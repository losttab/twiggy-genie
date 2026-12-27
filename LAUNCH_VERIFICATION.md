# Launch and submission verification

Current local application commit: 593c405 (named-ID checkout hotfix). The user supplied hosted screenshot evidence below; a fresh Render Live SHA was not supplied for this documentation review. This review adds no application feature or model change. Provider rotations are authorized but incomplete; do not infer completion from authorization.

## Current evidence

| Check | Result | Scope |
|---|---|---|
| Python regression | PASS: 270 in the hotfix gate | Real disposable loopback PostgreSQL; mocked provider/Auth transports; migrations 001-004 applied only locally. Not rerun for this documentation-only review. |
| Vitest | PASS: 50, rerun during submission review | Express commerce, in-memory PGlite migration/seed/RLS, auth and frontend tests. This review's initial sandbox attempt could not read the protected environment file; the permitted workspace-owner rerun passed all 50. Earlier localhost EACCES failures remain historical. |
| Evaluation scoring/diagnostics | PASS: 7 | Original assertions unchanged. |
| Deterministic evaluator smoke | PASS: original intent 7 | Real local HTTP/MCP/PostgreSQL with scripted inference. No paid inference; not a live performance measurement. |
| TypeScript and production builds | PASS | Earlier standalone type checks passed; Express/Next.js production builds (including their TypeScript compilation) were rerun successfully during this documentation review. |
| Dependency checks | PASS | pip check reports no conflicts; production npm audit reports zero advisories at check time. |
| Public links and health | PASS, fresh read-only checks | Repository metadata returned 200/public, frontend returned 200, backend /health returned 200 with status ok. These checks do not verify the deployed credential values, protected routes or Render SHA. Earlier redeploy timeouts remain historical evidence. |
| Exact named-ID hosted workflow | OBSERVED: user-supplied screenshots | add_to_cart + preview_order; Mysore Masala Dosa (Regular), D2114, quantity one, INR 272 total, INR 300 limit, ETA 18 minutes. Subsequent explicit confirmation produced simulator order b5cb3962-083a-43e2-8c2e-105c0013284d and an empty cart. Additional user-supplied hosted screenshot evidence verifies tracking this simulator order and its displayed DELIVERED status: 1 x Mysore Masala Dosa (Regular), INR 272, with an 18-minute delivery estimate at placement. This does not establish actual elapsed delivery time. Replay, cancellation and cleanup for this order are UNVERIFIED. No new order was created by this review. |
| Named external MCP client | PASS: 5 checks | MCP Inspector 2.21.0 against public HTTPS: evaluation token, exact eight-tool discovery with strict schema validation, cart, search and menu. One disposable account was deleted; temporary bearer config was removed. No order or inference. CLI verification does not claim a Claude/Cursor or Inspector GUI session. |
| Current real browser | PASS: 10 checks | Real Chrome against public Vercel/Render and Supabase: login, profile creation, deterministic D2114 cart/preview with INR 300 cap, session/history restoration, desktop/mobile in both themes and logout. No Auth/provider mocking. No new order or inference; the confirmed disposable account and owned records were removed. Signup email delivery was not exercised. |
| Public Auth settings | PASS for available flags | Email auth and signup are enabled; email confirmation is required. Actual email delivery and redirect allowlist need dashboard/inbox verification. |
| Secret scan | PASS for current tracked files | No exact current Groq/admin/connection secret values found; environment, backup and raw-run paths remain ignored. This is not a claim of exhaustive Git-history forensics. |
| Credential rotation | Supabase PASS; overall PARTIAL | Both replacements passed hosted startup preflight per user report. Supabase retirement is now verified: after the user confirmed default absent and twiggy_backend_rotation retained (deletion reported around 06:07 IST, date unspecified), fresh read-only administrative GET requests to the same project as the encrypted pre-rotation snapshot rejected the old key with HTTP 401 and authenticated the validated replacement with HTTP 200. Earlier HTTP 200 results for the old key occurred before confirmed deletion and remain preserved as historical evidence. No accounts/orders were written, no inference ran and no credentials were changed by verification. Groq dashboard mapping/retirement remains unresolved; maintenance-password reset remains separate and pending. |
| Final launch decision | NO-GO pending security completion | Finish key/password replacement, old-key rejection and post-rotation health. Official unlock timestamp/portal requirements are also unavailable. |

