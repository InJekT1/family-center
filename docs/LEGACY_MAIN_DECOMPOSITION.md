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
