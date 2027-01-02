# Legacy route migration matrix

Baseline: main commit cf397770cde0c1c29460315fbc99dc1bc7e5f66e.  
Source: app/main.py (3,367 lines; 101 route decorators).  
Purpose: prevent endpoint/function loss during v2 rewrite. Route names below are inventory, not an instruction to preserve legacy URL shapes.

| Legacy route group | Routes / operations | Target v2 module |
|---|---|---|
| Root and realtime | GET /, GET /sw.js, GET /static/voice/{filename}, GET /media/voice/{filename}, WS /ws/{family_id}/{user_id} | dashboard, notifications, chat |
| Authentication | POST /register, /login, /logout | identity/security |
| Profile/family | POST /profile/update, /profile/notifications, /profile/join_family, /settings/modules | family, profile_settings |
| Budget categories | POST /category/add, /category/edit/{cat_id}, /category/delete/{cat_id} | finance |
| Transactions | POST /transaction/add, /transaction/delete/{tx_id} | finance |
| Budget periods | POST /budget/close_month, /budget/close_month_distribute, /budget/reopen_period | finance |
| Savings and mandatory payments | POST /piggy/distribute_custom, /piggy/adjust/{bank_id}, /piggy/add, /piggy/edit/{bank_id}, /piggy/delete/{bank_id}, /piggy/toggle_share/{bank_id}, /mandatory/add, /mandatory/pay/{mp_id}, /mandatory/edit/{mp_id}, /mandatory/delete/{mp_id} | finance |
| Shopping and stores | POST /store/add, /store/delete/{store_id}, /shopping/add, /shopping/update/{item_id}, /shopping/toggle/{item_id}, /shopping/delete_batch, /shopping/delete/{item_id}, /shopping/load_base, /shopping/send_to | shopping |
| Shopping funds and receipts | POST /shopping/fund/topup, /shopping/fund/transfer_rem, /shopping/close_receipt, /shopping/import_from_chat/{msg_id} | shopping, finance, chat |
| Recipes | POST /recipe/add, /recipe/edit/{recipe_id}, /recipe/to_cart_selected, /recipe/delete/{recipe_id} | recipes, shopping |
| Meal planning | POST /mealplan/set, /mealplan/date/set | meal_planning |
| Tasks | POST /task/create_smart, /tasklist/edit/{list_id}, /taskitem/add/{list_id}, /taskitem/edit/{item_id}, /taskitem/toggle/{item_id}, /tasks/complete_batch | tasks |
| Calendar and birthdays | POST /bday/add, /bday/edit/{bday_id}, /bday/delete/{bday_id}, /bday/update_gifts/{bday_id}, /cal/add, /cal/edit/{rem_id}, /cal/delete/{rem_id}, /cal/done/{rem_id} | calendar |
| Chat rooms and messages | POST /chat/room/clear_period/{room_id}, /chat/room/create, /chat/room/delete/{room_id}, /chat/forward_list/{msg_id}, /api/chat/send, /api/chat/edit/{msg_id}, /api/chat/delete/{msg_id}, /api/chat/voice | chat |
| Vehicle | POST /car/settings, /car/mileage, /car/fuel, /car/transfer_remainder, /car/maintenance | vehicle, finance |
| English course | GET /api/english/progress, PUT /api/english/progress, POST /english/answer, /english/unlock_next, /english/import | learning |
| Push notifications | GET /api/push/vapid_public_key, POST /api/push/subscribe | notifications |
| Family status | POST /status/send, /status/button/add, /status/button/delete/{btn_id}, /status/button/edit/{btn_id} | family, notifications |
| Health | POST /health/treatment/add, /health/treatment/dose/{tr_id}, /health/treatment/stop/{tr_id}, /health/med/add, /health/med/to_shop/{med_id}, /health/med/delete/{med_id}, /health/visit/add, /health/visit/complete/{visit_id}, /health/checkup/done, /health/med/edit/{med_id}, /health/visit/edit/{visit_id}, /health/visit/delete/{visit_id} | health, shopping |
| Home inventory | POST /storage/add, /storage/delete/{item_id} | home_inventory |

