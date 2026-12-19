from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, DateTime, Index, UniqueConstraint
from datetime import datetime
from .database import Base

class Family(Base):
    __tablename__ = "families"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, default="Наша Семья")
    invite_code = Column(String, unique=True, index=True)
    current_period = Column(String, default="")
    budget_close_day = Column(Integer, default=9)  # последний день семейного цикла (день последнего планового поступления)
    food_fund_budget = Column(Float, default=0.0)
    food_fund_spent = Column(Float, default=0.0)
    household_fund_budget = Column(Float, default=0.0)
    household_fund_spent = Column(Float, default=0.0)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    display_name = Column(String)
    hashed_password = Column(String)
    session_version = Column(Integer, nullable=False, default=1, server_default="1")
    family_id = Column(Integer, ForeignKey("families.id"), nullable=True)
    is_admin = Column(Boolean, default=False)
    role = Column(String, default="close_circle") # close_circle или relative
    birth_date = Column(String, default="")       # YYYY-MM-DD для чекапов
    gender = Column(String, default="M")          # M или F
    theme = Column(String, default="light")

    show_budget = Column(Boolean, default=True)
    show_shopping = Column(Boolean, default=True)
    show_tasks = Column(Boolean, default=True)
    show_auto = Column(Boolean, default=True)
    show_english = Column(Boolean, default=True)
    show_chat = Column(Boolean, default=True)
    show_health = Column(Boolean, default=True)
    show_recipes = Column(Boolean, default=True)
    show_bdays = Column(Boolean, default=True)
    show_storage = Column(Boolean, default=True)
    last_seen = Column(DateTime, nullable=True)
    push_enabled = Column(Boolean, default=True)
    mute_until = Column(DateTime, nullable=True)
    show_statuses = Column(Boolean, default=True)
    salary_day = Column(Integer, nullable=True)  # день ежемесячного поступления, 1–31; None — не участвует в авто-закрытии
    weather_city = Column(String, default="")  # город для прогноза погоды


class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    t_type = Column(String)
    name = Column(String)

class PiggyBank(Base):
    __tablename__ = "piggy_banks"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    owner_id = Column(Integer, ForeignKey("users.id"))
    name = Column(String)
    sub_tag = Column(String, nullable=True)
    is_main = Column(Boolean, default=False)
    current_amount = Column(Float, default=0.0)
    target_amount = Column(Float, default=0.0)
    months_to_goal = Column(Integer, default=1)
    allocation_percent = Column(Float, default=0.0)
    is_manual_percent = Column(Boolean, default=False)
    is_shared = Column(Boolean, default=True)
    allowed_users = Column(String, default="")

class PiggyBankOperation(Base):
    """Append-only ledger for savings movements; bank_name survives bank deletion."""
    __tablename__ = "piggy_bank_operations"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"), index=True)
    bank_id = Column(Integer, nullable=True, index=True)
    bank_name = Column(String, default="")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    author_name = Column(String, default="")
    operation_type = Column(String, default="adjustment")
    amount = Column(Float, default=0.0)
    balance_after = Column(Float, default=0.0)
    comment = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.now, index=True)


class MandatoryPayment(Base):
    __tablename__ = "mandatory_payments"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    title = Column(String)
    default_amount = Column(Float, default=0.0)
    remember_amount = Column(Boolean, default=False)
    is_paid_this_month = Column(Boolean, default=False)
    is_shared = Column(Boolean, default=True)

class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    author_name = Column(String, default="")
    type = Column(String)
    category = Column(String)
    comment = Column(String, nullable=True)
    amount = Column(Float)
    is_personal = Column(Boolean, default=False)
    is_salary_contribution = Column(Boolean, default=False)
    mandatory_payment_id = Column(Integer, nullable=True, index=True)
    period_label = Column(String, default="")
    is_archived = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)

class Store(Base):
    __tablename__ = "stores"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    name = Column(String)

class ProductCatalog(Base):
    __tablename__ = "product_catalog"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    name = Column(String, index=True)

