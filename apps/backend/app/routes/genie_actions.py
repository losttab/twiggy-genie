"""Authenticated action controls. No model output reaches this dispatcher."""
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from .. import conversations
from ..agent import Answer, redact_secrets
from ..auth import CurrentUser
from ..database import transaction
from ..food import CommerceError
from ..commerce_actions import add, preview, place, cancel, lock_profile
from ..orders import lifecycle
from ..schemas.commerce import Add, DishId, Limit, Quantity
from ..schemas.mcp import Cart, Order, OrderDetails, OrderPreview, PendingAction

router = APIRouter(prefix="/api/genie/conversations")


class Control(BaseModel):
    model_config = ConfigDict(extra="forbid")
    requestId: UUID
    expectedRevision: Annotated[int, Field(strict=True, ge=0, le=2147483647)]


class AddControl(Control):
    action: Literal["add_to_cart"]
    dishId: DishId
    quantity: Annotated[Quantity, Field(strict=True)] = 1
    spendingLimit: Annotated[Limit, Field(strict=True)] | None = None


class PreviewControl(Control):
    action: Literal["preview_order"]
    spendingLimit: Annotated[Limit, Field(strict=True)] | None = None


class CancelControl(Control):
    action: Literal["prepare_cancel"]
    orderId: UUID


class Approval(Control):
    action: Literal["confirm_order", "confirm_cancel"]
    pendingId: UUID
    approved: Annotated[bool, Field(strict=True)]
    approvedTotal: Annotated[int, Field(strict=True, gt=0)] | None = None
    acknowledgeHighValue: Annotated[bool, Field(strict=True)] = False
    acceptBudgetOverrun: Annotated[bool, Field(strict=True)] = False


ActionControl = Annotated[AddControl | PreviewControl | CancelControl | Approval,
                          Field(discriminator="action")]
CONTROLS = {"add_to_cart": AddControl, "preview_order": PreviewControl, "prepare_cancel": CancelControl}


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


def execute(db, owner, cid, control):
    pending = None
    if isinstance(control, AddControl):
        profile = lock_profile(db, owner)
        change = Add(action="add", dishId=control.dishId, quantity=control.quantity,
                     **({"spendingLimit": control.spendingLimit} if control.spendingLimit else {}))
        data = Cart.model_validate(add(db, profile, change))
        tool, reply = "add_to_cart", "Item added to your cart."
    elif isinstance(control, PreviewControl):
        profile = lock_profile(db, owner)
        data = OrderPreview.model_validate(preview(db, profile, control.spendingLimit))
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
    return Answer(reply=reply, toolsUsed=[tool], results=[data], conversationId=cid,
                  pendingAction=pending)


def commit_action(pool, owner, cid, control, message, authorization, *, create=False):
    with transaction(pool) as db:
        if create:
            db.execute("insert into conversations(id,user_id) values (%s,%s) on conflict do nothing",
                       (cid, owner))
        state = conversations.owned(db, owner, cid, lock=True)
        cached = conversations.replay(db, owner, cid, control.requestId, message)
        if cached is not None:
            return cached
        if state["revision"] != control.expectedRevision:
            raise conversations.ConversationError("CONVERSATION_CHANGED", 409)
        answer = execute(db, owner, cid, control)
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
