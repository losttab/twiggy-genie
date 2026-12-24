# Twiggy Genie

India AI Open Round 2 · AI-assisted food ordering for India

Phase 3 includes authenticated discovery, carts, guarded checkout and simulated order tracking. The landing page and health endpoint run without credentials.

## Local setup

Use Node 24 and npm 11 from the repository root. On Windows use npm.cmd if PowerShell blocks npm.ps1.

```sh
npm ci
npm test
npm run build
npm run dev:web
```

Run `npm run dev:api` in another terminal. Visit http://localhost:3000 and http://localhost:4000/health (expected `{"status":"ok"}`). After building, use `npm start -w apps/frontend` and `npm start -w apps/backend` for production mode.

## FastAPI foundation

Express continues to serve the application on port 4000. FastAPI runs separately on port 8000 with public GET /health, POST /api/eval/token and authenticated GET and PUT /api/profile. Profile requests use the existing root .env.local Supabase URL and publishable key with the caller's bearer token. Evaluation provisioning also requires SUPABASE_SECRET_KEY for account creation and failure cleanup. Health checks need no credentials. For a temporary frontend check, set API_ORIGIN to http://127.0.0.1:8000 only in the Next.js process environment. The default remains Express.

From the repository root in PowerShell, set up the isolated environment once with Python 3.14.5 and pip 26.1.1 (tested versions).

```powershell
Set-Location apps/backend
python -m venv .venv
.venv\Scripts\python.exe -m pip install --group runtime --group test
```

From `apps/backend`, run the tests and start the server in separate commands.

Stage 6.1 uses the root DATABASE_URL for a lazy PostgreSQL pool. For Supabase, set PGSSLROOTCERT to the absolute path of the public CA downloaded from [Supabase SSL settings](https://supabase.com/docs/guides/platform/ssl-enforcement) if the system trust store lacks it. Keep hostname verification enabled. Health does not check connectivity.

For the complete suite, point TWIGGY_PG_BIN at a local PostgreSQL binary directory with initdb and pg_ctl. Run as a regular user with the extracted catalog, Node 24 and workspace dependencies available. The runner creates a temporary loopback cluster, applies the two existing migrations, loads the catalog, runs pytest and stops the cluster. It ignores the hosted DATABASE_URL. HTTP comparisons use simulated identities and real Express and FastAPI handlers.

```powershell
$env:TWIGGY_PG_BIN = 'C:\Program Files\PostgreSQL\17\bin'
.venv\Scripts\python.exe tests/run_postgres.py
```

Plain pytest skips commerce integration checks. Standalone pool tests also skip unless TEST_DATABASE_URL points to disposable PostgreSQL on 127.0.0.1.

```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Visit http://127.0.0.1:8000/health for HTTP 200 and `{"status":"ok"}`. Run `npm run dev:api` from the repository root in a separate terminal for Express. The existing `npm test` suite uses temporary in-memory PGlite databases and requires the local v1 dataset.

## Configure a development project

- Put SUPABASE_URL (project origin), SUPABASE_PUBLISHABLE_KEY, SUPABASE_SECRET_KEY and DATABASE_URL (PostgreSQL connection URI with URL-encoded password) in ignored root .env.local. Express commerce transactions and migration scripts require server-side database access to the same project. Use a trusted encrypted connection.
- Put NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY in apps/frontend/.env.local. Use the same project. API_ORIGIN defaults to http://127.0.0.1:4000. Restart after configuration and rebuild for production.
- Enable Supabase email/password auth and allow http://localhost:3000/profile as a confirmation redirect. Visit /signup, confirm by email if prompted, then /login and /profile. The browser SDK persists and refreshes sessions. Log out from the profile page.
- On a fresh Supabase development schema run `npm run db:migrate` for 001 followed by `node --env-file=.env.local database/run.mjs commerce` for 002. Apply each once. Both are already applied to the current development project. Extract the v1 archive as described in [data](data/README.md). Run `npm run db:seed` as often as needed. It upserts source IDs in a transaction and compares each stored record with JSON. Unrelated IDs are retained.
- Run `npm run typecheck`, `npm test` and `npm run build`. Tests require local HTTP and the v1 files. They use embedded PostgreSQL with simulated auth roles and mocked Auth/PostgREST responses.
- For a migrated development project, `node --env-file=.env.local database/verify-auth.mjs` creates temporary accounts, confirms a generated signup link, checks password sessions, two evaluation tokens, profile isolation and invalid bearer rejection, then attempts cleanup. Append `--auth-only` to check authentication before migration. The script sends no email.

Keep real configuration in ignored .env.local files or host environment settings. Never put secrets in NEXT_PUBLIC_* variables or the example file. Review staged changes before committing.

## Evaluation contract

Use port 4000 for Express or 8000 for FastAPI. Each successful request creates a fresh confirmed test account and profile.

```sh
curl -X POST http://localhost:4000/api/eval/token -H "Content-Type: application/json" -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

Both implementations return only a Supabase access token. Send `Authorization: Bearer <token>` before expiry for GET /api/profile and PUT /api/profile (full profile including address). The future /mcp endpoint is pending. Successful accounts persist. Restrict exposure to evaluation windows and plan rate limits and cleanup before hosting. No end-to-end agent evals have run.

## Commerce API

All nine routes are available on Express (4000, default) and FastAPI (8000). Send a bearer token and JSON request bodies. All amounts are integer rupees. Errors include a machine-readable `code`. Invalid input returns 400, invalid sessions 401, unavailable IDs 404 and commerce conflicts 409.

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

Add or preview can set a hard `spendingLimit`. A successful operation can only tighten the cap for that cart. Clear the cart to start over. A default budget is a preference. ABOVE_DEFAULT_BUDGET and HIGH_VALUE can both apply. Totals exclude fees and taxes. Carts allow one restaurant and 1–100 units per dish.

Preview confirmations expire after five minutes. A cart edit, profile update or changed quote requires a fresh preview. Retrying an already committed placement returns HTTP 409 `CONFIRMATION_USED`. Track an order using the ID returned by successful placement. Tracking advances simulated status every 60 seconds using database time. Cancellation closes at 120 seconds. The simulator reaches delivery at 240 seconds.

Run `node --env-file=.env.local database/verify-commerce.mjs` against seeded development data for hosted integration checks. It creates two temporary users, races two placements, adjusts timestamps only on test records and removes its accounts and associated data. See [architecture](ARCHITECTURE.md) for simulation timing and safety assumptions.

## Repository guide

- apps/frontend and apps/backend contain the npm workspaces. tests contains Vitest API and database checks.
- database/migrations and database/seed contain SQL and import code. evals is reserved for later.
- [Dataset audit](data/README.md) · [Requirements](REQUIREMENTS.md) · [Architecture](ARCHITECTURE.md) · [Progress](PROGRESS.md)
