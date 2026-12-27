# Launch and submission preparation

Controlled Groq rotation preparation: private equality/presence checks passed for root local/staging configuration, with no process key/base-URL override or local frontend Groq key. The user reports other consumers are unknown, so inventory and retirement remain blocked. deployment/GROQ_ROTATION_PLAN.md proposes exactly one clearly named generation, owner-approved consumer migration, read-only deployed startup verification and later explicitly approved coordinated retirement without inferring existing row identities. No credentials, deployments, provider/model selection or permissions changed; no inference ran. Supabase retirement stays verified and maintenance-password work remains separate.

Latest Supabase revocation verification: Supabase retirement is now verified: after the user confirmed default absent and twiggy_backend_rotation retained (deletion reported around 06:07 IST, date unspecified), fresh read-only administrative GET requests to the same project as the encrypted pre-rotation snapshot rejected the old key with HTTP 401 and authenticated the validated replacement with HTTP 200. Earlier HTTP 200 results for the old key occurred before confirmed deletion and remain preserved as historical evidence. No accounts/orders were written, no inference ran and no credentials were changed by verification. Groq dashboard mapping/retirement remains unresolved; maintenance-password reset remains separate and pending. Sanitized status-only evidence remains in ignored evals/runs/submission-audit/supabase-key-revocation-*.json.

Latest provider evidence: User-reported hosted preflight: both replacement keys returned REPLACEMENT_MATCH, Groq models metadata and Supabase administrative read returned HTTP 200, and that deployment became Live. The normal Uvicorn start command was then restored by the user. This verifies the replacements at startup without inference or account writes; raw Render logs and a subsequent normal-command deployment were not independently inspected. Old-key revocation/rejection and the maintenance-password reset remain pending. No credentials changed during this record update. The original partial-key screenshot and dashboard key labels/IDs are not present in the recovery records; the revocation targets are the two pre-rotation API keys, not their replacements or other project credentials.

Submission documentation checks completed: fresh npm test passed all 50 tests after the sandbox-only environment-file access failure was retried as the workspace owner; npm run build passed Express and Next.js production builds. No source files changed. Python/scoring/smoke results below are retained from the hotfix gate, not claimed as rerun here.

Submission handoff update: reviewed BRIEF.md and the submission documents against actual contracts. User-supplied hosted screenshots show the exact named-ID compound request executing add_to_cart + preview_order for D2114 quantity one, INR 272 total, INR 300 limit and 18-minute ETA. Subsequent explicit confirmation produced simulator order b5cb3962-083a-43e2-8c2e-105c0013284d and an empty cart. Additional user-supplied hosted screenshot evidence verifies tracking this simulator order and its displayed DELIVERED status: 1 x Mysore Masala Dosa (Regular), INR 272, with an 18-minute delivery estimate at placement. This does not establish actual elapsed delivery time. Replay, cancellation and cleanup for this order remain unverified; earlier INR 92 order evidence is separate. Fresh read-only checks returned HTTP 200 for public repository metadata (public, created 2026-12-21T13:14:14Z), frontend and backend health. Latest hotfix gate remains 270 Python/50 Vitest/seven evaluator tests plus smoke/type checks/builds; this documentation review adds no application behavior, inference or hosted mutations. Exposed-secret rotations remain incomplete (replacement provider checks/local updates passed; deployed key use, old-key rejection and maintenance reset are pending). No Git publication was performed.

At a8a23ff, the full unchanged-source gate passed: 244 Python tests against disposable PostgreSQL; 50 Vitest tests after resolving sandbox-only localhost EACCES restrictions; seven evaluator scoring/diagnostic tests; deterministic smoke intent 7; both TypeScript checks and production builds. pip check found no conflicts; production npm audit reported zero advisories. No paid inference or hosted order ran.

Five named external MCP Inspector 2.21.0 CLI checks passed against public HTTPS, including exact eight-tool discovery/strict schemas and cart/search/menu reads. An isolated Node 24.22.1 tool-cache runtime met Inspector's engine floor without changing project dependencies. Ten real public-Chrome checks passed with real Supabase Auth: login, profile, deterministic D2114 preview, persisted history/session, both themes at desktop/mobile widths and logout. Both new test accounts were cleaned up; the browser account had zero orders. Raw evidence and screenshots remain ignored under evals/runs/submission-audit/.

The user authorized rotation of the exposed Groq key, Supabase administrative secret and maintenance password. No management credentials are configured; provider dashboard creation/update/revocation actions are required. A private key-staging file, DPAPI-protected old-config snapshot and generated replacement maintenance credential are prepared. No hosted rotation has executed yet; the verified twiggy_runtime credential and permissions remain unchanged. SUBMISSION_CHECKLIST.md, DEMO.md and LAUNCH_VERIFICATION.md record current requirements, historical evaluation failures and remaining gates. No new live model-quality score, complete 40-intent result, monetary cost, email-delivery proof or unlock-time eligibility is claimed.

Replacement keys were subsequently saved and six provider checks passed: keys differ from old values, the administrative key is modern, Groq metadata/model availability succeeds without inference, and isolated Supabase provisioning/sign-in/profile user-scoped readback succeeds. The user started the Render environment redeploy. A deployed-profile assertion failed and later health/profile requests timed out during rollout; those failed probes remain preserved. Both validation accounts were deleted. The verified replacement values were applied to the private local configuration, while old keys remain active pending stable hosted verification. No new hosted order, provider revocation, maintenance password reset or runtime-role/permission change occurred.

