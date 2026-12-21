# Phase 2 architecture

The browser Supabase client handles signup, confirmation redirects, login, session refresh and local logout. Next.js proxies /api/profile to Express. Middleware calls Supabase Auth getUser with the bearer token and scopes database requests to that same token. GET returns null before first save. PUT validates the full profile with Zod and upserts by verified user ID.

POST /api/eval/token validates the four-field profile, provisions a confirmed account with random credentials using the admin client, signs in through a separate public client and inserts the profile under RLS. Only the access token is returned. Failed provisioning after account creation triggers a deletion attempt. Auth and database calls are separate transactions. No generated passwords are logged or returned.

Planned hosting uses Vercel and Render. Express middleware verifies identity. Genie runs server-side with Vercel AI SDK and Groq and connects as the user to the same official MCP TypeScript SDK Streamable HTTP server as external clients. MCP adapters and commerce routes call shared services and guardrails. Keep credentials out of model context. Send structured catalog facts and omit raw descriptions from model inputs. Validate tool arguments against authenticated state.

## Supabase PostgreSQL migration 001

The development database has migration 001 applied. The importer binds serialized source rows as text and casts to JSONB inside PostgreSQL. It upserts restaurants before dishes and verifies every imported row in the same transaction.

- restaurants(id text PK, name text, city text, cuisine text, description text, lat double precision, lng double precision, rating numeric, open_hours text, is_open boolean, price_band smallint 1–4). Index city and cuisine.
- dishes(id text PK, restaurant_id text FK restaurants, name text, veg_type text [veg, egg, nonveg], jain_friendly boolean, spice_level smallint 0–5, allergens text[], price integer INR, prep_minutes integer, rating numeric). Index restaurant_id. See [audit](data/README.md).
- profiles(user_id uuid PK referencing auth.users, address, city, diet, allergens text[], budget integer INR). Allow city-only evaluation profiles. Ask for missing destination before precise ETA.
- carts(id, user_id, restaurant_id, version), cart_items(cart_id, restaurant_id, dish_id, quantity) keyed by cart and dish. Validate positive quantities and a single restaurant per cart.
- order_confirmations(id, user_id, cart_id, restaurant_id, cart_version, total, created_at, expires_at, consumed_at, high_value_ack_at). Future commerce services must bind to the preview snapshot. Invalidate on changes. Lock and consume once in the same transaction as placement after rechecking availability, constraints, amount and consent.
- orders(id, user_id, restaurant_id, confirmation_id, address_snapshot, total, status, created_at), order_items(order_id, restaurant_id, dish_id, quantity, unit_price). Composite foreign keys enforce restaurant and confirmation ownership. A unique confirmation ID prevents reuse. Keep historical carts for referenced confirmations. Simulation and order events are deferred.

All eight tables have RLS. Anonymous access is revoked. Authenticated users can read catalog data and their own rows, including items through parent policies. Client writes are limited to inserting and updating their own profile. Derive ownership from verified identity. Keep privileged Supabase access confined to backend provisioning. Intents are eval fixtures only.
