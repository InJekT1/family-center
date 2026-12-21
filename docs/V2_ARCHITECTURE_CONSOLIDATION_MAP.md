# V2 Architecture Consolidation Map

Branch: `rewrite/family-center-v2`
Purpose: evidence-based inventory before consolidating or removing legacy modules.
Status: inventory only; no legacy files deleted and no runtime entrypoint changed.

## 1. Executive findings

1. Amvera currently runs the legacy entrypoint `uvicorn app.main:app`; V2 remains an isolated target runtime.
2. V2 registration, onboarding, profile/family settings, birthdays, tasks, calendar, shopping, recipes, meals and finance are represented by registered routers. Feature parity is not fully proven.
3. Legacy `app/main.py` has import/startup side effects (legacy create_all, realtime migrations, voice storage setup, English vocabulary seed); these must be deliberately replaced before production cutover.
4. V2 dashboard integration still has documented placeholders, and legacy-only English, health, chat, vehicle, storage, voice and push workflows remain.
5. Finance and calendar read-only migration dry-run tooling exists. Neither tool writes target rows; reports identify semantic/identity gaps. No production import is authorized.
6. Calendar V2 supports recurrence, scoped visibility, custom next date, completion and edit; legacy reminders still require reconciliation, timezone policy, allow-list precedence review and delivery/push parity.
7. Task V2 now has shared/private visibility, owner/admin mutation control, shared-task batch completion/reopen (atomic up to 100), archive/restore and completed/archive filters. Legacy hierarchy, schedule/repeat semantics and allowed-user lists remain parity gaps.
8. Do not treat successful isolated V2 tests as evidence that Amvera is running V2.

## 2. Runtime and migration boundaries

| Concern | Current implementation | Consolidation decision |
|---|---|---|
| Amvera entrypoint | `app.main:app` in `amvera.yml` | Keep unchanged until parity and release gates are satisfied |
| V2 factory | `app.v2.main:create_app` | Isolated target runtime |
| Legacy database | `app/database.py`, `app/models.py` | Preserve while legacy runtime remains active |
| V2 database | `app/v2/core/database.py` | Explicit migrations; no startup auto-create |
| Alembic | `migrations/env.py` | V2 allowlist; legacy tables excluded |
| Legacy realtime / English seed | Import-time side effects in legacy entrypoint | Move to explicit managed migration/seed processes |
| Voice files | Legacy upload directory and routes | Preserve storage and access rules until V2 plan exists |

## 3. V2 module inventory

| Module | Responsibility | Status |
|---|---|---|
| core / identity / family | Auth, sessions, profile, family membership | Routers registered, security tests present |
| dashboard | Today aggregation | Partial; finance/health/priority placeholders remain |
| tasks | Task CRUD and access controls | Shared/private visibility, owner-only private mutations, admin on shared, completed filter; legacy parity incomplete |
| calendar | Event recurrence, visibility, completion | Implemented; migration 0008 and API tests; legacy import dry-run tooling added |
| birthdays | Family/private birthday records | V2 storage and privacy CRUD; legacy birthday migration not done |
| shopping / recipes / meals | Household planning | Registered; detailed parity incomplete |
| finance | Budget/account/mandatory-payment domain | Registered; legacy finance audit tooling exists |

## 4. Legacy feature disposition

| Legacy area | V2 equivalent | Required before removal |
|---|---|---|
| Family/User/auth | V2 identity/family | Reconcile sessions, profile fields, invitation and authorization |
| Finance tables | V2 finance | Finish semantic mapping and dry-run reconciliation, including privacy and period history |
| Task lists/items | V2 tasks | Compare recurring reminders, hierarchy, archive, allowed-user rules and batch completion |
| Calendar reminders | V2 calendar events | Run read-only dry-run; reconcile timezone, visibility/allow-lists, recurrence, identity and push |
| Birthdays | birthdays_v2 | Map legacy records and gift fields, validate privacy |
| Shopping/stores/receipts | V2 shopping | Map store/catalog/receipt, price, quantity, batch and history semantics |
| Recipes/meals | V2 recipes/meals | Confirm ingredient formats, sharing, picker and aggregation |
| English | No V2 module yet | Build cumulative course, progress, content and audio |
| Health | No V2 module yet | Map records, privacy, reminders and AI workflows |
| Chat/realtime | No V2 module yet | Design authenticated family-scoped channel and moderation |
| Vehicle/storage/voice/push | No full V2 equivalent | Preserve; design mapping, access and retention |

## 5. Migration dry-run tools

### Finance
`python scripts/finance_migration_dry_run.py /path/to/family.db --json report.json`
- SQLite source opened read-only; aggregate and validation output only.
- Identity/category/amount/privacy/snapshot issues may block a family.
- Snapshot undo semantics remain unresolved.

### Calendar reminders
`python scripts/calendar_migration_dry_run.py /path/to/family.db --json report.json`
- SQLite source opened read-only; titles are omitted from report for privacy.
- Checks family and owner identities, recurrence set, timestamp parseability, custom date ordering, boolean visibility and allow-list membership.
- Private flag plus allow-list precedence, timezone conversion, missing V2 fields and push delivery remain review gates.
- Both tools set `migration_performed=false` and `database_mutated=false`; neither performs import.

## 6. Safe consolidation sequence

### Phase A — Inventory and contracts
- [x] Record runtime entrypoints, V2 router registration and dashboard gaps.
- [x] Record V2 module/migration inventory and legacy/V2 route matrix.
- [x] Add read-only finance migration audit.
- [x] Add read-only calendar reminders migration audit and privacy-conscious report.
- [x] Add task visibility boundaries and API authorization tests.
- [ ] Build model-field and permission-semantic matrix for every domain.

### Phase B — Feature parity
- [ ] Complete V2 finance dashboard integration and reconciliation.
- [ ] Complete shopping/recipes/meals behavior parity.
- [ ] Port task-list hierarchy and repeat/schedule semantics; reconcile legacy allowed-user rules. V2 archive and batch completion groundwork exists.
- [ ] Decide and implement English, health, chat/realtime, vehicle, storage and push.
- [ ] Test authorization, privacy, ownership, conversion and mobile API contracts.

### Phase C — Runtime cutover preparation
- [ ] Remove import-time schema creation, auto-migration and implicit seed side effects.
- [ ] Establish backup/rollback procedure.
- [ ] Verify file/voice storage behavior.
- [ ] Run full V2 tests against disposable DB and compare synthetic fixtures.

### Phase D — Controlled cleanup
- [ ] Switch entrypoint only with explicit release approval.
- [ ] Keep rollback and legacy data until production verification.
- [ ] Delete legacy code only after feature parity, mapping, zero call sites and sign-off.
- [ ] Re-run tests and static reference scans after each deletion batch.

## 7. Deletion gate

A legacy file/table is eligible for deletion only when all required features have replacements or approved retirement; data/privacy mapping is documented; no imports/routes/templates/JS/migrations/tests refer to it; equivalent tests pass; backup/rollback is verified; and production cutover is explicitly approved.

No production data was accessed or changed. No legacy file, main branch, pull request, deployment configuration or Amvera deployment was changed by this work.
