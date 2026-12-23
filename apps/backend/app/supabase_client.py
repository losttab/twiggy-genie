import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from dotenv import load_dotenv
from supabase import Client, ClientOptions, create_client

load_dotenv(Path(__file__).resolve().parents[3] / ".env.local", override=False)


def public_config() -> tuple[str, str]:
    url = os.getenv("SUPABASE_URL", "").strip().rstrip("/").removesuffix("/rest/v1")
    key = os.getenv("SUPABASE_PUBLISHABLE_KEY", "").strip()
    origin = urlsplit(url)
    if not origin.hostname or origin.username or origin.query or origin.fragment:
        raise ValueError("Invalid Supabase URL")
    if origin.scheme != "https" and not (
        origin.scheme == "http" and origin.hostname in {"localhost", "127.0.0.1", "::1"}
    ):
        raise ValueError("Invalid Supabase URL")
    if not key or key.startswith("sb_secret_") or key == os.getenv("SUPABASE_SECRET_KEY"):
        raise ValueError("Invalid Supabase public key")
    return url, key


@contextmanager
def _client(url: str, key: str, token: str | None = None) -> Iterator[Client]:
    with httpx.Client(follow_redirects=False) as transport:
        options = ClientOptions(
            persist_session=False, auto_refresh_token=False, httpx_client=transport
        )
        if token:
            options.headers["Authorization"] = f"Bearer {token}"
        yield create_client(url, key, options)


def public_client():
    return _client(*public_config())


def user_client(token: str):
    if not token:
        raise ValueError("Missing bearer token")
    return _client(*public_config(), token)


def admin_client():
    url, public_key = public_config()
    key = os.getenv("SUPABASE_SECRET_KEY", "").strip()
    if not key or key == public_key or key.startswith("sb_publishable_"):
        raise ValueError("Invalid Supabase administrative key")
    return _client(url, key)
