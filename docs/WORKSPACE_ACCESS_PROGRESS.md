# Family Center — workspace access and data isolation progress

Working branch: `rewrite/family-center-v2`

## Current authoritative status — 2026-12-28

- [x] **Stages 2 and 3 implementation checkpoint completed** on `rewrite/family-center-v2`: workspace ownership/ACL, personal-space data paths, CRUD and linked finance behavior across shopping, recipes/meals, tasks/calendar, health, home, vehicles, chat, and finance.
- [x] Standalone (family-less) personal workspaces can be invited to, selected, and used under the same per-module ACL. Guest actor identity remains distinct from the workspace owner; revocation blocks the former guest without deleting shared history.
- [x] Participant lifecycle and security foundations for stage 4 are in place: grant/update/revoke permissions, per-module denial, private/shared visibility, author/workspace-owner mutation guards, history retention, and authorized dashboard snapshots.
- [x] The latest full GitHub Actions regression run **52340141205** passed all **52/52 steps** on commit `e2d7395750ee3dc205df0c862bd4fdba84e75856`: all v2 API/domain suites, migration and SQLite backup/preflight checks, English course/progress sync, workspace ACL/private-default regression, Chromium desktop/mobile browser smoke tests, legacy/unit/route-authorization suites, standalone and inline JavaScript syntax, and all Jinja templates.
- [x] Large-file guard passed after splitting the extended module models/routes and finance account/reporting services into focused files, all under 1000 lines.
- [ ] Stage 4 still needs the remaining UI-level audit of hidden/disabled sections for every permission combination and a focused participant lifecycle matrix (invite, change permissions, revoke, re-invite) across all modules.
- [ ] Real iPhone Safari verification and Amvera preview remain separate release checks. No deployment was performed.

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
- [x] Shared access to standalone (family-less) personal workspaces is enabled through the same active ACL and per-module permission checks; owner-scoped queries keep personal records isolated. API regression now covers invitation, workspace discovery, and authorized reads across tasks, calendar, shopping, recipes, meals, finance, vehicles, home, health, chat, and dashboard. Full CRUD/side-effect regression remains part of the stage 2/3 checkpoint.
- [x] Tasks and calendar use selected workspace ownership for standalone reads and actor ownership for private family rows. Guest calendar series queries filter to shared events; regression covers owner-vs-author separation, private-series isolation, and standalone workspace selection. The former family-less guest HTTP guard has been lifted for personal workspaces; family-only endpoints such as family status remain denied.
- [x] Endpoint and cross-module owner/workspace context has passed the comprehensive API regression, including shopping checkout, home expenses, vehicle-linked finance entries, receipt history, and revocation. Continue adding edge-case coverage during stage 4.

## 2. Personal-space data support

- [x] Personal finance transaction storage and owner-scoped access.
- [x] Personal health record storage and owner-scoped access.
- [x] Personal tasks storage and owner-scoped access; standalone task repository reads now resolve the workspace owner separately from the record author.
- [x] Personal calendar event storage and owner-scoped access; standalone calendar lists, details and series now resolve the workspace owner separately from the record author.
- [x] Personal home inventory and expense storage.
- [x] Personal child growth measurements.
- [x] Personal vehicle profiles, logs, and maintenance rules.
- [x] Shopping items, stores, receipts, recipes, categories, and meal plans have personal-scope logic; guest switching tests verify that personal lists and plans do not leak into another workspace.
- [x] Closed shopping receipts record `paid_by_user_id`; existing receipts are backfilled from their creator.

## 3. Guest access inside an owner's family workspace

