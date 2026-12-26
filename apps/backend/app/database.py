import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

import psycopg
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import DictRow, dict_row
from psycopg_pool import ConnectionPool


class DatabaseUnavailable(RuntimeError):
    """Safe to translate into an HTTP 503 at the API boundary."""


class _Connection(psycopg.Connection[DictRow]):
    @classmethod
    def connect(cls, conninfo="", **kwargs):
        # Pool workers log connection exceptions before an acquisition times out.
        try:
            return super().connect(conninfo, **kwargs)
        except psycopg.Error:
            raise psycopg.OperationalError("Database connection failed") from None


def open_pool() -> ConnectionPool[_Connection] | None:
    """Called once during worker startup. No connection is opened until checkout."""
    url = os.getenv("DATABASE_URL")
    if not url:
        return None
    try:
        # Match the existing Node URI parser when a password contains a literal @.
        uri = urlsplit(url)
        if uri.netloc.count("@") > 1:
            credentials, _, host = uri.netloc.rpartition("@")
            url = uri._replace(netloc=credentials.replace("@", "%40") + "@" + host).geturl()
        params = conninfo_to_dict(url)
        if not params.get("host"):
            raise ValueError
        if params["host"] not in {"127.0.0.1", "::1"} or "hostaddr" in params:
            params["sslmode"] = "verify-full"
            ca = Path(__file__).resolve().parents[3] / "secrets/supabase-ca.pem"
            use_ca = params["host"].endswith(".pooler.supabase.com") and ca.is_file()
            params.setdefault("sslrootcert", os.getenv("PGSSLROOTCERT") or (str(ca) if use_ca else "system"))
        pool = ConnectionPool(
            connection_class=_Connection,
            kwargs={
                **params,
                "row_factory": dict_row,
                "prepare_threshold": None,
                "connect_timeout": 5,
            },
            min_size=0,
            max_size=5,
            max_idle=10,
            timeout=5,
            open=False,
        )
        pool.open()
        return pool
    except (psycopg.Error, ValueError):
        raise DatabaseUnavailable("Invalid database configuration") from None


@contextmanager
def transaction(pool: ConnectionPool[_Connection] | None, owner: UUID | str | None = None) -> Iterator[psycopg.Connection[DictRow]]:
    """Use in synchronous services. Bind values with execute(sql, params)."""
    if pool is None:
        raise DatabaseUnavailable("Database configuration missing")
    try:
        # Pool checkout commits on normal exit, rolls back on exceptions and always releases.
        with pool.connection() as connection:
            if owner is not None:
                identity = str(UUID(str(owner)))
                connection.execute("select set_config('twiggy.owner',%s,true)", (identity,))
            yield connection
    except psycopg.Error:
        raise DatabaseUnavailable("Database operation failed") from None
