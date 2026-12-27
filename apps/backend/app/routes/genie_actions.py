"""Authenticated action controls. No model output reaches this dispatcher."""
from typing import Annotated, Literal
import re
from uuid import UUID

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from .. import cart, conversations
from ..agent import Answer, redact_secrets
from ..auth import CurrentUser
from ..database import transaction
from ..food import CommerceError
from ..commerce_actions import add, preview, place, cancel, lock_profile
from ..orders import lifecycle
from ..schemas.commerce import Add, DishId, Limit, Quantity, Replace, Update
from ..conversation_food import effective
from ..food import conflict
from ..action_intent import CheckoutSelection, matches_dish
from ..schemas.mcp import Cart, Order, OrderDetails, OrderPreview, PendingAction

router = APIRouter(prefix="/api/genie/conversations")


class Control(BaseModel):
    model_config = ConfigDict(extra="forbid")
    requestId: UUID
    expectedRevision: Annotated[int, Field(strict=True, ge=0, le=2147483647)]


class AddControl(Control):
    action: Literal["add_to_cart", "add_and_preview"]
    dishId: DishId
    quantity: Annotated[Quantity, Field(strict=True)] = 1
    spendingLimit: Annotated[Limit, Field(strict=True)] | None = None


class PreviewControl(Control):
    action: Literal["preview_order"]
    spendingLimit: Annotated[Limit, Field(strict=True)] | None = None


class SelectedCheckout(Control, CheckoutSelection):
    """Server-only selection parsed from the current message; absent from action API."""
    action: Literal["add_and_preview"] = "add_and_preview"
    contextDishIds: list[DishId] = Field(default_factory=list)


class QuantityControl(Control):
    action: Literal["set_quantity"]
    dishId: DishId
    quantity: Annotated[Quantity, Field(strict=True)]


class CancelControl(Control):
    action: Literal["prepare_cancel"]
    orderId: UUID


class SwapControl(Control):
    action: Literal["swap_item"]
    source: str = Field(min_length=1, max_length=120)
    replacementId: DishId | None = None


class Approval(Control):
    action: Literal["confirm_order", "confirm_cancel"]
    pendingId: UUID
    approved: Annotated[bool, Field(strict=True)]
    approvedTotal: Annotated[int, Field(strict=True, gt=0)] | None = None
    acknowledgeHighValue: Annotated[bool, Field(strict=True)] = False
    acceptBudgetOverrun: Annotated[bool, Field(strict=True)] = False


ActionControl = Annotated[AddControl | QuantityControl | SwapControl | PreviewControl | CancelControl | Approval,
                          Field(discriminator="action")]
CONTROLS = {"add_to_cart": AddControl, "add_and_preview": AddControl, "set_quantity": QuantityControl,
            "preview_order": PreviewControl, "prepare_cancel": CancelControl}


def approved_pending(db, owner, cid, control):
    if not control.approved:
        raise CommerceError("USER_APPROVAL_REQUIRED", 400)
    row = db.execute("""
        select m.response->'pendingAction' as pending, clock_timestamp() as now
        from conversations c join conversation_messages m on m.conversation_id=c.id
        where c.user_id=%s and c.id=%s and m.request_id=%s
        """, (owner, cid, control.pendingId)).fetchone()
    if not row or not row["pending"]:
        raise CommerceError("INVALID_PENDING_ACTION", 404)
    pending = PendingAction.model_validate(row["pending"])
    if pending.action != control.action:
        raise CommerceError("INVALID_PENDING_ACTION", 400)
    if pending.expiresAt <= row["now"]:
        raise CommerceError("CONFIRMATION_EXPIRED")
    if pending.approvedTotal != control.approvedTotal:
        raise CommerceError("TOTAL_MISMATCH")
    return pending


