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
- [x] V2 Alembic chain is present; CI tests upgrade to head and downgrade to base on a disposable SQLite database.
- [ ] Staging backup/restore rehearsal against the actual Amvera staging storage/database. Local SQLite backup/verify/restore tooling and CI tests are available in `scripts/v2_sqlite_backup.py`.
- [ ] Explicit legacy-to-v2 data mapping and dry-run import.
- [ ] Complete legacy parity: finance/tasks/shopping remain partial. V2 has health-record/reminder, home-inventory and English-progress modules, but their complete legacy parity and full real-data migration are not yet accepted. Chat/realtime and vehicle workflows remain unported.
- [x] Core V2 task, calendar, finance, shopping, recipes and meals APIs have automated API/domain coverage (this is not full feature parity).
- [x] Dedicated V2 browser-level mobile and desktop end-to-end tests (`scripts/v2_browser_e2e.py`): Chromium login, theme, dashboard, task creation, section navigation, selected-section persistence after reload, mobile viewport, logout and session revocation. Passed in CI run [51097278321](https://github.com/InJekT1/family-center/actions/runs/51097278321) on commit `f71d3980210af5a11c7e987f4783096349b19bce`.
- [x] Amvera staging secrets, HTTPS cookie configuration, dedicated database and persistent storage plan documented in `docs/V2_AMVERA_PREVIEW_SETUP.md` (actual Amvera service creation and configuration remain pending).
- [x] Staging/production startup now fails closed if the session secret is weak/missing, secure cookies are disabled, or the default local database URL is used.
- [x] `/healthz` provides liveness and `/readyz` performs a real database round-trip for readiness.
- [x] `scripts/v2_preview_preflight.py` checks staging-only environment, HTTPS cookies, secret length and writable preview storage without printing secrets.
- [x] `scripts/v2_sqlite_backup.py` supports non-overwriting SQLite backup, integrity verification and restore to a new path; CI tests verify data preservation.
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
