import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
import subprocess
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
from uuid import UUID, uuid4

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
            method = "PATCH" if path == "/api/cart" else "POST"
            return await client.request(method, path, json=body, headers=headers)

    response = asyncio.run(request())
    assert response.status_code in (status if isinstance(status, tuple) else (status,)), response.text[:200]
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
    place = {"confirmationId": "$preview", "confirmed": True}
    ack = {"confirmationId": "$preview", "confirmedTotal": 2058}
    cases.extend([
        ("/api/orders/preview", {}), ("/api/orders", {}), ("/api/orders", 42),
        ("/api/orders/bad", None), ("/api/orders/bad/cancel", {}),
        ("/api/orders/" + str(uuid4()), None),
        ("/api/orders", {**place, "confirmationId": str(uuid4())}),
        ("/api/cart", {**ADD, "quantity": 6}),
        ("/api/orders/preview", {"spendingLimit": None}),
        ("/api/orders/preview", {"spendingLimit": 2000}),
        ("/api/orders/preview", {"spendingLimit": 2058}),
        ("/api/orders", {**place, "confirmed": 1}),
        ("/api/orders", {**place, "confirmed": False}),
        ("/api/orders", {**place, "total": 1}),
        ("/api/orders", place),
        ("/api/orders/acknowledge", {**ack, "confirmedTotal": 1}),
        ("/api/orders/acknowledge", ack), ("/api/orders", place),
        ("/api/orders", {**place, "acceptBudgetOverrun": True}),
        ("/api/orders", place), ("/api/orders/acknowledge", ack),
        ("/api/cart", None), ("/api/orders/$order", None),
        ("/api/orders/$order/cancel", {}), ("/api/orders/$order/cancel", {}),
        ("/api/orders/$order", None),
    ])
    reference = subprocess.run(
        ["node", Path(__file__).with_name("express_reference.mjs")],
        input=json.dumps({"user": str(users["b"]), "cases": cases}).encode(),
        stdout=subprocess.PIPE, check=True, timeout=60,
    )
    confirmation_id = order_id = None
    for (path, body), (status, cache, expected) in zip(cases, json.loads(reference.stdout), strict=True):
        assert cache == "no-store"
        path = path.replace("$order", str(order_id))
        if isinstance(body, dict) and body.get("confirmationId") == "$preview":
            body = {**body, "confirmationId": confirmation_id}
        actual = api(path, body, status=status)
        if path == "/api/orders/preview" and status == 200:
            confirmation_id = actual["confirmationId"]
            compare_generated_fields(actual, expected, "confirmationId", "expiresAt")
        if status == 201:
            order_id = actual["id"]
        if path.startswith("/api/orders") and "created_at" in expected:
            assert actual["id"] == order_id
            compare_generated_fields(actual, expected, "id", "created_at")
        assert actual == expected, (path, body)
    assert confirmation_id and order_id


def compare_generated_fields(actual, expected, id_field, date_field):
    for result in (actual, expected):
        assert UUID(result.pop(id_field)).version == 4
        value = result.pop(date_field)
        assert len(value) == 24 and value.endswith("Z")
        datetime.fromisoformat(value)


def preview(**fields):
    return api("/api/orders/preview", fields)


def place(confirmation, status=201, user="a", **fields):
    body = {"confirmationId": confirmation, "confirmed": True, **fields}
    return api("/api/orders", body, user=user, status=status)


def assert_pending(pool, user, confirmation):
    with transaction(pool) as db:
        row = db.execute(
            """select c.active, k.consumed_at, o.id from order_confirmations k
               join carts c on c.id=k.cart_id left join orders o on o.confirmation_id=k.id
               where k.user_id=%s and k.id=%s""", (user, confirmation),
        ).fetchone()
        assert row == {"active": True, "consumed_at": None, "id": None}