def execute(db, owner, cid, control, *, delegated=False, max_eta=None):
    pending = None
    if isinstance(control, SelectedCheckout):
        profile = lock_profile(db, owner)
        reference = control.dishRef
        named_id = re.fullmatch(r"(.+?)\s*\((d[0-9]{4})\)", reference, re.I)
        if named_id:
            reference = named_id[1].strip()
        # Exact catalog IDs can be supplied directly. Names without a venue require
        # verified conversation candidates; a named venue disambiguates its menu.
        explicit_id = named_id[2].upper() if named_id else (
            reference.upper() if re.fullmatch(r"d[0-9]{4}", reference, re.I) else None)
        mentioned_ids = re.findall(r"\bd[0-9]{4}\b", control.dishRef, re.I)
        if mentioned_ids and (len(mentioned_ids) != 1 or not explicit_id):
            return Answer(reply="Please provide one exact dish ID and its matching name and restaurant; nothing was added or previewed.", toolsUsed=[])
        ids = [explicit_id] if explicit_id else control.contextDishIds
        if not control.restaurantRef and not ids:
            return Answer(reply="Which dish and restaurant should I use for the checkout preview?", toolsUsed=[])
        rows = db.execute("""select d.id,d.name,r.id as restaurant_id from dishes d
                             join restaurants r on r.id=d.restaurant_id
                             where lower(r.city)=lower(%s)
                             and (%s::text is null or lower(r.name)=%s or lower(r.id)=%s)
                             and (cardinality(%s::text[])=0 or d.id=any(%s::text[]))
                             order by d.id for share of d,r""",
                          (profile["city"], control.restaurantRef, control.restaurantRef,
                           control.restaurantRef, ids, ids)).fetchall()
        matches = [row for row in rows if (
            row["id"] == explicit_id and (not named_id or matches_dish(reference, row["name"]))) or (
            not explicit_id and matches_dish(reference, row["name"]))]
        if len(matches) != 1:
            return Answer(reply="I couldn't resolve one exact dish and variant at the requested restaurant. Please provide the dish ID and restaurant; nothing was added or previewed.", toolsUsed=[])
        control = AddControl(action="add_and_preview", dishId=matches[0]["id"], quantity=control.quantity,
                             spendingLimit=control.spendingLimit, requestId=control.requestId,
                             expectedRevision=control.expectedRevision)
    if isinstance(control, SwapControl):
        profile = lock_profile(db, owner)
        current = cart.active_cart(db, owner)
        rows = db.execute("""select d.*,i.quantity from cart_items i join carts c on c.id=i.cart_id
                             join dishes d on d.id=i.dish_id where c.user_id=%s and c.id=%s
                             order by d.id for share of d,i""", (owner, current["id"] if current else None)).fetchall()
        source = control.source.casefold().removeprefix("the ")
        targets = [d for d in rows if source in {"it", "that", d["id"].casefold()}
                   or source in d["name"].casefold()]
        if len(targets) != 1:
            return Answer(reply="Which cart dish ID should I replace?", toolsUsed=[])
        old = targets[0]
        diet, excluded = effective(db, profile)
        candidates = db.execute("""select * from dishes where restaurant_id=%s and id<>%s
                                  order by spice_level,price,id for share""",
                                (current["restaurant_id"], old["id"])).fetchall()
        matches = [d for d in candidates if not conflict(d, diet, excluded)
                   and (d["id"] == control.replacementId if control.replacementId
                        else d["spice_level"] < old["spice_level"] and d["price"] <= old["price"])]
        if not matches:
            return Answer(reply="No compatible replacement matched at this restaurant. Your cart needs another choice.", toolsUsed=[])
        replacement = matches[0]
        data = Cart.model_validate(add(db, profile, Replace(action="replace", dishId=old["id"],
                                                          replacementId=replacement["id"])))
        tool, reply = "swap_item", f"Replaced {old['id']} with {replacement['id']}; quantity preserved. Review the updated cart before checkout."
    elif isinstance(control, (AddControl, QuantityControl)) and control.action != "add_and_preview":
        profile = lock_profile(db, owner)
        if isinstance(control, QuantityControl):
            current = cart.active_cart(db, owner)
            # A contextual quantity edit applies only while the verified target is the sole item.
            if not current or db.execute(
                """select i.dish_id from cart_items i join carts c on c.id=i.cart_id
                   where c.id=%s and c.user_id=%s""", (current["id"], owner)
            ).fetchall() != [{"dish_id": control.dishId}]:
                raise CommerceError("CART_CHANGED", 409)
            change = Update(action="update", dishId=control.dishId, quantity=control.quantity)
        else:
            change = Add(action="add", dishId=control.dishId, quantity=control.quantity,
                         **({"spendingLimit": control.spendingLimit} if control.spendingLimit else {}))
        data = Cart.model_validate(add(db, profile, change))
        tool, reply = ("set_quantity", "Cart quantity updated.") if isinstance(control, QuantityControl) else (
            "add_to_cart", "Item added to your cart.")
    elif isinstance(control, (AddControl, PreviewControl)):
        profile = lock_profile(db, owner)
        if delegated and cart.active_cart(db, owner):
            raise CommerceError("CART_CHANGED", 409)
        if isinstance(control, AddControl):
            add(db, profile, Add(action="add", dishId=control.dishId, quantity=control.quantity,
                                 **({"spendingLimit": control.spendingLimit} if control.spendingLimit else {})))
        data = OrderPreview.model_validate(preview(db, profile, control.spendingLimit))
        if data.spendingLimit is not None and data.total > data.spendingLimit:
            raise CommerceError("SPENDING_LIMIT")
        if max_eta is not None and data.etaMinutes > max_eta:
            raise CommerceError("DELIVERY_LIMIT", 409)
        pending = PendingAction(
            pendingId=control.requestId, action="confirm_order", confirmationId=data.confirmationId,
            expiresAt=data.expiresAt, approvedTotal=data.total,
            requiresHighValueAcknowledgement="HIGH_VALUE" in data.warnings,
            requiresBudgetOverrunConsent="ABOVE_DEFAULT_BUDGET" in data.warnings)
        tool, reply = "preview_order", "Review the cart and approve the total to place the order."
    elif isinstance(control, CancelControl):
        data = OrderDetails.model_validate(lifecycle(db, owner, control.orderId, cancel=False))
        if data.status not in {"PLACED", "ACCEPTED"}:
            raise CommerceError("CANCELLATION_CLOSED")
        expires = db.execute("select clock_timestamp() + interval '5 minutes' as expires").fetchone()
        pending = PendingAction(pendingId=control.requestId, action="confirm_cancel",
                                orderId=data.id, expiresAt=expires["expires"])
        tool, reply = "track_order", "Confirm cancellation of this order."
    else:
        target = approved_pending(db, owner, cid, control)
        if target.action == "confirm_cancel":
            data = OrderDetails.model_validate(cancel(db, owner, target.orderId))
            tool, reply = "cancel_order", "Order cancelled."
        else:
            if target.requiresHighValueAcknowledgement and not control.acknowledgeHighValue:
                raise CommerceError("HIGH_VALUE_CONFIRMATION_REQUIRED")
            if target.requiresBudgetOverrunConsent and not control.acceptBudgetOverrun:
                raise CommerceError("BUDGET_ACK_REQUIRED")
            profile = lock_profile(db, owner)
            data = Order.model_validate(place(
                db, profile, str(target.confirmationId), control.acceptBudgetOverrun,
                control.approvedTotal if control.acknowledgeHighValue else None))
            tool, reply = "place_order", "Order placed."
    tools = ["add_to_cart", tool] if control.action == "add_and_preview" else [tool]
    return Answer(reply=reply, toolsUsed=tools, results=[data], conversationId=cid,
                  pendingAction=pending)


