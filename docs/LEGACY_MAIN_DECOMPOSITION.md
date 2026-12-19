# Legacy entry-point decomposition and file-size policy

## Current finding

The legacy `app/main.py` is approximately 3,367 lines (171,943 bytes in the audited main baseline). It combines application construction, middleware and permissions, authentication, request handlers, domain logic, formatting helpers, database access, and integrations. It also performs database table creation, automatic migrations, directory creation, and English vocabulary seeding during module import.

The v2 entry point is already separated at `app/v2/main.py` and delegates identity, family, and dashboard behavior to module packages. The rewrite must continue in that direction rather than moving the legacy file wholesale.

## Mandatory size policy

- Maximum: 1,000 physical lines per new or rewritten Python module.
- Preferred range: 150–500 lines where a cohesive module allows it.
- A file must have one clear responsibility; do not split solely to satisfy the counter.
- Tests for v2 modules follow the same 1,000-line ceiling.
- Legacy files outside `app/v2` are measured and tracked, but are not mechanically rewritten or blocked while the compatibility layer is still in use.
- CI enforces the limit for `app/v2` and `tests/test_v2*.py`.

## Target structure

```text
app/v2/
  main.py                 # app factory and router wiring only
  core/
    config.py             # environment and settings
    database.py           # engine/session lifecycle
    security.py            # token primitives
    passwords.py           # password hashing and legacy verification
    permissions.py         # family and resource authorization
    rate_limit.py          # persistent login throttling
  modules/
    identity/              # login, logout, sessions, user profile
    family/                # family membership and family overview
    dashboard/             # dashboard composition only
    tasks/                 # task lists and task items
    calendar/              # events and reminders
    finance/               # income cycles, budgets, transactions
    shopping/              # lists, stores, products, purchase history
    meals/                 # weekly plans and recipes
    health/                # health records and checkup rules
    english/               # curriculum, vocabulary, progress, review
    chat/                  # rooms, messages, realtime delivery
    vehicle/               # car records and maintenance
    home/                  # household inventory
```

Each domain should use small, explicit layers as needed:
- `router.py`: HTTP contracts and dependency wiring.
- `schemas.py`: input/output validation.
- `service.py`: business rules and orchestration.
- `repository.py`: database queries, always family-scoped.
- `models.py`: domain persistence models.

Do not create empty layers just to mirror this template. Keep cohesive, genuinely small modules together.

## Safe extraction sequence from legacy main.py

1. Build a route/function inventory with exact line ranges and dependencies.
2. Extract pure helpers first (formatting, date/period calculations, URL validation) with characterization tests.
3. Extract authorization and authentication only after tests cover session, family scope, and permission behavior.
4. Extract one domain at a time; compare every legacy route against `REWRITE_V2_ROUTE_MATRIX.md`.
5. Move database access behind family-scoped repositories; prohibit cross-family lookups.
6. Replace import-time side effects with explicit app lifespan/startup or migration commands.
7. Run legacy regression tests and v2 tests after every extraction batch.
8. Remove legacy routes/files only after route parity, data migration, backup/restore, and user approval.

## Explicit non-goals

- Do not rewrite the 3,367-line legacy file in one operation.
- Do not change `main`, deploy to Amvera, or delete old branches during extraction.
- Do not run `create_all` or automatic schema changes against production data.
- Do not split files in a way that introduces circular imports or hides business logic in generic utility modules.

## Initial decomposition priorities

1. Move app construction, middleware, static/template setup, and startup behavior out of the legacy handler module.
2. Separate authentication/session and module-permission rules.
3. Separate date/period and formatting helpers into tested utility modules.
4. Extract tasks/calendar, then shopping/meals, finance, health, English, chat, vehicle, and home domains.
5. Keep route parity and data compatibility as release gates.


## First-pass route clusters from legacy `app/main.py`

The 101 registered route decorators were inspected in the legacy baseline. The ranges below are approximate extraction boundaries; individual functions and shared helpers must be checked before moving code.

