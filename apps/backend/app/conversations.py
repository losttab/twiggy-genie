"""Short transactions for Genie history. All queries use the verified owner."""
import json

from psycopg.types.json import Jsonb

from .agent import Answer, price_cap
from .database import transaction

HISTORY_BYTES = 6000


class ConversationError(Exception):
    def __init__(self, code, status):
        self.code, self.status = code, status


def owned(db, owner, cid, lock=False):
    query = "select revision,price_ceiling from conversations where user_id=%s and id=%s"
    row = db.execute(query + (" for update" if lock else ""), (owner, cid)).fetchone()
    if row is None:
        raise ConversationError("CONVERSATION_NOT_FOUND", 404)
    return row


def replay(db, owner, cid, request_id, message):
    if request_id is None:
        return None
    row = db.execute("""
        select a.response, u.content from conversations c
        join conversation_messages a on a.conversation_id=c.id
        join conversation_messages u on u.conversation_id=c.id and u.position=a.position-1
        where c.user_id=%s and c.id=%s and a.request_id=%s
        """, (owner, cid, request_id)).fetchone()
    if row is None:
        return None
    if row["content"] != message:
        raise ConversationError("REQUEST_ID_REUSED", 409)
    return Answer.model_validate(row["response"])


def context_for(rows):
    history = []
    remaining = HISTORY_BYTES
    for row in rows:
        text = row["content"]
        entry = {"role": row["role"], "text": text[:1200]}
        entities = row.get("entities") or []
        entry["entities"] = entities[:12]
        size = len(json.dumps(entry, ensure_ascii=False).encode("utf8")) + 4
        if size <= remaining:
            history.append(entry)
            remaining -= size
    return history[::-1]


def load(pool, owner, cid, create, request_id, message):
    with transaction(pool) as db:
        if create:
            row = db.execute("select revision from conversations where id=%s and user_id=%s",
                             (cid, owner)).fetchone()
            if row is None:
                return 0, [], None, None
        state = owned(db, owner, cid)
        revision = state["revision"]
        cached = replay(db, owner, cid, request_id, message)
        rows = db.execute("""
            select m.role, m.content, m.response->'entities' as entities
            from conversations c join conversation_messages m on m.conversation_id=c.id
            where c.user_id=%s and c.id=%s and m.position<=%s
            order by m.position desc limit 16
            """, (owner, cid, 2 * revision)).fetchall()
        return revision, context_for(rows), state["price_ceiling"], cached


def save(pool, owner, cid, create, revision, request_id, message, answer):
    with transaction(pool) as db:
        if create:
            db.execute("insert into conversations(id,user_id) values (%s,%s) on conflict do nothing",
                       (cid, owner))
        current = owned(db, owner, cid, lock=True)
        cached = replay(db, owner, cid, request_id, message)
        if cached is not None:
            return cached
        if current["revision"] != revision:
            raise ConversationError("CONVERSATION_CHANGED", 409)
        append_turn(db, owner, cid, revision, request_id, message, answer)
    return answer


def append_turn(db, owner, cid, revision, request_id, message, answer):
    payload = answer.model_dump(mode="json")
    entities = []
    for result in payload["results"]:
        for row in result.get("restaurants", [result])[:5]:
            if row.get("id"):
                entities.append({"id": row["id"], "name": row.get("name")})
            for item in row.get("items", [])[:3]:
                dish = item.get("id") or item.get("dishId") or item.get("dish_id")
                if dish:
                    entities.append({"id": dish, "name": item.get("name") or item.get("dish_name")})
    db.execute("""
        insert into conversation_messages(conversation_id,position,role,content,response,request_id)
        values (%s,%s,'user',%s,null,null), (%s,%s,'assistant',%s,%s,%s)
        """, (cid, 2 * revision + 1, message, cid, 2 * revision + 2, answer.reply,
              Jsonb({**payload, "entities": entities[:12]}), request_id))
    db.execute("""update conversations set revision=revision+1,updated_at=now(),
                  price_ceiling=coalesce(%s,price_ceiling) where id=%s and user_id=%s""",
               (price_cap(message), cid, owner))


def listing(pool, owner):
    with transaction(pool) as db:
        return db.execute("""
            select id as "conversationId", updated_at as "updatedAt", revision as turns
            from conversations where user_id=%s order by updated_at desc,id desc limit 50
            """, (owner,)).fetchall()


def messages(pool, owner, cid, after):
    with transaction(pool) as db:
        owned(db, owner, cid, lock=True)
        return db.execute("""
            select m.position,m.role,m.content,m.response - 'entities' as response
            from conversations c join conversation_messages m on m.conversation_id=c.id
            where c.user_id=%s and c.id=%s and m.position>%s order by m.position limit 50
            """, (owner, cid, after)).fetchall()


def delete(pool, owner, cid):
    with transaction(pool) as db:
        if not db.execute("delete from conversations where user_id=%s and id=%s returning id",
                          (owner, cid)).fetchone():
            raise ConversationError("CONVERSATION_NOT_FOUND", 404)
