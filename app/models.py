from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, DateTime
from datetime import datetime
from .database import Base

class Family(Base):
    __tablename__ = "families"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, default="Наша Семья")
    invite_code = Column(String, unique=True, index=True)
    current_period = Column(String, default="")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    display_name = Column(String)
    hashed_password = Column(String)
    family_id = Column(Integer, ForeignKey("families.id"), nullable=True)
    is_admin = Column(Boolean, default=False)

    show_budget = Column(Boolean, default=True)
    show_shopping = Column(Boolean, default=True)
    show_tasks = Column(Boolean, default=True)
    show_auto = Column(Boolean, default=True)
    show_english = Column(Boolean, default=True)
    show_chat = Column(Boolean, default=True)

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
    allowed_users = Column(String, default="") # Список ID через запятую, если выбран точечный доступ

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
    type = Column(String)
    category = Column(String)
    comment = Column(String, nullable=True)
    amount = Column(Float)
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
    is_bought = Column(Boolean, default=False)
    is_base_basket = Column(Boolean, default=False)
    assigned_to = Column(String, nullable=True)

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
    allowed_users = Column(String, default="") # Точечный доступ (ID через запятую)

class TaskItem(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    list_id = Column(Integer, ForeignKey("task_lists.id"), nullable=True) # None = одиночная задача
    family_id = Column(Integer, ForeignKey("families.id"))
    owner_id = Column(Integer, ForeignKey("users.id"))
    title = Column(String)
    is_shared = Column(Boolean, default=True)
    allowed_users = Column(String, default="")
    is_done = Column(Boolean, default=False)
    completed_at = Column(DateTime, nullable=True)
    completed_by = Column(String, nullable=True)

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
    is_shared = Column(Boolean, default=True)
    allowed_users = Column(String, default="")

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    sender_id = Column(Integer, ForeignKey("users.id"))
    recipient_id = Column(Integer, ForeignKey("users.id"), nullable=True) # None = Общий чат семьи
    sender_name = Column(String)
    text = Column(String, default="")
    audio_path = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.now)

class CarProfile(Base):
    __tablename__ = "car_profiles"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    car_name = Column(String, default="Мой автомобиль")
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

class CarLog(Base):
    __tablename__ = "car_logs"
    id = Column(Integer, primary_key=True, index=True)
    family_id = Column(Integer, ForeignKey("families.id"))
    log_type = Column(String)
    title = Column(String)
    liters = Column(Float, default=0.0)
    price_per_liter = Column(Float, default=0.0)
    amount = Column(Float, default=0.0)
    mileage_at = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)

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
    error_count = Column(Integer, default=0) # Счетчик ошибок для раздела "Работа над ошибками"
    is_mastered = Column(Boolean, default=False) # True = убрано из карточек изучения
    last_practiced = Column(DateTime, default=datetime.now)

class UserEnglishLevel(Base):
    __tablename__ = "user_english_levels"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    unlocked_level = Column(String, default="A0")
    unlocked_block = Column(Integer, default=1)