class ShoppingItem(Base):
    __tablename__ = "shopping_items"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    name = Column(String)
    store_name = Column(String, default="Любой")
    max_price = Column(Float, default=0.0)
    product_url = Column(String, default="")
    batch_id = Column(String, default="")
    is_bought = Column(Boolean, default=False)
    bought_at = Column(DateTime, nullable=True)
    is_base_basket = Column(Boolean, default=False)
    assigned_to = Column(String, nullable=True)
    actual_price = Column(Float, default=0.0)
    last_price = Column(Float, default=0.0)
    weight = Column(String, default="")
    # Quantity basis for the last saved purchase price; may differ from current cart quantity.
    price_weight = Column(String, default="")


class Recipe(Base):
    __tablename__ = "recipes"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    owner_id = Column(Integer, ForeignKey("users.id"))
    category = Column(String)
    title = Column(String)
    ingredients = Column(String)
    instructions = Column(String)
    is_shared = Column(Boolean, default=True)
class TaskList(Base):
    __tablename__ = "task_lists"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    owner_id = Column(Integer, ForeignKey("users.id"))
    title = Column(String)
    reminders_json = Column(String, default="[]")
    is_shared = Column(Boolean, default=True)
    allowed_users = Column(String, default="")
    is_archived = Column(Boolean, default=False)

class TaskItem(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    list_id = Column(Integer, ForeignKey("task_lists.id"), nullable=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    owner_id = Column(Integer, ForeignKey("users.id"))
    title = Column(String)
    time_slot = Column(String, default="") # Тайминг распорядка дня (напр. 08:30)
    is_shared = Column(Boolean, default=True)
    allowed_users = Column(String, default="")
    is_done = Column(Boolean, default=False)
    completed_at = Column(DateTime, nullable=True)
    completed_by = Column(String, nullable=True)
    is_archived = Column(Boolean, default=False)
    due_date = Column(String, default="")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=True)


class Birthday(Base):
    __tablename__ = "birthdays"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    owner_id = Column(Integer, ForeignKey("users.id"))
    person_name = Column(String)
    birth_date = Column(String)
    gift_ideas = Column(String, default="")
    is_shared = Column(Boolean, default=True)

class CalendarReminder(Base):
    __tablename__ = "calendar_reminders"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    owner_id = Column(Integer, ForeignKey("users.id"))
    title = Column(String)
    remind_at = Column(String)
    repeat_interval = Column(String, default="once")
    custom_next_date = Column(String, nullable=True)
    repeat_anchor_day = Column(Integer, nullable=True)
    is_shared = Column(Boolean, default=True)
    allowed_users = Column(String, default="")

class ChatRoom(Base):
    """Комнаты чатов: личные, групповые и Чат с помощником"""
    __tablename__ = "chat_rooms"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    title = Column(String, default="")
    chat_type = Column(String, default="group") # direct, group, assistant
    member_ids = Column(String, default="")     # ID участников через запятую
    updated_at = Column(DateTime, default=datetime.now)
    owner_id = Column(Integer, nullable=True)

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, ForeignKey("chat_rooms.id"), nullable=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    sender_id = Column(Integer, ForeignKey("users.id"))
    recipient_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    sender_name = Column(String)
    text = Column(String, default="")
    audio_path = Column(String, nullable=True)
    voice_duration = Column(Integer, default=0)     # Длительность в секундах
    voice_waveform = Column(String, default="[]")   # JSON массив амплитуд
    status = Column(String, default="read")         # sent, delivered, read
    shopping_batch_id = Column(String, default="")  # Связь со списком покупок в Помощнике
    read_at = Column(DateTime, nullable=True)
    edited_at = Column(DateTime, nullable=True)
    deleted_at = Column(DateTime, nullable=True)
    deleted_for_user_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    owner_id = Column(Integer, nullable=True)

class CarProfile(Base):
    __tablename__ = "car_profiles"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    car_name = Column(String, default="Мой автомобиль")
    car_type = Column(String(20), default="sedan")
    car_color = Column(String(20), default="#64748b")
    current_mileage = Column(Integer, default=0)
    last_oil_mileage = Column(Integer, default=0)
    oil_interval = Column(Integer, default=7500)
    work_days = Column(Integer, default=15)
    work_dist_roundtrip = Column(Float, default=75.0)
    weekend_days = Column(Integer, default=15)
    weekend_dist_per_day = Column(Float, default=20.0)
    avg_consumption = Column(Float, default=10.5)
    planned_fuel_price = Column(Float, default=75.0)
    buffer_percent = Column(Float, default=10.0)
    fuel_budget_month = Column(Float, default=0.0)
    fuel_spent_month = Column(Float, default=0.0)
    maintenance_fund = Column(Float, default=0.0)
    next_service_title = Column(String, default="")
    next_service_mileage = Column(Integer, nullable=True)
    next_service_date = Column(String, default="")
    next_service_items = Column(String, default="")
    last_mileage_check = Column(DateTime, default=datetime.now) # Дата последнего внесения пробега

class CarLog(Base):
    __tablename__ = "car_logs"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    car_id = Column(Integer, ForeignKey("car_profiles.id"), nullable=True, index=True)
    log_type = Column(String)
    title = Column(String)
    liters = Column(Float, default=0.0)
    price_per_liter = Column(Float, default=0.0)
    amount = Column(Float, default=0.0)
    mileage_at = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)