| Domain / responsibility | Legacy line ranges | Notes |
|---|---:|---|
| App setup, middleware, shared helpers | 1–474 | App construction, imports, startup side effects, permission middleware, access helpers, formatters, date/URL helpers, WebSocket entry point. Split setup from pure helpers. |
| Dashboard and home composition | 475–914 | Large `/` handler; likely needs a query/service layer and a thin page route. |
| Registration, login, profile, family join | 915–1170 | Identity and family membership; move only with session and invite tests. |
| Finance categories, transactions, budget, funds, mandatory expenses | 1171–1398; 2479–2761; 3112–3134 | Several finance subdomains are interleaved with shopping-fund and period-close handlers. |
| Shopping and stores | 1399–1564; 2479–2577; 2999–3021 | Store/product/list operations, receipt/fund flows, chat-to-list import. |
| Recipes and meal planning | 1565–1597; 2762–2857 | Recipe CRUD and weekly/date-specific menu behavior. |
| Tasks, task lists, birthdays, calendar reminders | 1598–1870; 3135–3193 | Separate tasks, family dates, and reminders even though legacy routes are adjacent. |
| Chat, private media, forwarding | 1128–1159; 1871–2114; 2999–3063 | One chat-period route is located near profile routes; voice/media require dedicated authorization tests. |
| Vehicle | 2115–2253 | Settings, mileage, fuel, maintenance. |
| English learning | 2254–2429 | Progress, answer checking, level unlock, import; split curriculum/content from progress and API. |
| Module settings and statuses | 2400–2478; 2431–2478; 3257–3367 | Permission toggles and quick status actions; overlapping ranges are intentional pending exact handler map. |
| Health | 2858–2978; 3194–3256 | Treatments, medicines, doctor visits, checkups; split patient records from checkup rules. |
| Home inventory | 2979–2998 | Storage items and locations. |
| Push notifications | 3064–3111 | VAPID key and subscription persistence; isolate external push delivery. |

### Extraction order refinement

Start with low-coupling pure helpers and app wiring, then identity and family scope. After that extract tasks/calendar and shopping/meals as separate domains. Finance, health, English, chat/media, vehicle, home inventory, and push follow with focused characterization tests. Do not treat route adjacency as proof that two handlers belong to the same module.


## Extraction progress (2026-12-19)

The first low-risk extraction batch has been applied on `rewrite/family-center-v2`:

- `app/legacy_helpers.py`: password policy, formatting, URL validation, push endpoint validation, expiry-date parsing.
- `app/legacy_permissions.py`: object, task, task-item and chat-room visibility checks.
- `app/legacy_periods.py`: budget-cycle date calculations.
- `app/legacy_security.py`: legacy signed-cookie helpers.
- `app/legacy_chat_helpers.py`: default chat-room and quick-status bootstrap.
- `app/legacy_request_context.py`: module-permission middleware rules and current-user/session resolution, with dependencies injected to avoid circular imports.

The legacy `app/main.py` now delegates these responsibilities through imports, preserving the old import surface for route handlers and tests. Its measured size fell from approximately 3,367 to approximately 3,041 lines (about 326 lines extracted). It is **not yet below the 1,000-line ceiling**.

The file-size guard now includes every extracted legacy helper module, all v2 modules, v2 tests, and migrations. The old monolith is intentionally not excluded from the final decomposition goal; it is temporarily exempt from the CI failure gate until route extraction is complete.

The extraction test suite checks helper behavior, current-user resolution, permission-rule coverage, and compatibility imports from `app.main`. No legacy route behavior is intentionally changed in this batch.

The next v2 package is also underway: family-scoped shopping item CRUD, per-item store selection, purchased-state history, dashboard summary integration, and a reversible Alembic revision. The Today screen now has a compact product/store form and an active-items list. The legacy shopping tables are not migrated or modified.

### Next legacy extraction targets

1. Extract the oversized home/dashboard query assembly into dashboard query/service modules, starting with independently testable query groups.
2. Continue domain parity with shopping and weekly meals, keeping legacy URLs stable until replacement coverage is complete.
3. Retire the legacy entry point only after v2 route parity and data migration are proven.

### Dashboard data-helper extraction (2026-12-19)

Extracted pure data assembly from the legacy `home()` handler into `app/legacy_dashboard_helpers.py`:
- shopping items grouped by store;
- visible recipes grouped by category;
- purchase receipts decoded and grouped by store;
- weekly meal map and unique ingredient summary;
- dated meal display rows;
- visible birthdays sorted by next occurrence, including February 29 handling.

The helpers receive already-loaded rows and the existing visibility callback. They do not issue queries, mutate database rows, or change route contracts. The route now delegates these transformations, reducing `app/main.py` from about 3,041 to about 2,995 lines. New characterization tests cover grouping, private recipe filtering, malformed receipt JSON, meal visibility, and birthday edge cases. CI now runs the focused dashboard-helper suite.
