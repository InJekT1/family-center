# Family Center v2 database migrations

The v2 schema is managed with Alembic. Application startup does not create tables or run migrations.

## First migration boundary

Revision `0001_v2_core` creates only the new v2-owned tables:

- `auth_sessions` — server-side session revocation and expiry.
- `login_attempts` — persistent login throttling; stored keys are HMAC digests, not raw usernames or IP addresses.
- `tasks` — family-scoped tasks.
- `calendar_events` — family-scoped calendar events.

Revision `0002_v2_shopping` adds `shopping_items_v2` with family ownership, item-level store, quantity, notes, purchased state, and purchase timestamp. It is separate from legacy shopping tables; no existing shopping data is copied or altered.\n\nRevision `0003_v2_meals` adds `recipes_v2`, `weekly_meal_plans_v2`, and `dated_meal_plans_v2`. Recipe visibility is owner/family scoped; the weekly plan has seven weekday slots with breakfast/lunch/dinner, while date-specific plans remain separate. Existing legacy recipes and meal plans are not copied or altered.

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