def test_checkout_ownership_expiry_and_validation(pool, users):
    api(body=ADD)
    summary = preview(spendingLimit=343)
    cid = summary.pop("confirmationId")
    expiry = datetime.fromisoformat(summary.pop("expiresAt"))
    with transaction(pool) as db:
        row = db.execute(
            """select k.*, c.version, p.revision from order_confirmations k
               join carts c on c.id=k.cart_id join profiles p on p.user_id=k.user_id where k.id=%s""",
            (cid,),
        ).fetchone()
        assert row["user_id"] == users["a"] and row["snapshot"] == summary
        assert row["cart_version"] == row["version"] == 3
        assert row["profile_revision"] == row["revision"]
        assert 299 < (expiry - row["created_at"]).total_seconds() < 305
    for fields in ({"user_id": str(users["b"])}, {"confirmed": 1}, {"confirmed": False},
                   {"acceptBudgetOverrun": "true"}, {"high_value_ack_at": "approved"}):
        assert place(cid, 400, **fields) == {"code": "INVALID_INPUT"}
    assert place(str(uuid4()), 409) == {"code": "INVALID_CONFIRMATION"}
    assert place(cid, 409, "b") == {"code": "INVALID_CONFIRMATION"}
    assert api("/api/orders/acknowledge", {"confirmationId": cid, "confirmedTotal": 343},
               user="b", status=409) == {"code": "INVALID_CONFIRMATION"}
    with transaction(pool) as db:
        db.execute("""update order_confirmations set created_at=now()-interval '10 minutes',
                      expires_at=now()-interval '1 minute' where id=%s""", (cid,))
    assert place(cid, 409) == {"code": "CONFIRMATION_EXPIRED"}
    assert_pending(pool, users["a"], cid)


def test_version_revision_and_preview_cap(pool, users):
    api(body=ADD)
    first = preview()["confirmationId"]
    assert api("/api/orders/preview", {"spendingLimit": 342}, status=409) == {"code": "SPENDING_LIMIT"}
    assert api()["spendingLimit"] is None
    api(body={**ADD, "action": "update", "quantity": 1})
    assert place(first, 409) == {"code": "STALE_CONFIRMATION"}
    second = preview(spendingLimit=400)["confirmationId"]
    assert preview(spendingLimit=1000)["spendingLimit"] == 400
    with transaction(pool) as db:
        for budget in (800, 500):
            db.execute("update profiles set budget=%s where user_id=%s", (budget, users["a"]))
    assert place(second, 409) == {"code": "STALE_CONFIRMATION"}
    assert_pending(pool, users["a"], second)


@pytest.mark.parametrize("change,code", [
    ("price", "STALE_CONFIRMATION"), ("closed", "RESTAURANT_CLOSED"),
    ("diet", "DIET_CONFLICT"), ("allergen", "ALLERGEN_CONFLICT"), ("cap", "SPENDING_LIMIT"),
])
def test_checkout_revalidates_catalog(pool, users, change, code):
    with transaction(pool) as db:
        db.execute("update profiles set allergens='{soy}' where user_id=%s", (users["a"],))
    api(body=ADD)
    cid = preview(spendingLimit=350)["confirmationId"]
    try:
        with transaction(pool) as db:
            if change == "closed":
                db.execute("update restaurants set is_open=false where id='R001'")
            elif change == "diet":
                db.execute("update dishes set veg_type='egg' where id='D0001'")
            elif change == "allergen":
                db.execute("update dishes set allergens='{soya}' where id='D0001'")
            else:
                db.execute("update dishes set price=%s where id='D0001'", (351 if change == "cap" else 300,))
        assert place(cid, 409) == {"code": code}
        assert_pending(pool, users["a"], cid)
    finally:
        with transaction(pool) as db:
            db.execute("update restaurants set is_open=true where id='R001'")
            db.execute("update dishes set price=343,veg_type='veg',allergens='{}' where id='D0001'")


@pytest.mark.parametrize("price", [2000, 2001])
def test_checkout_approvals_and_snapshots(pool, users, price):
    try:
        with transaction(pool) as db:
            db.execute("update dishes set price=%s where id='D0001'", (price,))
        api(body=ADD)
        cid = preview()["confirmationId"]
        ack = {"confirmationId": cid, "confirmedTotal": price}
        if price > 2000:
            assert place(cid, 409) == {"code": "HIGH_VALUE_CONFIRMATION_REQUIRED"}
            assert api("/api/orders/acknowledge", ack) == {"acknowledged": True}
        else:
            assert api("/api/orders/acknowledge", ack, status=409) == {"code": "TOTAL_MISMATCH"}
        assert place(cid, 409) == {"code": "BUDGET_ACK_REQUIRED"}
        assert_pending(pool, users["a"], cid)
        order = place(cid, acceptBudgetOverrun=True)
    finally:
        with transaction(pool) as db:
            db.execute("update dishes set price=343 where id='D0001'")
    path = "/api/orders/" + order["id"]
    assert api(path)["items"] == [{"dish_id": "D0001", "quantity": 1, "unit_price": price,
                                   "dish_name": "Mysore Masala Dosa"}]
    assert api(path, user="b", status=404) == {"code": "ORDER_NOT_FOUND"}
    assert api(path + "/cancel", {}, user="b", status=404) == {"code": "ORDER_NOT_FOUND"}
    assert api(path)["status"] == "PLACED"


