-- Approval required. No password is included. Apply once using the migration owner.
BEGIN;
SET LOCAL lock_timeout='5s';
SET LOCAL statement_timeout='60s';
CREATE ROLE twiggy_runtime LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD NULL;
GRANT CONNECT ON DATABASE postgres TO twiggy_runtime;
GRANT USAGE ON SCHEMA public TO twiggy_runtime;
GRANT SELECT ON profiles,restaurants,dishes,carts,cart_items,orders,order_items,order_confirmations,conversations,conversation_messages TO twiggy_runtime;
GRANT INSERT ON carts,cart_items,orders,order_items,order_confirmations,conversations,conversation_messages TO twiggy_runtime;
GRANT DELETE ON cart_items,conversations TO twiggy_runtime;
GRANT UPDATE(revision) ON profiles TO twiggy_runtime;
GRANT UPDATE(version,active,spending_limit) ON carts TO twiggy_runtime;
GRANT UPDATE(quantity) ON cart_items TO twiggy_runtime;
GRANT UPDATE(status) ON orders TO twiggy_runtime;
GRANT UPDATE(consumed_at,high_value_ack_at) ON order_confirmations TO twiggy_runtime;
GRANT UPDATE(revision,price_ceiling,updated_at,food_exclusions,food_diets) ON conversations TO twiggy_runtime;
-- PostgreSQL row locks require an UPDATE privilege. WITH CHECK false blocks writes.
GRANT UPDATE(id) ON restaurants,dishes TO twiggy_runtime;
CREATE POLICY runtime_restaurants ON restaurants TO twiggy_runtime USING(true) WITH CHECK(false);
CREATE POLICY runtime_dishes ON dishes TO twiggy_runtime USING(true) WITH CHECK(false);
CREATE POLICY runtime_profiles ON profiles TO twiggy_runtime
 USING(user_id=nullif(current_setting('twiggy.owner',true),'')::uuid)
 WITH CHECK(user_id=nullif(current_setting('twiggy.owner',true),'')::uuid);
CREATE POLICY runtime_carts ON carts TO twiggy_runtime
 USING(user_id=nullif(current_setting('twiggy.owner',true),'')::uuid)
 WITH CHECK(user_id=nullif(current_setting('twiggy.owner',true),'')::uuid);
CREATE POLICY runtime_orders ON orders TO twiggy_runtime
 USING(user_id=nullif(current_setting('twiggy.owner',true),'')::uuid)
 WITH CHECK(user_id=nullif(current_setting('twiggy.owner',true),'')::uuid);
CREATE POLICY runtime_confirmations ON order_confirmations TO twiggy_runtime
 USING(user_id=nullif(current_setting('twiggy.owner',true),'')::uuid)
 WITH CHECK(user_id=nullif(current_setting('twiggy.owner',true),'')::uuid);
CREATE POLICY runtime_cart_items ON cart_items TO twiggy_runtime
 USING(exists(select 1 from carts c where c.id=cart_id and c.user_id=nullif(current_setting('twiggy.owner',true),'')::uuid))
 WITH CHECK(exists(select 1 from carts c where c.id=cart_id and c.user_id=nullif(current_setting('twiggy.owner',true),'')::uuid));
CREATE POLICY runtime_order_items ON order_items TO twiggy_runtime
 USING(exists(select 1 from orders o where o.id=order_id and o.user_id=nullif(current_setting('twiggy.owner',true),'')::uuid))
 WITH CHECK(exists(select 1 from orders o where o.id=order_id and o.user_id=nullif(current_setting('twiggy.owner',true),'')::uuid));
CREATE POLICY runtime_conversations ON conversations TO twiggy_runtime
 USING(user_id=nullif(current_setting('twiggy.owner',true),'')::uuid)
 WITH CHECK(user_id=nullif(current_setting('twiggy.owner',true),'')::uuid);
CREATE POLICY runtime_messages ON conversation_messages TO twiggy_runtime
 USING(exists(select 1 from conversations c where c.id=conversation_id and c.user_id=nullif(current_setting('twiggy.owner',true),'')::uuid))
 WITH CHECK(exists(select 1 from conversations c where c.id=conversation_id and c.user_id=nullif(current_setting('twiggy.owner',true),'')::uuid));
GRANT EXECUTE ON FUNCTION effective_conversation_food(uuid,text,text[]) TO twiggy_runtime;
COMMIT;