class CarSupplyItem(Base):
    """Consumables shopping list scoped to one family vehicle."""
    __tablename__ = "car_supply_items"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"), index=True)
    car_id = Column(Integer, ForeignKey("car_profiles.id"), index=True)
    name = Column(String(120))
    quantity = Column(String(40), default="")
    is_bought = Column(Boolean, default=False)
    is_archived = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    bought_at = Column(DateTime, nullable=True)


class CarSeasonalTask(Base):
    """Recurring or one-off seasonal maintenance reminder for a single family vehicle."""
    __tablename__ = "car_seasonal_tasks"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"), index=True)
    car_id = Column(Integer, ForeignKey("car_profiles.id"), index=True)
    title = Column(String(80))
    category = Column(String(32), default="Прочее")
    due_date = Column(String(10), index=True)
    repeat_months = Column(Integer, default=12)
    is_active = Column(Boolean, default=True, index=True)
    completed_count = Column(Integer, default=0)
    last_completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.now)


class CarDocument(Base):
    """Expiry reminder metadata only; never stores policy or identity document numbers."""
    __tablename__ = "car_documents"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"), index=True)
    car_id = Column(Integer, ForeignKey("car_profiles.id"), index=True)
    title = Column(String(60))
    expires_on = Column(String(10), index=True)
    remind_days = Column(Integer, default=30)
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, nullable=True)


class EnglishWord(Base):
    __tablename__ = "english_words"
    id = Column(Integer, primary_key=True, index=True)
    level = Column(String, index=True)
    block_num = Column(Integer, default=1)
    word = Column(String)
    transcription = Column(String)
    ru_transcription = Column(String)
    translation = Column(String)
    confusable_group = Column(String, default="")

class UserEnglishProgress(Base):
    __tablename__ = "user_english_progress"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    word_id = Column(Integer, ForeignKey("english_words.id"))
    correct_count = Column(Integer, default=0)
    error_count = Column(Integer, default=0)
    is_mastered = Column(Boolean, default=False)
    last_practiced = Column(DateTime, default=datetime.now)

class UserEnglishLevel(Base):
    __tablename__ = "user_english_levels"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    unlocked_level = Column(String, default="A0")
    unlocked_block = Column(Integer, default=1)


class EnglishCourseSnapshot(Base):
    """Полный локальный прогресс интерактивного курса английского для одного аккаунта."""
    __tablename__ = "english_course_snapshots"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, index=True, nullable=False)
    payload_json = Column(String, default="{}")
    revision = Column(Integer, default=1, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class QuickStatusButton(Base):
    """Настраиваемые кнопки быстрых статусов на экране Сегодня"""
    __tablename__ = "quick_status_buttons"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    emoji = Column(String, default="🚗")
    label = Column(String)
    is_active = Column(Boolean, default=True)


class FamilyStatusLog(Base):
    """Текущий активный статус члена семьи"""
    __tablename__ = "family_status_logs"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    user_name = Column(String)
    status_text = Column(String)
    updated_at = Column(DateTime, default=datetime.now)

class PurchaseReceipt(Base):
    """Закрытые чеки покупок для иерархии День -> Магазин -> Товары"""
    __tablename__ = "purchase_receipts"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    user_name = Column(String)
    fund_type = Column(String, default="food") # food (Продукты) или household (Быт / Дети)
    total_amount = Column(Float, default=0.0)
    items_json = Column(String, default="[]") # Список купленных позиций с ценами и магазинами
    is_archived = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)

