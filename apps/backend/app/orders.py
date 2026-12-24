from datetime import UTC, datetime

from psycopg.types.json import Jsonb

from .cart import active_cart, quote
from .food import CommerceError
from .schemas.commerce import Acknowledge, Placement

STAGES = ("PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED")


def timestamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def preview(conn, profile, cart, limit: int | None):
    user = profile["user_id"]
    if limit is not None and (cart["spending_limit"] is None or limit < cart["spending_limit"]):
        cart = conn.execute(
            """update carts set spending_limit=%s, version=version+1
               where user_id=%s and id=%s returning *""",
            (limit, user, cart["id"]),
        ).fetchone()
    summary = quote(conn, profile, cart)
    if not summary["items"]:
        raise CommerceError("CART_EMPTY")
    confirmation = conn.execute(
        """insert into order_confirmations
           (user_id,cart_id,restaurant_id,cart_version,total,expires_at,profile_revision,snapshot)
           values(%s,%s,%s,%s,%s,clock_timestamp()+interval '5 minutes',%s,%s)
           returning id,expires_at""",
        (user, cart["id"], cart["restaurant_id"], cart["version"], summary["total"],
         profile["revision"], Jsonb(summary)),
    ).fetchone()
    return {**summary, "confirmationId": confirmation["id"], "expiresAt": timestamp(confirmation["expires_at"])}


def checkout(conn, profile, data: Acknowledge | Placement):
    # The caller already holds the profile lock. Lock cart, confirmation, then quote rows.
    user = profile["user_id"]
    cart = active_cart(conn, user)
    key = (user, data.confirmationId)
    confirmation = conn.execute(
        """select cart_id,cart_version,profile_revision,consumed_at,high_value_ack_at,
                  expires_at<=clock_timestamp() as expired
           from order_confirmations where user_id=%s and id=%s for update""",
        key,
    ).fetchone()
    if not confirmation:
        raise CommerceError("INVALID_CONFIRMATION")
    if confirmation["consumed_at"]:
        raise CommerceError("CONFIRMATION_USED")
    if confirmation["expired"]:
        raise CommerceError("CONFIRMATION_EXPIRED")
    if (not cart or confirmation["cart_id"] != cart["id"]
            or confirmation["cart_version"] != cart["version"]
            or confirmation["profile_revision"] != profile["revision"]):
        raise CommerceError("STALE_CONFIRMATION")

    summary = quote(conn, profile, cart)
    if not conn.execute(
        "select 1 from order_confirmations where user_id=%s and id=%s and snapshot=%s",
        (*key, Jsonb(summary)),
    ).fetchone():
        raise CommerceError("STALE_CONFIRMATION")

    total = summary["total"]
    if isinstance(data, Acknowledge):
        if total <= 2000 or total != data.confirmedTotal:
            raise CommerceError("TOTAL_MISMATCH")
        conn.execute(
            """update order_confirmations set high_value_ack_at=clock_timestamp()
               where user_id=%s and id=%s""", key,
        )
        return {"acknowledged": True}

    if total > 2000 and not confirmation["high_value_ack_at"]:
        raise CommerceError("HIGH_VALUE_CONFIRMATION_REQUIRED")
    if total > profile["budget"] and not data.acceptBudgetOverrun:
        raise CommerceError("BUDGET_ACK_REQUIRED")

    # Use the same clock reading for the expiry predicate and consumed_at.
    used = conn.execute(
        """with instant as (select clock_timestamp() as ts)
           update order_confirmations set consumed_at=instant.ts from instant
           where user_id=%s and id=%s and consumed_at is null and expires_at>instant.ts
           returning id""", key,
    ).fetchone()
    if not used:
        raise CommerceError("CONFIRMATION_EXPIRED")
    order = conn.execute(
        """insert into orders(user_id,restaurant_id,confirmation_id,total,address_snapshot,
                              status,eta_minutes,created_at)
           values(%s,%s,%s,%s,%s,'PLACED',%s,clock_timestamp())
           returning id,status,total,eta_minutes,created_at""",
        (user, cart["restaurant_id"], used["id"], total, profile["address"] or profile["city"],
         summary["etaMinutes"]),
    ).fetchone()
    conn.execute(
        """insert into order_items(order_id,restaurant_id,dish_id,quantity,unit_price,dish_name)
           select %s,i.restaurant_id,d.id,i.quantity,d.price,d.name from cart_items i
           join dishes d on d.id=i.dish_id join carts c on c.id=i.cart_id
           where c.id=%s and c.user_id=%s""",
        (order["id"], cart["id"], user),
    )
    conn.execute("update carts set active=false where id=%s and user_id=%s", (cart["id"], user))
    order["created_at"] = timestamp(order["created_at"])
    return order


def lifecycle(conn, user: str, order_id: str, *, cancel: bool):
    key = (user, order_id)
    order = conn.execute(
        """select id,status,total,eta_minutes,created_at from orders
           where user_id=%s and id=%s for update""", key,
    ).fetchone()
    if not order:
        raise CommerceError("ORDER_NOT_FOUND", 404)

    # Read time after obtaining the lock, including time spent waiting for another caller.
    elapsed = conn.execute(
        "select extract(epoch from clock_timestamp() - %s::timestamptz) as seconds",
        (order["created_at"],),
    ).fetchone()["seconds"]
    steps = []
    if order["status"] in STAGES:
        start = STAGES.index(order["status"]) + 1
        steps.extend(STAGES[start:1 + max(0, int(elapsed) // 60)])
    if cancel:
        current = steps[-1] if steps else order["status"]
        if current not in ("PLACED", "ACCEPTED"):
            raise CommerceError("CANCELLATION_CLOSED")
        steps.append("CANCELLED")
    for status in steps:
        conn.execute("update orders set status=%s where user_id=%s and id=%s", (status, *key))
        order["status"] = status
    order["created_at"] = timestamp(order["created_at"])
    order["items"] = conn.execute(
        """select i.dish_id,i.dish_name,i.quantity,i.unit_price from order_items i
           join orders o on o.id=i.order_id where o.user_id=%s and o.id=%s order by i.dish_id""",
        key,
    ).fetchall()
    return order
