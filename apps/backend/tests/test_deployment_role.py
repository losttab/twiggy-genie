"""Full runtime role, exercised only on disposable PostgreSQL."""
import os
from pathlib import Path
import secrets
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
import pytest

from app.database import transaction
from test_http import local_server, evaluation_token, test_mcp_workflow_and_isolation as mcp_workflow


def test_complete_runtime_role(pool, monkeypatch):
    root = Path(__file__).resolve().parents[3]
    password = secrets.token_hex(24)
    with pool.connection() as db:
        db.autocommit = True
        db.execute((root / "deployment/runtime-role.sql").read_text(), prepare=False)
        db.execute(sql.SQL("alter role twiggy_runtime password {}").format(sql.Literal(password)))
    url = make_conninfo(os.environ["TEST_DATABASE_URL"], user="twiggy_runtime", password=password)
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("GROQ_API_KEY", "")
    with local_server(pool, monkeypatch) as api:
        mcp_workflow(api, pool)
        compound_headers = {"Authorization": "Bearer " + evaluation_token(api)}
        compound = api.post("/api/genie", headers=compound_headers, json={
            "message": "Add one D2114 from R085 to my cart and preview my checkout up to INR 300",
            "requestId": str(uuid4())})
        assert compound.status_code == 200, compound.text
        assert compound.json()["pendingAction"]["approvedTotal"] == 272
        headers = {"Authorization": "Bearer " + evaluation_token(api)}
        other = {"Authorization": "Bearer " + evaluation_token(api)}
        response = api.post("/api/genie", headers=headers, json={"message": "Order D0154", "requestId": str(uuid4())})
        assert response.status_code == 200, response.text
        cid = response.json()["conversationId"]
        assert api.get("/api/genie/conversations/" + cid + "/messages", headers=other).status_code == 404
        request = {"message": "No dairy", "conversationId": cid, "requestId": str(uuid4())}
        response = api.post("/api/genie", headers=headers, json=request)
        assert response.status_code == 200 and "conflicts" in response.json()["reply"]
        assert api.post("/api/genie", headers=headers, json=request).json() == response.json()
        assert api.post("/api/orders/preview", headers=headers).json()["code"] == "ALLERGEN_CONFLICT"
        assert api.post("/api/genie", headers=headers, json={"message": "Clear this chat's food restrictions", "conversationId": cid, "requestId": str(uuid4())}).status_code == 200
        assert len(api.get("/api/genie/conversations/" + cid + "/messages", headers=headers).json()) == 6
        assert api.get("/api/genie/conversations", headers=headers).json()
        assert api.patch("/api/cart", headers=headers, json={"action": "update", "dishId": "D0154", "quantity": 2}).status_code == 200
        with transaction(pool) as db:
            replacement = db.execute("""select id from dishes where restaurant_id=(select restaurant_id from dishes where id='D0154')
                                      and id<>'D0154' and veg_type='veg' and not ('tree_nut'=any(allergens)) order by id limit 1""").fetchone()["id"]
        swapped = api.post("/api/genie", headers=headers, json={"message": f"swap D0154 for {replacement}", "conversationId": cid, "requestId": str(uuid4())})
        assert swapped.status_code == 200 and swapped.json()["toolsUsed"] == ["swap_item"]
        assert api.delete("/api/genie/conversations/" + cid, headers=headers).status_code == 204
    with ConnectionPool(url, min_size=1, max_size=1, kwargs={"row_factory": dict_row}) as runtime:
        with transaction(runtime) as db:
            assert db.execute("select current_user as name").fetchone()["name"] == "twiggy_runtime"
            assert not db.execute("select * from profiles").fetchall()
        with transaction(pool) as db:
            owner = db.execute("select user_id from profiles limit 1").fetchone()["user_id"]
        with transaction(runtime, owner) as db:
            assert db.execute("select user_id from profiles").fetchall() == [{"user_id": owner}]
        with pytest.raises(ValueError), transaction(runtime, owner):
            raise ValueError("fixture rollback")
        with transaction(runtime) as db:
            assert not db.execute("select * from profiles").fetchall()
        from app.database import DatabaseUnavailable
        with transaction(pool) as db:
            other_owner = db.execute("select user_id from profiles where user_id<>%s limit 1", (owner,)).fetchone()["user_id"]
        with pytest.raises(DatabaseUnavailable), transaction(runtime, owner) as db:
            db.execute("insert into conversations(id,user_id) values(gen_random_uuid(),%s)", (other_owner,))
        for query in ("update dishes set id=id", "update profiles set diet='nonveg'", "create table public.forbidden(id int)", "select * from auth.users"):
            with pytest.raises(DatabaseUnavailable), transaction(runtime, owner) as db:
                db.execute(query)
