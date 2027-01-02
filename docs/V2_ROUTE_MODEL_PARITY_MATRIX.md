# Legacy / V2 Route and Model Parity Matrix

Branch: `rewrite/family-center-v2`
Source revision: current branch at the time of this inventory.
This is a route/model inventory, not permission to delete or migrate anything.

## 1. Runtime facts

- Amvera still runs `uvicorn app.main:app` from `amvera.yml`.
- Legacy routes below are registered directly in `app/main.py`.
- V2 routes are registered by `app/v2/main.py:create_app`.
- V2 route paths below include the router prefixes.
- Legacy forms use many POST endpoints for edits/toggles; V2 uses REST-style PATCH/PUT/DELETE for several domains.
- Matching route intent does not prove behavior parity. Payload shape, visibility, audit history, notifications and side effects still require contract-level comparison.

## 2. V2 route inventory

| Module | Method + path | Implemented behavior |
|---|---|---|
| Identity | GET `/api/v2/auth/csrf` | Issue CSRF token |
| Identity | POST `/api/v2/auth/login` | Login / create session |
| Identity | GET `/api/v2/auth/me` | Current authenticated identity |
| Identity | POST `/api/v2/auth/logout` | Revoke session |
| Profile | GET/PATCH `/api/v2/profile` | Read/update own profile and module visibility |
| Profile | PATCH `/api/v2/profile/notifications` | Update own push and mute settings |
| Profile | POST `/api/v2/profile/password` | Change password and revoke other sessions |
| Family | GET/POST/PATCH `/api/v2/family` | Read family, create family for an unassigned account, admin-only rename |
| Family | POST `/api/v2/family/invite/rotate` | Admin-only invitation rotation |
| Family | POST `/api/v2/family/join` | Join by invitation code; prevents silent family transfer |
| Dashboard | GET `/api/v2/dashboard/snapshot` | Aggregated dashboard (some placeholders remain) |
| Tasks | GET `/api/v2/tasks` | List shared and own private tasks; filters for completed and archived |
| Tasks | POST `/api/v2/tasks` | Create task |
| Tasks | POST `/api/v2/tasks/complete-batch` | Atomically complete/reopen up to 100 shared or owned tasks |\n| Tasks | PATCH `/api/v2/tasks/{task_id}` | Update task including archive/restore; owner mutation and admin for shared |
| Tasks | DELETE `/api/v2/tasks/{task_id}` | Delete task |
| Calendar | GET `/api/v2/calendar/events` | List events with optional date range |
| Calendar | POST `/api/v2/calendar/events` | Create event |
| Calendar | PATCH `/api/v2/calendar/events/{event_id}` | Update event |
| Calendar | DELETE `/api/v2/calendar/events/{event_id}` | Delete event |
| Shopping | GET `/api/v2/shopping/items` | List items; include-purchased filter |
| Shopping | POST `/api/v2/shopping/items` | Create item |
| Shopping | PATCH `/api/v2/shopping/items/{item_id}` | Update item |
| Shopping | DELETE `/api/v2/shopping/items/{item_id}` | Delete item |
| Recipes | GET `/api/v2/recipes` | List recipes |
| Recipes | POST `/api/v2/recipes` | Create recipe |
| Recipes | POST `/api/v2/recipes/{recipe_id}/add-to-shopping` | Add recipe ingredients to shopping |
| Recipes | PATCH `/api/v2/recipes/{recipe_id}` | Update recipe |
| Recipes | DELETE `/api/v2/recipes/{recipe_id}` | Delete recipe |
| Meals | GET `/api/v2/meals/week` | Weekly menu + ingredients |
| Meals | PUT `/api/v2/meals/week/{day_index}/{meal_type}` | Set weekly slot |
| Meals | GET `/api/v2/meals/dated` | List dated meal slots |
| Meals | PUT `/api/v2/meals/dated/{plan_date}/{meal_type}` | Set dated slot |
| Meals | DELETE `/api/v2/meals/dated/{plan_date}/{meal_type}` | Delete dated slot |
| Finance | GET `/api/v2/finance/summary` | Finance summary |
| Finance | GET `/api/v2/finance/cycle` | Current/configured cycle |
| Finance | PUT `/api/v2/finance/cycle` | Update cycle |
| Finance | POST `/api/v2/finance/transactions` | Create transaction |
| Finance | POST `/api/v2/finance/categories` | Create category |
| Finance | GET `/api/v2/finance/accounts` | List accounts |
| Finance | GET `/api/v2/finance/accounts/{account_id}/history` | Account entries |
| Finance | POST `/api/v2/finance/accounts/{account_id}/adjust` | Adjust account balance |
| Finance | POST `/api/v2/finance/accounts` | Create account |
| Finance | GET `/api/v2/finance/mandatory` | List mandatory payments |
| Finance | GET `/api/v2/finance/mandatory/runs` | Payment run history |
| Finance | POST `/api/v2/finance/mandatory/{payment_id}/pay` | Record payment |
| Finance | POST `/api/v2/finance/mandatory` | Create mandatory payment |
| Finance | POST `/api/v2/finance/period/close` | Close period |
| Finance | POST `/api/v2/finance/period/reopen` | Reopen period |
| System | GET `/` | V2 today page |
| System | GET `/healthz` | Health check |
| System | GET `/api/v2/meta` | Runtime metadata |