class ShoppingFund(Base):
    """Дополнительный семейный фонд покупок с собственным лимитом и расходами."""
    __tablename__ = "shopping_funds"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"), index=True)
    name = Column(String, nullable=False)
    budget = Column(Float, default=0.0)
    spent = Column(Float, default=0.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)


class MedicineCabinetItem(Base):
    """Домашняя аптечка (каталог лекарств и сроки годности)"""
    __tablename__ = "medicine_cabinet"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    name = Column(String)
    category = Column(String, default="Прочее") # Жаропонижающее, Горло/Нос, ЖКТ, Перевязка и др.
    expiry_date = Column(String) # Формат YYYY-MM
    quantity_note = Column(String, default="")

class ActiveTreatmentCourse(Base):
    """Блок 'Сейчас принимаем' (трекер приёма лекарств и температуры)"""
    __tablename__ = "active_treatments"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    patient_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    patient_name = Column(String)
    medicine_name = Column(String)
    dosage = Column(String)
    interval_hours = Column(Float, default=6.0)  # legacy compatibility
    next_dose_at = Column(DateTime)
    last_temp = Column(String, default="")
    is_active = Column(Boolean, default=True)
    logs_json = Column(String, default="[]")
    course_start_at = Column(DateTime, nullable=True)
    duration_days = Column(Integer, default=1)
    doses_per_day = Column(Integer, default=1)
    meal_relation = Column(String, default="with")  # before, after, with, fasting
    schedule_json = Column(String, default="[]")  # ordered ISO timestamps for planned doses
    next_dose_index = Column(Integer, default=0)
    reminder_interval_minutes = Column(Integer, default=30)
    pending_dose_at = Column(DateTime, nullable=True)
    reminder_count = Column(Integer, default=0)

class DoctorAppointment(Base):
    """Запись к врачу и архив здоровья"""
    __tablename__ = "doctor_appointments"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    patient_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    patient_name = Column(String)
    specialty = Column(String)
    clinic_place = Column(String, default="")
    visit_at = Column(String) # YYYY-MM-DDTHH:MM
    notes = Column(String, default="")
    doctor_recommendations = Column(String, default="")
    is_completed = Column(Boolean, default=False)

class CheckupHistory(Base):
    """Пройденные чекапы Минздрава РФ (№ 514н / № 404н)"""
    __tablename__ = "checkup_history"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    member_id = Column(Integer, ForeignKey("users.id"))
    checkup_code = Column(String)
    completed_at = Column(DateTime, default=datetime.now)

class WeeklyMealPlan(Base):
    """Планировщик Меню на неделю (Пн-Вс, Завтрак/Обед/Ужин)"""
    __tablename__ = "weekly_meal_plan"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    day_index = Column(Integer) # 0=Пн .. 6=Вс
    meal_type = Column(String)  # breakfast, lunch, dinner
    recipe_id = Column(Integer, ForeignKey("recipes.id"), nullable=True)
    custom_title = Column(String, default="")

class DatedMealPlan(Base):
    """Блюдо, запланированное на конкретную календарную дату."""
    __tablename__ = "dated_meal_plans"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    plan_date = Column(String, index=True)  # YYYY-MM-DD
    meal_type = Column(String, default="dinner")
    recipe_id = Column(Integer, ForeignKey("recipes.id"), nullable=True)
    custom_title = Column(String, default="")


class StorageItem(Base):
    """Система хранения вещей (сезонные, детские, коробки)"""
    __tablename__ = "storage_items"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    title = Column(String)
    category = Column(String, default="Сезонное")
    location = Column(String)