def test_concurrent_placement(pool, users):
    api(body=ADD)
    cid = preview()["confirmationId"]
    with ThreadPoolExecutor(4) as workers:
        results = list(workers.map(lambda _: place(cid, (201, 409)), range(4)))
    assert results.count({"code": "CONFIRMATION_USED"}) == 3
    placed, = [result for result in results if result.get("status") == "PLACED"]
    assert place(cid, 409) == {"code": "CONFIRMATION_USED"}
    with transaction(pool) as db:
        rows = db.execute(
            """select o.id, o.address_snapshot, o.total, i.quantity, i.unit_price, c.active,
                      k.consumed_at is not null as consumed
               from orders o join order_confirmations k on o.confirmation_id=k.id
               join carts c on k.cart_id=c.id join order_items i on i.order_id=o.id
               where o.user_id=%s""", (users["a"],),
        ).fetchall()
        assert rows == [{"id": UUID(placed["id"]), "address_snapshot": "Bengaluru", "total": 343,
                         "quantity": 1, "unit_price": 343, "active": False, "consumed": True}]


def test_partial_placement_rolls_back(pool, users, monkeypatch):
    api(body=ADD)
    cid = preview()["confirmationId"]
    # Inject a real trigger violation after both inserts, without changing the schema.
    cls = pool.connection_class
    execute = cls.execute
    reached = []

    def fail_after_items(conn, sql, *args, **kwargs):
        result = execute(conn, sql, *args, **kwargs)
        if sql.startswith("insert into order_items"):
            reached.append(result.rowcount)
            execute(conn, "update orders set status='DELIVERED' where confirmation_id=%s", (cid,))
        return result

    with monkeypatch.context() as patch:
        patch.setattr(cls, "execute", fail_after_items)
        assert place(cid, 503) == {"code": "SERVICE_UNAVAILABLE"}
    assert reached == [1]
    assert_pending(pool, users["a"], cid)
    assert api()["total"] == 343
    assert place(cid)["status"] == "PLACED"


def test_competing_previews_for_one_cart(pool, users):
    api(body=ADD)
    ids = [preview()["confirmationId"] for _ in range(2)]
    assert ids[0] != ids[1]
    with ThreadPoolExecutor(2) as workers:
        results = list(workers.map(lambda cid: place(cid, (201, 409)), ids))
    assert results.count({"code": "STALE_CONFIRMATION"}) == 1
    assert sum(result.get("status") == "PLACED" for result in results) == 1
    with transaction(pool) as db:
        assert db.execute(
            """select count(k.consumed_at) as used, count(o.id) as placed
               from order_confirmations k left join orders o on o.confirmation_id=k.id
               where k.user_id=%s""", (users["a"],),
        ).fetchone() == {"used": 1, "placed": 1}


def age_order(pool, order_id, seconds):
    with transaction(pool) as db:
        db.execute("update orders set created_at=clock_timestamp()-make_interval(secs=>%s) where id=%s",
                   (seconds, order_id))


def test_lifecycle_catch_up_and_cancellation_window(pool, users):
    api(body=ADD)
    order_id = place(preview()["confirmationId"])["id"]
    path = "/api/orders/" + order_id
    age_order(pool, order_id, 125)
    assert api(path + "/cancel", {}, status=409) == {"code": "CANCELLATION_CLOSED"}
    for seconds, expected in [(125, "PREPARING"), (185, "OUT_FOR_DELIVERY"), (245, "DELIVERED")]:
        age_order(pool, order_id, seconds)
        assert api(path)["status"] == expected
        with transaction(pool) as db:
            assert db.execute("select status from orders where id=%s", (order_id,)).fetchone()["status"] == expected
    assert api(path + "/cancel", {}, status=409) == {"code": "CANCELLATION_CLOSED"}


def test_concurrent_tracking_and_cancellation(pool, users):
    api(body=ADD)
    order_id = place(preview()["confirmationId"])["id"]
    path = "/api/orders/" + order_id
    age_order(pool, order_id, 65)
    with ThreadPoolExecutor(3) as workers:
        track = workers.submit(api, path)
        cancels = [workers.submit(api, path + "/cancel", {}, status=(200, 409)) for _ in range(2)]
        assert track.result()["status"] in ("ACCEPTED", "CANCELLED")
        results = [job.result() for job in cancels]
    assert results.count({"code": "CANCELLATION_CLOSED"}) == 1
    assert sum(result.get("status") == "CANCELLED" for result in results) == 1
    age_order(pool, order_id, 300)
    assert api(path)["status"] == "CANCELLED"
    with transaction(pool) as db:
        assert db.execute("select status from orders where id=%s", (order_id,)).fetchone()["status"] == "CANCELLED"
