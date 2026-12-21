# Proposed architecture

Only the landing page and API liveness check exist today.

Next.js on Vercel will use Supabase Auth and call Express on Render. Express middleware verifies identity. Genie runs server-side with Vercel AI SDK and Groq and connects as the user to the same official MCP TypeScript SDK Streamable HTTP server as external clients. MCP adapters and commerce routes call shared services and guardrails. Keep credentials out of model context. Send structured catalog facts and omit raw descriptions from model inputs. Validate tool arguments against authenticated state.

## Proposed Supabase PostgreSQL tables

- restaurants(id text PK, name text, city text, cuisine text, description text, lat double precision, lng double precision, rating numeric, open_hours text, is_open boolean, price_band smallint 1–4). Index city and cuisine.
- dishes(id text PK, restaurant_id text FK restaurants, name text, veg_type text [veg, egg, nonveg], jain_friendly boolean, spice_level smallint 0–5, allergens text[], price integer INR, prep_minutes integer, rating numeric). Index restaurant_id. See [audit](data/README.md).
- profiles(user_id uuid PK referencing auth.users, address, city, lat, lng, diet, allergens text[], budget integer INR). Allow city-only evaluation profiles. Ask for missing destination before precise ETA.
- carts(id, user_id, restaurant_id, version), cart_items(cart_id, dish_id, quantity) keyed by cart and dish. Validate positive quantities and a single restaurant per cart.
- confirmations(id, user_id, cart_id, cart_version, total, expires_at, consumed_at, high_value_ack_at). Bind to the preview snapshot. Invalidate on changes. Lock and consume once in the same transaction as placement after rechecking availability, constraints, amount and consent.
- orders(id, user_id, restaurant_id, address_snapshot, total, status, created_at), order_items(order_id, dish_id, quantity, unit_price), order_events(order_id, status, occurred_at). Simulator persists transitions and skips cancelled or delivered orders.

Use UUID keys for new entities and foreign keys for ownership and child rows. Apply row-level security to user data including children via parents. Derive ownership from verified identity. Keep privileged Supabase access confined to backend provisioning. Intents are eval fixtures only.
