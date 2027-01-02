# Family Center V2 — existing Amvera service cutover

This runbook uses the **already-paid Amvera service**. It does not create another service or change the repository's `main` branch. It is a controlled technical cutover with rollback, not a claim of full legacy feature or data parity.

## Important limitations before switching

- The legacy application stores its SQLite database at `/data/family.db`.
- V2 must use a different file: `/data/family-center-v2.db`. Never point `FC_DATABASE_URL` at `family.db`.
- V2 currently starts with a new, empty database. Existing users, family records, finance records, shopping data, tasks and other legacy data are **not automatically imported**. Existing credentials will not work until a reviewed migration/import is implemented.
- V2 includes initial vehicle API/UI workflows and chat room/message REST API/UI workflows, but full legacy parity has not been established. Chat currently refreshes messages through foreground polling; it has no WebSocket/push delivery. Finance, tasks and shopping also have parity gaps. Do not treat this deployment as a fully migrated replacement.
- Switching the branch temporarily replaces the old app at the existing service URL. Rollback is possible by restoring the previous branch and its configuration, provided the old database file is left untouched.

If continued access to existing family data is required immediately, do not switch the service yet. Complete and rehearse the legacy-to-V2 data import first.

## 1. Confirm the current service and make a verified backup

Before changing the repository branch in Amvera:

1. Record the current repository, branch, start command, environment variables, domain and persistent mount.
2. Confirm the existing persistent storage is mounted at `/data`.
3. Confirm the legacy database is `/data/family.db`. Do not assume; verify the actual deployment configuration.
4. Create and verify a non-overwriting backup from the Amvera terminal:

```bash
python scripts/v2_sqlite_backup.py backup /data/family.db /data/backups/family-legacy-before-v2.db
python scripts/v2_sqlite_backup.py verify /data/backups/family-legacy-before-v2.db
```

If that backup filename already exists, choose a new destination. Keep the backup on persistent storage and, ideally, download an independent copy. Do not proceed if backup or integrity verification fails.

## 2. Configure the existing Amvera service

Keep the existing project and tariff. In its repository settings, change only the branch to:

```text
rewrite/family-center-v2
```

The V2 branch's `amvera.yml` now runs:

```bash
alembic upgrade head && uvicorn app.v2.main:app --host 0.0.0.0 --port 80
```

Keep the persistent mount at `/data`. Do not delete, reformat, or replace the existing volume. The legacy database `/data/family.db` must remain present and untouched.

## 3. Set V2 environment variables

Set these in the existing Amvera service's environment settings. Do not put secrets in Git or chat.

| Variable | Value |
|---|---|
| `FC_ENV` | `production` |
| `FC_DATABASE_URL` | `sqlite:////data/family-center-v2.db` |
| `FC_SESSION_SECRET` | Unique cryptographically random secret, at least 32 bytes |
| `FC_TIMEZONE` | `Europe/Moscow` |
| `FC_COOKIE_SECURE` | `1` |
| `FC_SESSION_TTL_SECONDS` | `1209600` |

Generate the secret in a trusted terminal or password manager and enter it directly in Amvera. Do not reuse the legacy `SESSION_SECRET`. HTTPS must be active on the service hostname. Do not disable secure cookies to bypass a startup error.

Do not remove legacy environment variables during the first V2 launch; they are needed if the service is rolled back to the old branch. V2 reads only the `FC_*` settings above.

## 4. Start and verify V2

On deployment, the configured command applies Alembic migrations to the separate V2 database file before starting Uvicorn. The app must fail closed if the secret, secure-cookie setting or explicit database URL is missing.

Check:

- `/healthz` — HTTP 200 and V2 version.
- `/readyz` — HTTP 200 with database ready.
- `/api/v2/meta` — version `2.0.0`, environment `production`.
- `/` — V2 Today/login page.

Then use a private browser session and synthetic data only:

1. Register a **new V2 test account** (legacy credentials are not imported).
2. Sign in and verify the Today dashboard.
3. Switch light/dark theme.
4. Open Today, Family, Shopping, Finance, Auto, Chat and Development; verify English opens from Development.
5. Create a test task, reload, and confirm persistence.
6. Verify iPhone-width layout and no horizontal overflow.
7. Log out and confirm the session is revoked.

Do not enter real family, financial, health or child information until the data migration and privacy review are complete.

## 5. Rollback

If V2 fails or is not accepted:

1. In Amvera, switch the repository branch back to the exact branch recorded before cutover (normally `main`).
2. Restore the original start command/configuration from that branch.
3. Keep the same persistent `/data` mount.
4. Confirm the legacy app reads its unchanged `/data/family.db`.

Do not restore the old database over the V2 database or vice versa. Do not delete either file. The legacy app should resume using its original database.

## 6. Full production acceptance remains blocked

A technically healthy V2 process is not proof of a complete replacement. Before calling the migration complete, implement and rehearse explicit legacy-to-V2 mappings, import users/family data and module data, reconcile counts and balances, test backup/restore, close feature-parity gaps (including vehicle and chat/realtime), and repeat full mobile E2E checks. Production data migration requires a separate reviewed plan and explicit approval.
