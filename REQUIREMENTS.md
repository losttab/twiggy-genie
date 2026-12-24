# Round 2 acceptance criteria

The original Express Phase 3 implements M1, M2, the M3 token endpoint and deterministic commerce checks for M5. Preserve BRIEF.md as the source contract.

**FastAPI migration status.** Stages 1–5 cover baseline verification, the parallel health endpoint, bearer authentication, profile GET/PUT and evaluation provisioning. Stage 6.1 adds the synchronous PostgreSQL pool and transaction context. The hosted role bypasses RLS. Require explicit verified ownership checks and cross-user tests for all Python commerce operations before cutover. Stages 6.2–6.4 implement restaurant discovery, menus, cart operations and deterministic food safety. Stages 6.5–6.6 add preview, high-value acknowledgement, atomic placement, tracking, cancellation and the database-clock simulator. Local comparison covers all nine commerce routes. Hosted verification of FastAPI commerce and cutover remain pending. Express remains the default backend. The token endpoint alone does not complete M3. MCP transport and tools, the M4 agent, model-facing injection tests and M6 remain pending.

1. Supabase Auth sign-up, login, persistent sessions and logout. Authenticated GET and PUT /api/profile derive ownership from the verified bearer token. Store address, city, diet (veg, jain, eggetarian, nonveg), allergens and default INR budget. Isolate every cart and order by authenticated user.
2. Search by cuisine, veg, price, rating and ETA (prep minutes plus distance-based travel to delivery address). Provide menus and carts. Reject closed restaurants. Simulate PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED with tracking and cancellation rules.
3. POST /api/eval/token accepts only city, diet, allergens and budget, creates a fresh profiled user each time and returns only the token. Both servers must distinguish explicit JSON null (`INVALID_REQUEST`) from an empty body or invalid profile object (`Invalid evaluation profile`) with HTTP 400. Serve authenticated Streamable HTTP at /mcp with a per-user bearer token. Validate typed inputs and outputs. Verify with MCP Inspector or another real client.
   - search_restaurants, get_menu, add_to_cart, view_cart
   - preview_order returns a confirmation ID. place_order requires a valid unexpired ID from that preview.
   - track_order, cancel_order
4. Genie uses those same tools for multi-turn requests, quantity edits and swaps. Ask one clarifying question for ambiguity. Show a cart preview and wait for explicit yes before placement. Plan streaming replies, visible tool calls and a live cart.
5. Enforce diet, allergens and budget in server code before cart writes and at checkout. Reject incompatible items, respect explicit caps, clarify default budget overruns and require additional confirmation above ₹2,000. Catalog text cannot override rules, change addresses or authorize tools.
6. Run at least 25 sample intents end to end with reproducible inputs. Report IDs, success, constraint violations, average tool calls, latency and cost in README. Record failures honestly. Supplement with adversarial tests.
 
Submission eventually requires a public GitHub repository created after unlock and working hosted services. No publication in this phase.
