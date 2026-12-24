import asyncio
import json
import os
from pathlib import Path
import subprocess
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
import pytest
from fastapi import Request

from app.auth import AuthContext, AuthFailure, authenticate
from app.database import open_pool, transaction
from app.food import CommerceError, conflict, normalize
from app.main import app


@pytest.mark.parametrize("diet,kind,jain,tags,allowed", [
    ("veg", "egg", False, [], False),
    ("veg", "veg", False, ["egg"], False),
    ("jain", "veg", False, [], False),
    ("jain", "veg", True, [], True),
    ("eggetarian", "egg", False, [], True),
    ("eggetarian", "nonveg", False, [], False),
    ("eggetarian", "veg", False, ["shellfish"], False),
    ("nonveg", "nonveg", False, [], True),
])
def test_diets(diet, kind, jain, tags, allowed):
    dish = {"veg_type": kind, "jain_friendly": jain, "allergens": tags}
    assert conflict(dish, diet, set()) == (None if allowed else "DIET_CONFLICT")


@pytest.mark.parametrize("alias,tag", [
    (" Peanuts ", "peanut"), ("Tree Nuts", "tree_nut"), ("milk", "dairy"),
    ("eggs", "egg"), ("soya", "soy"), ("wheat", "gluten"), ("shell-fish", "shellfish"),
    ("nuts", "groundnut"), ("nuts", "treenuts"),
])
def test_allergens(alias, tag):
    dish = {"veg_type": "veg", "jain_friendly": False, "allergens": [tag]}
    assert conflict(dish, "nonveg", normalize([alias])) == "ALLERGEN_CONFLICT"


@pytest.mark.parametrize("bad", [
    {"veg_type": None}, {"jain_friendly": 1}, {"allergens": None}, {"allergens": [None]},
])
def test_missing_safety(bad):
    dish = {"veg_type": "veg", "jain_friendly": False, "allergens": [], **bad}
    with pytest.raises(CommerceError, match="SAFETY_DATA_MISSING"):
        conflict(dish, "nonveg", set())


@pytest.fixture(scope="module")
def pool():
    if os.getenv("TWIGGY_TEST_CLUSTER") != "1":
        pytest.skip("Run tests/run_postgres.py for isolated commerce integration tests")
    url = os.environ["TEST_DATABASE_URL"]
    assert url == os.environ["DATABASE_URL"]
    assert urlsplit(url).hostname == "127.0.0.1" and urlsplit(url).query == "sslmode=disable"
    db = open_pool()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def users(pool, monkeypatch):
    ids = {key: uuid4() for key in ("a", "b", "empty")}

    def identity(request: Request):
        key = request.headers.get("x-test-user")
        if key not in ids:
            raise AuthFailure()
        return AuthContext(str(ids[key]), None)

    monkeypatch.setitem(app.dependency_overrides, authenticate, identity)
    monkeypatch.setattr(app.state, "db_pool", pool, raising=False)
    with transaction(pool) as db:
        for key, user in ids.items():
            db.execute("insert into auth.users values (%s)", (user,))
            if key != "empty":
                db.execute("""insert into profiles(user_id,city,diet,allergens,budget)
                              values(%s,'Bengaluru','veg','{}',500)""", (user,))
    return ids


def api(path="/api/cart", body=None, user="a", status=200):
    async def request():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            headers = {"x-test-user": user}
            if body is None:
                return await client.get(path, headers=headers)
            return await client.patch(path, json=body, headers=headers)

    response = asyncio.run(request())
    assert response.status_code == status, response.text[:200]
    assert response.headers["cache-control"] == "no-store"
    return response.json()


ADD = {"action": "add", "dishId": "D0001"}


