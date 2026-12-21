# Twiggy Genie

India AI Open Round 2 · AI-assisted food ordering for India

Foundation only. The Next.js App Router page and Express health endpoint run without credentials.

## Local setup

Use Node 24 and npm 11 from the repository root. On Windows use npm.cmd if PowerShell blocks npm.ps1.

```sh
npm ci
npm test
npm run build
npm run dev:web
```

Run `npm run dev:api` in another terminal. Visit http://localhost:3000 and http://localhost:4000/health (expected `{"status":"ok"}`). After building, use `npm start -w apps/frontend` and `npm start -w apps/backend` for production mode.

Keep real configuration in ignored workspace .env.local files or host environment settings. Express currently reads process.env.PORT only. Never put secrets in NEXT_PUBLIC_* variables or the example file. Review staged changes before committing.

## Evaluation contract (planned)

Once implemented, send this to the backend to create a fresh test user.

```sh
curl -X POST http://localhost:4000/api/eval/token -H "Content-Type: application/json" -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

Use the returned JSON token field as `Authorization: Bearer <token>` with Streamable HTTP at `/mcp`. Neither endpoint is active yet. No end-to-end evals have run.

## Repository guide

- apps/frontend and apps/backend contain the npm workspaces. tests contains the Vitest health check.
- database/migrations, database/seed and evals are reserved for later phases.
- [Dataset audit](data/README.md) · [Requirements](REQUIREMENTS.md) · [Architecture](ARCHITECTURE.md) · [Progress](PROGRESS.md)
