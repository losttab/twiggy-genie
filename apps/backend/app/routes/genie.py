from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from groq import APITimeoutError
from pydantic import BaseModel, ConfigDict, Field

from ..agent import AgentError, Answer, answer
from .profile import get_profile

router = APIRouter(prefix="/api")


class Prompt(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    message: str = Field(min_length=1, max_length=2000)


@router.post("/genie", response_model=Answer)
async def genie(request: Request, prompt: Prompt, profile=Depends(get_profile)):
    if isinstance(profile, JSONResponse):
        return profile
    defaults = profile.model_dump(include={"city", "diet", "allergens", "budget"}) if profile else {}
    # MCP's async task groups can wrap failures in an ExceptionGroup.
    try:
        return await answer(request.app, request.headers["authorization"], prompt.message, defaults)
    except Exception as error:
        while isinstance(error, ExceptionGroup) and len(error.exceptions) == 1:
            error = error.exceptions[0]
        if isinstance(error, (TimeoutError, APITimeoutError)):
            return JSONResponse({"code": "AGENT_TIMEOUT"}, status_code=504)
        if isinstance(error, AgentError) and str(error) != "AGENT_UNAVAILABLE":
            return JSONResponse({"code": str(error)}, status_code=502)
        return JSONResponse({"code": "AGENT_UNAVAILABLE"}, status_code=503)