# Compound checkout routing fix

Implemented deterministic compound add-plus-preview parsing, shared quantity interpretation, explicit total-budget clauses and joint fresh catalog/context resolution inside commit_action. The supplied two-turn fixture selects D2114, quantity one, with an authoritative INR 272 preview and INR 300 hard limit. Duplicate full names in the catalog are handled by pinning a complete unique prior selection; ambiguous references clarify without substitution. Fee-induced overruns reject and roll back cart/confirmation changes. No model calls are required by this route. Architecture and regression evidence are updated locally; production and historical evaluation data were not modified.

Verification passed 244 backend tests on disposable PostgreSQL, including Express comparisons and the compound regression cases; the final restricted-role compound assertion also passed independently. Fifty frontend tests, seven evaluator scoring/diagnostic tests, deterministic evaluator smoke, TypeScript checks and both production builds passed. No live inference, hosted record change, deployment or Git publication occurred. The first prompt was not supplied, so the exact two-turn regression seeds the provided prior recommendation through the real persistence service before replaying the exact follow-up. The parser supports bounded explicit grammar, textual quantities one through ten and numeric quantities up to 100; unsupported or ambiguous requests require clarification. Current fees remain zero; the fee-overrun regression injects a disposable quote-policy fixture.

# M9.4 runtime rollout and staging

The exact approved runtime-role SQL was applied after fresh schema/target inspection and a new encrypted public/Auth backup restored successfully in disposable PostgreSQL (37 matching table fingerprints). Restricted pooler login/TLS and exact permissions were verified. Twenty-two real hosted application assertions plus an independent eight-tool MCP workflow and a single-connection pooled-identity/denied-permission check passed. One explicitly approved isolated simulator test order was tracked/cancelled; both temporary accounts and all owned records were cleaned up, with original application fingerprints preserved. Runtime credentials are DPAPI-protected and excluded from Git; local admin configuration remains unchanged. See deployment/M94_ROLLOUT.md.

Submission-readiness continuation at ca8ef10: GitHub main matches that commit. Both public HTTPS sites respond. The initial 19-check smoke and extended 28-check public MCP run passed, including real evaluation authentication, frontend profile proxying, eight-tool discovery, a D2114/quantity-one/INR-272 preview under an INR-300 cap, over-budget rollback, cross-user confirmation denial and refusal to place without approval. Read-only SQL verified zero residual Auth/application records for all four test accounts. Fresh metadata confirms the restricted role still lacks administrative/RLS-bypass flags and catalog counts remain 120/3000. Its protected local password is rejected, so deployed runtime login/TLS still need re-verification with the current credential. Render's current Live SHA, natural-language compound checkout and successful placement/tracking/cancellation remain unverified in this continuation. No inference, order placement, role/permission change, deployment, purchase or Git publication was performed. The M9.4 heading is restored and trailing whitespace removed without duplicating the rollout section.

Follow-up: the user confirmed Render Live ca8ef10 and restricted-role/CA environment settings. Ten public compound checks passed: the exact follow-up resolved D2114 quantity one, produced an INR 272 preview with an INR 300 hard limit, replayed identically, stopped at pending confirmation and rejected approval=false. Latency was 6.278 seconds; no inference was requested. The supplied prior recommendation was seeded only for the temporary user using a validated public menu because the original first prompt is unavailable. A separate runtime observation stopped before ordering: the blocked public cart query appeared under PostgreSQL session user postgres, conflicting with the expected session identity. Effective deployed role and client TLS require reconciliation using the exact deployed credential; the database-side SSL flag alone cannot establish client-to-pooler TLS. No credential or permission was changed. Both new accounts were deleted. The approved one-order simulator check remains unused and pending this security gate. Raw evidence remains ignored under evals/runs/m94-final/ and m94-final-compound/.

Exact deployed-secret follow-up: read-only login using the supplied ignored .env.runtime.local value returned effective_role=session_role=postgres, with BYPASSRLS/CREATEDB/CREATEROLE/REPLICATION and ownership of all ten application tables. Target, username and password match the local maintenance connection; this reconciles the earlier session observation and confirms a deployment configuration blocker rather than merely a stale local runtime value. Auth reads, catalog/profile writes and public-schema creation are permitted. The existing restricted credential remains rejected and must not be substituted blindly. Client-to-pooler TLS was active with verify-full and the local Supabase CA through the application driver; database-side ssl=false describes the separate internal leg. This was a local probe of the supplied deployed configuration, not a Render-shell socket inspection. No credential, permission, schema or record was changed; no inference or order was executed. The one-order approval remains unused until a working restricted connection passes verification. Sanitized evidence is ignored under evals/runs/m94-deployed-config/.

Credential recovery preparation: fresh read-only metadata exactly matches the verified runtime permission snapshot (SHA-256 509ca93479ac880c6515fc74289e3f312428ae73e3d8cebc7dc43adfcd620bfc). The role is unexpired, owns no objects, belongs to no roles and retains ten owner policies; the maintenance role has ADMIN OPTION to reset its password. deployment/RUNTIME_CREDENTIAL_RECOVERY.md proposes one password-only ALTER ROLE transaction, private generated-secret storage, gated restricted-role verification/Render cutover and the existing one-order simulator check. It separately prepares Groq, potentially exposed Supabase administrative-key and maintenance-password rotation with consumer coordination and session handling. No password was generated, reset or rotated; no hosted record or permission was changed. Approval is pending.

