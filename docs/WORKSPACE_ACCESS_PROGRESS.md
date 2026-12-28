# Family Center — workspace access and data isolation progress

Working branch: `rewrite/family-center-v2`

Production safety: `main` is not changed, no branch is deleted, and Amvera is not deployed from this work.

Status legend:
- [x] Implemented and covered by the last successful CI run.
- [~] Code exists or was changed, but full regression/security verification is still pending.
- [ ] Not implemented yet.

## 1. Workspace identity and ACL

- [x] `WorkspaceAccess` model with eight independent permissions: shopping, recipes, finance, tasks, auto, home, health, chat.
- [x] Active/inactive membership and owner/member uniqueness.
- [x] API to list workspaces and grant, update, or revoke access.
- [x] Backend dependency checks selected workspace membership and requested module permission.
- [x] Workspace selector persists the selected owner and sends `X-Workspace-Owner-ID`.
- [x] Access management UI for the eight permissions.
- [~] Shared access to a standalone (family-less) personal workspace is still blocked; the data model needs an explicit workspace owner boundary before enabling it.
- [~] Audit every endpoint and cross-module action for consistent owner/workspace context.

## 2. Personal-space data support

- [x] Personal finance transaction storage and owner-scoped access.
- [x] Personal health record storage and owner-scoped access.
- [x] Personal tasks storage and owner-scoped access.
- [x] Personal calendar event storage and owner-scoped access.
- [x] Personal home inventory and expense storage.
- [x] Personal child growth measurements.
- [x] Personal vehicle profiles, logs, and maintenance rules.
- [~] Shopping items, stores, receipts, recipes, categories, and meal plans contain personal-scope logic; complete isolation and migration coverage remains to be verified as one end-to-end scenario.
- [x] Closed shopping receipts record `paid_by_user_id`; existing receipts are backfilled from their creator.

## 3. Guest access inside an owner's family workspace

- [x] Recipe listing filters private recipes from guests; existing ACL regression covers this.
- [x] Finance summary filters owner's personal transactions; existing ACL regression covers this.
- [~] Tasks: guests are restricted to shared tasks; private task creation in a foreign workspace is rejected; owner/author mutation rules were tightened. Regression tests cover visibility, creation, and deletion.
- [~] Calendar: guests are restricted to shared events; private event creation in a foreign workspace is rejected; shared-event changes/deletion are limited to author or workspace owner. Regression tests cover visibility, creation, and deletion.
- [~] Dashboard actor carries the guest workspace boundary so aggregate views can apply the same private/shared rules.
- [x] Recipes: guests no longer see their own personal recipes while viewing another owner's workspace; guest-created recipes must be shared. Category rename/delete is restricted to the author/workspace owner and updates only recipes the actor can see.
- [~] Shopping and meals: guest personal shopping lists, stores, receipts, and meal plans are no longer mixed into the selected owner's workspace. Shopping remains available under its explicit module permission.
- [~] Finance: guest personal transactions are excluded from owner-workspace views; private transaction creation is rejected there; accounts and mandatory payments use shared-or-owned visibility rules.
- [~] Home inventory: guest personal items are excluded; guest-created items in the owner's workspace must be shared.
- [~] Health records, growth measurements, and medication courses: guest views are restricted to shared records; private creation in the owner's workspace is rejected.
- [~] Auto: vehicle records are scoped to the selected family workspace; the module remains an explicit exception granted through `can_auto`. Mutation policy still needs a full endpoint audit.
- [ ] Historical author display remains available after membership revocation.
- [ ] Define a non-destructive rehoming policy for legacy private records that a guest created inside an owner's family workspace before private guest creation was blocked.
- [ ] Enforce author-or-workspace-owner deletion rules consistently across every shared module.

## 4. Finance correctness

- [x] Personal and family transaction scopes are separated in the finance service.
- [ ] Transfers move balances without appearing as income or expense.
- [ ] Reconcile fund/account balances and monthly totals after transfers.
- [ ] Verify shopping checkout payer, budget deduction, and receipt linkage without double counting.

## 5. Mobile safety and daily-use UX

- [ ] Wake Lock for shopping checklist and step-by-step recipe cooking.
- [ ] iPhone modal safety: outside tap/swipe does not dismiss; explicit close/save only.
- [ ] Confirm destructive actions and prevent accidental bulk deletion.
- [ ] Shopping/task author labels in shared spaces.
- [ ] Shopping WebSocket updates without full page rerender or loss of scroll/focus.
- [ ] Verify iPhone safe areas, keyboard behavior, scrolling, and Safari interactions.
- [ ] Keep mobile dashboard compact and avoid rendering every module as a large home-screen card.

## 6. Authentication, migrations, and release

- [x] Parallel personal-medication and shopping-receipt migrations are merged by `0042_merge_workspace_heads`; Alembic now has one migration head.
- [x] Previous CI run `52247425224` completed successfully: all 46 workflow steps passed, including migrations, API suites, browser smoke tests, JavaScript syntax, and template parsing.
- [x] Guest task/calendar, personal-vs-selected-workspace isolation, finance, home, and health regression tests pass in CI.
- [x] CI run `52250769995` completed successfully, including the finance migration rehearsal, single-head Alembic migration tests, workspace ACL regression suite, desktop/mobile browser smoke tests, JavaScript syntax, and template parsing.
- [x] Follow-up CI run `52251276697` also completed successfully after recipe-category ownership hardening.
- [~] The latest recipe-category protection change is committed after that successful run and awaits the next CI verification.
- [ ] Verify session lifetime (30–90 days) and safe renewal.
- [ ] Run a full migration upgrade/downgrade rehearsal with representative personal and shared data.
- [ ] Run a complete no-family account journey through all modules.
- [ ] Run owner + guest multi-account end-to-end scenarios for each permission combination.
- [ ] Test on a real iPhone Safari session; desktop/mobile browser smoke tests are not a substitute.
- [ ] Amvera preview deployment and phone testing only after explicit approval.

## Next implementation batch

1. Complete endpoint-by-endpoint authorization and deletion audit for shopping, auto, home, health, recipes, and finance; include historical author labels and legacy private-row rehoming.
2. Complete finance transfers and receipt-to-budget reconciliation, including ledger invariants.
3. Add mobile Wake Lock, safe modal behavior, and shared author labels.
4. Add WebSocket partial updates and session renewal checks.
5. Run the full CI/regression suite and fix every failure before considering deployment.