def test_combined_discovery(pool, users):
    with transaction(pool) as db:
        db.execute("update profiles set lat=13.04221,lng=77.61355 where user_id=%s", (users["a"],))
    result = api("/api/restaurants?city=bengaluru&cuisine=South+Indian&minRating=4.7&maxEta=10"
                 "&minSpice=4&maxSpice=4&minPrice=343&maxPrice=343&allergens=peanuts&sort=eta")
    row = next(r for r in result if r["id"] == "R001")
    assert row["travelMinutes"] == 0 and row["destination"] == "coordinates"
    assert row["items"][0]["id"] == "D0001" and row["etaMinutes"] == 10
    assert api("/api/restaurants?maxEta=1") == []
    assert api("/api/restaurants?allergens=invalid", status=409) == {"code": "UNKNOWN_ALLERGEN"}


def test_menu_sort_availability(users):
    menu = api("/api/restaurants/R001/menu")
    assert menu["travelMinutes"] > 0 and menu["destination"] == "city_center"
    assert all(d["veg_type"] == "veg" for d in menu["items"])
    assert "description" not in api("/api/restaurants/R007/menu")
    assert api("/api/restaurants/R999/menu", status=404) == {"code": "RESTAURANT_NOT_FOUND"}
    assert api("/api/restaurants/bad/menu", status=400) == {"code": "INVALID_INPUT"}
    closed = api("/api/restaurants?availability=closed")
    assert closed and all(not r["is_open"] for r in closed)
    for sort, field in (("rating", "rating"), ("price", "minPrice"), ("eta", "etaMinutes")):
        rows = api(f"/api/restaurants?sort={sort}&diet=jain&allergens=milk&allergens=peanuts")
        assert rows and rows == sorted(rows, key=lambda r: (r[field] * (-1 if sort == "rating" else 1), r["id"]))
        assert all(d["jain_friendly"] for r in rows for d in r["items"])


def test_edits_and_rollback(pool, users):
    assert api(body=ADD)["total"] == 343
    with transaction(pool) as db:
        db.execute("update profiles set allergens='{tree_nut}' where user_id=%s", (users["a"],))
    for dish, code in [("D0002", "DIET_CONFLICT"), ("D0026", "MULTIPLE_RESTAURANTS"),
                       ("D0003", "ALLERGEN_CONFLICT"), ("D9999", "DISH_NOT_FOUND")]:
        change = {"action": "replace", "dishId": "D0001", "replacementId": dish}
        assert api(body=change, status=404 if dish == "D9999" else 409) == {"code": code}
    assert api()["total"] == 343
    with transaction(pool) as db:
        assert db.execute("select version from carts where user_id=%s", (users["a"],)).fetchone()["version"] == 2
    assert api(body={**ADD, "action": "update", "quantity": 2})["total"] == 686
    assert api(body={**ADD, "action": "replace", "replacementId": "D0005"})["total"] == 572
    assert api(body={"action": "remove", "dishId": "D0005"})["total"] == 0
    assert api(body={"action": "clear"}) == api()


def test_limits_and_rejections(pool, users):
    assert api(body={**ADD, "dishId": "D0301"}, status=409) == {"code": "RESTAURANT_CLOSED"}
    assert api(body={**ADD, "spendingLimit": 342}, status=409) == {"code": "SPENDING_LIMIT"}
    with transaction(pool) as db:
        assert not db.execute("select id from carts where user_id=%s", (users["a"],)).fetchone()
    api(body={**ADD, "spendingLimit": 686})
    cart = api(body={**ADD, "spendingLimit": 999})
    assert cart["spendingLimit"] == 686 and cart["warnings"] == ["ABOVE_DEFAULT_BUDGET"]
    assert api(body=ADD, status=409) == {"code": "SPENDING_LIMIT"}
    assert api() == cart
    api(body={"action": "clear"})
    assert "HIGH_VALUE" in api(body={**ADD, "quantity": 100})["warnings"]
    assert api(body=ADD, status=409) == {"code": "QUANTITY_LIMIT"}
    assert api()["total"] == 34300


