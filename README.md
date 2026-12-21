# Twiggy Genie

India AI Open Round 2 · AI-assisted food ordering for India

Phase 2 includes Supabase authentication, profiles and evaluation user provisioning. The landing page and health endpoint run without credentials.

## Local setup

Use Node 24 and npm 11 from the repository root. On Windows use npm.cmd if PowerShell blocks npm.ps1.

```sh
npm ci
npm test
npm run build
npm run dev:web
```

Run `npm run dev:api` in another terminal. Visit http://localhost:3000 and http://localhost:4000/health (expected `{"status":"ok"}`). After building, use `npm start -w apps/frontend` and `npm start -w apps/backend` for production mode.

## Configure a development project

- Put SUPABASE_URL (project origin), SUPABASE_PUBLISHABLE_KEY, SUPABASE_SECRET_KEY and DATABASE_URL (PostgreSQL connection URI with URL-encoded password) in ignored root .env.local. Use a trusted encrypted connection. Only database scripts need DATABASE_URL.
- Put NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY in apps/frontend/.env.local. Use the same project. API_ORIGIN defaults to http://127.0.0.1:4000. Restart after configuration and rebuild for production.
- Enable Supabase email/password auth and allow http://localhost:3000/profile as a confirmation redirect. Visit /signup, confirm by email if prompted, then /login and /profile. The browser SDK persists and refreshes sessions. Log out from the profile page.
- On a fresh Supabase development schema run `npm run db:migrate` once. Extract the v1 archive as described in [data](data/README.md). Run `npm run db:seed` as often as needed. It upserts source IDs in a transaction and compares each stored record with JSON. Unrelated IDs are retained.
- Run `npm run typecheck`, `npm test` and `npm run build`. Tests require local HTTP and the v1 files. They use embedded PostgreSQL with simulated auth roles and mocked Auth/PostgREST responses.
- For a migrated development project, `node --env-file=.env.local database/verify-auth.mjs` creates temporary accounts, confirms a generated signup link, checks password sessions, two evaluation tokens, profile isolation and invalid bearer rejection, then attempts cleanup. Append `--auth-only` to check authentication before migration. The script sends no email.

Keep real configuration in ignored .env.local files or host environment settings. Never put secrets in NEXT_PUBLIC_* variables or the example file. Review staged changes before committing.

## Evaluation contract

After migration, send this to the backend to create a fresh test user.

```sh
curl -X POST http://localhost:4000/api/eval/token -H "Content-Type: application/json" -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

Use the returned JSON token field as `Authorization: Bearer <token>` with Streamable HTTP at `/mcp`. The Express token endpoint returns only a Supabase access token. Use it before expiry for GET /api/profile and PUT /api/profile (full profile including address). The future /mcp endpoint is pending. Each evaluation request creates a persistent account. Restrict exposure to evaluation windows and plan rate limits and cleanup before hosting. No end-to-end evals have run.

## Repository guide

- apps/frontend and apps/backend contain the npm workspaces. tests contains Vitest API and database checks.
- database/migrations and database/seed contain Phase 2 SQL and import code. evals is reserved for later.
- [Dataset audit](data/README.md) · [Requirements](REQUIREMENTS.md) · [Architecture](ARCHITECTURE.md) · [Progress](PROGRESS.md)
