# Family Center V2 — feature parity audit (2026-12-22)

Branch inspected: \`rewrite/family-center-v2\`  
Inspected head before this audit: \`8a094db00ce0cef6a21dc61768821913e1546cd7\`  
This is an evidence-based inventory, not migration authorization or a claim of full parity.

## 1. Runtime boundary

- Production configuration remains on the legacy entrypoint \`uvicorn app.main:app\` (see \`amvera.yml\`).
- V2 is constructed by \`app.v2.main:create_app\`; it registers identity/profile, family, birthdays, dashboard, tasks, calendar, shopping, recipes, meals and finance routers.
- V2 mounts its own assets at \`/assets/v2\` and serves a small V2 today page at \`/\`.
- The V2 factory does not create or migrate database tables. Schema changes are managed by Alembic.
- The legacy entrypoint still has startup side effects: legacy metadata \`create_all\`, legacy auto-migrations, voice directory creation and English vocabulary seeding.
- V2 CI success is not evidence that Amvera runs V2. No runtime switch is part of this audit.

## 2. Current domain coverage

Status definitions: **Implemented, parity open** means a V2 model/service/router exists but equivalent behavior and migration are not fully proven. **Partial** means core workflows exist but legacy operations or fields are absent. **Not implemented** means no registered V2 domain module was found. **Infrastructure gate** means delivery/storage/runtime behavior needs separate validation.

| Legacy domain / models | V2 target found | Current assessment | Main gaps before cutover |
|---|---|---|---|
| Family: \`Family\`, \`User\` | family, identity/profile | Implemented, parity open | Legacy hash/session handling, module visibility, profile fields, invite semantics, salary-day and preferences mapping |
| Finance: \`Category\`, \`PiggyBank\`, \`MandatoryPayment\`, \`Transaction\`, \`PeriodCloseSnapshot\`, receipt/fuel links | finance | Partial; migration rehearsal tooling exists | Category update/delete, transaction edit/delete, account update/delete/share/distribution, payment edit/delete, shopping funds/receipt effects, period snapshots and unsupported legacy flags |
| Tasks: \`TaskList\`, \`TaskItem\` | tasks | Partial | Legacy list metadata, allowed-user precedence, time-slot and due-date semantics, hierarchy/recurrence equivalence, reminders and notification side effects |
| Calendar: \`CalendarReminder\` | calendar | Implemented, parity open | Read-only legacy dry-run exists; timezone policy, allow-list precedence, identity reconciliation and push delivery remain open |
| Birthdays: \`Birthday\` | birthdays | Partial | V2 CRUD exists; legacy records and gift ideas still need dry-run/import and privacy reconciliation |
| Shopping: \`Store\`, \`ProductCatalog\`, \`ShoppingItem\`, \`PurchaseReceipt\` | shopping | Partial | Store/catalog, base basket, assignment/send, batch actions, actual/last prices, receipt history, fund reconciliation and chat import |
| Recipes: \`Recipe\` | recipes | Implemented, parity open | Confirm category/ingredient serialization, private/shared visibility and legacy recipe migration |
| Meals: \`WeeklyMealPlan\`, \`DatedMealPlan\` | meals | Implemented, parity open | Confirm recipe references, custom meal text, ingredient aggregation and legacy weekly/dated migration |
| Health: \`MedicineCabinetItem\`, \`ActiveTreatmentCourse\`, \`DoctorAppointment\`, \`CheckupHistory\` | none | Not implemented in V2 | Medication expiry, dose history, treatment courses, appointments, checkups, privacy and reminders |
| English: \`EnglishWord\`, \`UserEnglishProgress\`, \`UserEnglishLevel\`, \`EnglishCourseSnapshot\` | none | Not implemented in V2 | Cumulative vocabulary, deduplicated progress, A0–C2 content, audio, exams, import and snapshot reconciliation |
| Chat/realtime: \`ChatRoom\`, \`ChatMessage\` | none | Not implemented in V2 | Authenticated realtime, room membership, message lifecycle, voice storage, forwarding, delivery/read state and assistant integration |
| Vehicle: \`CarProfile\`, \`CarLog\` | none | Not implemented in V2 | Mileage, fuel, maintenance, reminder and finance side effects |
| Home inventory: \`StorageItem\` | none | Not implemented in V2 | CRUD, category/location semantics and migration |
| Family statuses: \`QuickStatusButton\`, \`FamilyStatusLog\` | none | Not implemented in V2 | Button management, status feed, visibility and realtime/push behavior |
| Push: \`PushSubscription\` | profile preference only | Infrastructure gate | Subscription lifecycle, VAPID endpoint, delivery worker, retries and unsubscribe |
| Voice files / service worker / PWA | legacy routes and static assets | Infrastructure gate | Authenticated file access, retention, backup/restore, service worker scope and cache invalidation |

## 3. Legacy model inventory (34 model classes)

- Family, User
- Category, PiggyBank, MandatoryPayment, Transaction, PeriodCloseSnapshot
- Store, ProductCatalog, ShoppingItem, PurchaseReceipt
- Recipe, WeeklyMealPlan, DatedMealPlan
- TaskList, TaskItem
- Birthday, CalendarReminder
- ChatRoom, ChatMessage
- CarProfile, CarLog
- EnglishWord, UserEnglishProgress, UserEnglishLevel, EnglishCourseSnapshot
- MedicineCabinetItem, ActiveTreatmentCourse, DoctorAppointment, CheckupHistory
- StorageItem
- QuickStatusButton, FamilyStatusLog
- PushSubscription

## 4. Important schema and mapping observations

1. V2 uses dedicated destination tables for several domains: \`shopping_items_v2\`, \`recipes_v2\`, \`weekly_meal_plans_v2\`, \`dated_meal_plans_v2\`, \`birthdays_v2\`, \`calendar_events\` and finance \`*_v2\` tables. Their existence does not migrate legacy rows.
2. Legacy and V2 both declare a table named \`tasks\`, but their columns and semantics differ. They belong to separate schema/runtime contexts today. Never point V2 migrations at the live legacy database without an explicit compatibility migration and backup plan.
3. V2 \`User\` preserves several legacy profile columns and password hash storage, but V2 sessions use a separate \`auth_sessions\` table. Session continuity is not implied.
4. Legacy JSON fields (receipt groups, treatment dose history, English snapshots, allowed-user lists) require domain-specific parsing and reconciliation. Generic row copying is unsafe.
5. Legacy timestamps may be naive local time. No UTC conversion policy should be inferred from column names.
6. Finance uses floating-point legacy fields and requires explicit decimal normalization and reconciliation. Do not use actual household financial data in tests.
7. Model parity is not route parity: push, chat forwarding, budget fund updates, reminder delivery and file lifecycle need their own acceptance tests.

## 5. Migration readiness tooling

### Existing
- Finance: read-only extraction, manifest reconciliation, materializer, provenance audit and isolated staging runner. End-to-end rehearsal currently uses synthetic fixtures only.
- Calendar reminders: read-only dry-run validates owner/family identity, recurrence, dates, visibility and allow-lists; it intentionally omits titles from reports.

### Added in this audit
\`python scripts/legacy_domain_inventory.py /path/to/family.db --json /path/to/report.json\`

- Opens SQLite with \`mode=ro\` and \`PRAGMA query_only=ON\`.
- Reports table names, row counts, column metadata, declared foreign keys and aggregate orphan counts.
- Never exports row values, comments, names, credentials or other record content.
- Does not mutate the source database.
- Structural inventory only: it does not validate JSON payloads, application-level IDs, privacy, authorization or domain meaning.

## 6. Next implementation order

1. Complete parity contracts for implemented V2 domains: finance, tasks, calendar, birthdays, shopping, recipes and meals. Compare legacy field → V2 field, CRUD/use case, visibility rule, side effect and migration handling.
2. Run structural inventory on a private copy of the real legacy database when available. Keep the report private; aggregate counts can still reveal household activity.
3. Build domain-specific read-only dry-runs for birthdays, tasks, shopping/receipts, recipes/meals and profile/family identity. Do not build one generic copier for semantically different records.
4. Design V2 modules for health, English, chat/realtime, vehicle, storage, statuses and push. Prioritize data contracts and privacy before UI.
5. Only after parity: disposable-database migration rehearsal, backup/rollback validation, frontend regression and explicit cutover approval.

## 7. Non-actions and release gates

- No production database was accessed or changed.
- No live data was migrated.
- No legacy tables, routes, templates or files were deleted.
- No branch was merged or deleted.
- \`main\`, Amvera configuration and deployment were not changed.
- A real-database rehearsal, feature parity and explicit release approval remain mandatory before runtime cutover.