def test_validation_and_ownership(users):
    assert api(user="empty", status=409) == {"code": "PROFILE_REQUIRED"}
    assert api(user="unknown", status=401)["code"] == "UNAUTHORIZED"
    for value in (0, -1, 101, "2", 1.5, True, None):
        assert api(body={**ADD, "quantity": value}, status=400) == {"code": "INVALID_INPUT"}
    a = api(body={**ADD, "quantity": 2.0})
    assert api(user="b")["items"] == []
    assert api(body={**ADD, "user_id": str(users["a"])}, user="b", status=400) == {"code": "INVALID_INPUT"}
    assert api(body={**ADD, "action": "remove"}, user="b", status=409) == {"code": "CART_EMPTY"}
    api(body=ADD, user="b")
    api(body={"action": "clear"}, user="b")
    assert api() == a


def test_revalidate_current_profile_and_catalog(pool, users):
    api(body=ADD)
    with transaction(pool) as db:
        db.execute("update profiles set city='Delhi' where user_id=%s", (users["a"],))
    assert api(body=ADD, status=409) == {"code": "OUTSIDE_CITY"}
    with transaction(pool) as db:
        db.execute("update profiles set city='Bengaluru' where user_id=%s", (users["a"],))
        db.execute("update dishes set allergens=array[null]::text[] where id='D0001'")
    try:
        assert api(body=ADD, status=409) == {"code": "SAFETY_DATA_MISSING"}
        assert api("/api/restaurants/R001/menu", status=409) == {"code": "SAFETY_DATA_MISSING"}
        for price in (2000, 2001):
            with transaction(pool) as db:
                db.execute("update dishes set allergens='{}', price=%s where id='D0001'", (price,))
            result = api()
            assert result["total"] == price
            assert ("HIGH_VALUE" in result["warnings"]) == (price > 2000)
    finally:
        with transaction(pool) as db:
            db.execute("update dishes set allergens='{}', price=343 where id='D0001'")


def test_concurrent_first_adds(pool, users):
    with ThreadPoolExecutor(4) as threads:
        results = list(threads.map(lambda _: api(body=ADD), range(4)))
    assert sorted(r["total"] for r in results) == [343, 686, 1029, 1372]
    with transaction(pool) as db:
        assert db.execute("select version from carts where user_id=%s", (users["a"],)).fetchall() == [{"version": 5}]


def test_express_parity(users):
    cases = [
        ("/api/restaurants" + query, None) for query in (
            "", "?availability=all&sort=price", "?availability=closed", "?city=Mumbai&sort=eta",
            "?cuisine=South+Indian&minSpice=2&maxPrice=400&minRating=4&maxEta=50",
            "?allergens=milk,nuts&diet=jain", "?allergens=soy&allergens=wheat",
            "?minSpice=6", "?page=2", "?allergens=unknown", "?minSpice=&maxSpice=4e0",
            "/R001/menu", "/R007/menu", "/R999/menu", "/bad/menu",
        )
    ]
    cases.extend(("/api/cart", body) for body in (
        None, {}, {"action": "clear"}, {**ADD, "quantity": None}, 42, [], {"payload": "x" * 16384},
        {**ADD, "quantity": "2"}, {**ADD, "spendingLimit": None},
        {**ADD, "dishId": "D0301"}, {**ADD, "dishId": "D9999"},
        {**ADD, "spendingLimit": 686}, {**ADD, "dishId": "D0002"},
        {**ADD, "dishId": "D0026"}, {**ADD, "action": "update", "quantity": 2},
        ADD, None, {**ADD, "action": "replace", "replacementId": "D0005"},
        {**ADD, "action": "remove"}, {"action": "remove", "dishId": "D0005"},
        ADD, {"action": "clear"}, None,
    ))
    reference = subprocess.run(
        ["node", Path(__file__).with_name("express_reference.mjs")],
        input=json.dumps({"user": str(users["b"]), "cases": cases}).encode(),
        stdout=subprocess.PIPE, check=True, timeout=60,
    )
    for (path, body), (status, cache, expected) in zip(cases, json.loads(reference.stdout), strict=True):
        assert cache == "no-store"
        assert api(path, body, status=status) == expected, (path, body)