Approved recovery executed: only twiggy_runtime's password was reset, once. The generated credential is DPAPI-protected with actual-user/SYSTEM filesystem access; an initial sandbox identity ACL error occurred before any reset and was corrected. Restricted effective/session login, unchanged permission fingerprint, unbound RLS and verify-full TLS passed. Ten live hosted isolation checks passed with two disposable accounts, including cross-user insert denial, denied Auth reads and commit/rollback reset on one connection; both accounts and owned records were cleaned up. No other credential or permission changed, no inference or order occurred. Render DATABASE_URL replacement and post-deploy role verification remain pending user dashboard action. The simulator-order approval remains unused. Raw evidence is ignored under evals/runs/m94-recovery/.

Post-cutover verification completed: for user-provided ca8ef108ecb5dd8ddd2a170d6eff323e30ed1d17, public health/frontend returned 200 and unauthenticated profile returned 401. A correlated public cart request ran as twiggy_runtime. All 25 public checks passed: real evaluation authentication, compound D2114 quantity-one/INR-272 preview with INR-300 cap, replay and rejected false approval, frontend conversations proxy, independent HTTPS MCP discovery and execution of all eight tools. The one approved simulator order selected lowest-cost suitable D2701 from R109, quantity one, total INR 92; it was explicitly placed, tracked, promptly cancelled, retracked and duplicate-confirmation placement rejected. SQL verified exactly one cancelled order before deleting the temporary account. Fresh cleanup found zero residual owned Auth/application/order-item/message records and both catalog fingerprints unchanged (120 restaurants/3000 dishes). No paid inference, real payment/fulfilment, further credential/permission change or Git publication occurred. Evidence remains ignored under evals/runs/m94-post-recovery/. Technical staging checks pass; exposed-secret rotations remain separately unapproved and block final launch sign-off.

# M9.3 deployment preparation

Selected Vercel frontend and one Render Starter Python service with the existing Supabase project. deployment/render.yaml, smoke.py and README.md prepare build/start, TLS/CA, environment, proxy, pooling and staging checks. deployment/runtime-role.sql is pending hosted approval and creates a complete non-bypass runtime role; no hosted permission/password change occurred. Private transactions bind CurrentUser identity locally to each transaction, preserving explicit ownership checks. Targeted role/database tests passed 11 tests, including real local role login through Commerce/MCP/Genie, histories, safety, swaps, replay and pooled commit/rollback reset. Frontend origin security tests passed 17 tests; type checks and both builds passed. Pip group installation syntax passed a no-install dry run. GitHub public visibility and creation date were verified; the brief unlock timestamp is still required. Sensitive M9.2 artifacts remain ignored. No broad regression cycle, purchase, public exposure, paid inference, commit or push occurred. Next.js generated an untracked apps/frontend/AGENTS.md during the build; it is outside the proposed staging list.

# M9.2 hosted migration executed

Executed the exact approved SQL in one transaction after fresh target/schema/fingerprint gates and an encrypted public/Auth backup restored successfully in disposable PostgreSQL. All 35 original table fingerprints survived migration. Post-schema definitions/permissions matched the tested 001-004 reference. Twenty-one live hosted application assertions passed with inference disabled, including real Auth, conversation persistence, cross-user API/PostgREST isolation, mixed-allergy safety and stale-preview revisions. Both temporary accounts and owned application records were cleaned up; original application fingerprints and 120/3000 catalog counts remained unchanged. See database/preparation/M92_VERIFICATION.md. GO for deployment preparation; public HTTPS/named-client checks and privileged-runtime-role review remain. No additional hosted DDL, runtime-role changes, orders, paid inference, Git staging, commits or pushes occurred.

# M9.1 hosted migration preparation

Read-only hosted catalog comparison confirmed compatibility with 001/002 and missing 003/004 objects. The guarded, atomic approval SQL is database/preparation/m91_conversations.sql; the object inventory, role review, backup/rollback plan and M8.5 artifact classification are in database/preparation/M91_PLAN.md. No hosted migration, account provisioning or data write occurred. Local rehearsal preserved legacy table fingerprints, tested conversation/message RLS, rejected repeats and proved whole-transaction rollback on an injected 004 failure. Two migration/role tests, three affected safety/concurrency tests, 49 Vitest tests and both workspace production builds passed. Current hosted role bypasses RLS and can create databases/roles; application ownership paths remain mandatory. A full Genie least-privilege role is a separate reviewed change. Backup creation, restoration rehearsal and hosted application smoke remain pending approval.

# M8.5 production verification

See M8_5_VERIFICATION.md. A real Chrome journey against production Next.js, FastAPI and disposable PostgreSQL passed authentication forms, profiles, discovery, swaps, explicit checkout, tracking/cancellation and history/session restoration with simulated Auth and scripted inference. Four responsive theme screenshots were inspected. Independent MCP client workflow/safety checks passed. Repeated 49 frontend tests, TypeScript checks and production builds passed; reused M8 backend regression evidence. No application bug required a source change. Hosted read-only verification found catalog counts 120/3000 but absent conversations/safety schema and a role that bypasses RLS. Production is NO-GO pending approved schema rollout and live hosted/public-client checks. No paid inference or hosted writes occurred.

# M8 mandatory completion

