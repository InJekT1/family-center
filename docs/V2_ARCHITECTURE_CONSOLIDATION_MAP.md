# V2 Architecture Consolidation Map

Branch: `rewrite/family-center-v2`
Purpose: evidence-based inventory before consolidating or removing legacy modules.
Status: inventory only; no legacy files deleted and no runtime entrypoint changed.

## 1. Executive findings

1. The deployed Amvera command in `amvera.yml` is currently `uvicorn app.main:app`. This is the legacy application entrypoint.
2. V2 now includes account registration with normalized unique usernames, PBKDF2 password hashing and immediate server-side session creation. First-run onboarding guides new accounts to create a family or join by invite code.
3. V2 includes profile and family APIs: self-service profile/module visibility, notification preferences, password change with revocation of other sessions, admin-only family rename/invite rotation, and guarded joining by invitation code.
4. Birthday records are stored in a dedicated `birthdays_v2` table, with family-visible/private scope and owner/admin mutation permissions. No legacy birthday rows are copied.
5. The independent V2 application factory is `app/v2/main.py:create_app`. It registers V2 auth, dashboard, tasks, calendar, shopping, recipes, meals, and finance routers and serves `templates/v2/today.html` plus `static/v2/*`.
6. V2 bootstrap tests exercise the factory separately and explicitly verify that it does not change the legacy entrypoint. They do not prove that Amvera is running V2.
7. The legacy `app/main.py` performs legacy metadata `create_all`, calls `realtime.run_auto_migrations()`, initializes voice-upload storage, and seeds English vocabulary during import/startup. These startup side effects must be removed or deliberately replaced before switching the production entrypoint.
8. V2 Alembic migrations are scoped through `MIGRATED_TABLES` in `migrations/env.py`; legacy tables are not currently part of that V2 migration allowlist.
9. V2 dashboard is a partial aggregation contract: finance is currently `None`, health reminders and priority items are empty arrays. These are explicit migration gaps, not completed feature parity.
10. V2 family, profile, registration and birthday routers are now registered. The profile endpoints update only the authenticated user; family rename and invitation rotation require family admin rights.
11. The English course, health, chat/realtime, vehicle, storage, stores/receipts, push and several legacy workflows have no corresponding V2 module visible in the current V2 module tree. V2 calendar events now include recurrence, private/family visibility and completion behavior, but legacy calendar rows and push delivery are not migrated. They must be inventoried and ported or consciously retired before legacy deletion.

## 2. Runtime and migration boundaries

| Concern | Current implementation | Consolidation decision |
|---|---|---|
| Amvera entrypoint | `app.main:app` in `amvera.yml` | Keep unchanged until V2 parity and release gates are satisfied |
| V2 factory | `app.v2.main:create_app` | Treat as isolated target runtime |
| Legacy database | `app/database.py`, `app/models.py` | Preserve while legacy runtime remains active |
| V2 database | `app/v2/core/database.py` and V2 model metadata | Keep migrations explicit; no startup auto-create |
| Alembic | `migrations/env.py` | V2 allowlist currently excludes legacy tables |
| Legacy realtime startup | `app/main.py` calls `realtime.run_auto_migrations()` | Replace with explicit managed migrations before cutover |
| English vocabulary seed | `app/main.py` calls `seed_english_words` | Move to explicit seed/import workflow before cutover |
| Voice files | Legacy `VOICE_UPLOAD_DIR` setup and static denial route | Preserve data and access rules; design V2 storage ownership before removal |

## 3. V2 module inventory

| V2 module | Files / responsibility | Current status |
|---|---|---|
| core | config, database, passwords, permissions, rate_limit, security | Shared V2 infrastructure |
| identity | auth, dependencies, models, repository, profile | Auth/session, personal profile, module visibility, notifications and password change routers registered |
| family | models, repository, schemas, service, router | Family creation, overview, admin rename, invite rotation and safe join flow registered |
| dashboard | router | Registered; partial snapshot with documented empty/None sections |
| tasks | models, repository, router, schemas, service | Router registered |
| calendar | models, repository, router, schemas, service, recurrence | Router registered; recurring reminders, custom next date, scoped visibility and completion endpoint implemented; migration 0008 added; schema/API CI verification completed on the latest green run |
| shopping | models, router, schemas, service | Router registered |
| recipes | models, router, schemas, service | Router registered |
| meals | models, router, schemas, service | Router registered |
| finance | models, period_rules, router, schemas, service | Router registered; legacy migration audit is in progress |

## 4. Legacy feature inventory and disposition

The legacy application is concentrated in `app/main.py`, `app/models.py`, `app/realtime.py`, `app/health_ai.py`, `app/english_data.py`, and helper modules. The following is a conservative disposition based on the V2 tree and registered routers; absence from the V2 tree is not proof that a feature is unused.

