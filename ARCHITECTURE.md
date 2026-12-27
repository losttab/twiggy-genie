# Twiggy Genie architecture

## Runtime architecture

```mermaid
flowchart LR
    Browser["Browser"] --> Web["Next.js frontend / API proxy<br/>Vercel"]
    Browser -->|"Signup, login and session refresh"| Auth
    Web -->|"Proxied requests with bearer"| API
    Client["External MCP client / evaluator"] -->|"Bearer; Streamable HTTP /mcp"| MCP
    Client -->|"POST /api/eval/token"| Eval

    subgraph Render["Render — FastAPI backend"]
        API["Authenticated API routes"] --> Genie["Genie routes and orchestrator"]
        API --> Commerce["Commerce routes and shared services<br/>Diet, allergens, pricing, confirmations and simulator"]
        API --> Profile["Profile routes"]
        MCP["Authenticated MCP server<br/>Eight typed tools"] -->|"In-process HTTP; bearer rechecked"| Commerce
        Genie -->|"Official MCP client; authenticated in-process HTTPX"| MCP
        Genie -->|"Authorized deterministic actions"| Commerce
        Genie -->|"Conversation memory / action persistence"| Pool
        Commerce --> Pool["Psycopg pool<br/>TLS; transaction-local owner"]
        Eval["Public evaluation-token provisioning"]
    end

    Genie <-->|"Inference and tool selection; no user bearer"| Groq["Groq"]
    API -->|"Remote token verification"| Auth
    MCP -->|"Remote token verification"| Auth
    Eval -->|"Administrative user creation; public sign-in"| Auth
    Eval -->|"User-scoped profile insert"| Rest
    Profile -->|"User-scoped Supabase client"| Rest
    Pool -->|"Restricted twiggy_runtime role; RLS"| DB

    subgraph Supabase["Supabase"]
        Auth["Auth"]
        Rest["PostgREST / profile RLS"] --> DB["PostgreSQL<br/>Catalog, profiles, carts, orders and conversations"]
    end
```

MCP tools reuse the existing commerce endpoints; deterministic Genie actions call the same transaction-level services directly so commerce changes and conversation replay records commit together. Placement and cancellation require explicit authenticated confirmation controls, not autonomous model approval. Express remains a local fallback and compatibility reference, outside the deployed request path.

Compound add-plus-preview requests now use a bounded current-message parser before LLM fallback. action_intent.checkout_selection recognizes a serving quantity, named dish/variant, optional restaurant and explicit total-budget declaration. Its shared requested_quantity helper also drives recommendation grounding. The leading compound intent remains add_and_preview in fallback classification. Malformed or conflicting parameters produce clarification with no mutation.

SelectedCheckout is a server-only control, excluded from the public action union and model tools. Inside commit_action's existing owner/revision/replay transaction, it locks the profile and fresh catalog candidates, jointly validates dish and restaurant, and converts one resolved ID to the existing AddControl(add_and_preview). Complete, unique verified context pins an ID when catalog names repeat; unresolved candidates require clarification. Names without a restaurant require verified context candidates or an explicit ID. Existing diet/allergen, city/availability, cart and pricing checks still run in the atomic dispatcher. A final payable-total comparison against the stored spending limit rolls back both cart changes and any provisional confirmation when fees exceed the cap. Profile budget preferences and explicit purchase/high-value approval remain separate.

Vercel hosts the frontend and one Render Python service hosts FastAPI/MCP, reusing Supabase. deployment/README.md records configuration; deployment/M94_ROLLOUT.md records the completed runtime-role rollout, approved password recovery and public cutover verification. Render commerce now uses twiggy_runtime, a non-owner NOBYPASSRLS login with narrowly scoped privileges. Every private SQL transaction binds the verified owner UUID with transaction-local set_config; commit/rollback clears it. Ten hosted identity/isolation checks and 25 public post-cutover checks passed, including the eight MCP tools and a cancelled/cleaned simulator order. Profile/Auth SDK behavior is unchanged. API_ORIGIN rejects insecure remote destinations before build. Separate exposed-secret rotation remains a launch gate.

