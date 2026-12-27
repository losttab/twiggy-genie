# Twiggy Genie submission checklist

Source contract: [BRIEF.md](BRIEF.md). Current evidence: [launch verification](LAUNCH_VERIFICATION.md), [deployment rollout](deployment/M94_ROLLOUT.md), [evaluation instructions](evals/README.md). Do not treat an unchecked item or historical failure as a pass.

## Required deliverables

- [x] Public frontend: https://twiggy-genie-brown-one.vercel.app/
- [x] Public repository: https://github.com/losttab/twiggy-genie (unauthenticated metadata confirms public visibility).
- [x] Public backend: https://twiggy-genie-t2vf.onrender.com
- [x] Authenticated Streamable HTTP MCP: https://twiggy-genie-t2vf.onrender.com/mcp
- [x] POST /api/eval/token accepts diet, allergens, city and budget, creates a fresh isolated profile and returns only token.
- [x] Eight typed tools: search_restaurants, get_menu, add_to_cart, view_cart, preview_order, place_order, track_order, cancel_order.
- [x] Independent MCP Inspector 2.21.0 CLI discovery, strict schema validation and authenticated read execution passed against public HTTPS. The official Python client separately exercised all eight tools.
- [x] A current real-Chrome public journey passed login/profile/cart-preview/history/logout and both themes at 1440/390px. It used a confirmed disposable account, created zero orders and was cleaned up; email delivery and live inference were not tested.
- [x] Auth, profile, commerce filters/ETA, carts, guarded preview, explicit confirmation, order snapshots, lifecycle and cancellation are implemented and covered by regression tests.
- [x] Conversation persistence, quantity edits, swaps and explicit action controls are implemented. Supported natural-language workflows are documented; arbitrary paraphrase/task completion is not guaranteed.
- [x] User-supplied hosted screenshots confirm the exact named-ID add-and-preview, D2114 quantity one, INR 272 total, INR 300 hard limit and 18-minute ETA; subsequent explicit confirmation produced simulator order b5cb3962-083a-43e2-8c2e-105c0013284d and an empty cart. Additional user-supplied hosted screenshot evidence verifies tracking this simulator order and its displayed DELIVERED status: 1 x Mysore Masala Dosa (Regular), INR 272, with an 18-minute delivery estimate at placement. This does not establish actual elapsed delivery time. Replay, cancellation and cleanup for this order remain unverified.
- [x] Code-level diet/allergen/spending constraints, high-value acknowledgement, ownership, replay and concurrency safeguards are tested.
- [x] Dataset IDs preserved: 120 restaurants and 3,000 dishes; hosted catalog fingerprints unchanged after verification.
- [x] Reproducible evaluator supports all 40 original intents. A live M6 run covered 25; a later run covered 29 before a safety stop. README reports actual results and unavailable cost rather than an invented amount.
- [x] README, ARCHITECTURE, progress, deployment configuration and demo instructions are present.
- [x] Hosted replacement-provider preflight passed per user report: both fingerprints matched, both read-only provider requests returned HTTP 200 and the deployment became Live; normal Uvicorn startup was subsequently restored. No inference or account writes were required.
- [x] Supabase retirement verified: user privately matched and deleted default, retaining twiggy_backend_rotation. Fresh same-project read-only checks rejected the saved old key (HTTP 401) and authenticated the validated replacement (HTTP 200). Earlier pre-deletion HTTP 200 evidence is preserved; no accounts/orders or credentials were changed by verification.
- [ ] Identify the exact pre-rotation Groq dashboard row and retire only that key after confirmation; mapping remains unresolved. Keep the verified replacement and unrelated keys.
- [ ] Complete the separate maintenance postgres password reset and verification; it has not been executed.
- [ ] Recheck public health/auth/evaluation/MCP after the final environment deployment. Do not place another order.
- [ ] Confirm actual hosting plan/receipt fits the previously approved budget; no additional service purchase is authorized.
- [ ] Verify Supabase Auth Site URL and allowed email redirect include the exact frontend origin and /profile callback; real email-delivery verification remains separate from confirmed disposable-account login.
- [ ] Confirm repository creation occurred after the official brief unlock time. Repository is public and creation time was verified as 2026-12-21T13:14:14Z; the supplied problem statement contains no unlock timestamp.
- [ ] Confirm submission portal, deadline, required fields and any upload/video rules with the organizer. These are not supplied in BRIEF.md and are not invented here.
- [ ] Owner reviews, stages, commits and pushes the final changes, then confirms any required deployment revision. The assistant does not perform Git writes.

