# Runtime credential recovery and exposed-secret rotation

Status: the approved runtime password reset committed once; unchanged privileges, RLS and TLS passed. Render cutover and 25 public post-cutover checks passed, and the one approved simulator order was placed/tracked/cancelled/cleaned. That order approval is now consumed. Other credential rotations remain unapproved and block final public-launch sign-off.

## Completed password-only recovery

The approved transaction committed once at 2026-12-26T21:08:08.057660Z. A 48-random-byte password was stored only as a CurrentUser-DPAPI-protected connection value in ignored secrets/backups/m94-recovery/runtime-url.dpapi. Its directory owner/access was verified for the actual Windows user and SYSTEM; an initial sandbox-account ACL problem stopped before password generation or any ALTER ROLE and was corrected before execution.

Authentication passed on its first verification attempt: effective and session role twiggy_runtime, no administrative/RLS-bypass flags, active client TLS with verify-full and the expected CA. The full permission fingerprint stayed `509ca93479ac880c6515fc74289e3f312428ae73e3d8cebc7dc43adfcd620bfc` before, within and after the transaction. No other password, permission, schema or role attribute changed. Do not rerun the password reset.

Ten further real hosted checks passed with two disposable evaluation users and a single pooled connection: each owner saw only its profile; commit and rollback cleared identity; cross-user insertion and Auth-table access were denied; catalog reads worked; cleanup removed both accounts and owned records. Evidence remains ignored under evals/runs/m94-recovery/execution.json and rls-verification.json. No inference or order occurred.

The user replaced Render DATABASE_URL using the new private clipboard helper and supplied commit ca8ef108ecb5dd8ddd2a170d6eff323e30ed1d17. A correlated public commerce request now appears as twiggy_runtime. The historical helper and .env.runtime.local still refer to obsolete/privileged values and must not be used as runtime credentials. Clipboard checking after deployment found it no longer contained the recovered value and left unrelated contents unchanged.

The 25 public checks exercised all eight MCP tools through an independent official client over HTTPS. The compound follow-up returned D2114 quantity one, total INR 272, hard limit INR 300, pending approval and an identical replay; approval=false was rejected. Its supplied prior recommendation was seeded only for the temporary account from a validated public menu; no original first-turn inference is claimed. The separately approved order used the lowest-price suitable catalog candidate D2701/R109, quantity one, final INR 92, with explicit confirmation. Tracking/cancellation succeeded, consumed-confirmation replay failed, and SQL verified exactly one cancelled order. The test account and owned records were removed; catalog fingerprints stayed unchanged. Raw evidence is ignored under evals/runs/m94-post-recovery/.

## Verified preconditions

Fresh read-only inspection matches the verified M9.4 permission snapshot exactly. The secret-free canonical snapshot SHA-256 is `509ca93479ac880c6515fc74289e3f312428ae73e3d8cebc7dc43adfcd620bfc`. Raw metadata is ignored under evals/runs/m94-recovery/.

- twiggy_runtime is LOGIN, NOINHERIT, NOSUPERUSER, NOCREATEDB, NOCREATEROLE, NOREPLICATION and NOBYPASSRLS.
- It owns zero objects and belongs to zero other roles. Its password expiry is unrestricted; there are no role-specific settings. All ten application tables have RLS enabled and all ten runtime policies match the verified rollout.
- Grants remain those in runtime-role.sql: catalog/application reads; required cart/order/confirmation/conversation inserts; limited column updates; cart-item/conversation deletes; effective_conversation_food execution. Catalog ID UPDATE exists only for row locking, with WITH CHECK false preventing writes.
- Public-schema creation, Auth reads, catalog-content updates and profile-diet updates are denied to the runtime role.
- The current maintenance role has ADMIN OPTION on twiggy_runtime. No permission correction, role recreation or migration is necessary.
- The supplied Render DATABASE_URL authenticates as the privileged maintenance postgres role. The old protected restricted connection fails authentication. These are separate facts; neither justifies deploying an administrative fallback.

## Exact operation proposed for approval

The only persistent hosted mutation in the password reset is ALTER ROLE on the existing twiggy_runtime password. This is an approval template; the placeholder is never a real password and must not be executed literally.

```sql
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
ALTER ROLE twiggy_runtime PASSWORD '<generated SCRAM-SHA-256 verifier>';
COMMIT;
```

After approval, generate 48 random bytes with Python secrets.token_urlsafe(48). Store the resulting percent-encoded pooler connection value using Windows CurrentUser DPAPI under ignored secrets/backups/m94-recovery/runtime-url.dpapi, with filesystem access limited to the executing user and SYSTEM. Verify protected-file recovery in memory before altering the role. Do not overwrite historical artifacts or print passwords, connection strings, verifiers or key material.

Use the existing maintenance connection over verify-full TLS. Reconfirm target and the permission snapshot immediately before the change. Use libpq encrypt_password with algorithm scram-sha-256, and psycopg.sql.Literal for the verifier in the single fixed-target ALTER ROLE statement. No plaintext password is sent as SQL. Disable client query/debug logging; treat the verifier as sensitive too. No GRANT, REVOKE, CREATE ROLE, policy, schema, membership, VALID UNTIL or role-attribute change is included.

Compare the full secret-free permission snapshot again before commit and after commit. Stop on drift. A transaction failure restores the previous password automatically. A post-commit login failure must not trigger another reset, permission expansion or administrative deployment fallback: retain the protected new credential, stop and investigate. Reverting to the previously unusable password is not a useful automatic rollback. Keep the previously verified encrypted database backups intact; do not restore application data for a password-only failure.