class UserNotificationPreference(Base):
    """Per-user push categories; absent rows preserve historical all-enabled behavior."""
    __tablename__ = "user_notification_preferences"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True, index=True)
    tasks_enabled = Column(Boolean, nullable=False, default=True)
    health_enabled = Column(Boolean, nullable=False, default=True)
    birthdays_enabled = Column(Boolean, nullable=False, default=True)
    chat_enabled = Column(Boolean, nullable=False, default=True)


class PushSubscription(Base):
    """Подписки iOS/Android на системные Web Push уведомления"""
    __tablename__ = "push_subscriptions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    endpoint = Column(String)
    p256dh = Column(String)
    auth = Column(String)
    user_agent = Column(String(500), nullable=False, default="")
    created_at = Column(DateTime, nullable=True, default=datetime.now)
    last_registered_at = Column(DateTime, nullable=True, default=datetime.now)


class ScheduledPushDelivery(Base):
    """Persistent queue for scheduled push reminders, one row per recipient."""
    __tablename__ = "scheduled_push_deliveries"
    id = Column(Integer, primary_key=True, index=True)
    event_key = Column(String(180), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    family_id = Column(Integer, ForeignKey("families.id"), nullable=True, index=True)
    title = Column(String(180), nullable=False)
    body = Column(String(500), nullable=False)
    url = Column(String(500), nullable=False, default="/")
    category = Column(String(24), nullable=False, default="general")
    status = Column(String(16), nullable=False, default="pending", index=True)
    attempts = Column(Integer, nullable=False, default=0)
    next_attempt_at = Column(DateTime, nullable=False, default=datetime.now, index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    sent_at = Column(DateTime, nullable=True)
    __table_args__ = (
        UniqueConstraint("event_key", "user_id", name="uq_scheduled_push_event_user"),
    )


class OfflineTaskOperation(Base):
    """Idempotency receipts for task state changes queued while offline."""
    __tablename__ = "offline_task_operations"
    id = Column(Integer, primary_key=True, index=True)
    action_id = Column(String(36), nullable=False, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    family_id = Column(Integer, ForeignKey("families.id"), nullable=False, index=True)
    task_item_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    desired_is_done = Column(Boolean, nullable=False)
    applied_at = Column(DateTime, nullable=False, default=datetime.now)


class OfflineShoppingOperation(Base):
    """Idempotency ledger for safe offline shopping-list mutations."""
    __tablename__ = "offline_shopping_operations"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    operation_key = Column(String(36), nullable=False)
    payload_hash = Column(String(64), nullable=False)
    operation_type = Column(String(32), nullable=False)
    result_json = Column(String, default="{}")
    created_at = Column(DateTime, default=datetime.now)
    __table_args__ = (
        UniqueConstraint("family_id", "operation_key", name="uq_offline_shopping_family_key"),
    )


class BudgetOperation(Base):
    """Idempotency ledger for money-moving form submissions."""
    __tablename__ = "budget_operations"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    operation_key = Column(String(128), nullable=False)
    operation_type = Column(String(64), nullable=False, default="")
    created_at = Column(DateTime, default=datetime.now)
    __table_args__ = (
        UniqueConstraint("family_id", "operation_key", name="uq_budget_operations_family_key"),
    )


class BudgetIncomeConfirmation(Base):
    """Per-user confirmation that all shared income for a budget period is entered, or none is expected."""
    __tablename__ = "budget_income_confirmations"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    period_label = Column(String, nullable=False)
    status = Column(String, nullable=False)  # complete or no_income
    confirmed_at = Column(DateTime, default=datetime.now)
    __table_args__ = (UniqueConstraint("family_id", "user_id", "period_label", name="uq_budget_income_confirmation"),)

class PeriodCloseSnapshot(Base):
    """Undo data for the most recent manual family budget-period close."""
    __tablename__ = "period_close_snapshots"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"), index=True)
    previous_period = Column(String, default="")
    next_period = Column(String, default="")
    snapshot_json = Column(String, default="{}")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)


# Composite indexes for the high-frequency family-scoped screens.
Index("ix_transactions_family_period_created", Transaction.family_id, Transaction.period_label, Transaction.created_at)
Index("ix_shopping_items_family_bought", ShoppingItem.family_id, ShoppingItem.is_bought)
Index("ix_tasks_family_list_done", TaskItem.family_id, TaskItem.list_id, TaskItem.is_done)
Index("ix_task_lists_family", TaskList.family_id)
Index("ix_chat_messages_room_created", ChatMessage.room_id, ChatMessage.created_at)
Index("ix_chat_messages_family_created", ChatMessage.family_id, ChatMessage.created_at)
Index("ix_calendar_reminders_family_time", CalendarReminder.family_id, CalendarReminder.remind_at)
Index("ix_english_progress_user_word", UserEnglishProgress.user_id, UserEnglishProgress.word_id)
Index("ix_push_subscriptions_user", PushSubscription.user_id)
# Additional composite indexes for the main family-scoped list and reminder queries.
Index("ix_transactions_family_archive_created", Transaction.family_id, Transaction.is_archived, Transaction.created_at)
Index("ix_shopping_items_family_base_bought", ShoppingItem.family_id, ShoppingItem.is_base_basket, ShoppingItem.is_bought)
Index("ix_task_lists_family_archive", TaskList.family_id, TaskList.is_archived)
Index("ix_tasks_family_list_archive_due", TaskItem.family_id, TaskItem.list_id, TaskItem.is_archived, TaskItem.due_date)
Index("ix_chat_rooms_family_type_updated", ChatRoom.family_id, ChatRoom.chat_type, ChatRoom.updated_at)
Index("ix_birthdays_family_date", Birthday.family_id, Birthday.birth_date)
Index("ix_car_logs_family_created", CarLog.family_id, CarLog.created_at)
Index("ix_active_treatments_family_active_dose", ActiveTreatmentCourse.family_id, ActiveTreatmentCourse.is_active, ActiveTreatmentCourse.next_dose_at)
Index("ix_doctor_appointments_family_completed_visit", DoctorAppointment.family_id, DoctorAppointment.is_completed, DoctorAppointment.visit_at)
Index("ix_purchase_receipts_family_archive_created", PurchaseReceipt.family_id, PurchaseReceipt.is_archived, PurchaseReceipt.created_at)
Index("ix_weekly_meal_plan_family_day_type", WeeklyMealPlan.family_id, WeeklyMealPlan.day_index, WeeklyMealPlan.meal_type)
Index("ix_dated_meal_plans_family_date", DatedMealPlan.family_id, DatedMealPlan.plan_date)
Index("ix_medicine_cabinet_family_category", MedicineCabinetItem.family_id, MedicineCabinetItem.category)
Index("ix_checkup_history_family_code", CheckupHistory.family_id, CheckupHistory.checkup_code)
Index("ix_storage_items_family_id_id", StorageItem.family_id, StorageItem.id.desc())


class ChildProfile(Base):
    """Family child profile for growth measurements and clothing-size context."""
    __tablename__ = "child_profiles"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"), index=True)
    name = Column(String, nullable=False)
    birth_date = Column(String, default="")  # YYYY-MM-DD
    gender = Column(String, default="")  # optional, used only for informational growth context
    notes = Column(String, default="")
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)


class ChildGrowthRecord(Base):
    """Dated height and weight measurements; append-only history."""
    __tablename__ = "child_growth_records"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"), index=True)
    child_id = Column(Integer, ForeignKey("child_profiles.id"), index=True)
    measured_at = Column(String, nullable=False)  # YYYY-MM-DD
    height_cm = Column(Float, nullable=True)
    weight_kg = Column(Float, nullable=True)
    notes = Column(String, default="")
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

# Frequently queried family-owned lookup tables.
Index("ix_users_family_id", User.family_id)
Index("ix_categories_family_id", Category.family_id)
Index("ix_piggy_banks_family_id", PiggyBank.family_id)
Index("ix_mandatory_payments_family_id", MandatoryPayment.family_id)
Index("ix_stores_family_id", Store.family_id)
Index("ix_recipes_family_id", Recipe.family_id)
