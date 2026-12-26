from .catalog import travel
from .conversation_food import effective
from .food import CommerceError, conflict
from .schemas.commerce import Add, Clear, Remove, Replace, Update


def active_cart(conn, user_id):
    return conn.execute(
        "select * from carts where user_id=%s and active for update", (user_id,)
    ).fetchone()


def edit(conn, user_id, cart, change: Add | Clear | Remove | Replace | Update):
    if isinstance(change, Clear):
        if cart:
            conn.execute(
                "update carts set active=false, version=version+1 where id=%s and user_id=%s",
                (cart["id"], user_id),
            )
        return None

    quantity = None if isinstance(change, Remove) else change.quantity
    if not isinstance(change, Add):
        if not cart:
            raise CommerceError("CART_EMPTY")
        removed = conn.execute(
            """delete from cart_items i using carts c
               where i.cart_id=c.id and c.id=%s and c.user_id=%s and i.dish_id=%s
               returning i.quantity""",
            (cart["id"], user_id, change.dishId),
        ).fetchone()
        if not removed:
            raise CommerceError("ITEM_NOT_FOUND", 404)
        if quantity is None:
            quantity = removed["quantity"]

    if not isinstance(change, Remove):
        dish_id = change.replacementId if isinstance(change, Replace) else change.dishId
        dish = conn.execute(
            "select restaurant_id from dishes where id=%s for share", (dish_id,)
        ).fetchone()
        if not dish:
            raise CommerceError("DISH_NOT_FOUND", 404)
        if not cart:
            cart = conn.execute(
                "insert into carts(user_id,restaurant_id) values(%s,%s) returning *",
                (user_id, dish["restaurant_id"]),
            ).fetchone()
        if cart["restaurant_id"] != dish["restaurant_id"]:
            raise CommerceError("MULTIPLE_RESTAURANTS")
        conn.execute(
            """insert into cart_items(cart_id,restaurant_id,dish_id,quantity)
               select id,restaurant_id,%s,%s from carts where id=%s and user_id=%s
               on conflict(cart_id,dish_id) do update
               set quantity=cart_items.quantity+excluded.quantity""",
            (dish_id, quantity, cart["id"], user_id),
        )

    limit = change.spendingLimit if isinstance(change, Add) else None
    return conn.execute(
        """update carts c set version=version+1,
           active=exists(select 1 from cart_items where cart_id=c.id),
           spending_limit=least(spending_limit,%s::integer)
           where id=%s and user_id=%s returning *""",
        (limit, cart["id"], user_id),
    ).fetchone()


def quote(conn, profile, cart, *, candidate_rows=None):
    rows = candidate_rows if candidate_rows is not None else []
    if candidate_rows is None and cart and cart["active"]:
        rows = conn.execute(
            """select d.*,i.quantity from cart_items i join dishes d on d.id=i.dish_id
               join carts c on c.id=i.cart_id where c.id=%s and c.user_id=%s
               order by d.id for share of d,i""",
            (cart["id"], profile["user_id"]),
        ).fetchall()
    if not rows:
        return {"items": [], "total": 0, "etaMinutes": 0, "warnings": [], "spendingLimit": None}
    restaurant = conn.execute(
        "select id,city,lat,lng,is_open from restaurants where id=%s for share",
        (cart["restaurant_id"],),
    ).fetchone()
    if not restaurant or not restaurant["is_open"]:
        raise CommerceError("RESTAURANT_CLOSED")
    if profile["city"].strip().lower() != restaurant["city"].lower():
        raise CommerceError("OUTSIDE_CITY")

    diet, excluded = effective(conn, profile)
    items = []
    for dish in rows:
        error = conflict(dish, diet, excluded)
        if error:
            raise CommerceError(error)
        if dish["quantity"] > 100:
            raise CommerceError("QUANTITY_LIMIT")
        items.append({
            "dishId": dish["id"], "name": dish["name"], "quantity": dish["quantity"],
            "unitPrice": dish["price"], "subtotal": dish["price"] * dish["quantity"],
        })

    total = sum(item["subtotal"] for item in items)
    limit = cart["spending_limit"]
    if total > 2147483647 or (limit is not None and total > limit):
        raise CommerceError("SPENDING_LIMIT")
    warnings = []
    if total > profile["budget"]:
        warnings.append("ABOVE_DEFAULT_BUDGET")
    if total > 2000:
        warnings.append("HIGH_VALUE")
    trip = travel(restaurant, profile)
    return {
        "restaurantId": restaurant["id"], "items": items, "total": total,
        "spendingLimit": limit, "warnings": warnings, **trip,
        "etaMinutes": trip["travelMinutes"] + max(d["prep_minutes"] for d in rows),
    }
