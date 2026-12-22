# Family Center V2 — isolated Amvera Preview setup

This runbook is for a **new, separate Preview service**. It must not replace or reconfigure the existing production service.

## 1. Create an isolated service

In Amvera, create a new service from repository `InJekT1/family-center` and branch `rewrite/family-center-v2`.

- Give it a distinct name such as `family-center-v2-preview`.
- Do not select `main` or the production service.
- Do not attach the production database, production volume, or production secrets.
- Keep the existing service and its `uvicorn app.main:app` command unchanged.
- For this Preview service only, set the start command to:

```bash
uvicorn app.v2.main:app --host 0.0.0.0 --port 80
```

The repository's current `amvera.yml` intentionally remains configured for the legacy production app. Do not edit it as part of this Preview setup.

## 2. Configure persistent storage

Mount a **new Preview-only persistent volume** at `/data`. The V2 SQLite database must live on that volume, not in the container's temporary filesystem.

Set the Preview database URL to:

```text
sqlite:////data/family-center-v2-preview.db
```

Do not reuse, copy over, or point to the legacy production database. Do not use the same volume for production and Preview.

## 3. Set Preview environment variables

Configure these in the Preview service's environment settings. Generate a unique random secret in the hosting dashboard; never commit it to Git or paste it into chat.

| Variable | Preview value |
|---|---|
| `FC_ENV` | `staging` |
| `FC_DATABASE_URL` | `sqlite:////data/family-center-v2-preview.db` |
| `FC_SESSION_SECRET` | Unique cryptographically random value, at least 32 bytes |
| `FC_TIMEZONE` | `Europe/Moscow` |
| `FC_COOKIE_SECURE` | `1` |
| `FC_SESSION_TTL_SECONDS` | `1209600` |

HTTPS must be enabled for the Preview hostname because secure session cookies are required in staging. If HTTPS is not active, do not weaken the cookie setting to make the app start.

## 4. Apply V2 migrations

Run from the repository root, against the Preview environment only:

```bash
alembic upgrade head
```

The migration environment reads `FC_DATABASE_URL`. Confirm that it resolves to the Preview-only database on `/data` before running the command.

Do not run `Base.metadata.create_all()` in a hosted environment. Do not run migrations against the production database.

## 5. Verify the service before sharing the link

Check these endpoints on the Preview hostname:

- `/healthz` — should return a healthy status and V2 version.
- `/` — should show the V2 login page.
- `/api/v2/meta` — should identify version `2.0.0` and environment `staging`.

Then verify in a private browser session:

1. Registration and login work.
2. Theme switching works.
3. Bottom navigation opens Today, Family, Shopping, Finance, and Development.
4. Create a test task and verify it remains after refresh.
5. Check the mobile layout at iPhone width; no horizontal page overflow.
6. Logout hides the dashboard and invalidates the session.

Use synthetic Preview data only. Do not enter real family, financial, health, or child information until privacy and data handling have been reviewed.

## 6. Scope and rollback

This is a limited functional preview, not a full replacement for the legacy Family Center. Health, English learning, chat/realtime, vehicle, home inventory, and other not-yet-ported areas are not available as complete V2 modules.

Keep the production service, database, and branch untouched. If Preview fails, stop or roll back the Preview service only. Do not switch production traffic. Production cutover requires separate migration mapping, import dry-run, reconciliation, verified backup/restore, full mobile checks, and explicit owner approval.
