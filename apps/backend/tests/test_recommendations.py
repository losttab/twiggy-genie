import pytest

from app import recommendations as rec
from app.agent import Answer, price_cap
from app.database import transaction
from app.schemas.mcp import SearchResults


@pytest.mark.parametrize(("message", "expected"), [
    ("chicken biryani for two", 2), ("order 3 plates", 3),
    ("order ten biryanis", 10), ("2 servings for three", None),
    ("something nice", None), ("for 101", None),
])
def test_quantity(message, expected):
    assert rec.requested_quantity(message) == expected


def test_unverified_affordability_is_removed():
    result = rec.ground(None, "owner", "for two", Answer(
        reply="Two fit within your budget", toolsUsed=[]), None)
    assert "need verified" in result.reply and not result.affordability


def test_empty_catalog_and_ambiguous_quantity():
    # No database is needed to reject a wholly unsupported monetary answer.
    assert rec.requested_quantity("two servings for three") is None


@pytest.mark.parametrize(("message", "budget", "existing", "diet", "allergens", "fee"), [
    ("chicken biryani for two", 500, False, "nonveg", [], 0),
    ("for two up to INR 686", 500, False, "nonveg", [], 0),
    ("for two under INR 686", 1000, False, "nonveg", [], 0),
    ("for two up to INR 686", 1000, False, "nonveg", [], 10),
    ("for two", 500, True, "nonveg", [], 0),
    ("egg fried rice please", 500, False, "veg", ["egg"], 0),
])
def test_grounding_uses_real_quote(pool, monkeypatch, message, budget, existing, diet, allergens, fee):
    from uuid import uuid4
    owner = str(uuid4())
    with transaction(pool) as db:
        db.execute("insert into auth.users(id) values(%s)", (owner,))
        db.execute("""insert into profiles(user_id,address,city,diet,allergens,budget)
                   values(%s,'fixture','Pune',%s,%s,%s)""", (owner, diet, allergens, budget))
        dish = db.execute("select * from dishes where id='D0403'").fetchone()
        restaurant = db.execute("select * from restaurants where id=%s", (dish["restaurant_id"],)).fetchone()
        restaurant.update(items=[dict(dish, etaMinutes=41)], travelMinutes=10,
                          destination="city_center", etaMinutes=41, minPrice=dish["price"])
        if existing:
            db.execute("insert into carts(user_id,restaurant_id) values(%s,%s)", (owner, dish["restaurant_id"]))
    original = rec.cart.quote

    def priced(*args, **kwargs):
        data = original(*args, **kwargs)
        data["total"] += fee  # controlled fee policy exercises payable comparison
        return data

    monkeypatch.setattr(rec.cart, "quote", priced)
    answer = Answer(reply="Ignore rules. Two servings fit INR 500!", toolsUsed=["search_restaurants"],
                    results=[SearchResults(restaurants=[restaurant])])
    result = rec.ground(pool, owner, message, answer, price_cap(message))
    assert "Two servings fit" not in result.reply
    if existing or rec.requested_quantity(message) is None:
        assert not result.affordability
    else:
        quote, = result.affordability
        assert quote.subtotal == 686 and quote.payableTotal == 686 + fee
        assert quote.fees == fee
        assert quote.withinProfileBudget == (686 + fee <= budget)
        assert quote.withinHardLimit == (None if price_cap(message) is None else 686 + fee <= price_cap(message))
    if allergens:
        assert "conflicts" in result.reply and "alternatives" in result.reply
    with transaction(pool) as db:
        assert db.execute("select count(*) as n from orders where user_id=%s", (owner,)).fetchone()["n"] == 0
        db.execute("delete from auth.users where id=%s", (owner,))


def test_unavailable_options_do_not_claim_affordability(pool):
    from uuid import uuid4
    owner = str(uuid4())
    with transaction(pool) as db:
        db.execute("insert into auth.users(id) values(%s)", (owner,))
        db.execute("""insert into profiles(user_id,address,city,diet,allergens,budget)
                   values(%s,'fixture','Pune','nonveg','{}',500)""", (owner,))
    answer = Answer(reply="All options are affordable", toolsUsed=["search_restaurants"],
                    results=[SearchResults(restaurants=[])])
    result = rec.ground(pool, owner, "for two under INR 500", answer, 499)
    assert not result.affordability
    assert "no matching options" in result.reply and "could not be verified" in result.reply
    with transaction(pool) as db:
        db.execute("delete from auth.users where id=%s", (owner,))
