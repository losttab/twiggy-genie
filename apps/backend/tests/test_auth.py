import asyncio
from threading import Barrier
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI

from app.auth import AuthFailure, CurrentUser
from app.main import app
from app.supabase_client import admin_client, public_client, user_client


protected = FastAPI(exception_handlers={AuthFailure: app.exception_handlers[AuthFailure]})


@protected.get("/private")
def private(user: CurrentUser):
    rows = user.db.table("profiles").select("user_id").execute().data
    return {"id": user.user_id, "rows": rows}


@pytest.fixture(autouse=True)
def settings(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://test.invalid/rest/v1/")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_fixture")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "sb_secret_fixture")

    def offline(self, request):
        pytest.fail("Unexpected network request")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", offline)


def get_private(headers, target=protected):
    async def request():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=target), base_url="http://test"
        ) as client:
            return await client.get("/private", headers=headers)

    return asyncio.run(request())


def assert_unauthorized(response):
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {"code": "UNAUTHORIZED", "error": "Invalid or missing session"}


@pytest.mark.parametrize("header", [
    None, "Basic foo", "Bearer", "Bearer ", "Bearer  foo", "Bearer foo bar", "Bearer foo,bar"
])
def test_malformed_headers_never_reach_supabase(header):
    headers = {"Authorization": header} if header else {}
    assert_unauthorized(get_private(headers))


def test_duplicate_headers():
    headers = [("Authorization", "Bearer first"), ("Authorization", "Bearer second")]
    assert_unauthorized(get_private(headers))


@pytest.mark.parametrize("failure", ["invalid", "expired", "timeout", "unavailable"])
def test_auth_failures_are_sanitized(monkeypatch, failure):
    def reject(self, request):
        assert request.url.path == "/auth/v1/user"
        if failure == "timeout":
            raise httpx.ReadTimeout("sensitive upstream detail")
        return httpx.Response(503 if failure == "unavailable" else 401,
                              json={"message": failure, "error_code": "bad_jwt"})

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", reject)
    response = get_private({"Authorization": "Bearer fixture"})
    assert_unauthorized(response)


def test_concurrent_verified_users_have_distinct_database_headers(monkeypatch):
    users = {"Bearer first": str(uuid4()), "Bearer second": str(uuid4())}
    barrier = Barrier(2, timeout=10)

    def respond(self, request):
        assert request.headers["apikey"] == "sb_publishable_fixture"
        identity = users[request.headers["authorization"]]
        if request.url.path == "/auth/v1/user":
            barrier.wait()
            return httpx.Response(200, json={
                "id": identity, "created_at": "2026-01-01T00:00:00Z",
                "aud": "authenticated", "app_metadata": {}, "user_metadata": {},
            })
        assert request.url.path == "/rest/v1/profiles"
        return httpx.Response(200, json=[{"user_id": identity}])

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", respond)

    async def requests():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=protected), base_url="http://test"
        ) as client:
            return await asyncio.gather(*[
                client.get("/private", headers={"Authorization": value.lower()}) for value in users
            ])

    for response, identity in zip(asyncio.run(requests()), users.values(), strict=True):
        assert response.status_code == 200
        assert response.json() == {"id": identity, "rows": [{"user_id": identity}]}


def test_sdk_client_separation():
    with public_client() as public, admin_client() as admin, user_client("fixture") as user:
        for db in (public, admin, user):
            assert not db.options.persist_session
            assert not db.options.auto_refresh_token
            assert str(db.auth_url) == "https://test.invalid/auth/v1"
        assert public.options.headers["apiKey"] == user.options.headers["apiKey"] == "sb_publishable_fixture"
        assert admin.options.headers["apiKey"] == "sb_secret_fixture"
        assert user.options.headers["Authorization"] == "Bearer fixture"
        assert public.options.headers["Authorization"] != user.options.headers["Authorization"]
    assert user.options.httpx_client.is_closed


@pytest.mark.parametrize("key", ["", "sb_secret_wrong"])
def test_misconfigured_public_key_fails_closed(monkeypatch, key):
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", key)
    response = get_private({"Authorization": "Bearer fixture"})
    assert response.status_code == 503
    assert response.json() == {"code": "SERVICE_UNAVAILABLE"}


def test_user_client_does_not_need_admin_key(monkeypatch):
    monkeypatch.delenv("SUPABASE_SECRET_KEY")
    with user_client("fixture") as user:
        assert user.options.headers["apiKey"] == "sb_publishable_fixture"
    with pytest.raises(ValueError):
        admin_client()


def test_malformed_upstream_response_is_sanitized(monkeypatch):
    def fail(self, request):
        return httpx.Response(200, json={"invalid": "private upstream detail"})

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", fail)
    response = get_private({"Authorization": "Bearer fixture"})
    assert response.status_code == 503
    assert response.json() == {"code": "SERVICE_UNAVAILABLE"}


def test_no_production_probe():
    assert get_private({}, target=app).status_code == 404