M8 routes explicit conversational swaps into SwapControl and the existing commit_action transaction. The profile/cart locks resolve the source against current owned rows, compatible replacements stay in the same restaurant, and less-spicy delegation chooses a cheaper-or-equal unit price. Replace preserves quantity and quote rechecks the complete cart. Conversation revision and request replay persist atomically with the change. Host/origin allowlists preserve MCP rebinding protection for configured public deployments; API_HOST controls the Uvicorn bind interface.

## FastAPI migration through Stage 6.7

Stage 1 established the Express baseline. Stage 2 added a parallel FastAPI application in `apps/backend/app/main.py` on port 8000. Stage 6.7 makes FastAPI the local default and retains Express on 4000 for rollback and comparison. Both serve GET /health, GET and PUT /api/profile and POST /api/eval/token. Both also serve all nine commerce endpoints.

- **Stage 3 — authentication.** FastAPI's synchronous `CurrentUser` dependency in `app/auth.py` verifies bearer tokens remotely through Supabase Auth. It supplies the verified user ID and a request-scoped client carrying that token. The client factories in `app/supabase_client.py` disable session persistence and automatic refresh and close HTTP transports after use.
- **Stage 4 — profiles.** `app/routes/profile.py` reads and upserts through PostgREST under the user's RLS policies. GET returns JSON null when no row exists. PUT derives ownership from authentication and validates the full profile with Pydantic, including paired coordinates.
- **Stage 5 — evaluation tokens.** `app/routes/evaluation.py` shares validation with profile updates through `EvaluationProfile`. The admin client creates a fresh confirmed account, the public client signs in and the user-scoped client inserts the profile after identity verification. Only the access token is returned. On failure after account creation, cleanup is attempted because Auth and PostgREST are separate transactions.

FastAPI applies no-store caching to API responses and a 16 KiB POST/PUT/PATCH body limit. For POST /api/eval/token, explicit JSON null gets HTTP 400 with `{"code":"INVALID_REQUEST"}` to match Express's strict JSON parser. An empty body or invalid profile object gets HTTP 400 with `{"error":"Invalid evaluation profile"}`.

