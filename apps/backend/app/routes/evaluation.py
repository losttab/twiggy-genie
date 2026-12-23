import logging
import secrets
from uuid import uuid4

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ..schemas.profile import EvaluationProfile
from ..supabase_client import admin_client, public_client, user_client


router = APIRouter(prefix="/api/eval")
logger = logging.getLogger(__name__)


class EvaluationToken(BaseModel):
    token: str


def _sign_in_and_insert(
    credentials: dict[str, str], user_id: str, profile: EvaluationProfile
) -> EvaluationToken:
    with public_client() as public:
        session = public.auth.sign_in_with_password(credentials).session
        if not session or session.user.id != user_id or not session.access_token:
            raise RuntimeError("Evaluation login failed")

    with user_client(session.access_token) as db:
        db.table("profiles").insert({**profile.model_dump(), "user_id": user_id}).execute()
    return EvaluationToken(token=session.access_token)


@router.post("/token", response_model=EvaluationToken)
def issue_token(profile: EvaluationProfile):
    credentials = {
        "email": f"eval-{uuid4()}@example.com",
        "password": secrets.token_hex(32),
    }
    try:
        with admin_client() as admin:
            created = admin.auth.admin.create_user({**credentials, "email_confirm": True})
            user_id = created.user.id
            try:
                return _sign_in_and_insert(credentials, user_id, profile)
            except Exception:
                # Auth and PostgREST cannot participate in a single transaction.
                try:
                    admin.auth.admin.delete_user(user_id)
                except Exception:
                    logger.error("Evaluation account cleanup failed for user %s", user_id)
                raise
    except Exception:
        return JSONResponse({"code": "SERVICE_UNAVAILABLE"}, status_code=503)