## Evidence boundaries

Current local gate: 270 Python backend tests on disposable PostgreSQL; 50 Vitest tests (24 Express commerce plus database/auth/frontend tests); seven evaluator tests; one deterministic evaluator smoke; TypeScript checks; both builds. Earlier dependency checks found pip consistency and zero production npm advisories at their check time. These tests use scripted inference and simulated Auth unless a report explicitly says hosted. This documentation-only review did not rerun the gate.

Hosted evidence: actual Supabase Auth, restricted-role pooler login/RLS/TLS, public frontend routing, eight-tool HTTPS MCP execution, explicit-confirmation protections and one previously approved INR 92 simulator order. That order was cancelled and cleaned up; its approval is consumed. The later Inspector check is read-only and used a separate cleaned-up account.

Streaming tokens, push tracking, voice, Hinglish and other bonus capabilities are not represented as implemented requirements. G1 streaming is explicitly good-to-have in the supplied brief. The application currently returns completed JSON responses with structured results and visible tool names.

## Final handoff

Submit the repository URL, frontend URL, backend/MCP URL, test-token instructions and honest evaluation report. Use [DEMO.md](DEMO.md) for the demonstration. Never submit service secrets, personal passwords, a permanent shared bearer token, raw inference checkpoints, private backups or local environment files.

No new paid inference or order placement is included in this checklist. A fresh live-agent demonstration or order must have its own specific bounded approval before the assistant runs it.

## Submission text (paste into the organizer's matching fields)

Twiggy Genie — Good food. Less thinking.

Public repository: https://github.com/losttab/twiggy-genie

Web app: https://twiggy-genie-brown-one.vercel.app/

Backend: https://twiggy-genie-t2vf.onrender.com

Authenticated Streamable HTTP MCP: https://twiggy-genie-t2vf.onrender.com/mcp

Test-token endpoint: POST https://twiggy-genie-t2vf.onrender.com/api/eval/token with Content-Type: application/json and body {"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}. It returns {"token":"..."}. Use that token privately as Authorization: Bearer <token> on every MCP request. Each successful provisioning call creates a fresh user; do not publish a permanent shared token.

Tools: search_restaurants, get_menu, add_to_cart, view_cart, preview_order, place_order, track_order, cancel_order.

The application combines a Next.js frontend, FastAPI commerce services, official Python MCP SDK and Groq-backed Genie. It uses 120 restaurants and 3,000 dishes, deterministic dietary/allergen/spending checks and explicit checkout confirmation. Orders are simulated; there is no real payment or restaurant fulfilment.

Evaluation evidence: M6 ran 25 original intents with real Groq and local FastAPI/MCP/disposable PostgreSQL (simulated Auth): 6 automated passes, 9 failures, 7 manual-review cases and 3 terminal errors. M7.4 measured 29/40 intents: 10 passes, 7 failures, 11 review cases and 1 provider error; it stopped on an unsupported affordability claim. Later correctness patches have regression coverage, not a new paid quality score. Cost is unverified. Full metrics and limitations are linked below.

Evaluation report: https://github.com/losttab/twiggy-genie#m6-evaluation-baseline

Demo instructions: https://github.com/losttab/twiggy-genie/blob/main/DEMO.md

Security status: exposed-secret rotation remains incomplete; final public-launch sign-off is pending. Confirm organizer eligibility and submission instructions before final submission. The new documentation links require owner publication before they are available on GitHub.