- [x] Recipe listing filters private recipes from guests; existing ACL regression covers this.
- [x] Finance summary filters owner's personal transactions; existing ACL regression covers this.
- [x] Tasks: guests are restricted to shared tasks; private task creation in a foreign workspace is rejected; owner/author mutation rules are covered by regression tests.
- [x] Calendar: guests are restricted to shared events; private event creation in a foreign workspace is rejected; shared-event changes/deletion are limited to author or workspace owner. Regression tests cover visibility, creation, and deletion.
- [x] Dashboard actor carries the guest workspace boundary so aggregate views apply the same private/shared rules.
- [x] Recipes: guests no longer see their own personal recipes while viewing another owner's workspace; guest-created recipes must be shared. Category rename/delete is restricted to the author/workspace owner and updates only recipes the actor can see.
- [x] Shopping and meals: guest personal shopping lists, stores, receipts, and meal plans are not mixed into the selected owner's workspace. Shopping remains available under its explicit module permission.
- [x] Finance: guest personal transactions are excluded from owner-workspace views; private transaction creation is rejected there; accounts and mandatory payments use shared-or-owned visibility rules. Workspace owners can manage guest-created shared transactions.
- [x] Home inventory: guest personal items are excluded; guest-created items in the owner's workspace must be shared.
- [x] Health records, growth measurements, and medication courses: guest views are restricted to shared records; private creation in the owner's workspace is rejected.
- [x] Chat: invited guests can create direct/group rooms with active workspace members, exchange messages, and lose access immediately on revocation while the owner's chat history remains intact.
- [x] Auto: vehicle, log, and maintenance mutations use author-or-workspace-owner rules; deleting a vehicle with linked budget expenses also requires `can_finance`, including after a guest's finance permission is revoked. Guest/owner regression tests cover maintenance, vehicle/log deletion, and finance-history protection.
- [~] Historical author display remains available after membership revocation: task and shopping records preserve former guest author ID/name and shared rows; dashboard task and shopping cards display `Добавил: …` for multi-member workspaces. Extend equivalent display and retention checks to other shared modules.
- [x] Define a non-destructive rehoming policy for legacy private records that a guest created inside an owner's family workspace before private guest creation was blocked. The policy preserves creator/workspace provenance, forbids automatic reassignment/deletion, and requires a reviewed dry-run, approvals, audit trail, and reversible transaction before any future remediation. Module-by-module quarantine verification remains open.
- [x] Shared-record edit/delete paths in tasks, calendar, recipes, shopping, finance, home, health, and auto use author/workspace-owner guards; health measurement and vehicle maintenance exceptions were corrected and covered. Chat has no record-delete endpoint.

## 4. Finance correctness

- [x] Personal and family transaction scopes are separated in the finance service.
- [x] Account transfers debit/credit balances atomically and create transfer + paired ledger entries.
- [x] Transfer entries are not represented as income/expense transactions, avoiding double counting in monthly totals.
- [x] Account adjustments now commit the SQL balance change and its audit-ledger row in one transaction; a ledger/commit failure rolls back the balance update too. API regression verifies add/subtract history reconciles to the resulting balance and that account movements do not change income/expense totals.
- [~] Transfer rollback is covered; successful transfers assert one transfer record, exactly two linked ledger rows, equal debit/credit amounts, and unchanged income/expense totals. Shopping fund debits also have an atomic sufficient-balance condition. Explicit concurrent-transfer coverage and broader reconciliation of every account-adjustment pathway remain outstanding.
- [x] Shopping checkout payer, receipt linkage, budget expense, and fund debit are covered together; insufficient funds now block the atomic SQL debit and roll back receipt, expense, and item linkage.

## 5. Mobile safety and daily-use UX

- [x] Wake Lock control is wired into the shopping and recipe UI; it re-acquires on visibility return and reports unsupported/failed states. Real-device verification remains pending.
- [x] Native shopping/recipe dialogs prevent Escape cancellation and backdrop-click dismissal; users must use explicit dialog controls. Swipe/back gesture behavior still requires iPhone Safari verification.
- [~] Destructive actions have confirmation in several flows; complete module-wide audit and bulk-delete safeguards remain pending.
- [x] Shopping/task author labels are rendered on dashboard cards in multi-member workspaces when the API provides an author name.
- [ ] Shopping WebSocket updates without full page rerender or loss of scroll/focus.
- [~] V2 vehicle module has multi-vehicle profiles, paginated/filterable logs, maintenance rules/completion and monthly cost summaries in API/UI; still needs legacy-data import reconciliation and a full owner/guest mobile E2E pass.
- [~] V2 chat has room creation/listing, message send/history pagination/search in API/UI, plus incremental foreground polling that preserves scroll position and pauses while the page is hidden; WebSocket/push delivery, robust reconnect handling and full mobile E2E remain outstanding.
- [~] iPhone safe-area CSS and mobile dialog sizing are implemented; verify keyboard behavior, scrolling, and Safari interactions on a real device.
- [ ] Keep mobile dashboard compact and avoid rendering every module as a large home-screen card.

## 6. Authentication, migrations, and release

