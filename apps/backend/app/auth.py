import re
from collections.abc import Iterator
from contextlib import ExitStack
from dataclasses import dataclass, field
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from fastapi.responses import JSONResponse
from supabase import AuthError, Client

from .supabase_client import user_client


@dataclass(frozen=True)
class AuthContext:
    user_id: str
    db: Client = field(repr=False)


class AuthFailure(Exception):
    def __init__(self, status: int = 401):
        self.status = status


def auth_error_response(_: Request, error: AuthFailure) -> JSONResponse:
    if error.status == 503:
        return JSONResponse(
            {"code": "SERVICE_UNAVAILABLE"},
            status_code=503,
            headers={"Cache-Control": "no-store"},
        )
    return JSONResponse(
        {"code": "UNAUTHORIZED", "error": "Invalid or missing session"},
        status_code=401,
        headers={"WWW-Authenticate": "Bearer", "Cache-Control": "no-store"},
    )


def authenticate(request: Request) -> Iterator[AuthContext]:
    headers = request.headers.getlist("authorization")
    if len(headers) != 1:
        raise AuthFailure()
    match = re.fullmatch(r"Bearer ([!-~]+)", headers[0], re.I | re.ASCII)
    if not match or "," in match[1]:
        raise AuthFailure()
    token = match[1]
    with ExitStack() as stack:
        try:
            db = stack.enter_context(user_client(token))
            result = db.auth.get_user(token)
            if not result or not result.user:
                raise AuthFailure()
            context = AuthContext(str(UUID(result.user.id)), db)
        except AuthError:
            # Express treats Supabase Auth error results as unauthenticated.
            raise AuthFailure() from None
        except AuthFailure:
            raise
        except Exception:
            # Never propagate SDK details or credentials into a response or traceback.
            raise AuthFailure(503) from None
        yield context


CurrentUser = Annotated[AuthContext, Depends(authenticate)]
