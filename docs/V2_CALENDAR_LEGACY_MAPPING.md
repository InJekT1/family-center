# V2 Calendar Legacy Mapping and Migration Gates

This document records the conservative mapping from legacy `calendar_reminders`
to V2 `calendar_events`. No production import is authorized by this inventory.

## Field mapping

| Legacy field | V2 field | Review / handling |
|---|---|---|
| `id` | external source identity (not a V2 primary key) | Keep an explicit mapping table during a future import; do not assume IDs are reusable. |
| `family_id` | `family_id` | Must resolve to a target family. |
| `owner_id` | `created_by` | Owner must resolve to a user in the same family. |
| `title` | `title` | Trim and validate; dry-run report intentionally does not output titles. |
| `remind_at` | `starts_at` | Parse legacy string formats and confirm timezone semantics before conversion. |
| `repeat_interval` | `repeat_interval` | V2 accepted values are once/daily/weekly/monthly/3months/6months/yearly/custom; unknown legacy values block. |
| `custom_next_date` | `custom_next_at` | Required and strictly later for custom recurrence; stray value for other intervals needs reconciliation. |
| `is_shared` | `is_shared` | Boolean shape must be valid. |
| `allowed_users` | `allowed_users` / `allowed_user_ids` | IDs must parse and belong to same family; private plus allow-list precedence needs explicit review. |
| (no legacy field) | `ends_at`, `all_day`, `notes`, `is_completed` | Use safe defaults only after product-level agreement; do not invent duration or completion history. |

## Dry-run

Run `python scripts/calendar_migration_dry_run.py /path/to/family.db --json report.json`.
The source DB is opened using SQLite `mode=ro`. The output is aggregate counts and
validation issues; titles are deliberately omitted to reduce personal-data exposure.
A blocked family requires manual reconciliation. Warnings require semantic review.
The script does not create target rows and reports both mutation flags as false.

## Cutover gates

- Validate source/target family and user mapping with explicit identity records.
- Decide timezone policy and convert all reminder timestamps consistently.
- Reconcile private visibility versus explicit allow-lists.
- Confirm recurrence semantics, especially custom-next-date and monthly boundary behavior.
- Add an idempotency key and transactional import with rollback strategy.
- Compare counts and visibility outcomes; test with synthetic fixtures only.
- Review auth, migration, backups, and rollback before any production data import.
