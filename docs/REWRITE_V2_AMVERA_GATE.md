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
- [ ] Persistent login throttling / abuse protection.
- [ ] Complete Alembic migration chain and tested rollback/backup procedure.
- [ ] Explicit legacy-to-v2 data mapping and dry-run import.
- [ ] Functional task, calendar, finance, shopping, menu, health and English modules.
- [ ] Browser-level mobile and desktop end-to-end tests.
- [ ] Production secrets, HTTPS cookie configuration, database and storage plan.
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

A staging deploy may begin only after CI is green on the exact commit, migrations are reviewed, and the staging database is isolated. Production replacement additionally requires a successful import dry run, data reconciliation, backup restore test, mobile E2E pass, and an explicit owner approval.

Never run `Base.metadata.create_all()` against the production database. Schema creation and changes must be delivered through reviewed migrations.

## Rollback

Keep the existing Amvera service, current branch and database intact until the v2 staging build is accepted. A rollback must switch traffic to the previous application and restore only from a verified backup if a schema change makes that necessary. Do not delete legacy branches or pull requests as part of deployment.
