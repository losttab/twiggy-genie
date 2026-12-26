# M9.2 hosted execution verification

**GO for deployment preparation.** The hosted schema blocker is resolved. Public production launch still needs the final platform/HTTPS/client checks described below.

## Approved operation and target

Executed only database/preparation/m91_conversations.sql, unchanged, as one transaction. SHA-256 before and after execution was `62a74d76d97f8e5686cb587d8927f4a7915c02755ec535e154c58c0568bd7fef`. Commit was confirmed at **2026-12-26 13:37:56 UTC**.

The database/user routing in root .env.local matched the configured Supabase project reference. Database was postgres, server PostgreSQL 17.12. The application connection enforced verify-full and libpq confirmed active client TLS. No other active client transaction was observed at the initial and immediately-before-execution gates. Fresh hosted schema matched the reviewed 001/002 baseline and contained no conversation objects. Original row fingerprints were checked again immediately before execution. No runtime role, original migration, catalog or connection configuration was changed.

The first diagnostic incorrectly treated pg_stat_ssl for the internal pooler/database connection as client TLS. The corrected check used libpq's client SSL flag and the application verify-full configuration; the internal hop reports SSL=false. Windows ACL SID syntax also needed correction before backup files were created. These were preparation-tool issues. No backup/restore failure was bypassed and no hosted write occurred before the prerequisites passed.

## Backup and restoration evidence

- A consistent custom-format pg_dump covered public and auth, including schema, data, ownership, ACLs, constraints and indexes. PostgreSQL 17.12 tools were obtained from the publisher and the archive matched its [published SHA-256](https://get.enterprisedb.com/postgresql/postgresql-17.12-4-windows-x64-binaries.zip.sha256).
- Backup archive size was **181,671 bytes**. Plaintext SHA-256 was `43c21e4998ea99da5a850f10441cc7b78ae81f8971db2b71f738e4ab1b5dfc1f`. The archive signature and pg_restore --list passed.
- The backup was held in memory, then persisted with AES-256-GCM encryption. Its key is Windows-DPAPI protected. secrets/backups/m92/ has inheritance disabled and exactly two access entries, for the executing user and SYSTEM. The temporary password file was removed. Credentials never appeared in command arguments or console output.
- Decryption, ciphertext/plaintext hashes and authenticated encryption were verified. The archive was restored with ownership and ACLs into a fresh disposable database. All **35 captured public/Auth table fingerprints** matched and restored constraints were validated. Local supporting roles/extensions were created only inside the disposable infrastructure. That cluster was stopped afterward.
- Backup, DPAPI key, archive listing, manifests and temporary-account ledgers remain ignored and access-restricted under secrets/backups/m92/. Raw diagnostic scripts/catalogs remain ignored under evals/runs/m92*. No backup material belongs in Git.

Recovery was rehearsed on this Windows account/machine. Off-machine recovery and provider backup/PITR availability were not established. DPAPI recovery depends on the Windows identity/key material; preserve that recovery path before relying on this as a disaster-recovery backup.

## Post-migration schema and data checks

Compared the hosted schema with the disposable 001-004 reference across columns/defaults/types/nullability, all constraints, indexes, RLS flags, policies, triggers, client grants, function definitions, invoker security, search_path and execution rights. All expected objects matched. Only CRLF/LF source line endings were normalized in function-body comparison; the executed SQL bytes remained unchanged.

Verified the two new tables, thirteen columns, eleven constraints, four indexes, two read policies and effective_conversation_food(uuid,text,text[]). No PUBLIC table grants exist on either new table. Authenticated users have SELECT only, and the safety function is denied to PUBLIC/anon/authenticated. The function's empty-conversation result retained the supplied saved diet and allergens.

Immediately after the migration, all **35 original public/Auth table fingerprints** were unchanged. After temporary-account checks and cleanup, all eight original application table fingerprints still matched. Catalog counts remained **120 restaurants / 3,000 dishes**. Profiles, carts, cart items, orders, order items and confirmations returned to their original zero counts. Both new conversation tables were empty after cleanup. Supabase may retain service audit events from the authorized Auth tests; those logs were not deleted.

## Real hosted application smoke

Executed **21 assertions**, using two fresh confirmed evaluation accounts through the existing FastAPI evaluation endpoint. The FastAPI TestClient exercised the real application lifespan and routes; Supabase Auth, PostgREST and PostgreSQL were live. This was not a public-network or browser test. GROQ_API_KEY was empty in the test process, so inference was disabled.

- Real evaluation-token provisioning, remote identity verification, profile access and invalid-token rejection passed.
- Added one known dairy dish to account A's cart and created a preview. Declaring no dairy returned the deterministic existing-cart conflict without inference. Replaying the same request returned the same persisted response.
- Account B could not retrieve A's message history. Real PostgREST RLS returned no rows for A's conversation or messages under B's token. B's cart remained empty.
- REST preview was blocked by ALLERGEN_CONFLICT. The mixed declaration retained dairy and added peanut, while the saved profile allergens stayed unchanged. The profile revision invalidated the older preview.
- Conversation messages persisted across an application restart. No orders were placed.
- Both account IDs were recorded immediately from the tokens generated by this run and verified remotely. Cleanup checked identity, creation time and evaluation email before deleting only those accounts through Supabase Admin. Cascades removed their application rows. A read-only final check found zero remaining owned records and unchanged original application data.

## Remaining risks and next gate

The SQL role remains non-superuser with BYPASSRLS, CREATEDB and CREATEROLE. Application-level ownership checks remain essential. This execution did not change roles or adopt the incomplete commerce-only restricted-role experiment. A dedicated runtime-role rollout needs separate review and approval.

Proceed to deployment configuration and staging smoke preparation. Before public launch verify platform environment/CA provisioning, public HTTPS health/Auth/evaluation/MCP routes, proxy headers, named assistant/Inspector interoperability and frontend redirect/session behavior. A new paid inference smoke requires separate authorization. Existing natural-language limitations and honest evaluation/cost disclosures remain in the M8/M7 reports. No application production code was changed and no Git staging, commit or push was performed.
