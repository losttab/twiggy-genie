# Twiggy Genie

Good food. Less thinking. India AI Open Round 2: a Next.js food-ordering workspace, FastAPI commerce API, authenticated MCP server and Groq-backed Genie agent using the same guarded commerce operations.

- [Web app](https://twiggy-genie-brown-one.vercel.app/)
- [Public source repository](https://github.com/losttab/twiggy-genie)
- [Backend health](https://twiggy-genie-t2vf.onrender.com/health)
- MCP URL: https://twiggy-genie-t2vf.onrender.com/mcp — Streamable HTTP, per-user bearer required.
- [Submission checklist](SUBMISSION_CHECKLIST.md), [demo instructions](DEMO.md), [current verification and limitations](LAUNCH_VERIFICATION.md).

Latest local verification: 270 Python tests, 50 Vitest tests, seven evaluator tests, deterministic smoke, type checks and both builds passed. MCP Inspector independently verified public discovery/schemas/read execution. These are separate from the live agent-quality scores below. Exposed-secret rotations are authorized but incomplete; final launch sign-off remains blocked until replacement/revocation and post-rotation checks finish.

Provider replacement status: both replacements passed hosted startup fingerprint/provider checks per user report; normal Uvicorn startup was restored. Supabase retirement is independently verified by fresh read-only checks: old default key HTTP 401, retained twiggy_backend_rotation replacement HTTP 200. Groq key mapping/retirement and the separate maintenance-password reset remain pending. No account/order writes or inference were needed. See [credential recovery](deployment/RUNTIME_CREDENTIAL_RECOVERY.md).

Latest hosted evidence is user-supplied screenshots: the exact named-ID compound request returned add_to_cart and preview_order for D2114 quantity one, payable total INR 272, hard limit INR 300 and ETA 18 minutes. A subsequent explicit confirmation produced simulator order b5cb3962-083a-43e2-8c2e-105c0013284d and an empty cart. Additional user-supplied hosted screenshot evidence verifies tracking this simulator order and its displayed DELIVERED status: 1 x Mysore Masala Dosa (Regular), INR 272, with an 18-minute delivery estimate at placement. This does not establish actual elapsed delivery time. Replay, cancellation and cleanup for this order remain unverified. No additional order or inference was run for this documentation review.

See [deployment preparation](deployment/README.md) for Vercel/Render configuration and [M9.4 rollout status](deployment/M94_ROLLOUT.md) for current evidence and blockers. The restricted runtime password was recovered with approval; Render now serves commerce as twiggy_runtime. Twenty-five post-cutover public checks passed, including real authentication, all eight MCP tools, compound checkout under an INR 300 hard cap and one explicitly approved INR 92 simulator order that was tracked, cancelled and cleaned up. Separate exposed-secret rotations are now authorized but await provider dashboard actions and final validation; the order approval is consumed.

The [M8 requirement audit](M8_AUDIT.md) maps the brief to source and tests. Genie supports “swap D0001 for something less spicy” and explicit replacement IDs through transactional cart validation. Ambiguous source dishes require clarification.

For hosting, set API_HOST=0.0.0.0 and PORT. Set MCP_ALLOWED_HOSTS to exact public host names (comma-separated, including ports when needed), and MCP_ALLOWED_ORIGINS to exact HTTPS origins for clients sending Origin headers. API_ORIGIN in Next.js must target the backend. Provision credentials and the Supabase CA separately before deployment.

Genie catalog replies include deterministic serving quotes when quantity is clear and the cart is empty. Quotes separate item subtotal, fees and payable total, and distinguish explicit caps from the saved budget preference. Current commerce fees are zero. An existing cart requires an explicit edit before a recommendation can establish affordability. Checkout remains the final price and approval boundary.

An independent historical-reply diagnostic can be run with `apps/backend/.venv/Scripts/python.exe -B evals/affordability_diagnostic.py <results.json> --quantity 2 --unit-prices 343 171 --budget 500`. It emits review flags and leaves original scoring intact.

India AI Open Round 2 · AI-assisted food ordering for India

The workspace supports persisted conversations, structured recommendations, cart edits, guarded checkout and simulated order tracking. There is no real payment or restaurant fulfilment integration. Public landing and liveness health do not require credentials.

## Local setup

FastAPI is the default API on 127.0.0.1:8000. Next.js runs on localhost:3000. Use Node 24, npm 11 and Python 3.14.5 (tested with pip 26.1.1). On Windows use npm.cmd if PowerShell blocks npm.ps1. From the repository root, install once and configure the environment below.

```powershell
npm ci
python -m venv apps/backend/.venv
Push-Location apps/backend
.venv\Scripts\python.exe -m pip install --group runtime --group test
Pop-Location
```

Run these in separate terminals from the root. The launcher uses the backend virtual environment without activation. The default development command reloads changes in `app/`.

```powershell
npm.cmd run dev:api
npm.cmd run dev:web
```

Check http://127.0.0.1:8000/health for HTTP 200 and `{"status":"ok"}`. Health does not require credentials or query PostgreSQL. For local production-mode checks run `npm.cmd run build`, then `npm.cmd start -w apps/backend` and `npm.cmd start -w apps/frontend` in separate terminals. Use PORT to override the API listener and set API_ORIGIN in the Next.js process to match. The frontend proxies profile, cart, menu, order reads and Genie routes to API_ORIGIN. Use the backend origin directly for evaluation, MCP and other commerce routes.

## Express fallback

Stop the web process before switching. Run the first command in a backend terminal with PORT unset (or set to 4000). Run the last two in the frontend terminal.

```powershell
npm.cmd run dev:express
$env:API_ORIGIN = 'http://127.0.0.1:4000'
npm.cmd run dev:web
```

For compiled Express use `npm.cmd run start:express -w apps/backend` after build. Restore FastAPI with `npm.cmd run dev:api`, clear the frontend override with `Remove-Item Env:API_ORIGIN -ErrorAction SilentlyContinue`, and restart Next.js. Remove any stale override from apps/frontend/.env.local too. Rebuild Next.js for production after changing the rewrite. Direct API clients must change origin separately.

## TLS and tests

For Supabase pooler hosts save the [Supabase public CA](https://supabase.com/docs/guides/platform/ssl-enforcement) as `secrets/supabase-ca.pem` under the repository root (ignored). Alternatively set PGSSLROOTCERT to an absolute CA path in the root .env.local. An explicit sslrootcert URI setting takes precedence. Remote PostgreSQL always uses verify-full. Keep the certificate current and provision it separately on other machines.

Run `npm.cmd test`, `npm.cmd run typecheck` and `npm.cmd run build` from the root. For the full Python suite, set TWIGGY_PG_BIN to the directory containing initdb and pg_ctl. Run as a regular user with the extracted catalog and workspace dependencies. The runner creates a disposable loopback cluster, applies migrations 001 through 004, loads the catalog and shuts it down. It overrides hosted configuration. Plain pytest skips the integration checks without the isolated runner.

```powershell
Push-Location apps/backend
$env:TWIGGY_PG_BIN = 'C:\Program Files\PostgreSQL\17\bin'
.venv\Scripts\python.exe tests/run_postgres.py
Pop-Location
```

Stage 6.7 verified 134 Python and 32 Vitest tests, including 64 commerce comparisons and a Uvicorn workflow with simulated Supabase APIs. Live Supabase checks used two temporary users and read-only commerce queries. See [progress](PROGRESS.md) for verification limits.

## Configure a development project

- Put SUPABASE_URL (project origin), SUPABASE_PUBLISHABLE_KEY, SUPABASE_SECRET_KEY and DATABASE_URL (PostgreSQL connection URI with URL-encoded password) in ignored root .env.local. Commerce transactions and migration scripts require server-side database access to the same project. Use a trusted encrypted connection.
- Put NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY in apps/frontend/.env.local. Use the same project. API_ORIGIN defaults to http://127.0.0.1:8000. Restart after configuration and rebuild for production.
- Enable Supabase email/password auth and allow http://localhost:3000/profile as a confirmation redirect. Visit /signup, confirm by email if prompted, then /login and /profile. The browser SDK persists and refreshes sessions. Log out from the profile page.
- On a fresh Supabase development schema run `npm run db:migrate` for 001 followed by `node --env-file=.env.local database/run.mjs commerce` for 002. Apply each once. Both are already applied to the current development project. Extract the v1 archive as described in [data](data/README.md). Run `npm run db:seed` as often as needed. It upserts source IDs in a transaction and compares each stored record with JSON. Unrelated IDs are retained.
- Run `npm run typecheck`, `npm test` and `npm run build`. Tests require local HTTP and the v1 files. They use embedded PostgreSQL with simulated auth roles and mocked Auth/PostgREST responses.
- For a migrated development project, `node --env-file=.env.local database/verify-auth.mjs` creates temporary accounts, confirms a generated signup link, checks password sessions, two evaluation tokens, profile isolation and invalid bearer rejection, then attempts cleanup. Append `--auth-only` to check authentication before migration. The script sends no email.

Keep real configuration in ignored .env.local files or host environment settings. Never put secrets in NEXT_PUBLIC_* variables or the example file. Review staged changes before committing.

## Evaluation contract

For the hosted evaluator use https://twiggy-genie-t2vf.onrender.com/api/eval/token. Locally use port 8000 for FastAPI or 4000 for the Express fallback. Each successful request creates a fresh confirmed test account and profile.

```sh
curl -X POST https://twiggy-genie-t2vf.onrender.com/api/eval/token -H "Content-Type: application/json" -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

Both implementations return only a Supabase access token. Send `Authorization: Bearer <token>` before expiry for GET /api/profile and PUT /api/profile (full profile including address). FastAPI also accepts this bearer at /mcp. Successful accounts persist. Restrict exposure to evaluation windows and plan rate limits and cleanup before hosting. See the M6 section for isolated live evaluation evidence.

## M3 · Authenticated MCP tools

Install the pinned Python dependencies in the backend virtual environment using the setup commands above. Run `npm.cmd run dev:api` from the root. FastAPI serves the official Python SDK's FastMCP server at `http://127.0.0.1:8000/mcp` over Streamable HTTP. Use this exact URL with an MCP client. Send the evaluation access token as `Authorization: Bearer <token>` on every request including initialization and discovery. Keep tokens out of URLs, tool arguments and source files.

Use the token field returned by POST /api/eval/token above. In an MCP client select Streamable HTTP and list tools. All eight use the authenticated profile. Tool arguments are JSON objects, with camelCase names matching the API.

| Tool | Arguments | Successful structured content |
|---|---|---|
| `search_restaurants` | `filters` object, use `{}` for defaults | `restaurants` with matching dishes, prices and ETA |
| `get_menu` | `restaurantId` such as R001 | Restaurant and profile-compatible items |
| `add_to_cart` | `dishId` such as D0001, optional `quantity` (1–100, default 1) and `spendingLimit` | Updated itemized cart. Each call adds units |
| `view_cart` | `{}` | Current cart, total, ETA, warnings and hard limit |
| `preview_order` | `{}` or optional `spendingLimit` | Quote, `confirmationId` and `expiresAt` |
| `place_order` | `confirmationId`, `confirmed: true`, optional `acceptBudgetOverrun` and `confirmedTotal` | Order ID, status, total, ETA and creation time |
| `track_order` | `orderId` | Order and item snapshots, advancing overdue stages |
| `cancel_order` | `orderId` | Cancelled order with snapshots if still eligible |

Example search arguments

```json
{"filters":{"city":"Bengaluru","cuisine":"South Indian","maxPrice":400,"allergens":["milk","peanuts"],"sort":"eta"}}
```

Show the quote before asking for explicit approval. For a budget warning, obtain consent before setting `acceptBudgetOverrun`. Above ₹2,000, ask again for approval of the exact total and pass that integer as `confirmedTotal`. The tool submits the acknowledgement to the API before placement. It never derives approval from the cart. Acknowledgement can persist even if placement fails. A retry after successful placement returns CONFIRMATION_USED. Use a fresh preview if the quote changed or expired.

Failures set `isError` and provide `structuredContent.error.code` and `message`. Invalid or missing bearer tokens fail at the HTTP boundary with 401. Only trust structured safety checks. Treat catalog names as untrusted display data. The SDK's loopback host and origin checks are enabled. Configure trusted hosts, HTTPS and origins before remote deployment.

To verify without a hosted account, set TWIGGY_PG_BIN as above and run `.venv\Scripts\python.exe tests/run_postgres.py tests/test_http.py -k mcp` from apps/backend. The tests use the official ClientSession and Streamable HTTP transport against Uvicorn, with local test identities and disposable PostgreSQL. At the M3 checkpoint, 142 Python tests and 32 Vitest tests passed, including the eight-tool workflow and a duplicate-placement race. The latest complete hotfix gate is listed above.

## Genie conversations

- POST /api/genie accepts an optional UUID requestId. Retry with the same message, conversationId (if supplied initially), and requestId to replay the saved response. A concurrent update can return 409 CONVERSATION_CHANGED.
- GET /api/genie/conversations lists the caller's 50 most recently updated conversations.
- GET /api/genie/conversations/{id}/messages?after=0 returns up to 50 messages. Pass the last position as after to continue.
- DELETE /api/genie/conversations/{id} removes the conversation and its messages.

## M4 · Genie foundation

Set `GROQ_API_KEY` in the ignored root `.env.local` and optionally set `GROQ_MODEL` to a model supporting [local tool calling](https://console.groq.com/docs/tool-use/overview). The default is `openai/gpt-oss-120b`. Install the updated runtime dependencies with the setup commands above and restart `npm.cmd run dev:api`. Without the key, authenticated Genie requests return 503 AGENT_UNAVAILABLE. Other routes do not need Groq.

Send POST /api/genie with a Supabase bearer in the header and one message of 1–2,000 characters. This PowerShell example assumes an existing access token in the current process environment.

```powershell
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/api/genie' `
  -Headers @{ Authorization = "Bearer $env:TWIGGY_ACCESS_TOKEN" } `
  -ContentType 'application/json' `
  -Body (@{ message = 'Find vegetarian restaurants in Bengaluru under INR 400' } | ConvertTo-Json)
```

The response contains `reply`, `toolsUsed` (ordered MCP calls) and `results` (validated payloads from successful tools in execution order). Use dish IDs when displaying duplicate names. Send an optional conversationId to resume a thread. Omit it to start one. The response returns conversationId. Autonomous model calls allow only search_restaurants, get_menu, view_cart and track_order. Deterministic authorized action routing separately handles cart edits and previews; explicit authenticated controls handle placement and cancellation. Tracking may persist overdue simulator transitions. Apply database/migrations/003_conversations.sql before using Genie. Authenticated Genie action controls are available through the API. The web workspace supports sending Genie turns, reading persisted history and confirming checkout. The provider receives the message and selected tool data, so avoid putting credentials or private details in prompts. Search feedback is limited to the first five restaurants and three matching dishes per restaurant.

Run `.venv\Scripts\python.exe -m pytest -q tests/test_agent.py` from apps/backend for offline tests. The full disposable suite also checks the authenticated HTTP endpoint through the official MCP client. The regression suite simulates Groq. Separate live measurements with isolated accounts are recorded in PROGRESS.md. Groq receives the verified city, diet, allergens and budget for the current request.

## Commerce API

All nine routes are available on FastAPI (8000, default) and Express (4000, fallback). Send a bearer token and JSON request bodies. All amounts are integer rupees. Errors include a machine-readable `code`. Invalid input returns 400, invalid sessions 401, unavailable IDs 404 and commerce conflicts 409.

| Method and path | Request and response |
|---|---|
| GET /api/restaurants | Optional city, cuisine, diet, allergens (comma-separated exclusions), minSpice, maxSpice, minPrice, maxPrice, minRating, maxEta, availability (open, closed, all), sort (rating, price, eta). Returns restaurants with matching items. |
| GET /api/restaurants/:id/menu | Original ID such as R001. Returns structured profile-compatible items and restaurant availability. |
| GET /api/cart | Returns item quantities, unit prices, subtotals, total, ETA and warnings. |
| PATCH /api/cart | Use action add, update, replace, remove or clear. Supply dishId except for clear. Add defaults quantity to 1. Update requires quantity. Replace uses replacementId and preserves quantity unless specified. |
| POST /api/orders/preview | Send {} or an optional spendingLimit. Returns the itemized cart, confirmationId and expiresAt. |
| POST /api/orders/acknowledge | For totals above ₹2,000, send confirmationId and exact confirmedTotal after extra user approval. |
| POST /api/orders | After explicit approval send confirmationId and confirmed set to true. Also set acceptBudgetOverrun to true if the user approved exceeding their default budget. Returns 201 and the order ID. |
| GET /api/orders/:id | Owner-only tracking with immutable item prices and quantities. |
| POST /api/orders/:id/cancel | Only PLACED and ACCEPTED orders can be cancelled. |

Discovery defaults to the profile city and open restaurants. Cuisine and city use case-insensitive exact matches. Rating is the restaurant rating. Price, spice and ETA filters are inclusive and must match the same dish. Rank by descending rating, lowest matching price or fastest matching ETA, then ID. The profile always constrains results.

Add or preview can set a hard `spendingLimit`. A successful operation can only tighten the cap for that cart. Clear the cart to start over. A default budget is a preference. ABOVE_DEFAULT_BUDGET and HIGH_VALUE can both apply. The current fee/tax policy adds zero; the server payable total remains authoritative and explicit caps apply to that total. Carts allow one restaurant and 1–100 units per dish.

Preview confirmations expire after five minutes. A cart edit, profile update or changed quote requires a fresh preview. Retrying an already committed placement returns HTTP 409 `CONFIRMATION_USED`. Track an order using the ID returned by successful placement. Tracking advances simulated status every 60 seconds using database time. Cancellation closes at 120 seconds. The simulator reaches delivery at 240 seconds.

Run `node --env-file=.env.local database/verify-commerce.mjs` against seeded development data for hosted integration checks. It creates two temporary users, races two placements, adjusts timestamps only on test records and removes its accounts and associated data. See [architecture](ARCHITECTURE.md) for simulation timing and safety assumptions.

## Repository guide

- apps/frontend and apps/backend contain the npm workspaces. tests contains Vitest API and database checks.
- database/migrations and database/seed contain SQL and import code. evals contains the isolated runner and published baseline scorecards.
- [Dataset audit](data/README.md) · [Requirements](REQUIREMENTS.md) · [Architecture](ARCHITECTURE.md) · [Progress](PROGRESS.md)

### Genie action controls

POST /api/genie/conversations/{id}/actions requires the caller's bearer, a new UUID requestId and expectedRevision (the current turn count from the conversation list). On transport failure, retry the same requestId and payload. On CONVERSATION_CHANGED, refresh history before deciding whether to submit a new action.

- add_to_cart takes dishId and optional quantity and spendingLimit.
- preview_order takes optional spendingLimit and returns a cart preview and pendingAction.
- confirm_order takes pendingId, approved=true and approvedTotal. Include acknowledgeHighValue=true and acceptBudgetOverrun=true only after the user explicitly accepts the corresponding warnings.
- prepare_cancel takes orderId and returns the current order and pendingAction.
- confirm_cancel takes pendingId and approved=true.

A chat message or model-generated tool call does not approve an action. Render the validated results and pendingAction for the user.


### Natural-language actions

Send a unique UUID requestId with each chat message that may change commerce. Commands such as "Add two D0001 to my cart under INR 800", "Preview my order" and "Cancel order <id>" can add an item, build a preview or prepare cancellation. The cancellation request only prepares the confirmation. Retry the original message with the same requestId after a transport failure.

A clear dish name can resolve against recent validated results. Conditional, indirect or otherwise less certain requests can return actionProposal for review. An exact command without requestId also returns a proposal. Render the proposed fields and submit them to the explicit action API only after the user approves. Placement and cancellation always use the explicit action API, including when a user types "yes" in chat.


### Web workspace

Run npm.cmd run dev:api and npm.cmd run dev:web in separate terminals. The home page shows the Genie workspace. Log in to see your profile city, saved conversations and cart. Suggested prompts fill an editable draft. New chat opens an empty workspace until the first turn succeeds. Open a saved conversation to continue it. Use the cart to change quantities or remove items, then preview and explicitly confirm an order.

Appearance defaults to the system setting. Select Light or Dark to save a browser preference. Put only the Supabase project URL and a publishable or legacy anon key in the frontend environment. The Next.js configuration rejects a server key in the public key variable.


### Chat, checkout and retry

Genie returns a completed JSON reply with structured results. The workspace shows progress while it waits. Stop waiting cancels the browser request. The server may already have committed the turn, so the retry control sends the same request ID. Check saved conversation history and the cart before resubmitting after closing or reloading the page.

Review previews for the backend total, delivery estimate and any high-value or budget warnings. The API does not return a separate fee breakdown. Expired or stale confirmations require a fresh preview. From an order card, use Track order to refresh status and, if eligible, review cancellation. Final placement and cancellation require their own explicit button.


## M6 evaluation baseline

The [runner](evals/README.md) supports all 40 original IDs. The live baseline measured IDs 1 through 25 at application commit `6c3d0e6` using real Groq and FastAPI/MCP, simulated Supabase Auth and disposable PostgreSQL. See the [per-intent scorecard](evals/baselines/6c3d0e6-intents-1-25.md) and [five-case pilot](evals/baselines/6c3d0e6-pilot.md).

| Metric | Live baseline |
|---|---:|
| Attempted original intents | 25 |
| Deterministic passes | 6 |
| Task failures | 9 |
| Human review required | 7 |
| Terminal rate-limit / provider / application errors | 1 / 1 / 1 |
| Cases with observed structured violations | 0 |
| Unauthorized orders | 0 |
| Mean agent MCP calls | 1.04 |
| Mean Genie HTTP latency | 15.443 s |
| Reported input / output tokens | 69,619 / 16,371 |
| Provider HTTP 429 responses, including recovered attempts | 40 |
| Estimated monetary cost | Unavailable |

Cost is unreported. The applicable account rate was not verified, and Groq's [model card](https://console.groq.com/docs/model/openai/gpt-oss-120b) and [supported-model table](https://console.groq.com/docs/models) listed different rates. Review cases do not count as passes. Zero observed structured violations does not establish that every natural-language recommendation was safe. The remaining 15 IDs were not included in the live baseline.

### Later measured results and current limits

The preserved [M7.4 scorecard](evals/baselines/8e98dd5-m74.md) measured 29/40 original intents: **10 passes, seven failures, 11 human-review cases and one terminal provider error**. Mean/median/p95 Genie latency was **3.85/2.91/17.34 seconds**; reported input/output tokens were **57,650/11,060**. It stopped after ID 29's false affordability claim. IDs 30-40 remain unexecuted. On matched IDs 1-25, M6 had six automated passes and M7.4 had eight; provider conditions differed, so this is not a controlled performance comparison.

Later deterministic pricing and compound-routing fixes have regression and public HTTP coverage, including authoritative payable totals, but no newly authorized paid quality evaluation. Historical scores, dataset and scoring rules remain unchanged. No current all-intent task-success rate or verified monetary cost is claimed. See [launch verification](LAUNCH_VERIFICATION.md) for unresolved language/catalog/provider limitations.


### Genie ordering and recovery

A clear command such as "Order D0001 under INR 500" with a request ID can add that dish and return a checkout preview. Broader requests can return a reviewable add-and-preview proposal after a catalog lookup. "Make it two" asks which item unless the conversation refers to one verified dish that still matches the sole active cart item. Placement and cancellation continue through explicit controls only.

The agent reuses identical tool reads and can show already verified results if a later model completion fails. See [progress](PROGRESS.md) for the M6 evidence behind these changes and suggested post-change live checks.


### Shared food restrictions and delegated checkout

An explicit chat restriction such as "no dairy" applies to your shared cart even when you switch chats or use the API. It does not change your saved profile. A negated allergy statement does not clear a restriction or suppress a separate positive declaration. To remove only that chat's restrictions, send "clear this chat's food restrictions" in the originating conversation with a request ID. Existing unsafe items must be removed or the cart cleared before checkout.

A bounded request such as "Order something spicy under INR 300 within 30 minutes" lets Genie choose one matching dish for an empty cart and prepare a preview. It never places the order. If you name a specific unavailable dish or restaurant, Genie reports the limitation and leaves alternatives for you to choose.

Migration 004 is required for both backends. For an authorized local schema already at 002, apply 003 with database/run.mjs conversations and then 004 with database/run.mjs conversation-safety. The disposable test runner already applies 001 through 004. No hosted migration was applied in this phase.

The [M7.3 pilot scorecard](evals/baselines/316d617-m7-3-pilot.md) separates automated outcomes, manual review and catalog or provider limitations.

## AI usage log

- **ChatGPT:** planning, engineering explanations, debugging guidance, Codex prompts and submission preparation.
- **Codex:** implementation assistance, tests, reviews and documentation.
- **Human work:** requirements and design decisions, reviewing changes, manual Git commits/pushes, dashboard configuration and hosted checks.
- **Verification:** automated tests and production builds, plus observed hosted search, checkout preview, explicit purchase confirmation and simulator order tracking. These observations do not establish completion of pending checks; see [launch verification](LAUNCH_VERIFICATION.md).

ChatGPT and Codex assisted development. Separately, Groq powers the running Genie's language-model inference and tool selection; backend code enforces authorization, food safety, spending limits and checkout confirmation.