## 3. Legacy route inventory and V2 mapping

Status meanings:
- **Covered (partial)** — a V2 route of related intent exists, but parity is not proven.
- **Missing** — no corresponding V2 route/module was found in the registered V2 router set.
- **Infrastructure** — runtime/PWA/system endpoint; requires separate operational review.

### Runtime, identity and profile

| Legacy method + path | V2 counterpart | Status / unresolved parity |
|---|---|---|
| GET `/` | GET `/` | Covered (partial): V2 dashboard is a different page and not yet the production entrypoint |
| POST `/register` | — | Missing: onboarding/invitation flow |
| POST `/login` | POST `/api/v2/auth/login` | Covered (partial): compare legacy password hashes, cookie/session migration and throttling |
| POST `/logout` | POST `/api/v2/auth/logout` | Covered (partial): verify CSRF, cookie clearing and revocation semantics |
| POST `/profile/update` | PATCH `/api/v2/profile` | Covered (partial): password change separated; legacy multi-theme options narrowed to V2 dark/light |
| POST `/profile/notifications` | PATCH `/api/v2/profile/notifications` | Covered (partial): browser push subscription lifecycle still missing |
| POST `/profile/join_family` | POST `/api/v2/family/join` | Covered (partial): existing family membership cannot be silently replaced |
| Family name / invite code | GET/POST/PATCH `/api/v2/family`, POST `/invite/rotate` | Covered: family creation for an unassigned account, admin-only rename and invite rotation |
| POST `/settings/modules` | — | Missing: per-user module visibility/preferences |
| GET `/sw.js`, GET `/static/voice/{filename}`, GET `/media/voice/{filename}` | V2 static mount only | Infrastructure / missing voice endpoint parity |

### Finance

| Legacy method + path | V2 counterpart | Status / unresolved parity |
|---|---|---|
| POST `/category/add`, `/category/edit/{cat_id}`, `/category/delete/{cat_id}` | POST `/api/v2/finance/categories` | Covered (partial): update/delete category routes not found |
| POST `/transaction/add`, `/transaction/delete/{tx_id}` | POST `/api/v2/finance/transactions` | Covered (partial): V2 delete/update route not found; reconcile personal/shared and salary-contribution flags |
| POST `/budget/close_month`, `/budget/close_month_distribute`, `/budget/reopen_period` | POST `/api/v2/finance/period/close`, `/period/reopen` | Covered (partial): compare distribution, salary confirmation, snapshot/undo semantics |
| POST `/piggy/add`, `/piggy/edit/{bank_id}`, `/piggy/delete/{bank_id}`, `/piggy/toggle_share/{bank_id}`, `/piggy/distribute_custom`, `/piggy/adjust/{bank_id}` | V2 accounts list/create/adjust/history | Covered (partial): update/delete/share/distribution and opening-balance semantics not proven |
| POST `/mandatory/add`, `/mandatory/edit/{mp_id}`, `/mandatory/delete/{mp_id}`, `/mandatory/pay/{mp_id}` | V2 mandatory list/create/pay/runs | Covered (partial): edit/delete routes not found; reconcile payment history and period identity |

### Shopping and receipts

| Legacy method + path | V2 counterpart | Status / unresolved parity |
|---|---|---|
| POST `/store/add`, `/store/delete/{store_id}` | — | Missing: store management |
| POST `/shopping/add`, `/shopping/update/{item_id}`, `/shopping/toggle/{item_id}`, `/shopping/delete/{item_id}`, `/shopping/delete_batch` | V2 shopping items GET/POST/PATCH/DELETE | Covered (partial): batch delete and bought-history behavior |
| POST `/shopping/load_base`, `/shopping/send_to` | — | Missing: base basket and assignment/send workflow |
| POST `/shopping/fund/topup`, `/shopping/fund/transfer_rem` | — | Missing: shopping funds/limits |
| POST `/shopping/close_receipt` | — | Missing: receipt close/reconciliation |
| POST `/shopping/import_from_chat/{msg_id}` | — | Missing: chat-to-shopping import |
| Legacy `PurchaseReceipt`, `Store`, `ProductCatalog` models | V2 ShoppingItem only | Partial: receipts, store catalog, product catalog, actual/last price, batch and weight need mapping |

