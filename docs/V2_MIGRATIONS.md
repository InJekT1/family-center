# Family Center v2 database migrations

The v2 schema is managed with Alembic. Application startup does not create tables or run migrations.

## First migration boundary

Revision `0001_v2_core` creates only the new v2-owned tables:

- `auth_sessions` — server-side session revocation and expiry.
- `login_attempts` — persistent login throttling; stored keys are HMAC digests, not raw usernames or IP addresses.
- `tasks` — family-scoped tasks.
- `calendar_events` — family-scoped calendar events.

Revision `0002_v2_shopping` adds `shopping_items_v2` with family ownership, item-level store, quantity, notes, purchased state, and purchase timestamp. It is separate from legacy shopping tables; no existing shopping data is copied or altered.

Revision `0003_v2_meals` adds `recipes_v2`, `weekly_meal_plans_v2`, and `dated_meal_plans_v2`. Recipe visibility is owner/family scoped; the weekly plan has seven weekday slots with breakfast/lunch/dinner, while date-specific plans remain separate. Existing legacy recipes and meal plans are not copied or altered.

It deliberately does not create, rename, or alter the legacy `users` and `families` tables. Those tables are prerequisites and must already exist with compatible primary keys. A full legacy-to-v2 data mapping is a separate, reviewed migration project.

## Local development

Install requirements, point `FC_DATABASE_URL` at a disposable development database, then run:

```bash
alembic upgrade head
alembic current
alembic downgrade base
```

The test suite verifies upgrade and downgrade against a temporary SQLite database containing minimal parent `users` and `families` tables.

## Production safeguards

- Never point the first migration test at the Amvera production database.
- Before any staging or production migration, take and verify a restorable backup.
- Inventory actual legacy table definitions and compare them with v2 models.
- Build a dedicated data migration that preserves every existing user, family, finance, health, shopping, menu, task, and learning record.
- Dry-run on a sanitized production-sized copy; compare row counts, foreign keys, and family ownership.
- Confirm rollback and restore procedures before approving a deployment.
- Do not use `Base.metadata.create_all` as a production migration mechanism.

The v2 application remains isolated from legacy `app/main.py`; no deployment or production schema changes are part of this branch work.


## Identity and family migration preflight

`scripts/identity_migration_dry_run.py` audits the legacy `users` and `families`
tables in read-only mode before any account import. It checks required V2 columns,
case-normalized username collisions, V2 username/display-name limits, password
hash compatibility, family references, administrator coverage, invite-code
collisions, and salary-day bounds. Its report contains aggregate counts and
numeric source IDs for exceptions only; it never exports names, usernames,
password hashes, or invite codes.

Run it against a disposable copy first:

```bash
python scripts/identity_migration_dry_run.py /path/to/family.db --json identity-report.json
```

Exit code 2 means the identity/family import is blocked. A clean report is only
a prerequisite check: it does not import users, preserve credentials by itself,
or certify any other domain. V2 currently verifies bcrypt and PBKDF2-SHA256
password hashes; unsupported legacy hash formats must be explicitly resolved
before users are moved.


## Explicit identity-only import (local copies only)

`scripts/import_legacy_identity.py` can copy legacy family and user rows into
an already-migrated, empty V2 SQLite database. It preserves numeric IDs and
password hashes, normalizes usernames/invite codes the same way the V2 login
and invite flows do, and fills missing optional columns from V2 defaults.

Default invocation is a dry run:

```bash
python -m scripts.import_legacy_identity /path/to/legacy-copy.db /path/to/family-center-v2.db
```

Applying requires all of `--apply`, `--backup-verified`, and (when the
preflight reports optional-column/default warnings) `--accept-warnings`.
The importer refuses the source file as a destination, refuses a destination
that is not already migrated, and refuses any V2 destination containing data
outside the Alembic version row. Both source and destination are handled as
separate files; the source is always opened read-only, and destination inserts
run in one transaction with rollback on error.

This is an identity/family bootstrap only. It does not import finance, shopping,
tasks, calendar, health, vehicles, chat, birthdays, recipes, meals, English
vocabulary, or English learning progress. Do not run it against Amvera or any
real family database yet. First test it on disposable copies, complete the
remaining domain mappings, and obtain explicit owner approval for any real-data
operation.


## Finance transaction history compatibility

Revision `0044_finance_transaction_history` adds a historical author snapshot
and an archive flag to V2 finance transactions. Legacy `author_name` and
`is_archived` can therefore be preserved without flattening them into current
user profiles or accidentally counting archived operations in active balances.
Normal finance summaries, period comparisons, forecasts, and trends exclude
archived rows; the underlying rows and provenance remain intact for a future
archive-history view. New operations capture the author's display name at
creation time.


### Legacy savings-account metadata

V2 finance accounts retain the legacy savings-account fields `sub_tag`, `is_main`, `months_to_goal`, `allocation_percent`, `is_manual_percent`, and the raw `allowed_users` list. The dry-run, staging materializer, and audit compare these values. V2 applies the legacy allow-list semantics at query and mutation time: owner access takes precedence; a non-empty allow-list overrides shared visibility; otherwise shared accounts are visible to family members. The dry-run validates every listed ID belongs to the same family, and the staging materializer verifies those users exist before writing the account.

Inactive legacy period-close undo snapshots are copied verbatim into `finance_legacy_period_snapshots_v2` and reconciled by the migration audit. An active legacy undo snapshot blocks migration because V2's period-close flow does not yet restore the old family, vehicle, account, payment, and transaction state. The original undo payload must not be discarded or misrepresented as V2's period summary.