| Legacy area / tables or helpers | V2 equivalent found | Disposition before legacy deletion |
|---|---|---|
| Family, User, login/session | V2 family + identity models and auth | Reconcile fields, permissions, sessions, invitation/onboarding and profile settings |
| Transactions, categories, piggy banks, mandatory payments, period snapshots | V2 finance models/service | Complete mapping and dry-run reconciliation; resolve privacy, historical period, opening-balance and payment-history gaps |
| Tasks/task lists | V2 tasks | Compare recurring reminders, allowed-users visibility, archive and completion semantics |
| Calendar reminders, birthdays | V2 calendar events + birthdays_v2 | Calendar recurrence/visibility/completion are implemented in V2; legacy data migration, push delivery and full field reconciliation remain open |
| Stores, product catalog, shopping items, receipts | V2 shopping items | Verify stores, product catalog, receipts, purchased history, actual/last price, quantities, assigned user and batch semantics |
| Recipes | V2 recipes | Compare ingredients format, visibility, categories, sharing and shopping conversion |
| Weekly and dated meal plans | V2 meals | Verify picker flow, recipe references, dated plans and ingredient aggregation |
| English vocabulary and learning progress | No V2 English module | Retain; build cumulative A1-C2 content, progress persistence, tests and audio before migration |
| Health / checkups / health AI | No V2 health module | Retain; map records, reminders, privacy and AI workflows |
| Chat rooms/messages and realtime websocket | No V2 chat module | Retain; design authenticated realtime and family-scoped authorization |
| Vehicle / auto records | No V2 vehicle module | Retain or formally retire only after user approval and data inventory |
| Storage / files / voice uploads | No complete V2 equivalent found | Retain; define file ownership, private access, retention and backup |
| Push notifications / subscriptions | No V2 equivalent found | Retain; design registration, delivery and mute preferences |
| Birthday helpers and dashboard aggregators | Partial dashboard only | Port each required behavior and test it before removing helpers |
| Legacy permission/security/request-context helpers | V2 core permissions and identity security partially overlap | Compare every call site and authorization rule; do not delete by filename |

## 5. Dashboard parity gaps

The V2 dashboard router currently returns:
- tasks, calendar events, shopping, meals/recipes and family overview;
- `finance: None`;
- `health_reminders: []`;
- `priority_items: []`.

The V2 bootstrap test asserts that these keys exist, not that every legacy workflow is represented. The next parity work must replace placeholders with real service-backed data and meaningful authorization tests. Empty placeholders must not be treated as completed modules.

## 6. Duplicate and overlap hotspots to audit

These are confirmed architectural overlap zones, not a claim that every function is duplicated line-for-line:

- Runtime/database: `app/main.py` + `app/database.py` versus `app/v2/main.py` + `app/v2/core/database.py`.
- Identity and permissions: legacy `legacy_security.py`, `legacy_permissions.py`, `legacy_request_context.py` versus V2 identity/auth and `core/permissions.py`.
- Finance period calculations: legacy `legacy_periods.py` versus V2 `finance/period_rules.py`.
- Dashboard aggregation: legacy `legacy_dashboard_helpers.py` and legacy `home()` versus V2 dashboard router.
- Domain models: legacy `app/models.py` versus V2 module-specific models and migration metadata.
- Shopping/meal/recipe aggregation: legacy helpers versus V2 service layer.

A symbol-level call-site scan is still required before deciding that any helper or route can be removed.

## 7. Safe consolidation sequence

### Phase A — Inventory and contracts
- [x] Record runtime entrypoints and V2 router registration.
- [x] Record V2 module and migration inventory.
- [x] Identify dashboard placeholders and major legacy-only feature groups.
- [x] Build endpoint-by-endpoint legacy/V2 route matrix.
- [x] Implement authenticated V2 profile and family settings APIs with tests.
- [x] Implement V2 account registration and first-run family onboarding.
- [x] Add isolated V2 birthday storage, migration, privacy-aware CRUD and dashboard integration.
- [ ] Build model-field and permission-semantic matrix for every domain.

### Phase B — Feature parity
- [ ] Complete V2 finance dashboard integration and legacy finance reconciliation.
- [ ] Complete shopping/recipes/meals behavior parity.
- [ ] Port task-list hierarchy and batch workflows; calendar recurrence, scoped visibility and completion are now implemented in V2, but legacy reminder data and push notifications remain unmigrated.
- [ ] Decide and implement English, health, chat/realtime, vehicle, storage and push modules.
- [ ] Add tests for authorization, privacy, ownership, data conversion and mobile-facing API contracts.

### Phase C — Runtime cutover preparation
- [ ] Remove import-time schema creation, auto-migration and implicit seed side effects from the production path.
- [ ] Establish explicit migration/backup/rollback procedure.
- [ ] Verify file and voice storage behavior.
- [ ] Run full V2 tests and route smoke tests against an isolated disposable database.
- [ ] Compare old and new behavior with non-production fixtures.

### Phase D — Controlled cleanup
- [ ] Switch entrypoint only after explicit release approval.
- [ ] Keep rollback path and old data untouched until production verification.
- [ ] Delete legacy routes/helpers/models only after zero remaining imports/call sites and feature sign-off.
- [ ] Re-run tests, migration checks and static reference scans after each deletion batch.

## 8. Deletion gate

A legacy file or table is eligible for deletion only when all are true:
1. Every required feature in it has a V2 replacement or explicit user-approved retirement.
2. Its data has a documented mapping, including excluded rows and privacy semantics.
3. No runtime import, route, template, JavaScript, migration or test still references it.
4. Equivalent authorization and regression tests pass on the target branch.
5. Backup and rollback behavior is documented and verified.
6. Production cutover is explicitly approved.

## 9. Scope and safety

This document is an architecture inventory, not a migration or deletion authorization. No production data was accessed or changed. No legacy file, branch, pull request, deployment configuration or Amvera deployment was changed as part of this inventory.