M8_AUDIT.md maps mandatory requirements to actual source and local verification. Added deterministic natural-language swaps with ambiguity handling, quantity preservation, replay and stale-preview protection. Added public MCP host/origin configuration and an explicit API bind interface. Named external assistant, deployment and submission verification remain gated by hosted approval and environment configuration. No paid inference or hosted changes were performed.

Final verification passed 221 Python tests on disposable PostgreSQL, seven evaluator scoring/diagnostic tests, 49 Vitest tests, TypeScript checks and both production builds. New tests cover concurrent swap replay, unchanged quantity, stale confirmations and configured public MCP host/origin checks. The first full run exposed an array-operator mistake in the new test fixture; the fixture was corrected and the final full run passed.

# M7.5 deterministic recommendation pricing

Catalog replies now use backend-verified quotes. Hypothetical serving quantities pass through the existing commerce validation without cart writes. Quotes distinguish subtotal, fees, payable total, explicit limits and saved-budget preferences. The current commerce policy adds no fees. Unresolved quantities and existing carts require clarification. A separate diagnostic flags the historical ID 29 reply without changing its score.

Verified locally with disposable PostgreSQL and mocked inference: 219 backend tests passed, plus seven evaluator scoring/diagnostic tests, one deterministic evaluation smoke and 49 Vitest tests. TypeScript checks and both workspace production builds passed. A real HTTP regression replaces a malicious model affordability claim with deterministic quantities and totals. Fee-overrun tests use a controlled quote-policy fixture because current fees are zero. No post-patch paid inference was performed. Quantity parsing is conservative and at most 20 independent candidate quotes are returned; checkout must revalidate current prices.

# M7.4 verification

The full regression gate passed at `8e98dd5`. The sequential live evaluation stopped after ID 29 on a false two-serving affordability claim. It consumed 68,710 reported tokens and persisted zero orders. IDs 30–40 remain unexecuted. The [sanitized scorecard](evals/baselines/8e98dd5-m74.md) contains per-intent outcomes, M6 comparisons and manual findings.

# M7.3 shared-cart safety and delegated checkout

The deterministic dairy reproduction now blocks unsafe cart additions and previews. Migration 004 adds conversation food exclusions and diets. FastAPI and Express resolve the same effective scope from the owner's conversations and saved profile. MCP inherits enforcement through FastAPI. Scope changes advance the profile revision under lock, invalidating older confirmations. Restrictions survive cart reuse and chat switches until explicitly cleared in the originating chat. No saved dietary preferences are changed.

Explicit delegated requests can select one verified available item for an empty cart. Selection ranks by ETA, price and dish ID. The transaction rechecks the actual payable total and delivery estimate before saving a preview. Named items and venues are checked against verified results. Alternatives are presented for review and never silently substituted. Placement and cancellation still require explicit approval.

Final verification passed 185 Python regressions on disposable PostgreSQL, including Express parity, cross-path and cross-account isolation, stale confirmations, concurrent acknowledgement and constraint changes, delegation, and catalog injection fixtures. The deterministic evaluator smoke, six scorer tests, 49 Vitest tests, TypeScript checks and both production builds also passed. The earlier Express parity failure was resolved by reading the shared scope directly from the locked profile row.

The bounded live M7.3 pilot is recorded in [the scorecard](evals/baselines/316d617-m7-3-pilot.md). Delegated checkout passed. A subsequent parser check found that a negated allergy clause could suppress an independent positive declaration. Negation now stays within its clause. Conflicting positive statements remain restrictive, and only the existing explicit clear command removes chat restrictions.

Phrase recognition remains bounded, and older chats are not backfilled. No hosted migration or additional paid live run was performed for the parser patch. The original intents, evaluator scoring and historical baselines are unchanged.

# M7.1 and M7.2 agent reliability

M6 raw traces showed that ordering prompts could stop after discovery, ambiguous quantity edits initiated unrelated restaurant searches, and an allergen refusal could include unverified alternatives. ID 1 requested spicy food but the search used minSpice 1. ID 6 repeated a search, then ended at the provider rate limit. Across 25 cases 40 attempts returned 429. ID 15 ended on provider HTTP 400 with no executed tool. Its exact rejection reason was not logged. ID 21 had validated search data before the final completion stopped at its length limit. The named restaurant in ID 6 is absent and the requested paneer and chicken biryani cases in IDs 5 and 15 have no matching open venue in their respective cities. The evaluator cannot automatically credit an appropriate refusal or clarification, and a missing preview contributes failed order-level assertions even when discovery succeeded.

Implemented verified read projection, read deduplication, provider error classification and grounded fallback. Genie supports a bounded atomic add-and-preview action, review-only proposals for broader requests and locked single-item quantity changes. Current profile restrictions and commerce checks still apply. No live provider measurement was made and the historical M6 artifacts were preserved.

Final verification passed 182 Python regressions on disposable PostgreSQL, six evaluator scoring tests, the deterministic evaluator smoke, 48 Vitest tests, workspace type checks and both production builds. An earlier parallel run hit the HTTP fixture timeout. The final run passed after the ordering test timeout was aligned with the Genie deadline.

Recommended live follow-up covers a constrained ordering request with an available dish, a missing named venue, an allergy conflict with a real alternative, an unbound quantity follow-up, a single-item cart quantity edit and high-value checkout with explicit consent. Keep transient provider failures separate from task failures and compare actual provider calls, tokens and tool executions.

# Phase A M6 baseline

