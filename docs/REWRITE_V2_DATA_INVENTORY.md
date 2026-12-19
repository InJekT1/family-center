# Legacy data model inventory

Source: app/models.py on main commit cf397770cde0c1c29460315fbc99dc1bc7e5f66e.  
Inventory contains 32 SQLAlchemy model classes/tables. This is a schema-name inventory, not a complete migration specification; inspect every column, default, nullability, index and foreign key before writing migrations.

| Model | Table | V2 ownership |
|---|---|---|
| Family | families | family |
| User | users | identity, family, profile_settings |
| Category | categories | finance |
| PiggyBank | piggy_banks | finance |
| MandatoryPayment | mandatory_payments | finance |
| Transaction | transactions | finance |
| Store | stores | shopping |
| ProductCatalog | product_catalog | shopping |
| ShoppingItem | shopping_items | shopping |
| Recipe | recipes | recipes |
| TaskList | task_lists | tasks |
| TaskItem | tasks | tasks |
| Birthday | birthdays | calendar |
| CalendarReminder | calendar_reminders | calendar |
| ChatRoom | chat_rooms | chat |
| ChatMessage | chat_messages | chat |
| CarProfile | car_profiles | vehicle |
| CarLog | car_logs | vehicle, finance |
| EnglishWord | english_words | learning |
| UserEnglishProgress | user_english_progress | learning |
| UserEnglishLevel | user_english_levels | learning |
| EnglishCourseSnapshot | english_course_snapshots | learning |
| QuickStatusButton | quick_status_buttons | family |
| FamilyStatusLog | family_status_logs | family |
| PurchaseReceipt | purchase_receipts | shopping, finance |
| MedicineCabinetItem | medicine_cabinet | health |
| ActiveTreatmentCourse | active_treatments | health |
| DoctorAppointment | doctor_appointments | health, calendar |
| CheckupHistory | checkup_history | health |
| WeeklyMealPlan | weekly_meal_plan | meal_planning |
| DatedMealPlan | dated_meal_plans | meal_planning |
| StorageItem | storage_items | home_inventory |
| PushSubscription | push_subscriptions | notifications |

Note: the source audit counted 32 model classes, but the table above enumerates the models present in app/models.py; verify the final count against the source before migration. The authoritative list is the actual SQLAlchemy metadata, not this document.

## Migration hazards
- Many tables are family-scoped; target repositories must enforce family ownership on every query and mutation.
- Some records are user-owned or have shared/private visibility and allowed-user lists.
- Chat messages may reference private voice files outside the database.
- English progress exists in both per-word tables and a JSON snapshot; reconcile both without double-counting progress or vocabulary.
- Budget periods and closed-period snapshots are operational history, not disposable caches.
- Shopping receipts store item groups in JSON; preserve parseable payloads and quarantine malformed rows rather than dropping them.
- Treatment dose history is stored in JSON; preserve original content and timestamps.
- Existing timestamps may be naive local time; define a timezone conversion policy before converting to UTC.
- Several monetary fields are Float in the legacy schema; use decimal-safe conversion with explicit rounding and reconciliation reports.
- SQLite indexes and foreign-key behavior must be inventoried separately; model declarations alone may not represent every migration-added index.
