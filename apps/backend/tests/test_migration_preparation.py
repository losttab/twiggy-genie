"""Approval SQL rehearsal on the disposable PostgreSQL cluster only."""
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest

from app import cart, orders
from app.database import transaction
from app.schemas.commerce import Add, Placement

ROOT = Path(__file__).resolve().parents[3]


def test_m91_preserves_data_and_fails_closed(pool):
    sql = (ROOT / "database/preparation/m91_conversations.sql").read_text()
    owner = uuid4()
    with transaction(pool) as db:
        db.execute("insert into auth.users(id) values(%s)", (owner,))
        profile = db.execute("""insert into profiles(user_id,address,city,diet,allergens,budget)
                               values(%s,'fixture','Bengaluru','veg','{}',500) returning *""", (owner,)).fetchone()
        current = cart.edit(db, owner, None, Add(action="add", dishId="D0001", quantity=1))
        preview = orders.preview(db, profile, current, 500)
        orders.checkout(db, profile, Placement(confirmationId=str(preview["confirmationId"]), confirmed=True))

    # The runner creates 001-004. Reproduce hosted 001+002 with no conversations.
    with pool.connection() as db:
        db.autocommit = True
        db.execute("drop function public.effective_conversation_food(uuid,text,text[])")
        db.execute("drop table public.conversation_messages, public.conversations")
        tables = ("profiles", "restaurants", "dishes", "carts", "cart_items", "orders", "order_items", "order_confirmations")
        def fingerprints():
            return {table: db.execute(
                "select count(*) as n,md5(coalesce(string_agg(row_to_json(t)::text,'' order by row_to_json(t)::text),'')) as hash "
                "from public." + table + " t").fetchone() for table in tables}
        before = fingerprints()
        db.execute(sql)
        assert fingerprints() == before
        cid = uuid4()
        db.execute("insert into conversations(id,user_id,food_exclusions) values(%s,%s,'{dairy}')", (cid, owner))
        assert db.execute("select allergens from effective_conversation_food(%s,'veg','{}')", (owner,)).fetchone()["allergens"] == ["dairy"]
        for role in ("anon", "authenticated"):
            assert not db.execute("select has_function_privilege(%s,'effective_conversation_food(uuid,text,text[])','execute') as allowed", (role,)).fetchone()["allowed"]
        with db.transaction(force_rollback=True):
            other, other_cid = uuid4(), uuid4()
            db.execute("insert into auth.users(id) values(%s)", (other,))
            db.execute("insert into conversations(id,user_id) values(%s,%s)", (other_cid, other))
            db.execute("""insert into conversation_messages(conversation_id,position,role,content)
                          values(%s,1,'user','owner fixture'),(%s,1,'user','other fixture')""", (cid, other_cid))
            db.execute("grant usage on schema auth to authenticated")
            db.execute("""create or replace function auth.uid() returns uuid language sql as
                          $$select current_setting('request.jwt.claim.sub',true)::uuid$$""")
            db.execute("set local role authenticated")
            db.execute("select set_config('request.jwt.claim.sub',%s,true)", (str(owner),))
            assert db.execute("select id from conversations").fetchall() == [{"id": cid}]
            assert db.execute("select conversation_id from conversation_messages").fetchall() == [{"conversation_id": cid}]
            with pytest.raises(psycopg.errors.InsufficientPrivilege), db.transaction():
                db.execute("update conversations set food_exclusions='{}'")
            with pytest.raises(psycopg.errors.InsufficientPrivilege), db.transaction():
                db.execute("select * from effective_conversation_food(%s,'veg','{}')", (other,))
            db.execute("select set_config('request.jwt.claim.sub',%s,true)", (str(other),))
            assert db.execute("select id from conversations").fetchall() == [{"id": other_cid}]
            assert db.execute("select conversation_id from conversation_messages").fetchall() == [{"conversation_id": other_cid}]
        with pytest.raises(psycopg.errors.RaiseException):
            db.execute(sql)
        db.execute("rollback")
        assert fingerprints() == before
        assert db.execute("select food_exclusions from conversations where id=%s", (cid,)).fetchone()["food_exclusions"] == ["dairy"]

        # Any failure in 004 must roll back the new 003 tables too.
        db.execute("drop function effective_conversation_food(uuid,text,text[])")
        db.execute("drop table conversation_messages,conversations")
        broken = sql.replace("add column food_exclusions", "add column id text, add column food_exclusions")
        with pytest.raises(psycopg.errors.DuplicateColumn):
            db.execute(broken)
        db.execute("rollback")
        assert db.execute("select to_regclass('public.conversations') as relation").fetchone()["relation"] is None
        assert fingerprints() == before
        db.execute(sql)
    with transaction(pool) as db:
        db.execute("delete from auth.users where id=%s", (owner,))