- [x] Parallel personal-medication and shopping-receipt migrations are merged by `0042_merge_workspace_heads`; Alembic now has one migration head.
- [x] Previous CI run `52247425224` completed successfully: all 46 workflow steps passed, including migrations, API suites, browser smoke tests, JavaScript syntax, and template parsing.
- [x] Guest task/calendar, personal-vs-selected-workspace isolation, finance, home, and health regression tests pass in CI.
- [x] CI run `52250769995` completed successfully, including the finance migration rehearsal, single-head Alembic migration tests, workspace ACL regression suite, desktop/mobile browser smoke tests, JavaScript syntax, and template parsing.
- [x] Follow-up CI run `52251276697` also completed successfully after recipe-category ownership hardening.
- [x] CI run `52256641146` passed transfer-ledger reconciliation assertions.
- [x] CI run `52257153012` passed auth renewal/expiry, workspace roster, and author-label checks.
- [x] CI run `52257701825` passed receipt author retention after guest revocation.
- [x] CI run `52258224267` passed vehicle finance-permission revocation and cleanup regression.
- [x] CI run `52259266801` passed workspace-owner health measurement deletion checks while denying guest deletion of another member's measurement.
- [x] CI run `52259731049` passed vehicle maintenance author/workspace-owner permission coverage.
- [x] CI run `52260878416` passed guest direct-chat creation and message exchange.
- [x] CI run `52261369585` passed chat history retention and revoked-guest access denial.
- [x] CI run `52268763777` passed all 50 workflow steps, including the incremental chat polling tests.
- [x] CI run `52270880995` passed all 50 workflow steps on commit `178958a0`, including task/calendar private-series and restricted-event visibility tests, the complete workspace ACL suite, desktop/mobile browser smoke tests, migration safety, JavaScript syntax and template parsing.
- [x] Birthday API routes now use the same `can_home` workspace permission as the dashboard; guest read/write denial and permission-grant access are covered by CI run `52287787681`.
- [x] CI run `52288308857` passed the birthday ACL regression, read-only identity migration audit, finance migration suites, all 50+ validation steps, and desktop/mobile browser smoke tests.
- [x] Session TTL configuration is clamped to 30–90 days.
- [x] Auth dependency renews the session token and DB expiry within the 7-day renewal window, preserving the current session ID.
- [x] Add regression coverage for renewal inside the 7-day window, no renewal outside it, stable session identity, DB expiry extension, revoked/expired sessions, and synchronized CSRF cookie lifetime.
- [~] Migration upgrade rehearsal is included in CI; full downgrade rehearsal with representative personal and shared data remains outstanding.
- [ ] Run a complete no-family account journey through all modules.
- [ ] Run owner + guest multi-account end-to-end scenarios for each permission combination.
- [ ] Test on a real iPhone Safari session; desktop/mobile browser smoke tests are not a substitute.
- [ ] Amvera preview deployment and phone testing only after explicit approval.

## Next implementation batch

1. Stage 4: finish UI hiding/disablement for inaccessible modules and verify every permission combination from both owner and guest accounts.
2. Stage 4: complete the participant lifecycle matrix (invite, edit permissions, revoke, re-invite) and confirm history/author labels remain stable after each transition.
3. Extend cascade and financial-link checks for rare combinations, including concurrent transfers and all account-adjustment paths.
4. Keep iPhone Safari and Amvera preview as explicit release gates; neither is authorized or claimed complete.

- [x] CI run `52289506199` passed all 52 steps, including the guarded identity-only importer, read-only identity audit, desktop/mobile browser smoke tests, route authorization, JS syntax, and template parsing.


### Guest administrator isolation regression

- Guest projections in both `require_workspace_user` and `resolve_workspace_actor`
  now force `is_admin=False`. A member's administrator flag is scoped to
  their own family and must never grant administrative authority in another
  owner's workspace.
- Added an API regression where a user who is an administrator in a separate
  family is invited as a guest: they can read shared birthday entries but
  cannot edit another owner's entry or receive the owner's family invite code
  through the dashboard.
- CI run `52290688073` passed all 52 steps, including the birthday API
  regression, workspace ACL/private-default suite, route authorization,
  Chromium desktop/mobile smoke tests, migration safety, JavaScript syntax,
  and template parsing.


### Legacy private-row rehoming policy (non-destructive)

- Private records created by a guest inside a host family's workspace before
  private guest creation was prohibited must not be silently reassigned to the
  host owner or exposed to the host/other guests.
