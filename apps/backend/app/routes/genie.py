from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from groq import APITimeoutError
from pydantic import BaseModel, ConfigDict, Field

from .. import conversations
import re

from ..action_intent import exact_action, unclear_dish
from ..agent import AgentError, Answer, answer, price_cap, redact_secrets
from ..auth import CurrentUser
from ..database import DatabaseUnavailable
from ..food import CommerceError
from .genie_actions import CONTROLS, commit_action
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
        revision, history, cap, cached = await run_in_threadpool(
            conversations.load, pool, owner, cid, create, prompt.requestId, message)
        if cached is not None:
            return cached
        action = exact_action(message, history, price_cap)
        if action and prompt.requestId:
            control = CONTROLS[action.action](
                **action.model_dump(), requestId=prompt.requestId, expectedRevision=revision)
            return await run_in_threadpool(commit_action, pool, owner, cid, control, message,
                                           authorization, create=create)
        if action:
            result = Answer(reply="Review the proposed action. No action has been taken.",
                            toolsUsed=[], actionProposal=action)
        elif unclear_dish(message, history) and re.match(r"(?i)(?:please )?add\b", message):
            result = Answer(reply="Which dish ID should I add?", toolsUsed=[])
        elif re.fullmatch(r"(?i)(?:yes|confirm(?: (?:my |the )?(?:order|cancellation))?|"
                          r"(?:please )?place (?:my |the )?order)[.!?]*", message):
            result = Answer(reply="Use the explicit confirmation control to approve an order or cancellation.",
                            toolsUsed=[])
        else:
            result = await answer(request.app, authorization, message, defaults, history, cap)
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
