# Family Center V2 — Amvera deployment gate

This branch is configured for a controlled cutover on the **existing paid Amvera service**. It does not create another service and does not change `main`. A successful process start is a technical smoke test, not acceptance of full production parity or data migration.

## Current status

- [x] Independent `app/v2` namespace and app factory.
- [x] Versioned HMAC session token primitives.
- [x] CSRF-protected login and logout endpoints.
- [x] Password verification with legacy bcrypt compatibility and hash upgrade.
- [x] Server-side session records with expiry and revocation.
- [x] Dashboard API requires an authenticated, non-revoked session.
- [x] Sign-in UI wired to the v2 auth and dashboard endpoints.
- [x] Persistent login throttling / abuse protection.
- [x] V2 Alembic chain; CI tests upgrade to head and downgrade to base on disposable SQLite.
- [x] Core V2 task, calendar, finance, shopping, recipes and meals APIs have automated API/domain coverage (not full feature parity).
- [x] V2 desktop/mobile browser E2E covers Chromium login, theme, dashboard, task creation, section navigation, selected-section persistence, mobile viewport, logout and session revocation.
- [x] Startup fails closed in staging/production if the session secret is weak/missing, secure cookies are disabled, or the default local database URL is used.
- [x] `/healthz` liveness and `/readyz` database readiness probes.
- [x] SQLite backup/verify/restore utility with non-overwrite behavior and CI coverage.
- [x] `amvera.yml` on this branch runs `alembic upgrade head` before `uvicorn app.v2.main:app`; CI checks the entrypoint and persistent mount.
- [ ] Backup and restore rehearsal against the actual Amvera `/data` storage.
- [ ] Confirm existing service settings, HTTPS, persistent `/data` mount and required `FC_*` environment variables.
- [ ] Deploy V2 to the existing service and verify live health/readiness endpoints and mobile smoke test.
- [~] Identity/family preflight and an explicit transactional identity-only importer are implemented and covered by CI; the importer has not been run on real data.
- [ ] Complete legacy-to-V2 domain mapping, import dry runs, real-data reconciliation and verified rollback.
- [~] Complete legacy parity: finance/tasks/shopping remain partial. V2 has a vehicle API and UI (multi-vehicle profiles, logs, maintenance rules and cost summaries) plus chat REST APIs and UI (rooms, messages, history pagination and search). These are initial V2 workflows, not yet verified as full legacy parity; chat now refreshes newly arrived messages with lightweight visible-panel polling that preserves scroll position and avoids replacing the message list; it still has no WebSocket/push delivery, and both modules require migration/reconciliation of legacy records and broader end-to-end coverage.

## Existing Amvera storage and database isolation

The legacy application uses `/data/family.db`. V2 must use the separate database file `/data/family-center-v2.db` through:

```text
FC_DATABASE_URL=sqlite:////data/family-center-v2.db
```

Never point V2 at `/data/family.db`, never run V2 migrations against the legacy database, and never delete or replace the legacy file. Both files may reside on the same persistent `/data` volume, but they are separate databases.

Before switching the existing service, create and verify a non-overwriting backup of `/data/family.db` and retain the current branch/configuration so rollback is possible. Full step-by-step instructions are in `docs/V2_AMVERA_PREVIEW_SETUP.md`.

## Required V2 environment

For the existing HTTPS Amvera service configure:

- `FC_ENV=production`
- `FC_DATABASE_URL=sqlite:////data/family-center-v2.db`
- `FC_SESSION_SECRET` — unique cryptographically random secret, at least 32 bytes; never commit or share it.
- `FC_TIMEZONE=Europe/Moscow` (or the family-selected timezone).
- `FC_COOKIE_SECURE=1`
- `FC_SESSION_TTL_SECONDS=1209600`

Keep legacy environment variables during initial rollout so the previous branch can be restored without reconstructing its settings.

## Data and feature limitations

V2 initializes an independent database. A guarded, identity-only importer now exists for local copies and preserves legacy user IDs and compatible password hashes, but no production import has been performed. Finance, shopping, tasks, calendar, health, vehicles, chat, birthdays, recipes, meals and English data still have no complete reviewed importer. Legacy users cannot sign in to a deployed V2 instance until the identity import and remaining domain mappings are reviewed and executed. Vehicle management and chat are no longer wholly unported: V2 includes basic vehicle API/UI workflows and chat room/message REST API/UI workflows. However, chat currently uses periodic foreground polling rather than WebSocket/push delivery, legacy records are not imported, and full parity for vehicles, finance, tasks and shopping has not been established.

Therefore a live V2 process may be used only as a limited technical/test rollout with synthetic data. Do not represent it as a complete replacement or enter real family, financial, health or child information before migration and privacy review.

## Production acceptance gate

Do not declare the migration complete until all of the following are true:

1. A verified backup and restore rehearsal has been completed against the actual Amvera storage.
2. Legacy-to-V2 mapping and dry-run import have been reviewed.
3. Users, family records and supported module data have been imported and reconciled, including financial balances and record counts.
4. Feature parity gaps are either closed or explicitly accepted by the owner.
5. Mobile E2E, authorization, session, persistence, backup/restore and rollback checks pass against the deployed service.
6. The owner explicitly approves the final production cutover.

Never run `Base.metadata.create_all()` against a hosted production database. Schema creation and changes must be delivered through reviewed Alembic migrations.