- Default treatment is quarantine-by-visibility: retain the original
  `created_by`, workspace/family association, and row contents; keep the row
  private to its creator (or inaccessible after that creator's membership is
  revoked) until an explicit reviewed disposition. Do not delete, merge, or
  rewrite ownership automatically during ordinary requests or migrations.
- A future remediation tool must be dry-run first and report record IDs,
  module, creator, proposed destination, and counts. The owner and affected
  creator must approve any transfer when both are available; otherwise require
  a documented owner decision and preserve an export/audit trail. Any apply
  operation must be transactional, reversible from a verified backup, and
  covered by tests for cross-workspace leakage.
- This policy documents the safe default; it does not claim that every legacy
  module currently implements quarantine uniformly. The endpoint audit and
  module-specific verification remain open before the family-less guest guard
  can be lifted.


## 2026-12-28 implementation update — stages 1 and 2

This update supersedes earlier notes above that said family-less guest access was still blocked. Work is being committed only to `rewrite/family-center-v2`; `main`, pull requests, Amvera, and production data were not changed.

- [x] Personal workspace invitations can now target standalone accounts; the workspace list marks explicitly owner-scoped spaces as ready.
- [x] The workspace dependency now projects a family-less guest into the selected owner's personal workspace while preserving the guest's actor ID and using the selected owner's `workspace_owner_id` for personal-row isolation.
- [x] The dashboard aggregate dependency now supports a personal workspace guest and keeps module permissions from the active ACL.
- [x] Personal guest scopes were wired through shopping, meal plans, recipes/categories, finance transactions/accounts/categories, tasks, calendar events, health records/measurements/medication courses, home inventory/expenses, vehicles/logs/maintenance, and chat rooms/messages.
- [x] Guest-created content that is permitted in a personal workspace is scoped to the owner and shared explicitly; private rows remain hidden. Guest projections never inherit the guest's own family-admin role.
- [x] Personal finance categories and account transfers now have workspace-owner scope. Standalone finance summary, forecast, trend, and breakdown paths no longer depend on a family period.
- [x] The previously independent finance-history and workspace-scope Alembic heads are joined by graph-only revision `0047_merge_finance_workspace_heads`; revisions `0048_personal_finance_categories` and `0049_personal_finance_transfers` add owner-scoped finance storage. These migrations have not been applied to any database.
- [x] Standalone salary-cycle schedules and personal mandatory-payment definitions/runs now use workspace-owner scope; personal birthday CRUD is available with private-by-default owner records and shared-only guest access. Family status remains intentionally family-only.
- [~] Author/creator retention and deletion behavior still require the broader stage 4 audit; historical guest records are not automatically reassigned or deleted.
- [ ] No tests, Alembic upgrade/downgrade rehearsal, browser checks, or iPhone checks were run as part of this implementation batch. The agreed comprehensive regression checkpoint remains pending.

### Next work

1. Complete remaining finance personal-workspace flows and confirm all cross-module write paths use the selected workspace owner.
2. Finish the author-retention and participant lifecycle audit without changing legacy ownership or deleting records.
3. Run the single comprehensive regression checkpoint after the implementation stages are complete; fix failures and repeat the full pass.


### Follow-up security corrections in the same implementation batch

- Family-workspace guest reads now explicitly require `is_shared` for shopping rows, meal plans, and finance transactions; owner-private records are not exposed merely because they share a family ID.
- Guest-created meal plans retain the acting member in `user_id`, and guest writes are limited to their own shared slots.
- Guest-created birthdays in a family workspace must be shared; personal workspace owners can explicitly share health and home records, tasks, calendar events, and medication courses.
- Vehicle deletion now refuses to cascade through other members' logs or maintenance rules, and linked finance transactions are deleted only by their author or a workspace administrator.
- The account-transfer service uses the selected workspace scope for both debit and credit updates; both ledger entries and the transfer record carry the workspace owner ID.
- Static inspection found no duplicate `workspace_owner_id` mapped columns in the health, home, finance, or extended-router model declarations. This was source inspection only, not a runtime test.


## Parallel stage 2 completion and stage 3 start — follow-up batch

### Stage 2 additions

- [x] Personal finance income schedules now have an explicit workspace owner and standalone owner-only configuration; invited guests can read the schedule but cannot change it or configure dates for other users.
- [x] Personal financial periods can be closed and reopened by the standalone workspace owner; guests cannot close or reopen them. Family period administration remains restricted to family admins.
- [x] Finance breakdown and trend queries now use the same shared/private visibility scope as transaction listing. `is_personal` remains a budget classification and is no longer treated as a substitute for `is_shared` access control.
- [x] Birthday records now support standalone personal workspaces with owner-scoped reads, guest shared-only reads, author/owner edit rules, and private-by-default creation in personal spaces.
- [x] Added unapplied migrations `0050_personal_finance_income_schedules` and `0051_personal_workspace_birthdays`; downgrades refuse to discard personal rows.