The browser uses Supabase directly for signup, confirmation, login, refresh and logout. Next.js proxies /api/profile to FastAPI unless API_ORIGIN overrides the destination. Commerce and evaluation clients use the API origin directly. The same-origin browser design requires no cross-origin API grants. Direct requests from a separate browser origin would require an explicit allowlist. See [startup and rollback](README.md#express-fallback).

### Stage 6.1 PostgreSQL access

FastAPI lifespan opens and closes one synchronous Psycopg pool per worker in a thread pool. With no DATABASE_URL the pool stays absent. With configuration it starts empty and grows to five connections, with a 5 s checkout timeout and 10 s maximum idle setting. Budget for five connections per worker alongside Express. Remote TLS uses verify-full. Automatic prepared statements are disabled for pooler compatibility.

Use `with transaction(request.app.state.db_pool) as conn` inside a synchronous service running in a worker thread. Bind values with `conn.execute(sql, params)` using %s placeholders. Dictionary rows preserve PostgreSQL types. Normal exit commits, exceptions roll back and checkout always ends. Driver errors map to a generic 503. Let business errors escape the transaction before handling them.

Direct SQL does not carry the Supabase bearer identity. Pass the verified CurrentUser ID explicitly, constrain reads, writes and locks by owner, and join child rows through owned parents. The deployed runtime role additionally uses a transaction-local owner setting; never persist identities, JWTs or role changes across pooled transactions. Profile and evaluation routes still use the Supabase SDK.

### Stage 6.7 security review

At Stage 6.7, hosted commerce used postgres with BYPASSRLS, CREATEDB and CREATEROLE; RLS was inactive for that role. M9.4 subsequently replaced the deployed connection with verified twiggy_runtime and owner policies across the ten current application tables. Profile API calls use user-scoped PostgREST with a verified bearer. Evaluation uses an administrative Auth client only for account creation and compensating deletion. Direct commerce scopes profile, cart, confirmation and order operations by verified identity. Cart and order item access uses those owned parents. Catalog rows are shared. The transaction pool stores no session identity.

A disposable PostgreSQL trial in `apps/backend/tests/test_runtime_role.py` tested a non-owner, NOBYPASSRLS runtime role via SET LOCAL ROLE. It used public schema USAGE, SELECT on the eight tables, INSERT on carts, cart_items, order_confirmations, orders and order_items, DELETE on cart_items, and UPDATE restricted to carts(version, active, spending_limit), cart_items(quantity), order_confirmations(consumed_at, high_value_ack_at) and orders(status). Row locks additionally needed UPDATE privilege on one column of profiles, restaurants and dishes. The trial used their key columns and policies with WITH CHECK (false) to prevent actual edits.

The trial used owner policies on private parents and parent visibility on child rows. It set a verified owner inside each test transaction via transaction-local set_config. Missing context exposed no rows. Adopting this design requires separate login and connection provisioning, reviewing inherited grants, applying policies and wiring the transaction-local identity before the first query. A custom setting is supplied by trusted application code and cannot defend against arbitrary SQL execution by the same role. Keep explicit owner predicates and parameter binding. No hosted role, grant or policy was changed. Do not switch the connection string alone.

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

## M3 · Authenticated MCP tools

`app/mcp_server.py` exposes the official SDK's FastMCP transport on the exact FastAPI path /mcp. FastAPI runs the existing bearer dependency before the SDK handles each request. A single stateless session manager runs per application lifespan. No user token is stored in the manager.

Eight typed tools use the same in-process HTTPX ASGI adapter. Only the current Authorization header is forwarded to fixed FastAPI endpoints. Each endpoint validates the bearer again and applies the existing profile, ownership and commerce checks. The MCP layer has no database access. The extra Auth round trip per API request is intentional. Pydantic validates tool arguments and selects structured response fields, excluding raw restaurant descriptions. Unknown fields, validation failures and backend errors become sanitized MCP tool failures. HTTP authentication errors stay at the transport boundary.

Search, menu and cart viewing are read-only. Adding units is cumulative. Preview can tighten a cap and creates a fresh confirmation. Tracking may persist simulator updates. Placement and cancellation are marked destructive and repeated successful operations cannot be applied twice. The add tool sends only the add action. The REST API retains the other cart mutations.

Placement validates the explicit confirmation flag before any acknowledgement. When the caller supplies the separately approved exact total, the adapter calls POST /api/orders/acknowledge with the same confirmation ID and requires a positive result. POST /api/orders enforces all approvals, revalidation and atomic placement. These are separate HTTP requests and transactions, so an acknowledgement can survive a later rejection. The tool never supplies a missing approval, retries a write or mints a confirmation on behalf of placement. Clients are responsible for obtaining genuine user consent.

## M4 · Genie conversation memory

POST /api/genie authenticates with the existing Supabase dependency. For each request, `app/agent.py` creates an official MCP ClientSession over an in-process HTTPX ASGI transport and a separate AsyncGroq client. The MCP destination is fixed and the user bearer is attached only to MCP traffic. The server rechecks identity on each MCP request and commerce endpoint. The authenticated profile reader supplies only city, diet, allergens and budget as untrusted JSON. The response carries validated MCP payloads separately from the generated reply.

Genie discovers tools at runtime, intersects their names with a four-tool allowlist, inlines local schema references and supplies Groq function definitions. The orchestrator checks every tool name in the batch before dispatch, executes calls sequentially and pairs structured results with their tool call IDs. It uses the tool role for untrusted JSON, excludes raw exception details, limits search results, redacts credentials and bounds result size. These controls restrict execution. They cannot guarantee a model's factual accuracy or immunity to injection.

A request permits four tool attempts and at most five model completions. The final call after exhausting the budget disables tool selection. Groq has a 15-second timeout and up to two application retries per completion for transient failures within the remaining deadline. Retry-After takes precedence over exponential backoff. SDK retries are disabled, MCP reads have a 10-second timeout, and the agent has a 45-second deadline. Tools run as the caller, including track_order's existing simulator catch-up. Conversation state lives in migration 003. Conversations reference auth.users and cascade on account deletion. Messages have a per-conversation position and cascade on conversation deletion. Anonymous access and client writes are revoked. Authenticated reads are scoped by RLS. The privileged API database role separately checks the verified owner on every operation.

Genie loads the current revision and history before inference, then checks the revision under a row lock and stores the user and assistant pair in one transaction. Holding the lock only at commit avoids occupying a pooled connection while waiting for Groq. Concurrent requests may both infer. Only one can commit against a given revision. A matching requestId can replay a committed response. For new threads, the ID is derived from the authenticated owner and requestId so retries still deduplicate.

Memory includes up to 16 recent rows within a shared 6,000-byte serialized history budget, compact entity references and a separately persisted explicit INR search ceiling. The latest explicit ceiling replaces it. Current profile and commerce checks apply to new tool calls. Historical assistant text and entities are untrusted. Stored tool results are snapshots. Replay and history can contain older prices or preferences.

## Remaining work

Before production, provision a restricted runtime role, validate it with hosted Auth and pooler access, rate-limit evaluation provisioning and monitor pool saturation. Additional live evaluations, remote MCP hosting, multi-turn ordering, frontend chat, agent evaluations and deployment remain pending. Future model inputs must exclude raw descriptions and credentials.

## Supabase PostgreSQL migration 001

The development database has migration 001 applied. The importer binds serialized source rows as text and casts to JSONB inside PostgreSQL. It upserts restaurants before dishes and verifies every imported row in the same transaction.

- restaurants(id text PK, name text, city text, cuisine text, description text, lat double precision, lng double precision, rating numeric, open_hours text, is_open boolean, price_band smallint 1–4). Index city and cuisine.
- dishes(id text PK, restaurant_id text FK restaurants, name text, veg_type text [veg, egg, nonveg], jain_friendly boolean, spice_level smallint 0–5, allergens text[], price integer INR, prep_minutes integer, rating numeric). Index restaurant_id. See [audit](data/README.md).
- profiles(user_id uuid PK referencing auth.users, address, city, diet, allergens text[], budget integer INR). Allow city-only evaluation profiles. Ask for missing destination before precise ETA.
- carts(id, user_id, restaurant_id, version), cart_items(cart_id, restaurant_id, dish_id, quantity) keyed by cart and dish. Validate positive quantities and a single restaurant per cart.
- order_confirmations(id, user_id, cart_id, restaurant_id, cart_version, total, created_at, expires_at, consumed_at, high_value_ack_at). Migration 002 adds the quote and profile revision.
- orders(id, user_id, restaurant_id, confirmation_id, address_snapshot, total, status, created_at), order_items(order_id, restaurant_id, dish_id, quantity, unit_price). Composite foreign keys enforce restaurant and confirmation ownership. A unique confirmation ID prevents reuse. Keep historical carts for referenced confirmations.

All eight tables have RLS. Anonymous access is revoked. Authenticated users can read catalog data and their own rows, including items through parent policies. Client writes are limited to inserting and updating their own profile. Derive ownership from verified identity. Keep privileged Supabase access confined to backend provisioning. Intents are eval fixtures only.

### Transactional Genie action controls

Chat retains the four discovered read tools. The authenticated action route accepts typed controls directly from the caller, including separate approval for placement or cancellation. Genie and the REST endpoints behind MCP share transaction-level commerce services. The action path avoids an MCP HTTP round trip so commerce changes, conversation messages and the stored replay response use the same transaction.

The transaction locks the owned conversation, checks for a replay, verifies expectedRevision and then takes the existing profile/cart or order locks. It validates and saves the authoritative outcome before commit. A persistence failure rolls back commerce. If the response is lost after commit, repeating the request ID and canonical payload returns the stored outcome. IDs are scoped to a conversation and the replay record is deleted with that conversation. No provider work runs on this path.

Preview and cancellation preparation record typed pending actions in the assistant response. Approval resolves the pending ID within the owned conversation and checks action type and expiry. Checkout revalidates the current profile, cart version and saved price snapshot under lock, and high-value acknowledgement and placement commit together. Cancellation rechecks the current lifecycle state.


### Natural-language routing

The chat route loads owned history and checks a bounded whole-message grammar against the current request. A validated proposal with a requestId can go straight to the existing atomic action dispatcher only on this deterministic path. The dispatcher rechecks revision, ownership, current commerce rules and the durable replay record. The natural-language path restricts its action types to cart addition, preview and cancellation preparation.

For less certain requests, Groq can return one typed proposal through a local response function. This function is separate from the four read-only MCP tools and cannot run commerce. The agent checks that a proposed dish or order ID came from the current request or validated tool data. The frontend must render the proposed target, quantity and limit for approval. Historical search price ceilings remain discovery preferences. Explicit cart limits stay in the cart and apply through the commerce backend.


### Web workspace foundation

The Next.js shell uses semantic theme variables with Tailwind layout utilities. A small document-head script applies local appearance preferences before rendering. Native modal dialogs handle conversation history and mobile drawers.

The Supabase browser singleton manages session restoration and sign-out. Private reads use the current bearer through same-origin Next.js rewrites to FastAPI. The typed client can refresh a rejected token once, checks identity before replay and avoids retries for network failures. The workspace remounts private UI on account changes and aborts pending reads. The profile editor is gated on browser session restoration, while FastAPI remains the authorization boundary. The integration uses the same typed client for reads and authenticated submissions.


### Functional frontend integration

The composer submits POST /api/genie through lib/api.ts. The workspace remembers only the selected conversation ID per account and reloads owned messages by position. The use-genie hook serializes browser writes, aborts obsolete reads and keeps the same request ID for an uncertain chat or control retry. A network failure is not proof that the server aborted. A user who reloads should check persisted history and the cart before retrying an interrupted operation.

The Genie endpoint returns one JSON document. MCP Streamable HTTP is internal to the tool path. The UI uses progress and an abortable request rather than adding a streaming bridge or simulating tokens. A failed read after a known successful write can be refreshed separately.

Result components render structured dishes, ETA, cart and order fields. Menu and tracking requests use direct authenticated reads. Catalog Add uses a bounded Genie cart command with replay protection. Quantity and removal use PATCH /api/cart with absolute quantities and reload backend totals. The cart refreshes after both routes. An application-level operation lock keeps local edits from overlapping. The existing backend transactions remain responsible for isolation across devices and clients.

Checkout and cancellation use the pending action from the latest saved turn. The confirmation dialog binds the saved amount and collects the separate required consents. Action requests include the saved conversation revision and a fresh request ID. FastAPI revalidates the pending action and records the result atomically with the commerce change. Stale or expired previews are displayed as recoverable errors and are never automatically approved.

### M6 measurement

The evals runner starts a disposable PostgreSQL cluster and reuses the loopback Uvicorn test fixture. Each original intent receives a fresh evaluation bearer and conversation. The live path calls Groq without a provider fixture. Scoped traces capture model usage and MCP calls without adding a production telemetry endpoint. The official MCP client independently verifies discovery and cart access, and owner-scoped database reads check persisted outcomes. Fixture and live reports use distinct mode labels.


### M7 hybrid ordering and provider resilience

The agent has a read-only MCP loop. The route recognizes bounded whole-message ordering and quantity commands. An exact dish order can add and preview atomically using the existing revision and request-ID checks. A broader ordering request can produce an add-and-preview proposal only for a dish grounded in fresh results. The user reviews it before the action endpoint can write. Both paths use the existing cart, quote and confirmation code. The frontend shows the combined action separately from final placement. Neither route places or cancels an order without explicit approval.

A bare contextual quantity change needs a single verified candidate in conversation history and a matching sole item in the owned active cart under lock. An ambiguous reference asks for clarification. Recognized turn-specific price, diet, allergen, spice and ETA constraints narrow structured discovery results. Extra food or delivery qualifiers can prevent model-originated write proposals. Saved profile restrictions and explicit cart caps remain the checkout authority. Ad hoc restrictions do not persist as a new checkout policy.

The MCP loop caches identical reads within a turn. Structured results survive a provider failure or truncated final completion if a read succeeded earlier. Safety-sensitive catalog answers use verified records, and unsupported textual alternatives are withheld. Two transient retries are shared across the turn. Retry-After is honored within the deadline, with jitter on fallback delays. Permanent provider HTTP 400 is classified separately and is not retried. No provider retry can run a commerce mutation.


### M7.5 deterministic affordability

After inference, Genie routes catalog results through recommendations.ground in a short synchronous transaction. It locks the authenticated profile and active cart, resolves effective chat safety, and reuses cart.quote with hypothetical dish rows loaded from PostgreSQL. This performs no cart, confirmation or order writes. Prices and totals are fresh at that transaction; checkout revalidates them later. Existing carts require an explicit edit before quoting recommendations. Up to 20 distinct returned dish IDs receive independent serving quotes. Current commerce fees are zero. Typed affordability results expose subtotal, fees, payable total, hard-limit compliance and saved-budget preference compliance. Catalog prose is rendered deterministically, replacing model arithmetic. Unknown quantities receive a clarification. The separate evals/affordability_diagnostic.py supplies conservative review flags without changing the M6 scorer.

### M7.3 shared-cart constraints and delegation

Migration 004 stores explicitly declared food exclusions and diets on their originating conversations. The cart is account-wide, so the effective scope is the union of exclusions across the owner's chats and saved profile, and the strictest applicable diet. The same PostgreSQL resolver feeds FastAPI discovery and quote validation and Express commerce. MCP calls those existing FastAPI services. Temporary delivery, spice and search preferences remain distinct from durable food safety.

A declaration or explicit removal locks the owned conversation and then the profile. A changed declaration advances the profile revision without modifying profile preferences. Preview snapshots already bind that revision. Under the same profile lock, acknowledgement and placement recheck revision, cart version, current constraints and the authoritative quote. Existing unsafe carts cannot be previewed, and clearing the cart does not silently drop the constraints. Concurrent checkout and restriction changes serialize by profile lock. A checkout that commits first cannot be undone by a later declaration.

The exact command clear this chat's food restrictions, with a request ID in that chat, explicitly removes only that chat's restrictions. Other chats and saved preferences remain in force. Deleting a chat with restrictions requires clearing them first. This prevents a new chat, deleted transcript, cart reuse, or API transport from implicitly weakening safety. Recognition is deliberately bounded. Unsupported explicit allergies put a hold on shopping. Legacy chat history is not backfilled.

Bounded delegated commands can choose one available item from validated catalog results. Genie ranks by estimated delivery, price and stable dish ID. The guarded transaction requires an empty cart, computes the actual quote, applies the spending cap and rechecks the delivery ceiling before committing the add and preview together. The pending confirmation and conversation turn remain in that transaction. Explicit or implicit writes outside this bounded delegation stay under the existing action rules. An unavailable exact dish or venue yields a limitation and any verified alternatives, without substituting or creating a preview.
