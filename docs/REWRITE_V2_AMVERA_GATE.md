# Family Center v2 — Amvera deployment gate

This branch is an isolated rewrite preview. It is not a production replacement.

## Current status

- [x] Independent `app/v2` namespace and app factory.
- [x] Versioned HMAC session token primitives.
- [x] CSRF-protected login and logout endpoints.
- [x] Password verification with legacy bcrypt compatibility and hash upgrade.
- [x] Server-side session records with expiry and revocation.
- [x] Dashboard API requires an authenticated, non-revoked session.
- [x] Sign-in UI wired to the v2 auth and dashboard endpoints.
- [x] Persistent login throttling / abuse protection (`login_attempts`, HMAC-keyed counters, 15-minute lockout).
- [x] V2 Alembic chain is present; CI tests upgrade to head and downgrade to base on a disposable SQLite database.\n- [ ] Staging backup/restore rehearsal against the actual Amvera staging storage/database.
- [ ] Explicit legacy-to-v2 data mapping and dry-run import.
- [ ] Complete legacy parity: finance/tasks/shopping remain partial; health, English, chat/realtime, vehicle, home inventory and family status modules are not yet implemented in V2.\n- [x] Core V2 task, calendar, finance, shopping, recipes and meals APIs have automated API/domain coverage (this is not full feature parity).
- [ ] Dedicated V2 browser-level mobile and desktop end-to-end tests. The existing `scripts/browser_e2e.py` exercises the legacy app, not the V2 entrypoint.
- [ ] Amvera staging secrets, HTTPS cookie configuration, dedicated database and persistent storage plan.\n- [x] Staging/production startup now fails closed if the session secret is weak/missing, secure cookies are disabled, or the default local database URL is used.
- [ ] Backup restore rehearsal and production cutover/rollback plan.

## Required environment configuration

Do not put secrets in Git. For a future staging environment configure:

- `FC_ENV=staging`
- `FC_DATABASE_URL` — dedicated staging database, never the production DB during rehearsal.
- `FC_SESSION_SECRET` — cryptographically random secret, at least 32 bytes.
- `FC_TIMEZONE=Europe/Moscow` (or the family-selected timezone).
- `FC_COOKIE_SECURE=1` when HTTPS is enabled.
- `FC_SESSION_TTL_SECONDS=1209600`

The app must fail closed if the session secret is missing or weak. Do not copy the current production database into staging without a verified backup and a privacy-safe migration plan.

## Cutover conditions

A limited V2 preview may be deployed to a separate Amvera staging service after CI is green on the exact commit, the staging environment variables are configured, and the database/storage are isolated from production. This preview can be used to test implemented V2 modules on a phone; it must not be presented as full feature parity. Production replacement additionally requires a successful import dry run, data reconciliation, backup restore test, mobile E2E pass, and an explicit owner approval.

Never run `Base.metadata.create_all()` against the production database. Schema creation and changes must be delivered through reviewed migrations.

## Rollback

Keep the existing Amvera service, current branch and database intact until the v2 staging build is accepted. A rollback must switch traffic to the previous application and restore only from a verified backup if a schema change makes that necessary. Do not delete legacy branches or pull requests as part of deployment.
