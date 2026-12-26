# M8.5 pre-deployment verification

The hosted schema blocker recorded below was subsequently resolved under M9.2 approval. See database/preparation/M92_VERIFICATION.md for the executed migration, backup/restore and real hosted Auth/isolation evidence. Public deployment/client checks remain separate gates.

Recommendation: **NO-GO for production deployment**. Local production integration passed, but the configured hosted database lacks required conversation/safety schema. No application source changes were necessary.

## Executed evidence

| Check | Actual result and scope |
|---|---|
| Production application | Built both workspaces; started Next.js with next start on port 3005 and Uvicorn without reload. A test-only HTTP proxy on port 18085 connected the production frontend to isolated services. The normal production build was restored afterward. |
| Real Chrome journey | Headless installed Chrome controlled through CDP. Signup, profile edit, discovery, chat, deterministic ordering preview, conversational less-spicy swap, explicit confirmation, order tracking, cancellation, reload/history restoration, logout and login passed. Auth responses were simulated; Groq completions were scripted. Commerce, conversation persistence, validation, approval and order transitions used real FastAPI and disposable PostgreSQL with migrations 001-004. |
| Browser cart/menu | Menu dialog retrieval, rendered Add button, increment to quantity 2, removal and empty-cart state passed. |
| Responsive/themes | Inspected screenshots at 1440x900 and 390x900 in light and dark themes. Theme selection used the real appearance control. All four had no horizontal overflow. Mobile cart drawer and native Escape dismissal passed. |
| Browser errors | Offline menu request displayed the connection error; restoring connectivity and Try again recovered the menu. A browser request with an invalid bearer returned 401. Hosted session expiry and live email confirmation were not exercised. |
| Independent MCP client | Official MCP ClientSession and Streamable HTTP transport ran test_mcp_workflow_and_isolation and test_mcp_checkout_safety over real loopback HTTP, with independent users. All eight tools completed their workflow; tests cover isolated carts, quantity, pricing, diet/allergen conflicts, invalid confirmations, high-value acknowledgement and order operations. |
| Automated checks rerun | 49 Vitest tests passed, TypeScript checks passed, workspace production builds passed. Reused the M8 evidence of 221 passing backend tests and seven scoring/diagnostic tests because application source did not change. |
| Secrets/dependencies | Configured Groq key, Supabase service credential and DATABASE_URL occurred in zero frontend static JS chunks. Git tracked no .env.local, private key or PEM files. Root/frontend .env.local and the CA path are ignored. npm audit --omit=dev reported zero advisories. This scan covered configured current private values, not every conceivable historical secret. |
| Hosted read-only PostgreSQL | Real configured database connected using app/database.py TLS policy inside SET TRANSACTION READ ONLY. Catalog counts were 120 restaurants and 3,000 dishes. Current role had rolsuper=false and rolbypassrls=true. public.conversations and effective_conversation_food were absent. No hosted migrations, Auth provisioning or record writes occurred. |

Screenshots and local harnesses are ignored under evals/runs/m85*. Earlier fixture attempts needed corrected port routing, asynchronous waits, CORS preflight responses and dialog selectors. These were verification-harness issues. The successful final browser sequence and independent client checks are the evidence reported above. No paid inference ran. The browser tested the production frontend and application code with test-only Auth/provider transports, rather than a fully live provider deployment.

## Remaining gates by severity

- **P1 deployment blocker:** hosted conversation and safety schema is absent. Verify the migration ledger and apply the required reviewed migrations only after explicit hosted approval. Then check ownership policies, triggers, functions and application compatibility.
- **P1 verification blocker:** real Supabase signup/login/refresh/confirmation and protected commerce against the final hosted schema require approved isolated accounts. Test actual public HTTPS /mcp through Inspector, Cursor or Claude, including token provisioning and explicit approval. Official-client local success does not establish public reverse-proxy or named-assistant behavior.
- **P1 security risk:** the configured SQL role bypasses RLS. Private commerce queries depend on explicit ownership checks. Local regressions cover isolation. Review the existing least-privilege proposal and permission tests before general exposure; changing the hosted role needs approval. TLS remains verify-full and private credentials must stay server-side.
- **P2 competition readiness:** broader natural-language completion remains partial, documented in M7.4. Streaming is G1 in BRIEF.md. Cost measurement and repository visibility/creation-date eligibility remain unverified. No new live quality score is claimed.

## Manual deployment checklist

1. Approve and verify hosted schema updates in a development/staging Supabase project. Provision the CA and environment variables separately. Review the runtime SQL role and public evaluation-token provisioning exposure.
2. Build with the actual backend API_ORIGIN. Set backend API_HOST=0.0.0.0, platform PORT, exact MCP_ALLOWED_HOSTS and HTTPS MCP_ALLOWED_ORIGINS. Configure Supabase redirect URLs for the frontend. Run npm.cmd run build, npm.cmd start -w apps/backend and npm.cmd start -w apps/frontend locally, or equivalent platform commands.
3. With an explicitly authorized isolated account, sign up, confirm email, log in, edit profile, search food, open a menu, add and change quantity, swap an item, preview, and approve the displayed total. Track and cancel while eligible. Reload chat history and log out. Repeat in mobile layout and both themes.
4. Verify a second user cannot access the first user's cart, confirmation, conversation or order. Try stale previews, allergy/diet conflicts, explicit caps, default-budget consent and high-value acknowledgement. Use disposable records only.
5. From a named independent assistant/Inspector, get a token from POST /api/eval/token, connect to public /mcp, discover eight tools, and run the same approval-bound workflow. Check proxy headers, TLS, errors and shutdown behavior.
6. Approve a bounded live Groq smoke separately. Confirm the public repository and submission URLs meet BRIEF.md and retain honest evaluation disclosures.

Production approval remains blocked by these external gates. No P0 local application defect was found. Local test servers were stopped and no application or environment source files were changed.
