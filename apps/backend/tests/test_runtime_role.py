"""Disposable-only role experiment. No production role, policy or session changes."""

import psycopg
import pytest
from uuid import uuid4

from app import cart, catalog, orders
from app.database import transaction
from app.schemas.commerce import Add, Filters, Placement, Update


def test_restricted_role(pool):
    owner, other = uuid4(), uuid4()
    with transaction(pool) as db, db.transaction(force_rollback=True):
        assert db.execute("select current_user as name").fetchone()["name"] == "twiggy_test"
        db.execute("insert into auth.users values (%s),(%s)", (owner, other))
        db.execute("""insert into profiles(user_id,city,diet,budget,allergens)
                      values (%s,'Bengaluru','veg',500,'{}'),(%s,'Bengaluru','veg',500,'{}')""", (owner, other))
        db.execute("""
            create role commerce_trial nologin nobypassrls;
            grant usage on schema public to commerce_trial;
            grant select on profiles,restaurants,dishes,carts,cart_items,orders,order_items,
                order_confirmations,conversations to commerce_trial;
            grant execute on function public.effective_conversation_food(uuid,text,text[]) to commerce_trial;
            create policy trial_food_scope on conversations for select to commerce_trial
                using (user_id=current_setting('twiggy.owner',true)::uuid);
            grant insert on carts,cart_items,orders,order_items,order_confirmations to commerce_trial;
            grant delete on cart_items to commerce_trial;
            grant update(version,active,spending_limit) on carts to commerce_trial;
            grant update(quantity) on cart_items to commerce_trial;
            grant update(status) on orders to commerce_trial;
            grant update(consumed_at,high_value_ack_at) on order_confirmations to commerce_trial;

            -- Row locks require an UPDATE privilege and visibility under UPDATE policies.
            grant update(id) on restaurants,dishes to commerce_trial;
            grant update(user_id) on profiles to commerce_trial;
            create policy trial_restaurants on restaurants for all to commerce_trial
                using (true) with check (false);
            create policy trial_dishes on dishes for all to commerce_trial
                using (true) with check (false);
            create policy trial_profile on profiles for all to commerce_trial
                using (user_id=current_setting('twiggy.owner',true)::uuid) with check (false);
            create policy trial_carts on carts to commerce_trial
                using (user_id=current_setting('twiggy.owner',true)::uuid);
            create policy trial_confirmations on order_confirmations to commerce_trial
                using (user_id=current_setting('twiggy.owner',true)::uuid);
            create policy trial_orders on orders to commerce_trial
                using (user_id=current_setting('twiggy.owner',true)::uuid);
            create policy trial_cart_items on cart_items to commerce_trial
                using (exists(select from carts where id=cart_id));
            create policy trial_order_items on order_items to commerce_trial
                using (exists(select from orders where id=order_id));
            set local role commerce_trial;
        """)
        assert db.execute("select user_id from profiles").fetchall() == []
        db.execute("select set_config('twiggy.owner',%s,true)", (str(owner),))
        profile, = db.execute("select * from profiles for update").fetchall()
        assert profile["user_id"] == owner
        assert catalog.search(db, profile, Filters())
        current = cart.edit(db, owner, None, Add(action="add", dishId="D0001"))
        current = cart.edit(db, owner, current, Update(action="update", dishId="D0001", quantity=1))
        preview = orders.preview(db, profile, current, 400)
        order = orders.checkout(db, profile, Placement(confirmationId=str(preview["confirmationId"]), confirmed=True))
        assert orders.lifecycle(db, str(owner), str(order["id"]), cancel=True)["status"] == "CANCELLED"
        for sql in ("update dishes set id=id where id='D0001'", "update profiles set user_id=user_id"):
            with pytest.raises(psycopg.errors.InsufficientPrivilege), db.transaction():
                db.execute(sql)
        db.execute("select set_config('twiggy.owner',%s,true)", (str(other),))
        for table in ("carts", "cart_items", "order_confirmations", "orders", "order_items"):
            assert db.execute(f"select 1 from {table}").fetchall() == []