Raw evidence is ignored under evals/runs/submission-audit/. Earlier public write evidence is under evals/runs/m94-post-recovery/ and documented in deployment/M94_ROLLOUT.md. Secrets remain under ignored protected local storage; no values belong in this report.

## Requirement audit

| Original requirement | Classification and actual references |
|---|---|
| M1 Auth/profile and ownership | Implemented and verified through app/auth.py, app/supabase_client.py, routes/profile.py, frontend app/account.tsx and lib/api.ts; auth/profile regressions and hosted API checks. Email delivery/redirect dashboard verification is a remaining manual item. |
| M2 commerce API/ETA/lifecycle | Implemented and verified through app/catalog.py, cart.py, orders.py, commerce_actions.py and routes/commerce.py; commerce/HTTP regressions and public simulator journey. All lifecycle stages are tested locally; the public journey covered prompt cancellation rather than waiting for delivery. |
| M3 eval token/MCP | Implemented and verified through routes/evaluation.py, mcp_server.py, schemas/mcp.py; real public evaluation identities, official Python client and named Inspector CLI. OAuth-only client onboarding is not part of the stated bearer contract. |
| M4 Genie/multi-turn workflow | Core supported journeys implemented and verified through agent.py, action_intent.py, conversations.py and routes/genie*.py; deterministic regression/public compound checks. Broader natural-language completion remains partial, as the preserved live results show. No new paid quality result is claimed. |
| M5 deterministic safety | Implemented and verified through food.py, conversation_food.py, commerce_actions.py, orders.py, migrations 002/004 and action/conversation regressions. Runtime RLS is a second boundary; explicit owner predicates remain required. |
| M6 reproducible evaluation/report | Implemented; at least 25 original IDs actually ran live. evals/run.py/scoring.py and baseline scorecards preserve outcomes. Monetary cost is unavailable, not zero; no full 40-intent success rate exists. |
| Engineering/deployment/submission | Code, documentation and public services exist. Exposed-secret rotations, final health after rotation and unlock-time eligibility remain gates. Submission portal/deadline/video rules are not supplied. |
| G1 streaming and other optional features | Not complete; not represented as mandatory. Completed JSON replies expose validated structured data/tool names. No new optional feature is introduced for submission. |

Paths in the audit are relative to apps/backend/ unless a frontend, database or evals path is named.

## Existing application failures and resolution limits

- The earlier compound-routing fix in ca8ef10 had public coverage, but did not support the later named-ID/protective-suffix message. Hotfix 593c405 covers that exact request locally. The latest user-supplied screenshots show its add/preview and subsequent explicit placement; tracking and the displayed DELIVERED status are now verified by an additional user-supplied hosted screenshot. Its 18 minutes is the estimate at placement, not measured elapsed delivery time. Replay and cancellation for this new order remain unverified. Earlier replay/cancellation evidence belongs to a separate cleaned-up INR 92 order and must not be transferred to this one.
- The M7.4 unsupported affordability claim is addressed by deterministic commerce quotes and response grounding, including quantities, fees, hard caps and saved preferences. Its historical failed score remains unchanged. M7.5 and current regressions pass; no new live inference was authorized.
- The privileged Render connection was a real deployment blocker. It was replaced with the verified non-owner NOBYPASSRLS twiggy_runtime login after an approved password-only reset. Ten hosted isolation checks and the 25-check public journey passed. Preserve that credential and CA while rotating other secrets.
- M7.4 IDs 2/8/22 did not progress to previews; implicit/vague language and review-only authorization remain limitations. Completing an unclear order by guessing authorization would weaken safeguards. Use supported explicit commands or reviewed UI controls; do not label these historical failures fixed by documentation.
- IDs 5/6/15/29 include unavailable exact catalog fixtures; ID 20 returned no matching constrained recommendations. Missing catalog matches cannot be solved by inventing dishes or silently substituting. Original scoring remains untouched.
- HTTP 400/429 provider failures are preserved in the scorecard; permanent errors are not blindly retried. Their current frequency is unmeasured without bounded live evaluation.

No current automated application regression failed. The latest complete test/build gate is valid for this unchanged application source. Historical live task success is not replaced by unit-test counts.
