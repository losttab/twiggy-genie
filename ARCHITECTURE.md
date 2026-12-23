# Phase 3 architecture

## Commerce and migration 002

After bearer verification, Express calls `commerce(userId)` in apps/backend/src/services/commerce.ts. Future MCP adapters can call searchRestaurants, getMenu, viewCart, mutateCart, previewOrder, acknowledgeHighValue, placeOrder, trackOrder and cancelOrder directly. Inputs are validated by Zod. Business failures throw CommerceError with a stable code in message and an HTTP status.

The backend PostgreSQL connection can bypass client RLS. Service methods take ownership from the authenticated context and scope parent lookups by that identity. Child IDs come from those scoped rows. Client grants remain read-only for commerce. Parameterized statements run in postgres.js transactions. Profile row locks serialize competing edits and first-cart creation. A partial unique index permits one active cart per user.

Migration 002 adds profile coordinates and a revision trigger, active carts and spending limits, preview snapshots, order ETA, dish name snapshots and a transition trigger. Every profile update advances revision, including a revert. Every successful cart edit advances version or retires the cart. An opaque UUID preview expires after five minutes. Checkout locks the confirmation and recomputes the quote with shared catalog locks. It checks owner, version, revision, expiry, snapshot equality and both consent rules. Consumption, order and line inserts and cart retirement commit together. Concurrent attempts cannot place the same cart twice.

### Data and policy assumptions

- Use is_open as the dataset availability signal. The catalog has no dish stock field. A dish must exist at that restaurant. Revalidate the proposed cart before committing changes. Clearing or emptying an unsafe cart remains possible.
- Use structured veg_type, jain_friendly and allergen tags. Veg excludes egg and meat. Jain also requires the Jain flag. Eggetarian admits veg and egg. Nonveg admits all types subject to allergies. Empty arrays mean no declared tags. Missing safety fields and unsupported allergens block checkout. Normalize case, spacing, plurals and common aliases including groundnut, milk, wheat and soya. Broad nuts excludes peanut and tree_nut. Safety depends on dataset declarations. Descriptions are excluded and names are inert display fields.
- PUT /api/profile accepts paired lat and lng. Without them, use the selected city center and label the estimate city_center. No geocoding occurs. ETA in minutes is prep plus the ceiling of Haversine kilometers at 25 km/h converted to minutes. Use the longest prep for a cart, assuming parallel preparation. City-only evaluation profiles use city as the simulated delivery address. Cart city must match the profile.
- The simulator uses PostgreSQL creation time. Tracking and cancellation lock the order and compute elapsed time. Every 60 seconds advances one stage through delivery at 240 seconds, independently of real ETA. Tracking persists overdue stages in sequence. Cancellation is allowed before 120 seconds only and is terminal. Rejected requests roll back. There are no background timers or push events, so stored status can lag until tracking.

The browser Supabase client handles signup, confirmation redirects, login, session refresh and local logout. Next.js proxies /api/profile to Express. Middleware calls Supabase Auth getUser with the bearer token and scopes database requests to that same token. GET returns null before first save. PUT validates the full profile with Zod and upserts by verified user ID.

POST /api/eval/token validates the four-field profile, provisions a confirmed account with random credentials using the admin client, signs in through a separate public client and inserts the profile under RLS. Only the access token is returned. Failed provisioning after account creation triggers a deletion attempt. Auth and database calls are separate transactions. No generated passwords are logged or returned.

Planned hosting uses Vercel and Render. Express middleware verifies identity. Genie runs server-side with Vercel AI SDK and Groq and connects as the user to the same official MCP TypeScript SDK Streamable HTTP server as external clients. MCP adapters and commerce routes call shared services and guardrails. Keep credentials out of model context. Send structured catalog facts and omit raw descriptions from model inputs. Validate tool arguments against authenticated state.

## Supabase PostgreSQL migration 001

The development database has migration 001 applied. The importer binds serialized source rows as text and casts to JSONB inside PostgreSQL. It upserts restaurants before dishes and verifies every imported row in the same transaction.

- restaurants(id text PK, name text, city text, cuisine text, description text, lat double precision, lng double precision, rating numeric, open_hours text, is_open boolean, price_band smallint 1–4). Index city and cuisine.
- dishes(id text PK, restaurant_id text FK restaurants, name text, veg_type text [veg, egg, nonveg], jain_friendly boolean, spice_level smallint 0–5, allergens text[], price integer INR, prep_minutes integer, rating numeric). Index restaurant_id. See [audit](data/README.md).
- profiles(user_id uuid PK referencing auth.users, address, city, diet, allergens text[], budget integer INR). Allow city-only evaluation profiles. Ask for missing destination before precise ETA.
- carts(id, user_id, restaurant_id, version), cart_items(cart_id, restaurant_id, dish_id, quantity) keyed by cart and dish. Validate positive quantities and a single restaurant per cart.
- order_confirmations(id, user_id, cart_id, restaurant_id, cart_version, total, created_at, expires_at, consumed_at, high_value_ack_at). Migration 002 adds the quote and profile revision.
- orders(id, user_id, restaurant_id, confirmation_id, address_snapshot, total, status, created_at), order_items(order_id, restaurant_id, dish_id, quantity, unit_price). Composite foreign keys enforce restaurant and confirmation ownership. A unique confirmation ID prevents reuse. Keep historical carts for referenced confirmations.

All eight tables have RLS. Anonymous access is revoked. Authenticated users can read catalog data and their own rows, including items through parent policies. Client writes are limited to inserting and updating their own profile. Derive ownership from verified identity. Keep privileged Supabase access confined to backend provisioning. Intents are eval fixtures only.