### Recipes and meals

| Legacy method + path | V2 counterpart | Status / unresolved parity |
|---|---|---|
| POST `/recipe/add`, `/recipe/edit/{recipe_id}`, `/recipe/delete/{recipe_id}` | V2 recipes GET/POST/PATCH/DELETE | Covered (partial): compare sharing, category and ingredient serialization |
| POST `/recipe/to_cart_selected` | POST `/api/v2/recipes/{recipe_id}/add-to-shopping` | Covered (partial): V2 endpoint adds ingredients for a recipe; selected subset semantics not confirmed |
| POST `/mealplan/set`, `/mealplan/date/set` | V2 meals weekly/dated PUT | Covered (partial): compare slot replacement, picker payloads and ingredient aggregation |

### Tasks, calendar and birthdays

| Legacy method + path | V2 counterpart | Status / unresolved parity |
|---|---|---|
| POST `/task/create_smart`, `/tasklist/edit/{list_id}`, `/taskitem/add/{list_id}`, `/taskitem/edit/{item_id}`, `/taskitem/toggle/{item_id}`, `/tasks/complete_batch` | V2 tasks GET/POST/PATCH/DELETE | Covered (partial): task lists, recurring reminders, batch completion, allowed-users, archive and schedule semantics |
| POST `/cal/add`, `/cal/edit/{rem_id}`, `/cal/delete/{rem_id}`, `/cal/done/{rem_id}` | V2 calendar events GET/POST/PATCH/DELETE/POST complete | Covered (partial): recurrence intervals, custom next date, private/family visibility and completion are implemented; push delivery and exact legacy allowed-user semantics still require parity review |
| POST `/bday/add`, `/bday/edit/{bday_id}`, `/bday/delete/{bday_id}`, `/bday/update_gifts/{bday_id}` | — | Missing: birthdays and gift ideas |

### Chat, status and realtime

| Legacy method + path | V2 counterpart | Status / unresolved parity |
|---|---|---|
| WEBSOCKET `/ws/{family_id}/{user_id}` | — | Missing: authenticated V2 realtime channel |
| POST `/chat/room/clear_period/{room_id}`, `/chat/room/create`, `/chat/room/delete/{room_id}` | — | Missing: chat rooms |
| POST `/api/chat/send`, `/api/chat/edit/{msg_id}`, `/api/chat/delete/{msg_id}`, `/api/chat/voice`, GET `/media/voice/{filename}` | — | Missing: messages, voice, attachments and moderation |
| POST `/chat/forward_list/{msg_id}` | — | Missing: forwarding |
| POST `/status/send`, `/status/button/add`, `/status/button/edit/{btn_id}`, `/status/button/delete/{btn_id}` | — | Missing: quick statuses and family status feed |

### English, health, vehicle, storage and push

| Legacy method + path | V2 counterpart | Status / unresolved parity |
|---|---|---|
| GET/PUT `/api/english/progress`, POST `/english/answer`, `/english/unlock_next`, `/english/import` | — | Missing: English learning module and progress API |
| POST `/health/treatment/add`, `/health/treatment/dose/{tr_id}`, `/health/treatment/stop/{tr_id}` | — | Missing: treatment courses/doses |
| POST `/health/med/add`, `/health/med/edit/{med_id}`, `/health/med/to_shop/{med_id}`, `/health/med/delete/{med_id}` | — | Missing: medicine cabinet and shopping integration |
| POST `/health/visit/add`, `/health/visit/edit/{visit_id}`, `/health/visit/delete/{visit_id}`, `/health/visit/complete/{visit_id}`, `/health/checkup/done` | — | Missing: appointments and checkup history |
| POST `/car/settings`, `/car/mileage`, `/car/fuel`, `/car/transfer_remainder`, `/car/maintenance` | — | Missing: vehicle profile and logs |
| POST `/storage/add`, `/storage/delete/{item_id}` | — | Missing: storage inventory |
| GET `/api/push/vapid_public_key`, POST `/api/push/subscribe` | — | Missing: push subscription management and delivery |

## 4. Legacy model inventory

