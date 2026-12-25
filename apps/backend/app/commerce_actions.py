"""Transaction-level commerce actions shared by the REST/MCP and Genie paths."""
from . import cart, orders
from .food import CommerceError
from .schemas.commerce import Acknowledge, Placement


def lock_profile(db, owner):
    profile = db.execute("select * from profiles where user_id=%s for update", (owner,)).fetchone()
    if not profile:
        raise CommerceError("PROFILE_REQUIRED")
    return profile


def add(db, profile, change):
    owner = profile["user_id"]
    updated = cart.edit(db, owner, cart.active_cart(db, owner), change)
    return cart.quote(db, profile, updated)


def preview(db, profile, limit):
    current = cart.active_cart(db, profile["user_id"])
    if not current:
        raise CommerceError("CART_EMPTY")
    return orders.preview(db, profile, current, limit)


def place(db, profile, confirmation, accept_budget, high_value_total=None):
    if high_value_total is not None:
        orders.checkout(db, profile, Acknowledge(confirmationId=confirmation, confirmedTotal=high_value_total))
    return orders.checkout(db, profile, Placement(confirmationId=confirmation, confirmed=True,
                                                  acceptBudgetOverrun=accept_budget))


def cancel(db, owner, order_id):
    return orders.lifecycle(db, owner, order_id, cancel=True)
