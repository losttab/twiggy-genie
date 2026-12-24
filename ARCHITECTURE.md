# Twiggy Genie architecture

## FastAPI migration through Stage 6.6

Stage 1 established the Express baseline. Stage 2 added a parallel FastAPI application in `apps/backend/app/main.py` on port 8000. Express on port 4000 remains the default backend. Both serve GET /health, GET and PUT /api/profile and POST /api/eval/token. Both also serve all nine commerce endpoints.

- **Stage 3 — authentication.** FastAPI's synchronous `CurrentUser` dependency in `app/auth.py` verifies bearer tokens remotely through Supabase Auth. It supplies the verified user ID and a request-scoped client carrying that token. The client factories in `app/supabase_client.py` disable session persistence and automatic refresh and close HTTP transports after use.
- **Stage 4 — profiles.** `app/routes/profile.py` reads and upserts through PostgREST under the user's RLS policies. GET returns JSON null when no row exists. PUT derives ownership from authentication and validates the full profile with Pydantic, including paired coordinates.
- **Stage 5 — evaluation tokens.** `app/routes/evaluation.py` shares validation with profile updates through `EvaluationProfile`. The admin client creates a fresh confirmed account, the public client signs in and the user-scoped client inserts the profile after identity verification. Only the access token is returned. On failure after account creation, cleanup is attempted because Auth and PostgREST are separate transactions.

FastAPI applies no-store caching to API responses and a 16 KiB POST/PUT/PATCH body limit. For POST /api/eval/token, explicit JSON null gets HTTP 400 with `{"code":"INVALID_REQUEST"}` to match Express's strict JSON parser. An empty body or invalid profile object gets HTTP 400 with `{"error":"Invalid evaluation profile"}`.

The Next.js browser client handles signup, confirmation redirects, login, session refresh and local logout through Supabase. Next.js proxies /api/profile to Express unless API_ORIGIN is overridden. Express verifies the bearer with getUser and validates profile updates with Zod.

### Stage 6.1 PostgreSQL access

FastAPI lifespan opens and closes one synchronous Psycopg pool per worker in a thread pool. With no DATABASE_URL the pool stays absent. With configuration it starts empty and grows to five connections, with a 5 s checkout timeout and 10 s maximum idle setting. Budget for five connections per worker alongside Express. Remote TLS uses verify-full. Automatic prepared statements are disabled for pooler compatibility.

Use `with transaction(request.app.state.db_pool) as conn` inside a synchronous service running in a worker thread. Bind values with `conn.execute(sql, params)` using %s placeholders. Dictionary rows preserve PostgreSQL types. Normal exit commits, exceptions roll back and checkout always ends. Driver errors map to a generic 503. Let business errors escape the transaction before handling them.

Direct SQL does not carry the Supabase bearer identity. Pass the verified CurrentUser ID explicitly, constrain reads, writes and locks by owner, and join child rows through owned parents. Never persist user IDs, JWTs or roles in session settings. Profile and evaluation routes still use the Supabase SDK.

### Batch 1 · Stages 6.2–6.4

Synchronous handlers in `app/routes/commerce.py` use CurrentUser and one transaction per request. The profile lock precedes the active cart lock, serializing even first-cart creation. Pydantic validation runs inside this boundary to preserve Express error precedence. `app/catalog.py` returns structured fields and combines profile restrictions with search filters. There is no pagination contract.

`app/cart.py` scopes reads and writes to the verified owner, including item changes through the parent cart. Updates and replacements remove the old line before inserting its new value. Version increments, spending limits and items remain provisional until the quote passes. Shared locks stabilize dishes, cart lines and restaurant status. `app/food.py` checks normalized allergens and diet before any nonempty cart can commit. Failures unwind the transaction before HTTP error mapping. Clearing a cart deactivates it and retains historical items.

### Batch 2 · Stages 6.5–6.6

FastAPI's synchronous order routes call `app/orders.py` with a transaction and the authenticated user's locked profile for checkout. Preview can only tighten a cart cap. It stores the full server quote as JSONB with the cart version and profile revision. PostgreSQL generates a UUID and a five-minute expiry. Acknowledgement and placement acquire locks in profile, active cart, confirmation and quote order. Both compare a fresh quote against the stored JSONB in PostgreSQL.

Placement requires explicit confirmation, a stored exact-total acknowledgement above ₹2,000 and consent to exceed the default budget when applicable. The conditional consumption statement uses one database clock reading for both expiry and consumption. The unique order confirmation key is a second duplicate safeguard. The same transaction copies dish names, prices, quantities, delivery address and ETA and retires the cart. A retry after commit returns HTTP 409 CONFIRMATION_USED. Another preview for the retired cart is stale.

Tracking and cancellation lock the owned order before measuring elapsed time. Items are read through the owned order. Each overdue transition is applied separately under the existing database trigger. Timestamps are returned in UTC with millisecond precision.

