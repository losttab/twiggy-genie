from fastapi import APIRouter
from fastapi.responses import JSONResponse
from httpx import HTTPError
from postgrest.exceptions import APIError

from ..auth import CurrentUser
from ..schemas.profile import Profile, ProfileUpdate


router = APIRouter(prefix="/api")
columns = ",".join(Profile.model_fields)


@router.get("/profile", response_model=Profile | None)
def get_profile(user: CurrentUser):
    try:
        rows = (
            user.db.table("profiles")
            .select(columns)
            .eq("user_id", user.user_id)
            .execute()
            .data
        )
        return Profile.model_validate(rows[0]) if rows else None
    except (APIError, HTTPError, ValueError):
        return JSONResponse({"code": "SERVICE_UNAVAILABLE"}, status_code=503)


@router.put("/profile", response_model=Profile)
def put_profile(profile: ProfileUpdate, user: CurrentUser):
    values = profile.model_dump()
    try:
        user.db.table("profiles").upsert({**values, "user_id": user.user_id}).execute()
    except (APIError, HTTPError, ValueError):
        return JSONResponse({"code": "SERVICE_UNAVAILABLE"}, status_code=503)
    return values