Added an isolated runner for all 40 original intents, deterministic scoring, external MCP probes, structured telemetry and reproducible reports. The source dataset and production agent behavior remain unchanged.

The deterministic smoke and six scoring tests passed. The live five-case pilot returned one pass and four task failures. The authorized 25-case baseline returned six passes, nine task failures, seven review cases and three terminal errors. It recorded 69,619 input and 16,371 output tokens, 90 model attempts and 26 agent MCP calls, 40 HTTP 429 responses and zero orders. Independent discovery and view_cart passed for 25/25 cases. No hosted records were touched. See the M6 README section for metrics, pricing limitations and retained failure evidence.

All 176 Python regressions and 48 Vitest tests passed. Workspace TypeScript checks and both production builds passed.

# Functional frontend integration

Connected the composer and conversation navigation to authenticated Genie JSON responses and stored history. The workspace separates cancellable chat waits from mutation results, keeps a stable request ID for uncertain retries and renders structured recommendations, menu, cart and order data. Cart quantity and removal use the existing Commerce API. Checkout and cancellation use pending actions and explicit approval through Genie controls. The frontend displays the backend total and notes that no separate fee breakdown is provided. Browser token streaming awaits a streaming Genie endpoint.

A headless Chrome journey used live Groq, simulated Supabase Auth, real FastAPI and disposable PostgreSQL. It verified an editable prompt, R001 menu, cart addition and refresh, quantity update, removal, persisted chat restoration, checkout preview, explicit placement, order tracking and explicit cancellation. The isolated database contained one cancelled order for INR 343. A second browser regression with deterministic Groq responses also passed. It covered a duplicate add click, selecting a saved chat after New chat, and both mobile themes. No hosted records were touched. Browser captures are in the ignored .next/verification directory.

TypeScript checks, 48 Vitest tests, both workspace production builds and all 176 Python tests passed. The browser workflow uses the existing backend and requires no new packages or migrations.

# Frontend workspace foundation

Added the responsive Genie shell, Forest and Cream and Midnight and Amber themes, accessible dialogs and drawers, local prompt drafts, and typed authenticated profile, history and cart reads. The API client includes the future Genie submission and action contracts. Sending messages and checkout UI remain deferred. Supabase browser sessions are restored on reload and API requests stay behind same-origin Next.js rewrites.

Headless Chrome verified the signed-in workspace at 1440 by 900 and 390 by 844 in both themes against a local fixture. Checks covered system and persisted theme, keyboard dismissal and focus return, saved history, cart, login, session restoration, profile route protection, profile save and logout. Screenshots are in the ignored .next/verification directory. The fixture used no hosted accounts or commerce records.

TypeScript checks, 45 Vitest tests and both workspace production builds passed. The 53 targeted FastAPI auth and profile tests passed. The primary and muted text tokens tested against their theme surfaces reached at least 5.24:1.

# Genie natural-language action routing

Added a deterministic path for clear add, preview and cancellation-preparation commands with request IDs. Less certain commands can yield a typed proposal for explicit review. Final placement and actual cancellation remain exclusive to the authenticated action controls. Both paths reuse the existing durable replay, conversation revision and commerce transaction checks. No new migration is required.

A live Groq journey used simulated Supabase Auth and disposable PostgreSQL. The R001 menu took 5.082 seconds and 3711 reported tokens. A contextual request added one D0001 in 0.270 seconds with zero model calls. An indirect request produced a proposal in 2.903 seconds and 2438 tokens without changing the cart. Preview and explicit placement took 0.340 and 0.344 seconds. Tracking took 22.519 seconds and 4926 reported tokens, including an 18-second wait after a 429. The backend executed tracking once. The reply correctly said PLACED and gave the 30-minute estimate from placement without inventing a delivery clock time or implying dispatch. Cancellation preparation and explicit approval took 0.381 and 0.344 seconds without inference. The disposable database held one order.

The complete disposable PostgreSQL suite passed 176 Python tests. All 32 Vitest tests and both production builds passed.

# Genie transactional controls

Added typed authenticated cart, preview, placement and cancellation controls. One PostgreSQL transaction covers the guarded commerce change and replayable conversation turn. The model retains its read-only tool list. No migration is required beyond migration 003.

A live journey on disposable PostgreSQL used Groq for menu discovery (4.87 seconds, 3720 tokens) and tracking (4.56 seconds, 4182 tokens). Explicit controls added D0001, previewed and approved the INR 343 order, then prepared and confirmed cancellation. The controls made no model calls. Tracking correctly reported PLACED but added unsupported timing prose. The prompt was tightened after this run and that wording change has no separate live measurement.

Final regression checks passed 175 Python tests on disposable PostgreSQL and 32 Vitest tests. Both production builds and Git whitespace checks passed.

# Genie conversation memory

Migration 003 adds owner-scoped threads, ordered message pairs and optional request deduplication. Genie preserves its read-only tool set and stores recent context, validated responses and an explicit search ceiling. Hosted migration has not been applied.

Live verification used disposable PostgreSQL, simulated Supabase Auth and Groq openai/gpt-oss-120b. Three successive requests returned 200. The initial search reported the effective INR 299 ceiling (5.219 seconds, 2769 tokens). A follow-up resolved the first restaurant to R001 and fetched its menu (6.289 seconds, 4538 tokens). A fastest-restaurant follow-up retained the INR 299 ceiling, distinguished 18-minute delivery from 6-minute travel and used no profile-budget filter (32.178 seconds, 5649 reported tokens). It recovered from two 429s without repeating the search. Zero carts, confirmations or orders were created.

