"""Run pytest in a fresh loopback-only PostgreSQL cluster. No existing DSN is used."""

import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory

import psycopg

ROOT = Path(__file__).resolve().parents[3]


def initialize(url):
    with psycopg.connect(url, autocommit=True) as db:
        db.execute("""create role anon; create role authenticated; create schema auth;
                      create table auth.users(id uuid primary key);
                      create function auth.uid() returns uuid language sql as $$select null::uuid$$""")
        for migration in ("001_phase2.sql", "002_commerce.sql", "003_conversations.sql", "004_conversation_food_safety.sql"):
            db.execute((ROOT / "database/migrations" / migration).read_text(encoding="utf8"))
        for table in ("restaurants", "dishes"):
            rows = (ROOT / "data/twiggy_genie_v1" / (table + ".json")).read_text(encoding="utf8")
            db.execute(
                f"insert into public.{table} select * from jsonb_populate_recordset(null::public.{table}, %s::jsonb)",
                (rows,),
            )


def run(command=None):
    # A libpq host address or service override must never redirect a local test.
    for key in list(os.environ):
        if key.startswith("PG"):
            del os.environ[key]
    binaries = Path(os.environ["TWIGGY_PG_BIN"])
    with TemporaryDirectory(prefix="twiggy-pg-") as directory:
        root = Path(directory)
        data = root / "data"
        password = secrets.token_hex(24)
        password_file = root / "pw"
        password_file.write_text(password)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        subprocess.run([
            binaries / "initdb", "-D", data, "-U", "twiggy_test", "--auth=scram-sha-256",
            f"--pwfile={password_file}", "--no-locale", "--encoding=UTF8", "--no-sync",
        ], check=True, stdout=subprocess.DEVNULL)
        ctl = [binaries / "pg_ctl", "-D", data, "-w"]
        subprocess.run([*ctl, "-l", root / "log", "-o", f"-h 127.0.0.1 -p {port} -F", "start"],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            url = f"postgresql://twiggy_test:{password}@127.0.0.1:{port}/postgres?sslmode=disable"
            initialize(url)
            env = dict(os.environ, TEST_DATABASE_URL=url, DATABASE_URL=url,
                       SUPABASE_URL="http://127.0.0.1:1", SUPABASE_PUBLISHABLE_KEY="",
                       SUPABASE_SECRET_KEY="", TWIGGY_TEST_CLUSTER="1")
            return subprocess.call(command or [sys.executable, "-m", "pytest", "-q", *sys.argv[1:]],
                                   cwd=ROOT / "apps/backend", env=env)
        finally:
            subprocess.run([*ctl, "stop", "-m", "fast"], check=True)


if __name__ == "__main__":
    sys.exit(run())
