from contextlib import contextmanager
from typing import Any

from fastapi import APIRouter, Body, Request
from pydantic import ValidationError

from .. import cart, catalog
from ..auth import CurrentUser
from ..database import transaction
from ..food import CommerceError
from ..schemas.commerce import Filters, Mutation, RestaurantId

router = APIRouter(prefix="/api")


@contextmanager
def with_profile(request: Request, user_id: str):
    with transaction(request.app.state.db_pool) as conn:
        # A stable owner lock also serializes concurrent first-cart creation.
        profile = conn.execute(
            "select * from profiles where user_id=%s for update", (user_id,)
        ).fetchone()
        if not profile:
            raise CommerceError("PROFILE_REQUIRED")
        try:
            yield conn, profile
        except ValidationError:
            raise CommerceError("INVALID_INPUT", 400) from None


@router.get("/restaurants")
def restaurants(request: Request, user: CurrentUser):
    with with_profile(request, user.user_id) as (conn, profile):
        params = request.query_params
        query = {key: params.getlist(key) if len(params.getlist(key)) > 1 else params[key]
                 for key in params}
        return catalog.search(conn, profile, Filters.model_validate(query))


@router.get("/restaurants/{id}/menu")
def menu(id: str, request: Request, user: CurrentUser):
    with with_profile(request, user.user_id) as (conn, profile):
        return catalog.search(conn, profile, Filters(), RestaurantId.validate_python(id))[0]


@router.get("/cart")
def view_cart(request: Request, user: CurrentUser):
    with with_profile(request, user.user_id) as (conn, profile):
        return cart.quote(conn, profile, cart.active_cart(conn, user.user_id))


@router.patch("/cart")
def mutate_cart(request: Request, user: CurrentUser, body: Any = Body(default=None)):
    with with_profile(request, user.user_id) as (conn, profile):
        current = cart.active_cart(conn, user.user_id)
        change = Mutation.validate_python(body)
        updated = cart.edit(conn, user.user_id, current, change)
        return cart.quote(conn, profile, updated)