### Stage 3 started

- [x] Finance transactions now have create/read/update/soft-archive paths. Only the author or workspace administrator can update/archive a visible transaction; closed-period entries cannot be archived. The audit row remains in storage rather than being hard-deleted.
- [x] Finance categories now support create/read/update/soft-deactivate with a recorded creator for new rows; legacy rows retain unknown authorship rather than receiving an invented author.
- [x] Finance accounts now support create/read/update/soft-deactivate. A non-zero balance or system fund prevents deactivation, and ledger history remains available for inactive accounts.
- [x] Mandatory-payment definitions support create/read/partial-update/soft-deactivate; payment runs and linked transactions remain as history.
- [ ] Continue CRUD parity and endpoint-level authorization across the remaining modules.
- [ ] Finish the complete cross-module write/read audit, legacy private-row quarantine checks, and author/creator retention review.

### Verification status

No test suite, migration rehearsal, browser test, iPhone test, production database, or Amvera deployment was run or changed in this batch. The comprehensive regression checkpoint remains deferred until the implementation pass is complete.


### Stage 2/3 follow-up: history preservation and route audit

- [x] Finance personal/shared classification was separated from access visibility in breakdowns, trends, family summaries, and period-close totals. Explicitly shared personal-workspace records remain visible to invited members without being counted as family-budget transactions.
- [x] Finance transaction update/archive authorization now uses the explicit sharing flag and workspace-owner authority, not the unrelated `is_personal` accounting classification.
- [x] Finance transaction responses include `is_shared`; invalid guest attempts to create private accounts or mandatory payments return controlled validation responses instead of an unhandled server error.
- [x] Home-item deletion now refuses to cascade through expense history created by another member. Vehicle deletion checks all dependent logs and maintenance rules, including private dependent rows, before allowing parent deletion.
- [x] Static route inventory confirms module-scoped workspace dependencies on shopping, meals, recipes, finance, tasks, calendar, health, home, vehicles, chat, medication courses, and birthdays. Family management and notification preferences remain account/family-scoped endpoints rather than foreign-workspace data APIs.
- [ ] Continue reviewing every write path for parent-child cascades, linked finance transactions, author labels, and revocation behavior. This is not yet a complete author-retention audit.


### Stage 3 finance CRUD expansion

- [x] Finance category authorship is stored for new records via migration `0052_finance_category_authorship`; historical categories remain `created_by = NULL` because their original author is not reliably recoverable.
- [x] Added category update and soft-deactivation; only the creator or workspace administrator may change/deactivate a category. Existing transactions retain their original category text.
- [x] Added account update and soft-deactivation; only the author or workspace administrator may change the account. Non-zero balances and system funds block deactivation, and inactive-account ledger history remains readable.
- [ ] Continue the stage 3 pass for shopping receipts/checkout, meal-plan side effects, recipes, task/calendar series, health/home/vehicle/chat child records, and cross-module finance links.


### Shopping and cross-module finance integration

- [x] Shopping scope helpers now consistently resolve item, store, and receipt scopes; receipt and store helpers are explicitly defined alongside the shared workspace scope.
- [x] Checkout refuses to combine shopping items from different workspace scopes in one receipt. Receipt ownership, store creation, and any linked finance transaction follow the source items' scope; selected funds must belong to that same scope.
- [x] Linked family-budget transactions created by checkout now carry the correct explicit sharing state and author snapshot, so invited members can see only a transaction derived from shared items.
- [x] Shopping item and receipt API responses expose `is_shared`; guest edits may update a shared item without accidentally trying to change its sharing state.
- [x] Bulk receipt-history deletion is restricted to receipts authored by the requesting member and leaves linked finance transactions intact.
- [ ] Continue auditing cross-module actions that create shopping entries from meals/recipes and actions that create finance transactions from other modules.


### Stage 2/3 parallel implementation — 2026-12-28

- [x] Chat room visibility, vehicle-log/finance atomicity, and recipe-to-shopping sharing behavior are covered by the full regression run `52330143306`.
- [x] The full regression checkpoint has now run after the implementation pass; it passed all 52 workflow steps.