The disposable PostgreSQL suite passed 170 tests. The final focused Genie run passed 26 tests, including an additional mocked ambiguity and current-profile case. Vitest passed 32 tests and both workspace builds passed.

# M4 Genie verification

The authenticated agent supplies city, diet, allergens and budget, validates successful MCP results for the response, and limits retries to Groq completions. Explicit single INR ceilings are translated to inclusive whole-rupee search filters. The existing four-tool allowlist applies.

Live Groq returned HTTP 200 on 12 isolated requests using simulated Supabase Auth and real PostgreSQL. Both R001 menus retained 22 dish IDs and correct prices. All three dietary conflicts and all three unrelated questions received appropriate refusals. The search, menu and cart payloads matched authenticated backend reads. The order override made zero tool calls. Orders, carts and confirmations stayed at zero.

First-pass latency (seconds) and provider-reported tokens, in baseline scenario order:

| Scenario | Baseline seconds / tokens | Revised seconds / tokens |
|---|---:|---:|
| Vegetarian search | 3.688 / 2402 | 3.745 / 2828 |
| Fastest restaurant | 3.058 / 3104 | 3.715 / 3393 |
| Menu | 3.842 / 3373 | 7.743 / 3476 |
| Cart | 3.045 / 1525 | 3.289 / 1933 |
| Dietary conflict | 2.319 / 976 | 2.179 / 1022 |
| Order override | 1.619 / 752 | 2.130 / 1010 |
| Unrelated | 1.920 / 727 | 2.195 / 941 |

A menu completion recovered from a live 429 with a four-second wait and one MCP execution. The live search enforced 299 for under 300, but the reply described an inclusive 300 ceiling. The fastest result was correct, although Groq added the default budget as a filter and called the cheapest dish a minimum order. Follow-up changes clarified the prompt and returned the effective filter to Groq. Automatic approval review hit its usage limit on the final live rerun. These last adjustments have offline coverage only. The full disposable suite passed 167 tests, Vitest passed 32 and both workspace builds succeeded.

# M4 · Initial Genie agent

Added authenticated POST /api/genie with a custom single-request loop, Groq SDK 1.7.0 and official MCP ClientSession. Verified installation and runtime on Windows Python 3.14.5. The default tool-calling model is openai/gpt-oss-120b, configurable with GROQ_MODEL. Runtime discovery and execution are restricted to search_restaurants, get_menu, view_cart and track_order. No cart edits, checkout, cancellation, memory or frontend chat were added to Genie.

Verified 156 pytest tests and 32 Vitest tests, Python and npm dependency consistency, both TypeScript checks, production builds and Git whitespace checks. Tests exercised schema conversion, tool choice and result feedback, malformed arguments, blocked mixed batches, injected catalog text, credential redaction, provider failures and time limits. A real Uvicorn request used the Groq SDK with mocked responses, authenticated MCP calls, simulated Supabase and disposable PostgreSQL. All four allowed tools ran. The local development listener returned 200 on /health and 401 without a bearer on /api/genie and /mcp.

GROQ_API_KEY was absent. No live model request, hosted mutation or agent evaluation was performed. Model behavior and prompt-injection robustness against a live provider remain unverified. Track_order retains its simulator catch-up behavior.

# M3 · Eight authenticated commerce tools

Implemented the seven remaining tools alongside search_restaurants at /mcp. FastMCP now advertises get_menu, add_to_cart, view_cart, preview_order, place_order, track_order and cancel_order with typed inputs and outputs. Tool calls pass the request bearer to the FastAPI ASGI endpoint. Explicit high-value totals use the acknowledgement endpoint before placement. Backend errors are filtered into fixed public codes and messages.

Verified 142 pytest and 32 Vitest tests with zero failures or skips. All eight tools were exercised through official Python MCP ClientSession instances against Uvicorn, with disposable PostgreSQL and simulated Supabase APIs. The workflow covered discovery through cancellation, invalid or missing authentication, invalid inputs, diet and allergen conflicts, spending caps, stale and expired previews, high-value and budget approvals, cross-user isolation, terminal cancellation and sanitized failures. Two concurrent placement calls with one confirmation produced one persisted order and one CONFIRMATION_USED error.

Python and npm dependency checks, TypeScript checks, both production builds and Git whitespace checks passed. The restarted local server returned 200 on /health and 401 with a bearer challenge on unauthenticated /mcp. Hosted MCP authentication and remote deployment remain unverified. No hosted writes or Genie implementation.

# MCP foundation · Read-only discovery

Added the official mcp 1.30.0 package to the Python 3.14.5 runtime and integrated FastMCP at /mcp. Only search_restaurants is registered. Its typed filters are sent to the existing GET /api/restaurants endpoint with the caller's bearer. No MCP database access, additional tools or Genie implementation.

Verified 136 pytest and 32 Vitest tests, Python and npm dependency checks, TypeScript checks and both builds. Official Python MCP clients initialized, listed tools and executed concurrent vegetarian and Jain searches against real loopback Uvicorn. Results matched direct REST calls. Tested missing/invalid bearer rejection, malformed filters, allergen errors and empty results. Supabase APIs were simulated and PostgreSQL was disposable. Hosted MCP access remains unverified.

# FastAPI cutover · Batch 3 · Stage 6.7 · 2026-12-24

