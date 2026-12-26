"""Short transactions for Genie history. All queries use the verified owner."""
import json
from collections import Counter

from psycopg.types.json import Jsonb

from .agent import Answer, price_cap
from .action_intent import entities_from_results
from .database import transaction
from .commerce_actions import lock_profile
from . import cart
from .food import CommerceError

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
    with transaction(pool, owner) as db:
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
    with transaction(pool, owner) as db:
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


def record_food_safety(pool, owner, cid, create, request_id, message, exclusions, diets, *, clear=False):
    """Take the conversation lock before the profile lock, as action commits do."""
    with transaction(pool, owner) as db:
        if create and not clear:
            db.execute("insert into conversations(id,user_id) values (%s,%s) on conflict do nothing", (cid, owner))
        state = owned(db, owner, cid, lock=True)
        cached = replay(db, owner, cid, request_id, message)
        if cached is not None:
            return cached
        profile = lock_profile(db, owner)
        old = db.execute("select food_exclusions,food_diets from conversations where id=%s and user_id=%s",
                         (cid, owner)).fetchone()
        tags = [] if clear else sorted(set(old["food_exclusions"]) | exclusions)
        rules = [] if clear else sorted(set(old["food_diets"]) | diets)
        if tags != old["food_exclusions"] or rules != old["food_diets"]:
            db.execute("update conversations set food_exclusions=%s,food_diets=%s where id=%s and user_id=%s",
                       (tags, rules, cid, owner))
            # Advance the existing confirmation epoch without changing any profile preferences.
            db.execute("update profiles set revision=revision+1 where user_id=%s", (owner,))
        reply = None
        if clear:
            reply = "Cleared this chat's food restrictions. Saved profile and other chat restrictions still apply."
        elif "unrecognized_allergy" in tags:
            reply = ("I couldn't identify an allergy in that message. Shopping is blocked until you clear "
                     "this chat's food restrictions and restate the allergy using a supported ingredient.")
        else:
            try:
                cart.quote(db, profile, cart.active_cart(db, owner))
            except CommerceError as error:
                if error.code in {"DIET_CONFLICT", "ALLERGEN_CONFLICT"}:
                    reply = "An item already in your cart conflicts with your food restrictions. Remove it or clear the cart before checkout."
                elif error.code == "UNKNOWN_ALLERGEN":
                    reply = "Checkout is blocked by an unrecognized allergy. Review your saved profile and chat restrictions."
        if reply:
            result = Answer(reply=reply, toolsUsed=[], conversationId=cid)
            append_turn(db, owner, cid, state["revision"], request_id, message, result)
            return result
    return None


def append_turn(db, owner, cid, revision, request_id, message, answer):
    payload = answer.model_dump(mode="json")
    entities = list(entities_from_results(payload["results"]))
    dish_names = Counter((row.get("name") or "").casefold() for row in entities
                         if row["id"].startswith("D"))
    compact_entities = [
        {**entity, "complete": len(entities) <= 12,
         "uniqueName": dish_names[(entity.get("name") or "").casefold()] == 1}
        for entity in entities[:12]
    ]
    db.execute("""
        insert into conversation_messages(conversation_id,position,role,content,response,request_id)
        values (%s,%s,'user',%s,null,null), (%s,%s,'assistant',%s,%s,%s)
        """, (cid, 2 * revision + 1, message, cid, 2 * revision + 2, answer.reply,
              Jsonb({**payload, "entities": compact_entities}), request_id))
    db.execute("""update conversations set revision=revision+1,updated_at=now(),
                  price_ceiling=coalesce(%s,price_ceiling) where id=%s and user_id=%s""",
               (price_cap(message), cid, owner))


def listing(pool, owner):
    with transaction(pool, owner) as db:
        return db.execute("""
            select id as "conversationId", updated_at as "updatedAt", revision as turns
            from conversations where user_id=%s order by updated_at desc,id desc limit 50
            """, (owner,)).fetchall()


def messages(pool, owner, cid, after):
    with transaction(pool, owner) as db:
        owned(db, owner, cid, lock=True)
        return db.execute("""
            select m.position,m.role,m.content,m.response - 'entities' as response
            from conversations c join conversation_messages m on m.conversation_id=c.id
            where c.user_id=%s and c.id=%s and m.position>%s order by m.position limit 50
            """, (owner, cid, after)).fetchall()


def delete(pool, owner, cid):
    with transaction(pool, owner) as db:
        owned(db, owner, cid, lock=True)
        if not db.execute("""delete from conversations where user_id=%s and id=%s
                              and cardinality(food_exclusions)=0 and cardinality(food_diets)=0 returning id""",
                          (owner, cid)).fetchone():
            raise ConversationError("CLEAR_FOOD_RESTRICTIONS_FIRST", 409)