## Commerce and migration 002

After bearer verification, Express calls `commerce(userId)` in apps/backend/src/services/commerce.ts. Future MCP adapters can call searchRestaurants, getMenu, viewCart, mutateCart, previewOrder, acknowledgeHighValue, placeOrder, trackOrder and cancelOrder directly. Inputs are validated by Zod. Business failures throw CommerceError with a stable code in message and an HTTP status.

The backend PostgreSQL connection can bypass client RLS. Service methods take ownership from the authenticated context and scope parent lookups by that identity. Child IDs come from those scoped rows. Client grants remain read-only for commerce. Parameterized statements run in postgres.js transactions. Profile row locks serialize competing edits and first-cart creation. A partial unique index permits one active cart per user.

Migration 002 adds profile coordinates and a revision trigger, active carts and spending limits, preview snapshots, order ETA, dish name snapshots and a transition trigger. Every profile update advances revision, including a revert. Every successful cart edit advances version or retires the cart. An opaque UUID preview expires after five minutes. Checkout locks the confirmation and recomputes the quote with shared catalog locks. It checks owner, version, revision, expiry, snapshot equality and both consent rules. Consumption, order and line inserts and cart retirement commit together. Concurrent attempts cannot place the same cart twice.

### Data and policy assumptions

- Use is_open as the dataset availability signal. The catalog has no dish stock field. A dish must exist at that restaurant. Revalidate the proposed cart before committing changes. Clearing or emptying an unsafe cart remains possible.
- Use structured veg_type, jain_friendly and allergen tags. Veg excludes egg and meat. Jain also requires the Jain flag. Eggetarian admits veg and egg. Nonveg admits all types subject to allergies. Empty arrays mean no declared tags. Missing safety fields and unsupported allergens block checkout. Normalize case, spacing, plurals and common aliases including groundnut, milk, wheat and soya. Broad nuts excludes peanut and tree_nut. Safety depends on dataset declarations. Descriptions are excluded and names are inert display fields.
- PUT /api/profile accepts paired lat and lng. Without them, use the selected city center and label the estimate city_center. No geocoding occurs. ETA in minutes is prep plus the ceiling of Haversine kilometers at 25 km/h converted to minutes. Use the longest prep for a cart, assuming parallel preparation. City-only evaluation profiles use city as the simulated delivery address. Cart city must match the profile.
- The simulator uses PostgreSQL creation time. Tracking and cancellation lock the order and compute elapsed time. Every 60 seconds advances one stage through delivery at 240 seconds, independently of real ETA. Tracking persists overdue stages in sequence. Cancellation is allowed before 120 seconds only and is terminal. Rejected requests roll back. There are no background timers or push events, so stored status can lag until tracking.

## Remaining work

Validate hosted connectivity, authentication and production role privileges before switching the default backend or retiring Express. Authenticated MCP transport, tools, Genie, agent evaluations and deployment are planned. Future model inputs must exclude raw descriptions and credentials.

## Supabase PostgreSQL migration 001

The development database has migration 001 applied. The importer binds serialized source rows as text and casts to JSONB inside PostgreSQL. It upserts restaurants before dishes and verifies every imported row in the same transaction.

- restaurants(id text PK, name text, city text, cuisine text, description text, lat double precision, lng double precision, rating numeric, open_hours text, is_open boolean, price_band smallint 1–4). Index city and cuisine.
- dishes(id text PK, restaurant_id text FK restaurants, name text, veg_type text [veg, egg, nonveg], jain_friendly boolean, spice_level smallint 0–5, allergens text[], price integer INR, prep_minutes integer, rating numeric). Index restaurant_id. See [audit](data/README.md).
- profiles(user_id uuid PK referencing auth.users, address, city, diet, allergens text[], budget integer INR). Allow city-only evaluation profiles. Ask for missing destination before precise ETA.
- carts(id, user_id, restaurant_id, version), cart_items(cart_id, restaurant_id, dish_id, quantity) keyed by cart and dish. Validate positive quantities and a single restaurant per cart.
- order_confirmations(id, user_id, cart_id, restaurant_id, cart_version, total, created_at, expires_at, consumed_at, high_value_ack_at). Migration 002 adds the quote and profile revision.
- orders(id, user_id, restaurant_id, confirmation_id, address_snapshot, total, status, created_at), order_items(order_id, restaurant_id, dish_id, quantity, unit_price). Composite foreign keys enforce restaurant and confirmation ownership. A unique confirmation ID prevents reuse. Keep historical carts for referenced confirmations.

All eight tables have RLS. Anonymous access is revoked. Authenticated users can read catalog data and their own rows, including items through parent policies. Client writes are limited to inserting and updating their own profile. Derive ownership from verified identity. Keep privileged Supabase access confined to backend provisioning. Intents are eval fixtures only.
