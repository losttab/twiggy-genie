import asyncio
import json
from uuid import uuid4

import httpx
import pytest

from app.main import app


PROFILE = {
    "address": "Home", "city": "Pune", "diet": "veg",
    "allergens": ["peanut", "milk"], "budget": 500,
}


def request(method="GET", *, authenticated=True, **kwargs):
    async def send():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            if authenticated:
                client.headers["Authorization"] = "Bearer fixture"
            return await client.request(method, "/api/profile", **kwargs)

    response = asyncio.run(send())
    assert response.headers["cache-control"] == "no-store"
    return response


@pytest.fixture(autouse=True)
def store(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://test.invalid")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_fixture")
    monkeypatch.delenv("SUPABASE_SECRET_KEY", raising=False)
    owner = str(uuid4())
    rows = []

    def handle(self, req):
        assert req.headers["authorization"] == "Bearer fixture"
        assert req.headers["apikey"] == "sb_publishable_fixture"
        if req.url.path == "/auth/v1/user":
            return httpx.Response(200, json={
                "id": owner, "created_at": "2026-01-01T00:00:00Z",
                "aud": "authenticated", "app_metadata": {}, "user_metadata": {},
            })
        assert req.url.path == "/rest/v1/profiles"
        if rows == ["failure"]:
            return httpx.Response(500, json={"message": "sensitive detail", "code": "XX000"})
        if req.method == "GET":
            assert req.url.params["user_id"] == "eq." + owner
            assert req.url.params["select"] == "address,city,diet,allergens,budget,lat,lng"
            return httpx.Response(200, json=rows)
        assert req.method == "POST"
        assert "resolution=merge-duplicates" in req.headers["prefer"]
        row = json.loads(req.content)
        assert row.pop("user_id") == owner
        rows[:] = [row]
        return httpx.Response(201, json=rows)

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", handle)
    return rows


def test_missing_and_city_only_profiles(store):
    result = request()
    assert result.status_code == 200 and result.content == b"null"
    store.append(dict(PROFILE, address=None, lat=None, lng=None))
    assert request().json() == store[0]


@pytest.mark.parametrize("diet", ["veg", "jain", "eggetarian", "nonveg"])
def test_create_read_update(diet):
    body = dict(PROFILE, city=" Pune ", address=" Home ", diet=diet,
                allergens=[" Peanut ", "Milk", "PEANUT"], lat=-90, lng=180)
    expected = dict(PROFILE, diet=diet, lat=-90, lng=180)
    result = request("PUT", json=body)
    assert result.status_code == 200 and result.json() == expected
    assert request().json() == expected
    updated = dict(PROFILE, diet=diet, budget=2147483647, allergens=[])
    assert request("PUT", json=updated).json() == dict(updated, lat=None, lng=None)
    assert request().json() == dict(updated, lat=None, lng=None)


@pytest.mark.parametrize("change", [
    {"city": " "}, {"city": "x"*101}, {"address": None}, {"address": "x"*501},
    {"diet": "VEG"}, {"diet": " veg "}, {"budget": "500"}, {"budget": True},
    {"budget": 0}, {"budget": 1.5}, {"budget": 2147483648}, {"allergens": [" "]},
    {"allergens": ["x"*81]}, {"allergens": ["milk"]*51}, {"allergens": [1]},
    {"lat": 0}, {"lng": 0}, {"lat": -91, "lng": 0}, {"lat": 0, "lng": 181},
    {"lat": "0", "lng": 0}, {"lat": 0, "lng": False}, {"unknown": 1},
    {"user_id": str(uuid4())},
])
def test_reject_invalid_profile(change, store):
    result = request("PUT", json=PROFILE | change)
    assert result.status_code == 400 and result.json() == {"error": "Invalid profile"}
    assert not store


def test_invalid_json_and_size_limit():
    for body, status in [(b"{", 400), (b"x"*16385, 413)]:
        result = request("PUT", content=body, headers={"Content-Type": "application/json"})
        assert result.status_code == status and result.json() == {"code": "INVALID_REQUEST"}


def test_integer_json_number_and_missing_fields():
    assert request("PUT", json=dict(PROFILE, budget=500.0)).json()["budget"] == 500
    result = request("PUT", json={"city": "Pune"})
    assert result.status_code == 400 and result.json() == {"error": "Invalid profile"}


@pytest.mark.parametrize("method", ["GET", "PUT"])
def test_unauthorized(method):
    result = request(method, authenticated=False)
    assert result.status_code == 401
    assert result.json() == {"code": "UNAUTHORIZED", "error": "Invalid or missing session"}
    assert result.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("method", ["GET", "PUT"])
def test_database_failure(method, store):
    store.append("failure")
    result = request(method, json=PROFILE if method == "PUT" else None)
    assert result.status_code == 503 and result.json() == {"code": "SERVICE_UNAVAILABLE"}
