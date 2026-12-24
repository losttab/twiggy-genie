import asyncio
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from threading import Barrier
from urllib.parse import urlsplit

import httpx
import pytest

from app.database import DatabaseUnavailable, open_pool, transaction
from app.main import app


def test_lifespan_opens_one_lazy_pool_and_closes_it(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://invalid.example/test")

    async def check():
        async with app.router.lifespan_context(app):
            pool = app.state.db_pool
            assert not pool.closed
            assert (pool.min_size, pool.max_size, pool.max_idle, pool.timeout) == (0, 5, 10, 5)
            assert pool.get_stats()["pool_size"] == 0
            assert pool.kwargs["prepare_threshold"] is None
            assert pool.kwargs["sslmode"] == "verify-full"
        assert pool.closed and app.state.db_pool is None

    asyncio.run(check())


def test_missing_database_keeps_existing_routes_available(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    async def check():
        async with app.router.lifespan_context(app):
            with pytest.raises(DatabaseUnavailable, match="configuration missing"):
                with transaction(app.state.db_pool):
                    pytest.fail("Missing database should fail on checkout")
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                assert (await client.get("/health")).json() == {"status": "ok"}
                assert (await client.get("/api/profile")).status_code == 401
                assert (await client.post("/api/eval/token", json={})).status_code == 400

    asyncio.run(check())


def test_bad_configuration_is_sanitized(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://private.invalid:invalid/test?unknown=private")
    with pytest.raises(DatabaseUnavailable) as exc:
        open_pool()
    assert "private" not in str(exc.value)


@pytest.mark.parametrize("password", ["a@b", "a%40b"])
def test_existing_connection_uri_and_tls(monkeypatch, password):
    monkeypatch.setenv("PGSSLROOTCERT", "fixture.crt")
    monkeypatch.setenv("DATABASE_URL", f"postgresql://fixture:{password}@test.invalid/db?sslmode=disable")
    pool = open_pool()
    try:
        assert pool.kwargs["host"] == "test.invalid"
        assert pool.kwargs["password"] == "a@b"
        assert pool.kwargs["sslrootcert"] == "fixture.crt"
        assert pool.kwargs["sslmode"] == "verify-full"
    finally:
        pool.close()


@pytest.fixture
def local_pool(monkeypatch):
    # Never fall back to the development DATABASE_URL.
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to an isolated loopback PostgreSQL server")
    uri = urlsplit(url)
    if uri.hostname != "127.0.0.1" or uri.query not in ("", "sslmode=disable"):
        pytest.fail("Only isolated loopback PostgreSQL test connections are allowed")
    monkeypatch.setenv("DATABASE_URL", url)
    pool = open_pool()
    try:
        yield pool
    finally:
        pool.close()


def test_real_commit_parameters_and_release(local_pool):
    value = "O'Reilly %s; --"
    with transaction(local_pool) as conn:
        row = conn.execute(
            "select pg_current_xact_id()::text as xid, %s::text as value", (value,)
        ).fetchone()
        assert row["value"] == value
        assert conn.prepare_threshold is None
    assert local_pool.get_stats()["pool_available"] == 1
    with transaction(local_pool) as conn:
        status = conn.execute("select pg_xact_status(%s::xid8) as state", (row["xid"],)).fetchone()
        assert status["state"] == "committed"


def test_real_rollback_preserves_business_error(local_pool):
    with pytest.raises(ValueError, match="DIET_CONFLICT"):
        with transaction(local_pool) as conn:
            xid = conn.execute("select pg_current_xact_id()::text as xid").fetchone()["xid"]
            raise ValueError("DIET_CONFLICT")
    with transaction(local_pool) as conn:
        status = conn.execute("select pg_xact_status(%s::xid8) as state", (xid,)).fetchone()
        assert status["state"] == "aborted"


def test_real_sql_error_is_sanitized_and_connection_recovers(local_pool):
    with pytest.raises(DatabaseUnavailable) as exc:
        with transaction(local_pool) as conn:
            conn.execute("select %s::int", ("sensitive-fixture",))
    assert str(exc.value) == "Database operation failed"
    with transaction(local_pool) as conn:
        assert conn.execute("select 1 as ok").fetchone() == {"ok": 1}


def test_real_pool_exhaustion_and_recovery(local_pool):
    with ExitStack() as stack:
        held = [stack.enter_context(transaction(local_pool)) for _ in range(5)]
        assert len({conn.info.backend_pid for conn in held}) == 5
        with pytest.raises(DatabaseUnavailable):
            with transaction(local_pool):
                pytest.fail("Sixth connection exceeded the pool bound")
    assert local_pool.get_stats()["pool_available"] == 5


def test_real_parallel_checkouts(local_pool):
    barrier = Barrier(2)

    def query(value):
        with transaction(local_pool) as conn:
            row = conn.execute("select %s::int as value", (value,)).fetchone()
            barrier.wait(timeout=5)
            return row["value"], conn.info.backend_pid

    with ThreadPoolExecutor(2) as workers:
        first, second = workers.map(query, [1, 2])
    assert (first[0], second[0]) == (1, 2)
    assert first[1] != second[1]
