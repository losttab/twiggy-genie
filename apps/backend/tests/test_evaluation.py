import asyncio
import json
from uuid import uuid4

import httpx
import pytest

from app.main import app


PROFILE = {"diet": "veg", "city": "Pune", "allergens": ["peanut"], "budget": 500}


def issue(**kwargs):
    async def send():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.post("/api/eval/token", **kwargs)

    result = asyncio.run(send())
    assert result.headers["cache-control"] == "no-store"
    return result


@pytest.fixture
def sdk(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://test.invalid")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_fixture")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "sb_secret_fixture")
    state = {"failure": None, "created": {}, "inserted": {}, "deletions": [], "tokens": {}}

    def handle(self, req):
        path = req.url.path
        body = json.loads(req.content)
        failure = state["failure"]
        error = httpx.Response(500, json={"message": "private upstream details", "code": "XX000"})
        if path.startswith("/auth/v1/admin/users"):
            assert req.headers["apikey"] == "sb_secret_fixture"
            if req.method == "DELETE":
                state["deletions"].append(path.split("/")[-1])
                return error if failure == "cleanup" else httpx.Response(200, json={})
            if failure == "create":
                return error
            assert body["email_confirm"] is True
            user = {"id": str(uuid4()), "email": body["email"], "aud": "authenticated",
                    "created_at": "2026-01-01T00:00:00Z", "app_metadata": {}, "user_metadata": {}}
            state["created"][body["email"]] = user
            return httpx.Response(200, json=user)
        assert req.headers["apikey"] == "sb_publishable_fixture"
        if path == "/auth/v1/token":
            if failure == "login":
                return error
            user = state["created"][body["email"]]
            if failure == "identity":
                user = dict(user, id=str(uuid4()))
            token = str(uuid4())
            state["tokens"][token] = user["id"]
            return httpx.Response(200, json={
                "user": user, "access_token": token, "refresh_token": "fixture",
                "token_type": "bearer", "expires_in": 3600,
            })
        assert path == "/rest/v1/profiles" and req.method == "POST"
        assert "resolution=merge-duplicates" not in req.headers["prefer"]
        owner = state["tokens"][req.headers["authorization"].removeprefix("Bearer ")]
        assert body.pop("user_id") == owner
        if failure in {"insert", "cleanup"}:
            return error
        state["inserted"][owner] = body
        return httpx.Response(201, json=[body])

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", handle)
    return state


@pytest.mark.parametrize("diet", ["veg", "jain", "eggetarian", "nonveg"])
def test_evaluation_profile(sdk, diet):
    response = issue(json=dict(PROFILE, diet=diet, city=" Pune ", allergens=[" Peanut ", "PEANUT"]))
    assert response.status_code == 200 and set(response.json()) == {"token"}
    owner = sdk["tokens"][response.json()["token"]]
    assert sdk["inserted"] == {owner: dict(PROFILE, diet=diet)}
    assert not sdk["deletions"]


def test_repeated_requests_create_distinct_accounts(sdk):
    tokens = [issue(json=PROFILE).json()["token"] for _ in range(2)]
    assert len(sdk["created"]) == 2
    assert len({sdk["tokens"][token] for token in tokens}) == 2


@pytest.mark.parametrize("failure", ["create", "login", "identity", "insert", "cleanup"])
def test_provisioning_failures(sdk, failure, caplog):
    sdk["failure"] = failure
    response = issue(json=PROFILE)
    assert response.status_code == 503 and response.json() == {"code": "SERVICE_UNAVAILABLE"}
    assert sdk["deletions"] == [user["id"] for user in sdk["created"].values()]
    assert not sdk["inserted"]
    assert ("cleanup failed" in caplog.text) == (failure == "cleanup")
    assert "private upstream details" not in caplog.text


@pytest.mark.parametrize("body", [
    {}, dict(PROFILE, budget=True), dict(PROFILE, budget="500"), dict(PROFILE, budget=0),
    dict(PROFILE, budget=2147483648), dict(PROFILE, diet="other"), dict(PROFILE, city=" "),
    dict(PROFILE, allergens=[" "]), dict(PROFILE, address="Home"), dict(PROFILE, lat=0),
    dict(PROFILE, user_id=str(uuid4())),
])
def test_invalid_payload_never_provisions(monkeypatch, body):
    monkeypatch.setattr("app.routes.evaluation.admin_client", lambda: pytest.fail("Admin called"))
    result = issue(json=body)
    assert result.status_code == 400 and result.json() == {"error": "Invalid evaluation profile"}


@pytest.mark.parametrize("content", [b"null", b" \t null\r\n"])
def test_explicit_json_null_is_a_parser_error(monkeypatch, content):
    monkeypatch.setattr("app.routes.evaluation.admin_client", lambda: pytest.fail("Admin called"))
    result = issue(content=content, headers={"Content-Type": "application/json"})
    assert result.status_code == 400 and result.json() == {"code": "INVALID_REQUEST"}


def test_empty_body_is_still_a_profile_error(monkeypatch):
    monkeypatch.setattr("app.routes.evaluation.admin_client", lambda: pytest.fail("Admin called"))
    result = issue(content=b"", headers={"Content-Type": "application/json"})
    assert result.status_code == 400 and result.json() == {"error": "Invalid evaluation profile"}


def test_malformed_and_oversized_json(monkeypatch):
    monkeypatch.setattr("app.routes.evaluation.admin_client", lambda: pytest.fail("Admin called"))
    for content, status in [(b"{", 400), (b"x" * 16385, 413)]:
        result = issue(content=content, headers={"Content-Type": "application/json"})
        assert result.status_code == status and result.json() == {"code": "INVALID_REQUEST"}