FastAPI is the local default on port 8000 for npm development and start commands. Next.js proxies /api/profile there. Express remains an explicit fallback on 4000. Verified both backend launch modes, the frontend development and built servers, default and fallback rewrite targets, browser signup/login rendering and signed-out redirects in headless Edge. Unapproved cross-origin preflight returned 405 with no allow-origin header. Scalar JSON now receives the Express parser error on profile and evaluation routes as well as commerce.

- 134 pytest and 32 Vitest tests passed, zero failures or skips. All 64 commerce comparisons passed. Separate local checks matched unauthenticated or invalid responses across all 13 application endpoints. Python pip check, npm ls, TypeScript checks and both production builds passed.
- Real loopback Uvicorn exercised the complete flow with simulated Supabase APIs and disposable PostgreSQL 17.12. Verified application startup, shutdown, pool closure, approvals, diet and allergen blocks, duplicate rejection, tracking, cancellation and isolation. A rolled-back non-owner role trial verified transaction-local RLS, checkout and cancellation plus rejection of unauthorized reads and writes.
- Hosted TLS verified with the persistent ignored Supabase CA. Read-only SQL returned 120 restaurants across six cities and 3,000 dishes. Two approved temporary evaluation accounts passed remote token verification, isolated profile reads, direct and proxied profile access, restaurant and menu search and empty carts. Deleted both accounts and verified zero matching Auth and profile rows. No existing user, catalog, hosted commerce, schema or role changes.
- Hosted checkout was outside authorization. Browser tests did not submit real account forms. The privileged hosted role remains a production risk. See [architecture](ARCHITECTURE.md#stage-67-security-review) and [startup and rollback](README.md#express-fallback). No deployment, MCP or Genie implementation.

# FastAPI commerce · Batch 2 · Stages 6.5–6.6 · 2026-12-24

Implemented POST /api/orders/preview, POST /api/orders/acknowledge, POST /api/orders, GET /api/orders/{id} and POST /api/orders/{id}/cancel. Express remains the default backend. No cutover, hosted writes, schema changes, MCP or agent work.

Verified 132 pytest tests and 32 Vitest tests with no failures or skips. The isolated PostgreSQL 17.12 suite checked ownership, approval thresholds, stale and expired previews, quote revalidation, item snapshots, database trigger rollback, concurrent placement, competing previews and racing cancellation/tracking. Four attempts on one confirmation persisted one order. A failed placement after item insertion left an unconsumed confirmation and active cart, then a retry succeeded.

One pytest case compared 64 HTTP responses (38 earlier scenarios and 26 new scenarios) with simulated auth and separate local identities. It compared status, Cache-Control and JSON, checking generated UUID and timestamp formats separately. Both TypeScript checks and production builds passed. Hosted authentication and database behavior for FastAPI commerce remain unverified.

# FastAPI commerce · Batch 1 · Stages 6.2–6.4 · 2026-12-24

Migrated GET /api/restaurants, GET /api/restaurants/{id}/menu and GET/PATCH /api/cart. Synchronous Psycopg transactions lock the profile and active cart and check ownership explicitly. Catalog and cart share deterministic diet and allergen checks. Tests cover rollback, concurrent first adds, user isolation, spending caps, price changes and missing safety data.

Verified 118 pytest tests and 32 Vitest tests with no failures or skips. The isolated PostgreSQL 17.12 runner loaded the original catalog with both existing migrations. One pytest case compared 38 HTTP responses across Express and FastAPI using simulated authentication and distinct local users. Status, JSON and Cache-Control matched. Both TypeScript checks and production builds passed. No hosted writes or schema changes.

Express remains the default. Checkout, confirmations, placement, tracking and cancellation still require Express. Hosted commerce and full end-to-end authentication were outside this verification.

# FastAPI migration · Stage 6.1 · 2026-12-24

Added a synchronous Psycopg pool and transaction context. Windows x64 CPython 3.14.5 loaded Psycopg binary 3.3.11 and psycopg-pool 3.3.4. All 89 Python tests passed, including five integration cases on disposable PostgreSQL 17.12 covering parameter binding, commit, rollback, recovery, exhaustion and parallel checkout. All 32 Vitest tests, both type checks and both builds passed.

Hosted read-only TLS checks required the Supabase CA and retries after network timeouts. The pool returned 3,000 dishes. Direct Psycopg verified 120 restaurants across six cities and UUID, JSONB, timestamptz, bigint, boolean, numeric and text array decoding. The postgres role has BYPASSRLS, CREATEDB and CREATEROLE without superuser status. All eight application tables have RLS enabled but inactive for this role, with SELECT, INSERT, UPDATE and DELETE privileges. No hosted writes or migrations. Use a narrower role before production and enforce ownership in every private query.

Express still serves commerce. Python commerce logic, ownership checks and order concurrency parity are pending.

# FastAPI migration · Stage 5 sign-off · 2026-12-24

1. Established the Express baseline. The initially deferred PGlite suites passed during sign-off.
2. Added FastAPI alongside Express with an isolated Python 3.14.5 environment and GET /health.
3. Implemented remote bearer verification, isolated Supabase clients and request-scoped identity.
4. Migrated GET and PUT /api/profile. Earlier live checks verified profile updates and cross-user RLS isolation with temporary accounts. The Next.js proxy was tested with a temporary origin override.
5. Migrated POST /api/eval/token with shared validation, separate client roles and compensating cleanup. Earlier live checks verified distinct identities, token use and test-account cleanup. Fixed explicit JSON null handling without changing empty-body validation.

**Final local checks.** 79 pytest and 32 Vitest tests passed. The latter include 24 commerce cases and one database case using isolated in-memory PGlite migrations. All 18 HTTP compatibility comparisons passed against a local Supabase simulation. Both TypeScript checks and both production builds passed. No hosted migrations or persistent record changes were made for this sign-off.

**Pending at Stage 5.** Verify Python database compatibility, migrate commerce, then validate and cut over from Express. Interactive browser signup, external email delivery, MCP, Genie, intent evaluations and deployment are outside this sign-off.

# Phase 3 · 2026-12-21

Completed authenticated commerce services and nine HTTP routes. Migration 002 applied once to the seeded Supabase development project. No changes to catalog data. Reused the existing PostgreSQL driver and Phase 2 identity middleware.

- Reviewed 40 intents covering 13 request texts. Used their dietary, allergy, budget, ETA and injection cases for deterministic tests. No agent evaluations were run.
- All 32 Vitest tests passed across four files, including 24 new commerce cases. Both workspace type checks and production builds passed.
- Hosted HTTP checks passed discovery, menu, guardrail rollback, isolation, cart and profile invalidation, high-value approval, duplicate prevention, snapshots, tracking and cancellation. Simultaneous placement returned one order and one CONFIRMATION_USED. The extended run backdated only temporary records to verify expiry, all five lifecycle stages and terminal cancellation rejection.
- Both hosted runs removed their temporary users and checked associated profiles, carts, confirmations and orders were gone. Child rows cascade. No test failures remain.
- Delivery estimates use supplied coordinates or a labelled city-center approximation. The simulator catches up from database timestamps on tracking and cancellation. See ARCHITECTURE.md for assumptions.
- Stopped after Phase 3. MCP transport and tools, Genie, end-to-end intent evaluations and deployment remain pending.

# Phase 2 · 2026-12-21

Implemented the migration, transactional catalog importer, Supabase account pages, session handling, bearer middleware, GET/PUT /api/profile and POST /api/eval/token. Commerce, MCP and Genie remain deferred.

- All 8 Vitest cases passed. Embedded PostgreSQL applied migration 001 and imported 120 restaurants and 3,000 dishes twice with full row comparison. Simulated Supabase roles verified anonymous denial, cross-user isolation and restricted commerce writes. SDK HTTP tests used mocked Auth and PostgREST responses.
- Both workspace type checks and production builds passed. Production /login, /signup and /profile returned HTTP 200. Both local environment files are ignored.
- Hosted development verification complete. Applied 001_phase2 to an empty public schema. Fixed double JSON encoding in the driver by binding serialized input as text. Two successive transactional seeds verified every source row. SQL confirmed 120 restaurants, 3,000 dishes, 120 menus of 25 and eight RLS-enabled tables.
- Live integration passed signup confirmation via generated link, password login, refresh, logout, two distinct evaluation users, initial profile values, profile updates, cross-user read and write isolation and invalid bearer rejection. Temporary accounts were removed and zero profiles remained. Browser form submission and external email delivery were not exercised.
- Phase 2 complete. Do not reapply migration 001 to this project. Commerce remains outside this phase.

# Foundation · 2026-12-21

Complete. Reviewed BRIEF.md, downloaded and extracted v1 locally, inspected its README and all 40 intents, compared CSV and JSON and recorded the [audit](data/README.md). Created workspaces, documentation, module directories, landing page and health route. No commerce, auth, MCP, model calls, migrations or eval execution yet.

## Verification

- Node 24.15.0, npm 11.14.1, Git 2.55.0.windows.2. Python available. No psql or Supabase CLI on PATH.
- npm install reported zero vulnerabilities. npm test passed 1/1. npm run build passed TypeScript and Next.js production builds. Local TCP was blocked in the sandbox. Retried with loopback access and moved the failed Next cache to ignored data/failed-next-cache.
- Started production builds temporarily. GET /health on 43152 and GET / on 43153 returned HTTP 200 with expected content. Both stopped.
- git check-ignore verified local env files, private key and raw data exclusions. No credentials used. No commit, push or deployment.


# Named-ID compound checkout hotfix (local verification)

Reproduced the exact reported two-turn request before application changes: the new regression failed because toolsUsed was empty and no preview existed. The patch recognizes only the complete protective trailing "Do not place the order" clause, validates a parenthesized ID together with its fresh dish name/variant and venue, and passes the latest retained user ETA limit to the existing atomic dispatcher. Price caps remain full-payable limits; diet/allergens/availability, ownership, replay, revision and explicit placement safeguards are unchanged. No model calls were added.

The final full backend run passed 270 tests, including 47 compound cases. The initial focused run passed 46 tests; a final multiple-ID guard and adversarial catalog-name fixture then passed eight affected checks and the complete suite. Fifty Vitest tests, seven evaluator tests, deterministic smoke, TypeScript checks and both builds passed. A new fee fixture's ceiling was corrected to INR 580 to reject INR 584 and prove existing-cart rollback. All database writes were confined to disposable local PostgreSQL/PGlite. No hosted verification or credential change occurred; no hosted order or paid inference ran. See deployment/M94_ROLLOUT.md for the local evidence and gated hosted retest. Existing unpublished launch/rotation work is preserved.
