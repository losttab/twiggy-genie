import json
import os
from urllib.parse import urlsplit

import httpx
import pytest

from app.database import open_pool


@pytest.fixture(scope="module")
def pool():
    if os.getenv("TWIGGY_TEST_CLUSTER") != "1":
        pytest.skip("Run tests/run_postgres.py for isolated commerce integration tests")
    url = os.environ["TEST_DATABASE_URL"]
    uri = urlsplit(url)
    if (url != os.environ["DATABASE_URL"] or uri.hostname != "127.0.0.1"
            or uri.query != "sslmode=disable" or uri.username != "twiggy_test"):
        pytest.fail("Expected the disposable loopback PostgreSQL cluster")
    db = open_pool()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def groq_stub(monkeypatch):
    """Use the actual AsyncGroq SDK with scripted HTTP responses and no external network."""
    monkeypatch.setenv("GROQ_API_KEY", "test-only-provider-key")
    monkeypatch.setenv("GROQ_BASE_URL", "https://groq.invalid")
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    requests, replies = [], []

    async def handle(self, request):
        assert request.url.host == "groq.invalid" and request.url.path.endswith("/chat/completions")
        requests.append(json.loads(request.content))
        reply = replies.pop(0)
        if isinstance(reply, httpx.Response):
            return reply
        if isinstance(reply, Exception):
            raise reply
        if isinstance(reply, str):
            message = {"role": "assistant", "content": reply}
            reason = "stop"
        else:
            calls = [{"type": "function", "id": f"call_{len(requests)}_{n}",
                      "function": {"name": name, "arguments": args if isinstance(args, str) else json.dumps(args)}}
                     for n, (name, args) in enumerate(reply)]
            message = {"role": "assistant", "tool_calls": calls}
            reason = "tool_calls"
        return httpx.Response(200, json={
            "id": "mock", "model": requests[-1]["model"], "object": "chat.completion", "created": 1,
            "choices": [{"index": 0, "finish_reason": reason, "message": message}],
        })

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", handle)
    return requests, replies