## Current v2 endpoint coverage (incremental)

| V2 endpoint | Coverage | Notes |
|---|---|---|
| GET /api/v2/shopping/items | Implemented | Family-scoped list; optional `include_purchased=false`. |
| POST /api/v2/shopping/items | Implemented | CSRF-protected create; item-level store and quantity. |
| PATCH /api/v2/shopping/items/{item_id} | Implemented | CSRF-protected update and purchased timestamp. |
| DELETE /api/v2/shopping/items/{item_id} | Implemented | CSRF-protected, family-scoped delete. |
| GET /api/v2/recipes | Implemented | Family-shared recipes plus the current user's private recipes. |
| POST /api/v2/recipes | Implemented | CSRF-protected recipe creation. |
| PATCH /api/v2/recipes/{recipe_id} | Implemented | Owner-only recipe updates. |
| DELETE /api/v2/recipes/{recipe_id} | Implemented | Owner-only recipe deletion. |
| POST /api/v2/recipes/{recipe_id}/add-to-shopping | Implemented | Adds all or selected recipe ingredients to the current family list; skips existing open items and rejects private/foreign recipes. |
| GET /api/v2/meals/week | Implemented | Seven-day plan and ingredient summary. |
| PUT /api/v2/meals/week/{day_index}/{meal_type} | Implemented | Upsert one of 21 weekly slots. |
| GET /api/v2/meals/dated | Implemented | Date-range query, capped at 366 days. |
| PUT /api/v2/meals/dated/{plan_date}/{meal_type} | Implemented | Upsert meal for an arbitrary date. |
| DELETE /api/v2/meals/dated/{plan_date}/{meal_type} | Implemented | CSRF-protected dated-plan removal. |

Shopping still needs store catalog management, named lists, receipts, budgets/funds, chat import, and legacy data migration. Recipe-to-shopping now supports all or selected ingredients, store assignment, duplicate skipping, and family/private-recipe authorization. Legacy recipe/menu data migration remains outstanding.

## Recipe-to-shopping integration (2026-12-19)

The v2 recipe flow now exposes `POST /api/v2/recipes/{recipe_id}/add-to-shopping`:
- Omit `selected_ingredients` to add every parsed ingredient, or pass an explicit subset.
- Assign an optional store name to every newly created item.
- Ingredient parsing supports comma, semicolon, and newline separators and removes repeats within the recipe.
- Existing open family-list items are skipped case-insensitively; purchased items do not block a future addition.
- Private recipes remain owner-only and foreign-family recipes return not found.
- Today dashboard shows the recipe list with a one-tap add-to-shopping action.

Focused API tests cover default-all, selected-only, duplicate skipping, invalid ingredient selection, private recipe access, and cross-family access.

## Recipe and shopping UI follow-up (2026-12-19)

- Today dashboard now renders recipe edit/delete controls only for the recipe owner; server-side owner checks remain authoritative.
- Recipe payloads include the owning user ID, and the dashboard snapshot exposes the authenticated current user ID solely to decide which owner controls to render.
- Inline edits use the existing PATCH endpoint; deletes use the existing DELETE endpoint.
- Recipe-to-shopping supports escaped and real line breaks plus comma/semicolon separators.
- Focused tests cover ingredient normalization, duplicate skipping, family/private visibility, owner metadata, and the dashboard identity value.

## Migration gates
- Each legacy operation must be mapped to a new service/use case and a new endpoint or explicitly retired with product approval.
- Keep an endpoint parity checklist and test every create/read/update/delete path.
- Re-check object ownership and family scoping; never port an endpoint without its authorization test.
- Preserve side effects deliberately: notifications, realtime broadcasts, chat list forwarding, shopping fund updates, budget close/reopen, and medicine reminders.
- Legacy line numbers are informational only; re-run inventory after changes to main.