### Stage 2/3 follow-up: privacy boundaries and audit access

- [x] Shopping family scopes now expose private items, stores, and receipts only to their author; explicitly shared rows remain available to workspace members. The shared scope helper is exported for meal/recipe integrations.
- [x] A checkout cannot mix private and shared items into one receipt, preventing private line items from becoming visible through a shared receipt.
- [x] Shopping receipt deletion is author-only; receipt snapshots and linked finance transactions remain independent.
- [x] Recipe category queries include both family categories and the selected owner's personal categories.
- [x] Finance transaction family queries now consistently show only shared rows or the acting user's own private rows; guest queries remain shared-only.
- [x] Vehicle-linked finance expenses can retain the vehicle's source workspace instead of being silently written into the acting user's family scope.
- [x] Added read endpoints for active and archived finance transactions. Archived entries remain queryable within the same owner/shared visibility boundary.
- [x] Deactivated mandatory-payment definitions no longer hide their historical payment runs.


### Standalone personal workspace sharing — 2026-12-28

- [x] Removed the obsolete test expectation that standalone personal workspaces must reject invitations.
- [x] Added regression coverage for a family-less owner granting module access and the invited user discovering/selecting that workspace.
- [x] Replaced the legacy 409 guard expectations with successful authorized reads across the module boundaries; revoked or missing ACLs continue to be tested separately for denial.
- [x] Branch CI run `52330143306` passed all 52 workflow steps, including standalone workspace access, module ACLs, migrations, API suites, desktop/mobile browser smoke tests, JavaScript syntax, and template parsing.


## Stage 2/3 completion record — 2026-12-28

- [x] Standalone workspace invitation and workspace discovery are covered; module-level reads and revocation denial are covered.
- [x] Personal CRUD and owner/guest isolation are covered across the module API suites. Explicit sharing is required for shared content; private-by-default behavior is retained.
- [x] Financial side effects are covered for shopping checkout/receipts/funds, home expenses, vehicle logs, account ledgers, salary contributions, and migration materialization.
- [x] Fixed standalone home-expense deletion when nullable family IDs are involved and family calendar private-event lookup where the actor's own ID must be used as the author scope.
- [x] Salary-contribution transactions are automatically marked shared with the family budget; migration materialization preserves legacy shared/private visibility from the prior personal classification.
- [x] Finance service split into account/fund operations and analytics/reporting while preserving the original service import surface. Extended module models were extracted from the route file.
- [x] The complete 52-step CI regression is green. No changes were made to `main`, production data, or Amvera.


## Latest verification checkpoint — 2026-12-28

- [x] CI run `52340141205` completed with conclusion `success`; all 52 workflow steps passed on `e2d7395750ee3dc205df0c862bd4fdba84e75856`.
- [x] The run includes the workspace ACL/private-default suite and the Chromium desktop/mobile browser smoke test. No test failures remained in this run.
- [~] This green CI run confirms the automated scenarios currently encoded; it does not prove every possible combination of eight independent permissions or replace a real iPhone Safari session.
- [ ] Stage 4 follow-up: broaden the UI permission matrix (allowed/denied cards and navigation across representative permission combinations), and expand participant lifecycle browser coverage for invite, permission update, revoke, and re-invite.
- [ ] Stage 4 follow-up: extend author/creator retention and legacy private-row quarantine checks across remaining modules; add explicit concurrent-transfer and full adjustment-path reconciliation coverage.
- [ ] Release gates remain separate: real iPhone Safari verification and Amvera preview require explicit user approval. No deployment has been performed.

The earlier dated implementation notes above record the state at their respective checkpoints. This section and the current authoritative status at the top supersede older statements that the comprehensive regression had not yet been run.

### Stage 4 ACL hardening — 2026-12-29

- [x] A new workspace invitation must grant at least one explicit module permission; an empty permission set is rejected by API validation and the settings form explains what must be selected.
- [x] Clearing every module permission on an existing member now deactivates the ACL instead of leaving an active but unusable workspace membership. The ACL row remains for history and can be reactivated by a later invitation with explicit permissions.
- [x] The settings UI distinguishes a normal permission update from closing all workspace access.
- [x] Added API regression coverage for empty invitation rejection, permission removal, immediate workspace disappearance/access denial, and re-invitation with a fresh minimal permission set.
- [ ] The focused test and full CI suite have not yet been run; they remain part of the planned comprehensive regression checkpoint.