def commit_action(pool, owner, cid, control, message, authorization, *, create=False,
                  delegated=False, max_eta=None, discovery_tools=()):
    with transaction(pool, owner) as db:
        if create:
            db.execute("insert into conversations(id,user_id) values (%s,%s) on conflict do nothing",
                       (cid, owner))
        state = conversations.owned(db, owner, cid, lock=True)
        cached = conversations.replay(db, owner, cid, control.requestId, message)
        if cached is not None:
            return cached
        if state["revision"] != control.expectedRevision:
            raise conversations.ConversationError("CONVERSATION_CHANGED", 409)
        answer = execute(db, owner, cid, control, delegated=delegated, max_eta=max_eta)
        if delegated:
            dish_id = answer.results[0].items[0].dishId
            answer.reply = (f"I selected dish {dish_id} from the verified matches. "
                            "Review the item, payable total and delivery estimate before approving.")
            answer.toolsUsed = [*discovery_tools, *answer.toolsUsed]
        # Display fields can originate in the untrusted catalog.
        for result in answer.results:
            for item in getattr(result, "items", []):
                field = "name" if hasattr(item, "name") else "dish_name"
                setattr(item, field, redact_secrets(getattr(item, field), authorization))
        conversations.append_turn(db, owner, cid, state["revision"], control.requestId, message, answer)
        return answer


@router.post("/{cid}/actions", response_model=Answer)
def submit(cid: UUID, control: ActionControl, request: Request, user: CurrentUser):
    message = control.model_dump_json(exclude={"requestId", "expectedRevision"})
    try:
        return commit_action(request.app.state.db_pool, user.user_id, cid, control, message,
                             request.headers["authorization"])
    except conversations.ConversationError as error:
        return JSONResponse({"code": error.code}, status_code=error.status)