## Gated recovery and rollout after approval

1. Reset only the password as above, once. Permit bounded authentication retries for pooler verifier refresh (up to five connection attempts with 0/2/5/10/15-second delays); never blindly repeat ALTER ROLE.
2. Connect through the application's open_pool/transaction helpers using the new protected URL and the Supabase CA. Confirm current_user and session_user are twiggy_runtime; no administrative flags, object ownership, memberships or extra grants; client TLS active with sslmode=verify-full. The local CA path maps to Render's /etc/secrets/supabase-ca.pem; this does not require disabling verification.
3. Verify unbound private reads fail closed, denied administrative/catalog/profile-field operations, and unchanged grants/RLS. Use at most two fresh disposable evaluation identities for ownership and single-connection commit/rollback isolation tests. Touch only their records and clean up both accounts. No existing user data is modified.
4. Guide the user to replace only Render DATABASE_URL using a private clipboard helper reading the newly protected value. Clear the clipboard afterward. Keep the CA path and security settings. The old m94_copy_runtime_url.ps1 reads the obsolete artifact and must not be used for recovery. Keep local maintenance configuration separate; never copy it back into Render. Store an independent encrypted password-manager copy for recovery outside this Windows account.
5. Redeploy the existing ca8ef10 implementation without adding features. Verify the deployed secret independently with current_user and correlate a public cart request to the expected runtime database session. Check application driver TLS, public health, real authentication/evaluation profiles, MCP discovery/read tools and frontend proxying. Do not infer client TLS solely from database-side pg_stat_ssl.
6. Recheck the deterministic compound request and replay/approval boundary without inference. Only after every runtime security gate passes, use the existing approval for exactly one simulator-only order: lowest-cost suitable available dish, quantity one, authoritative final total at most INR 300. Explicitly confirm, track, cancel promptly while allowed and verify one persisted cancelled order. Do not replay an uncertain placement; reconcile owned database state first. Clean up only the recorded temporary accounts and their records.

No Render purchase/upgrade, hosted migration, new permission, paid inference or other credential rotation is included in this password-reset approval.

## Coordinated rotation plan — separate approval required

Known sensitive material includes the exposed Groq key and the maintenance password identified by the user. The local Supabase administrative key is a modern secret key; include it in the coordinated plan if it was visible, or rotate it conservatively with explicit approval. The original screenshot's full contents are not available for independent confirmation; do not send another screenshot containing secrets.

| Credential | Proposed change after separate approval | Consumers and verification | Revoke old value |
|---|---|---|---|
| Groq API key | Create a replacement key in GroqCloud. | Update Render and ignored local provider configuration; redeploy. Validate authentication without paid inference if a suitable endpoint is supported; any paid inference needs its own approval. | Delete the exposed key after replacement validation; if active abuse is suspected, request approval for immediate revocation and temporary Genie unavailability. |
| Supabase administrative secret, if exposed or conservatively approved | Create a new named modern secret key, not a JWT signing-key rotation. | Update only backend SUPABASE_SECRET_KEY and protected local maintenance/test configuration; restart. Validate approved disposable evaluation provisioning/cleanup. Never put this key in Vercel or browser variables. | Revoke/delete the old named secret after all known consumers are switched; verify it is rejected. |
| Maintenance postgres password | After Render is verified on twiggy_runtime, reset the managed database password using the Supabase-supported dashboard workflow. | Inventory maintenance scripts, CI, tools and other direct postgres clients first. Save the new value privately; update only those consumers. Verify maintenance TLS and unchanged application runtime access. | Confirm old credentials fail after pooler refresh. Password changes do not terminate existing sessions: identify and request approval to close only stale application/admin sessions; do not broadly terminate platform or other-user sessions. |
| Other screenshot-visible secrets | Inventory by credential name only and obtain explicit provider-specific approval. | Update each actual consumer, validate and record a secret-free completion ledger. | Revoke old credentials and verify rejection. Do not assume a screenshot exposed an unobserved JWT signing key. |

Order: recover and cut over the restricted runtime first so maintenance rotation cannot strand the application; coordinate Groq and any exposed Supabase secret replacement/revocation promptly without waiting for paid inference. Rotate the maintenance password next in a controlled window and reconcile old privileged sessions. Each provider mutation, revocation and targeted session termination needs explicit approval; this document is not that approval.

Publishable Supabase keys and project URLs are intentionally public and do not require rotation merely because they were visible. Modern secret-key rotation does not require rotating Auth JWT signing keys or invalidating every user session. No Auth signing-key rotation, broad user logout or unrelated public-key replacement is proposed.

After approved rotations, update ignored local copies, provider secret stores, password-manager entries and recovery helpers; retire obsolete plaintext copies only with authorization. Retain encrypted backups with restricted access and label superseded credentials unusable. Scan tracked files and staging diffs without printing secret matches. Screenshots, raw runs, connection files and DPAPI artifacts stay excluded from Git.

## Sources

- [PostgreSQL ALTER ROLE](https://www.postgresql.org/docs/current/sql-alterrole.html) and [psql password handling](https://www.postgresql.org/docs/18/app-psql.html).
- [Supabase connection/password guidance](https://supabase.com/docs/guides/database/connecting-to-postgres), [pooler caching and existing sessions](https://supabase.com/kb/troubleshooting/managing-existing-sessions-and-pooler-caching-after-database-password-rotation-946000), and [API key rotation and classifications](https://supabase.com/docs/guides/getting-started/api-keys).
- [Groq key management](https://console.groq.com/keys) and [environment-based configuration](https://console.groq.com/docs/quickstart).
