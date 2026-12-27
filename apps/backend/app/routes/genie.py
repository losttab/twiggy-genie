from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from groq import APIStatusError, APITimeoutError
from pydantic import BaseModel, ConfigDict, Field

from .. import conversations
from ..recommendations import ground
import re

from ..action_intent import (OrderProposal, QuantityProposal, delegated_order, delivery_limit, exact_action,
                             quantity_edit, recent_entities, unclear_dish, checkout_add_intent, checkout_selection,
                             matches_dish)
from ..agent import AgentError, Answer, answer, price_cap, redact_secrets
from ..auth import CurrentUser
from ..database import DatabaseUnavailable
from ..food import CommerceError
from ..conversation_food import CLEAR, declared
from ..schemas.mcp import SearchResults, Restaurant
from .genie_actions import CONTROLS, SelectedCheckout, SwapControl, commit_action
from .profile import get_profile

router = APIRouter(prefix="/api")


class Prompt(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    message: str = Field(min_length=1, max_length=2000)
    conversationId: UUID | None = None
    requestId: UUID | None = None


@router.post("/genie", response_model=Answer)
async def genie(request: Request, prompt: Prompt, user: CurrentUser, profile=Depends(get_profile)):
    if isinstance(profile, JSONResponse):
        return profile
    defaults = profile.model_dump(include={"city", "diet", "allergens", "budget"}) if profile else {}
    authorization = request.headers["authorization"]
    message = redact_secrets(prompt.message, authorization)
    owner = user.user_id
    create = prompt.conversationId is None
    cid = prompt.conversationId or (
        uuid5(NAMESPACE_URL, f"twiggy-genie/{owner}/{prompt.requestId}") if prompt.requestId else uuid4()
    )
    pool = request.app.state.db_pool
    # MCP's async task groups can wrap failures in an ExceptionGroup.
    try:
        exclusions, diets = declared(message)
        clear = message.casefold().replace(chr(8217), "'").strip().rstrip(".!") == CLEAR
        if exclusions or diets or clear:
            if clear and create:
                raise CommerceError("CONVERSATION_NOT_FOUND", 404)
            if clear and not prompt.requestId:
                raise CommerceError("REQUEST_ID_REQUIRED", 400)
            recorded = await run_in_threadpool(conversations.record_food_safety, pool, owner, cid, create,
                                               prompt.requestId, message, exclusions, diets, clear=clear)
            if recorded is not None:
                return recorded
        revision, history, cap, cached = await run_in_threadpool(
            conversations.load, pool, owner, cid, create, prompt.requestId, message)
        if cached is not None:
            return cached
        if checkout_add_intent(message):
            selection = checkout_selection(message, price_cap)
            if selection is None:
                result = Answer(reply="Please clarify the dish/restaurant, quantity or total-budget wording for the checkout preview. Nothing was added.", toolsUsed=[])
            elif not prompt.requestId:
                raise CommerceError("REQUEST_ID_REQUIRED", 400)
            else:
                if selection.spendingLimit is None:
                    selection.spendingLimit = cap
                if selection.spendingLimit is not None and selection.spendingLimit < 1:
                    raise CommerceError("SPENDING_LIMIT")
                control = SelectedCheckout(**selection.model_dump(), requestId=prompt.requestId,
                    expectedRevision=revision, contextDishIds=[row["id"] for row in recent_entities(history)
                        if re.fullmatch(r"D[0-9]{4}", row["id"]) and row.get("complete")
                        and row.get("uniqueName") and matches_dish(selection.dishRef, row.get("name") or "")])
                max_eta = delivery_limit(message)
                for turn in reversed(history):
                    if max_eta is not None:
                        break
                    if turn["role"] == "user":
                        max_eta = delivery_limit(turn["text"])
                return await run_in_threadpool(commit_action, pool, owner, cid, control, message,
                                               authorization, create=create, max_eta=max_eta)
            result.conversationId = cid
            return await run_in_threadpool(conversations.save, pool, owner, cid, create, revision,
                                           prompt.requestId, message, result)
        swap = re.fullmatch(r"(?i)(?:please )?(?:swap|replace) (.{1,120}?) (?:for|with) "
                            r"(something (?:less spicy|milder)|D[0-9]{4})[.!?]*", message)
        if swap:
            if not prompt.requestId:
                raise CommerceError("REQUEST_ID_REQUIRED", 400)
            control = SwapControl(action="swap_item", source=swap[1],
                                  replacementId=swap[2].upper() if swap[2].upper().startswith("D") else None,
                                  requestId=prompt.requestId, expectedRevision=revision)
            return await run_in_threadpool(commit_action, pool, owner, cid, control, message,
                                           authorization, create=create)
        action = exact_action(message, history, price_cap)
        quantity = quantity_edit(message)
        if quantity is not None and 1 <= quantity <= 100:
            entities = recent_entities(history)
            dishes = {row["id"] for row in entities if re.fullmatch(r"D[0-9]{4}", row["id"])}
            if len(dishes) == 1 and all(row.get("complete") for row in entities):
                action = QuantityProposal(action="set_quantity", dishId=next(iter(dishes)), quantity=quantity)
        if isinstance(action, OrderProposal) and cap is not None:
            if cap < 1 and action.spendingLimit is None:
                raise CommerceError("SPENDING_LIMIT")
            if action.spendingLimit is None:
                action.spendingLimit = cap
        if action and prompt.requestId:
            control = CONTROLS[action.action](
                **action.model_dump(), requestId=prompt.requestId, expectedRevision=revision)
            return await run_in_threadpool(commit_action, pool, owner, cid, control, message,
                                           authorization, create=create)
        if action:
            result = Answer(reply="Review the proposed action. No action has been taken.",
                            toolsUsed=[], actionProposal=action)
        elif quantity is not None:
            result = Answer(reply="Which cart item and quantity (1 to 100) should I use?", toolsUsed=[])
        elif unclear_dish(message, history) and re.match(r"(?i)(?:please )?add\b", message):
            result = Answer(reply="Which dish ID should I add?", toolsUsed=[])
        elif re.fullmatch(r"(?i)(?:yes|confirm(?: (?:my |the )?(?:order|cancellation))?|"
                          r"(?:please )?place (?:my |the )?order)[.!?]*", message):
            result = Answer(reply="Use the explicit confirmation control to approve an order or cancellation.",
                            toolsUsed=[])
        else:
            result = await answer(request.app, authorization, message, defaults, history, cap)
            if delegated_order(message) and prompt.requestId:
                limit = price_cap(message)
                if limit is None:
                    limit = cap
                if limit is None:
                    # Delegation does not imply consent to exceed the saved budget.
                    limit = defaults.get("budget")
                eta_limit = delivery_limit(message)
                rows = (row for data in result.results for row in (
                    data.restaurants if isinstance(data, SearchResults) else
                    [data] if isinstance(data, Restaurant) else []))
                candidates = [dish for row in rows if row.is_open for dish in row.items
                              if (limit is None or dish.price <= limit)
                              and (eta_limit is None or dish.etaMinutes <= eta_limit)]
                if candidates:
                    chosen = min(candidates, key=lambda dish: (dish.etaMinutes, dish.price, dish.id))
                    control = CONTROLS["add_and_preview"](
                        action="add_and_preview", dishId=chosen.id, quantity=1, spendingLimit=limit,
                        requestId=prompt.requestId, expectedRevision=revision)
                    return await run_in_threadpool(commit_action, pool, owner, cid, control, message,
                                                   authorization, create=create, delegated=True,
                                                   max_eta=eta_limit, discovery_tools=result.toolsUsed)
        result = await run_in_threadpool(ground, pool, owner, message, result,
                                        price_cap(message) if price_cap(message) is not None else cap)
        result.conversationId = cid
        # Scrub string values before serialization, retaining typed IDs and numbers.
        def scrub(value):
            if isinstance(value, str):
                return redact_secrets(value, authorization)
            if isinstance(value, list):
                return [scrub(item) for item in value]
            if isinstance(value, dict):
                return {key: scrub(item) for key, item in value.items()}
            return value

        result = Answer.model_validate(scrub(result.model_dump(mode="json")))
        return await run_in_threadpool(conversations.save, pool, owner, cid, create, revision,
                                       prompt.requestId, message, result)
    except conversations.ConversationError as error:
        return JSONResponse({"code": error.code}, status_code=error.status)
    except CommerceError as error:
        return JSONResponse({"code": error.code}, status_code=error.status)
    except Exception as error:
        while isinstance(error, ExceptionGroup) and len(error.exceptions) == 1:
            error = error.exceptions[0]
        if isinstance(error, (TimeoutError, APITimeoutError)):
            return JSONResponse({"code": "AGENT_TIMEOUT"}, status_code=504)
        if isinstance(error, APIStatusError):
            if error.status_code == 429:
                return JSONResponse({"code": "AGENT_RATE_LIMITED"}, status_code=503)
            if error.status_code == 400:
                return JSONResponse({"code": "AGENT_PROVIDER_REJECTED"}, status_code=502)
        if isinstance(error, AgentError) and str(error) != "AGENT_UNAVAILABLE":
            return JSONResponse({"code": str(error)}, status_code=502)
        return JSONResponse({"code": "AGENT_UNAVAILABLE"}, status_code=503)


def history_operation(operation, request, user, *args):
    try:
        return operation(request.app.state.db_pool, user.user_id, *args)
    except conversations.ConversationError as error:
        return JSONResponse({"code": error.code}, status_code=error.status)
    except DatabaseUnavailable:
        return JSONResponse({"code": "SERVICE_UNAVAILABLE"}, status_code=503)


@router.get("/genie/conversations")
def list_conversations(request: Request, user: CurrentUser):
    return history_operation(conversations.listing, request, user)


@router.get("/genie/conversations/{cid}/messages")
def conversation_messages(cid: UUID, request: Request, user: CurrentUser, after: int = Query(0, ge=0)):
    return history_operation(conversations.messages, request, user, cid, after)


@router.delete("/genie/conversations/{cid}", status_code=204)
def delete_conversation(cid: UUID, request: Request, user: CurrentUser):
    result = history_operation(conversations.delete, request, user, cid)
    return result if isinstance(result, Response) else Response(status_code=204)