| Legacy model / table | V2 model found | Status |
|---|---|---|
| Family / `families` | Family | Partial: compare fields, invitations and family settings |
| User / `users` | User | Partial: compare profile, role, module flags, salary schedule and session fields |
| Category / `categories` | FinanceCategory | Partial: duplicate names and transaction references |
| Transaction / `transactions` | FinanceTransaction | Partial: privacy, salary contributions, archive, period label, author audit |
| PiggyBank / `piggy_banks` | FinanceAccount + FinanceAccountEntry | Partial: opening balance and allocation metadata |
| MandatoryPayment / `mandatory_payments` | FinanceMandatoryPayment + FinanceMandatoryPaymentRun | Partial: mutable paid flag vs immutable period payment history |
| TaskList / `task_lists`, TaskItem / `tasks` | Task | Partial: list hierarchy and reminder semantics |
| CalendarReminder / `calendar_reminders` | CalendarEvent | Partial: recurrence, custom date, visibility and completion fields exist in V2; existing rows are not migrated and notification delivery is not ported |
| ShoppingItem / `shopping_items` | ShoppingItem | Partial: inspect field compatibility |
| Store / `stores`, ProductCatalog / `product_catalog`, PurchaseReceipt / `purchase_receipts` | — | Missing |
| Recipe / `recipes` | Recipe | Partial: inspect field compatibility |
| WeeklyMealPlan / `weekly_meal_plan`, DatedMealPlan / `dated_meal_plans` | WeeklyMealPlan, DatedMealPlan | Partial: inspect field compatibility |
| Birthday / `birthdays` | Birthday (`birthdays_v2`) | Partial: V2 CRUD/privacy exists; legacy rows are not migrated yet |
| ChatRoom / `chat_rooms`, ChatMessage / `chat_messages` | — | Missing |
| CarProfile / `car_profiles`, CarLog / `car_logs` | — | Missing |
| EnglishWord / `english_words`, UserEnglishProgress / `user_english_progress`, UserEnglishLevel / `user_english_levels`, EnglishCourseSnapshot / `english_course_snapshots` | — | Missing |
| QuickStatusButton / `quick_status_buttons`, FamilyStatusLog / `family_status_logs` | — | Missing |
| MedicineCabinetItem / `medicine_cabinet`, ActiveTreatmentCourse / `active_treatments`, DoctorAppointment / `doctor_appointments`, CheckupHistory / `checkup_history` | — | Missing |
| StorageItem / `storage_items` | — | Missing |
| PushSubscription / `push_subscriptions` | — | Missing |

## 5. Confirmed parity gaps requiring implementation or explicit retirement decision

1. Account registration and first-run family onboarding now exist in V2; profile editing, joining and family invitation settings are available.
2. Birthday CRUD and family visibility now exist in an isolated V2 table. Existing legacy birthdays are not copied automatically.
2. Finance category update/delete, transaction update/delete, account update/delete/share/allocation, mandatory-payment update/delete and full period-distribution behavior.
3. Store/product catalog, base basket, shopping funds, batch actions, receipt workflow and chat imports.
4. Task-list hierarchy, recurring reminders, batch completion and fine-grained allowed-users visibility.
5. Legacy birthday data reconciliation; V2 birthday management and dashboard content are implemented.
6. Chat rooms/messages/voice/realtime and forwarding.
7. English progress/lesson API and the cumulative vocabulary learning experience.
8. Health treatment, medication, doctor appointments and checkup history.
9. Vehicle records, storage inventory and push notifications.
10. Full dashboard parity; V2 currently has placeholder finance/health/priority sections.

## 6. Next implementation order

1. Finish endpoint and field-level contract tests for already-present V2 domains (finance, shopping, recipes, meals, tasks, calendar).
2. Add missing CRUD routes only after matching V2 service and schema semantics are explicit.
3. Remaining missing domains include legacy calendar data/push delivery, stores/receipts, English, health, vehicle/storage, chat/realtime and push.
4. Wire dashboard sections only to real services; remove placeholder values when their modules are implemented.
5. Add route registry tests that enumerate expected method/path pairs for each V2 router and ensure every protected mutation requires CSRF and authentication.
6. Run the complete test suite and migration checks on an isolated database.
7. Only then plan entrypoint cutover; keep rollback and legacy tables intact.

## 7. Deletion gate

No legacy route, model, helper, template, JavaScript or table is safe to remove merely because a similarly named V2 feature exists. Require:
- behavior and payload parity tests;
- authorization/privacy parity;
- data mapping and reconciliation;
- no remaining imports or UI references;
- tested backup and rollback;
- explicit production cutover approval.

No production data was accessed or changed during this inventory. No deployment configuration, `main`, old branches or old pull requests were changed.
