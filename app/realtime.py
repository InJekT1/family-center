import json
import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
import pytz
from fastapi import WebSocket
from sqlalchemy import text, inspect
from .database import engine

MSK_TZ = pytz.timezone("Europe/Moscow")

def now_msk() -> datetime:
    """Возвращает текущее время по Москве (без tzinfo для совместимости с SQLite)"""
    return datetime.now(MSK_TZ).replace(tzinfo=None)

def _backup_sqlite_database(target_engine, backup_path=None):
    """Create a consistent SQLite backup using SQLite's online backup API."""
    if target_engine.dialect.name != "sqlite":
        return None
    database_path = target_engine.url.database
    if not database_path or database_path == ":memory:" or database_path.startswith("file:"):
        return None

    source_path = Path(database_path).expanduser().resolve()
    if not source_path.is_file() or source_path.stat().st_size == 0:
        return None

    backup_dir = source_path.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    if backup_path is None:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        backup_path = backup_dir / f"{source_path.stem}-{timestamp}.sqlite3"
    else:
        backup_path = Path(backup_path).expanduser().resolve()
        if backup_path.parent != backup_dir.resolve():
            raise ValueError("Backup destination must be inside the database backup directory")

    try:
        with sqlite3.connect(str(source_path), timeout=30) as source:
            with sqlite3.connect(str(backup_path), timeout=30) as destination:
                source.backup(destination)
    except Exception:
        try:
            backup_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    try:
        with sqlite3.connect(str(backup_path), timeout=30) as verification:
            result = verification.execute("PRAGMA integrity_check").fetchone()
            if not result or result[0] != "ok":
                raise RuntimeError(f"SQLite backup integrity check failed: {result}")
    except Exception:
        backup_path.unlink(missing_ok=True)
        raise
    return backup_path


def create_daily_database_backup(target_engine=engine, retention=14):
    """Create at most one verified daily backup and retain the newest copies."""
    if target_engine.dialect.name != "sqlite":
        return None
    database_path = target_engine.url.database
    if not database_path or database_path == ":memory:" or database_path.startswith("file:"):
        return None
    source_path = Path(database_path).expanduser().resolve()
    if not source_path.is_file() or source_path.stat().st_size == 0:
        return None

    backup_dir = source_path.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    day = datetime.now(timezone.utc).strftime("%Y%m%d")
    backup_path = backup_dir / f"{source_path.stem}-{day}-daily.sqlite3"
    if backup_path.is_file():
        try:
            with sqlite3.connect(str(backup_path), timeout=30) as existing:
                result = existing.execute("PRAGMA integrity_check").fetchone()
            if result and result[0] == "ok":
                return backup_path
        except sqlite3.Error:
            pass
        backup_path.unlink(missing_ok=True)

    backup_path = _backup_sqlite_database(target_engine, backup_path=backup_path)
    if backup_path is None:
        return None

    backups = sorted(
        backup_dir.glob(f"{source_path.stem}-*.sqlite3"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    for old_backup in backups[max(1, int(retention)):]:
        try:
            old_backup.unlink()
        except OSError:
            # Keep the new verified backup even if an old file cannot be pruned.
            pass
    return backup_path


def restore_database_backup(backup_path, destination_path):
    """Restore a verified backup to a new file; never overwrite an existing database."""
    backup_path = Path(backup_path).expanduser().resolve()
    destination_path = Path(destination_path).expanduser().resolve()
    if not backup_path.is_file():
        raise FileNotFoundError("Backup file does not exist")
    if destination_path.exists():
        raise FileExistsError("Restore destination already exists")
    destination_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with sqlite3.connect(str(backup_path), timeout=30) as source:
            result = source.execute("PRAGMA integrity_check").fetchone()
            if not result or result[0] != "ok":
                raise RuntimeError(f"Source backup integrity check failed: {result}")
            with sqlite3.connect(str(destination_path), timeout=30) as destination:
                source.backup(destination)
        with sqlite3.connect(str(destination_path), timeout=30) as restored:
            result = restored.execute("PRAGMA integrity_check").fetchone()
            if not result or result[0] != "ok":
                raise RuntimeError(f"Restored database integrity check failed: {result}")
    except Exception:
        destination_path.unlink(missing_ok=True)
        raise
    return destination_path


def run_auto_migrations(target_engine=engine, create_backup=True):
    """Idempotently add schema changes; back up file-backed SQLite before column changes."""

    alter_statements = [
        "ALTER TABLE families ADD COLUMN food_fund_budget FLOAT DEFAULT 0.0",
        "ALTER TABLE families ADD COLUMN food_fund_spent FLOAT DEFAULT 0.0",
        "ALTER TABLE families ADD COLUMN household_fund_budget FLOAT DEFAULT 0.0",
        "ALTER TABLE families ADD COLUMN household_fund_spent FLOAT DEFAULT 0.0",
        "ALTER TABLE families ADD COLUMN budget_close_day INTEGER DEFAULT 9",
        "ALTER TABLE users ADD COLUMN role VARCHAR DEFAULT 'close_circle'",
        "ALTER TABLE users ADD COLUMN birth_date VARCHAR DEFAULT ''",
        "ALTER TABLE users ADD COLUMN gender VARCHAR DEFAULT 'M'",
        "ALTER TABLE users ADD COLUMN theme VARCHAR DEFAULT 'light'",
        "ALTER TABLE users ADD COLUMN show_health BOOLEAN DEFAULT 1",
        "ALTER TABLE users ADD COLUMN show_recipes BOOLEAN DEFAULT 1",
        "ALTER TABLE users ADD COLUMN show_bdays BOOLEAN DEFAULT 1",
        "ALTER TABLE users ADD COLUMN show_storage BOOLEAN DEFAULT 1",
        "ALTER TABLE transactions ADD COLUMN author_name VARCHAR DEFAULT ''",
        "ALTER TABLE transactions ADD COLUMN is_personal BOOLEAN DEFAULT 0",
        "ALTER TABLE shopping_items ADD COLUMN product_url VARCHAR DEFAULT ''",
        "ALTER TABLE shopping_items ADD COLUMN batch_id VARCHAR DEFAULT ''",
        "ALTER TABLE shopping_items ADD COLUMN bought_at DATETIME",
        "ALTER TABLE shopping_items ADD COLUMN actual_price FLOAT DEFAULT 0.0",
        "ALTER TABLE shopping_items ADD COLUMN last_price FLOAT DEFAULT 0.0",
        "ALTER TABLE tasks ADD COLUMN time_slot VARCHAR DEFAULT ''",
        "ALTER TABLE tasks ADD COLUMN is_archived BOOLEAN DEFAULT 0",
        "ALTER TABLE tasks ADD COLUMN remind_before_mins INTEGER DEFAULT 0",
        "ALTER TABLE task_lists ADD COLUMN is_archived BOOLEAN DEFAULT 0",
        "ALTER TABLE car_profiles ADD COLUMN car_type VARCHAR(20) DEFAULT 'sedan'",
        "ALTER TABLE car_profiles ADD COLUMN car_color VARCHAR(20) DEFAULT '#64748b'",
        "ALTER TABLE car_profiles ADD COLUMN last_mileage_check DATETIME",
        "ALTER TABLE car_profiles ADD COLUMN next_service_title VARCHAR DEFAULT ''",
        "ALTER TABLE car_profiles ADD COLUMN next_service_mileage INTEGER",
        "ALTER TABLE car_profiles ADD COLUMN next_service_date VARCHAR DEFAULT ''",
        "ALTER TABLE car_profiles ADD COLUMN next_service_items VARCHAR DEFAULT ''",
        "ALTER TABLE car_logs ADD COLUMN car_id INTEGER REFERENCES car_profiles(id)",
        "ALTER TABLE chat_rooms ADD COLUMN owner_id INTEGER",
        "ALTER TABLE chat_messages ADD COLUMN owner_id INTEGER",
        "ALTER TABLE chat_messages ADD COLUMN room_id INTEGER",
        "ALTER TABLE chat_messages ADD COLUMN voice_duration INTEGER DEFAULT 0",
        "ALTER TABLE chat_messages ADD COLUMN voice_waveform VARCHAR DEFAULT '[]'",
        "ALTER TABLE chat_messages ADD COLUMN status VARCHAR DEFAULT 'read'",
        "ALTER TABLE chat_messages ADD COLUMN shopping_batch_id VARCHAR DEFAULT ''",
        "ALTER TABLE chat_messages ADD COLUMN read_at DATETIME",
        "ALTER TABLE chat_messages ADD COLUMN edited_at DATETIME",
        "ALTER TABLE chat_messages ADD COLUMN deleted_at DATETIME",
        "ALTER TABLE chat_messages ADD COLUMN deleted_for_user_id INTEGER",
        "ALTER TABLE users ADD COLUMN last_seen DATETIME",
        "ALTER TABLE users ADD COLUMN push_enabled BOOLEAN DEFAULT 1",
        "ALTER TABLE users ADD COLUMN mute_until DATETIME",
        "ALTER TABLE users ADD COLUMN show_statuses BOOLEAN DEFAULT 1",
        "ALTER TABLE users ADD COLUMN salary_day INTEGER",
        "ALTER TABLE users ADD COLUMN weather_city VARCHAR DEFAULT ''",
        "ALTER TABLE users ADD COLUMN session_version INTEGER NOT NULL DEFAULT 1",
        "ALTER TABLE scheduled_push_deliveries ADD COLUMN category VARCHAR(24) DEFAULT 'general'",
        "ALTER TABLE scheduled_push_deliveries ADD COLUMN family_id INTEGER",
        "ALTER TABLE push_subscriptions ADD COLUMN user_agent VARCHAR(500) DEFAULT ''",
        "ALTER TABLE push_subscriptions ADD COLUMN created_at DATETIME",
        "ALTER TABLE push_subscriptions ADD COLUMN last_registered_at DATETIME",
        "ALTER TABLE transactions ADD COLUMN is_salary_contribution BOOLEAN DEFAULT 0",
        "ALTER TABLE transactions ADD COLUMN mandatory_payment_id INTEGER",
        "ALTER TABLE quick_status_buttons ADD COLUMN is_active BOOLEAN DEFAULT 1",
        "ALTER TABLE shopping_items ADD COLUMN weight VARCHAR DEFAULT ''",
        "ALTER TABLE shopping_items ADD COLUMN price_weight VARCHAR DEFAULT ''",
        "ALTER TABLE tasks ADD COLUMN due_date VARCHAR DEFAULT ''",
        "ALTER TABLE tasks ADD COLUMN updated_at DATETIME",
        "ALTER TABLE calendar_reminders ADD COLUMN repeat_anchor_day INTEGER",
        "ALTER TABLE active_treatments ADD COLUMN created_by_user_id INTEGER",
        "ALTER TABLE doctor_appointments ADD COLUMN created_by_user_id INTEGER",
        "ALTER TABLE active_treatments ADD COLUMN patient_user_id INTEGER",
        "ALTER TABLE active_treatments ADD COLUMN course_start_at DATETIME",
        "ALTER TABLE active_treatments ADD COLUMN duration_days INTEGER DEFAULT 1",
        "ALTER TABLE active_treatments ADD COLUMN doses_per_day INTEGER DEFAULT 1",
        "ALTER TABLE active_treatments ADD COLUMN meal_relation VARCHAR DEFAULT 'with'",
        "ALTER TABLE active_treatments ADD COLUMN schedule_json VARCHAR DEFAULT '[]'",
        "ALTER TABLE active_treatments ADD COLUMN next_dose_index INTEGER DEFAULT 0",
        "ALTER TABLE active_treatments ADD COLUMN reminder_interval_minutes INTEGER DEFAULT 30",
        "ALTER TABLE active_treatments ADD COLUMN pending_dose_at DATETIME",
        "ALTER TABLE active_treatments ADD COLUMN reminder_count INTEGER DEFAULT 0",
        "ALTER TABLE doctor_appointments ADD COLUMN patient_user_id INTEGER",

    ]

    index_statements = [
        "CREATE INDEX IF NOT EXISTS ix_transactions_family_archive_created ON transactions (family_id, is_archived, created_at)",
        "CREATE INDEX IF NOT EXISTS ix_transactions_mandatory_payment ON transactions (mandatory_payment_id)",
        "CREATE INDEX IF NOT EXISTS ix_shopping_items_family_base_bought ON shopping_items (family_id, is_base_basket, is_bought)",
        "CREATE INDEX IF NOT EXISTS ix_task_lists_family_archive ON task_lists (family_id, is_archived)",
        "CREATE INDEX IF NOT EXISTS ix_tasks_family_list_archive_due ON tasks (family_id, list_id, is_archived, due_date)",
        "CREATE INDEX IF NOT EXISTS ix_chat_rooms_family_type_updated ON chat_rooms (family_id, chat_type, updated_at)",
        "CREATE INDEX IF NOT EXISTS ix_birthdays_family_date ON birthdays (family_id, birth_date)",
        "CREATE INDEX IF NOT EXISTS ix_car_logs_family_created ON car_logs (family_id, created_at)",
        "CREATE INDEX IF NOT EXISTS ix_car_logs_car_created ON car_logs (car_id, created_at)",
        "CREATE INDEX IF NOT EXISTS ix_active_treatments_family_active_dose ON active_treatments (family_id, is_active, next_dose_at)",
        "CREATE INDEX IF NOT EXISTS ix_doctor_appointments_family_completed_visit ON doctor_appointments (family_id, is_completed, visit_at)",
        "CREATE INDEX IF NOT EXISTS ix_active_treatments_patient_user ON active_treatments (patient_user_id)",
        "CREATE INDEX IF NOT EXISTS ix_doctor_appointments_patient_user ON doctor_appointments (patient_user_id)",
        "CREATE INDEX IF NOT EXISTS ix_purchase_receipts_family_archive_created ON purchase_receipts (family_id, is_archived, created_at)",
        "CREATE INDEX IF NOT EXISTS ix_weekly_meal_plan_family_day_type ON weekly_meal_plan (family_id, day_index, meal_type)",
        "CREATE INDEX IF NOT EXISTS ix_dated_meal_plans_family_date ON dated_meal_plans (family_id, plan_date)",
        "CREATE INDEX IF NOT EXISTS ix_medicine_cabinet_family_category ON medicine_cabinet (family_id, category)",
        "CREATE INDEX IF NOT EXISTS ix_checkup_history_family_code ON checkup_history (family_id, checkup_code)",
        "CREATE INDEX IF NOT EXISTS ix_storage_items_family_id_id ON storage_items (family_id, id DESC)",
        "CREATE INDEX IF NOT EXISTS ix_users_family_id ON users (family_id)",
        "CREATE INDEX IF NOT EXISTS ix_categories_family_id ON categories (family_id)",
        "CREATE INDEX IF NOT EXISTS ix_piggy_banks_family_id ON piggy_banks (family_id)",
        "CREATE INDEX IF NOT EXISTS ix_mandatory_payments_family_id ON mandatory_payments (family_id)",
        "CREATE INDEX IF NOT EXISTS ix_stores_family_id ON stores (family_id)",
        "CREATE INDEX IF NOT EXISTS ix_recipes_family_id ON recipes (family_id)",
        "CREATE INDEX IF NOT EXISTS ix_scheduled_push_deliveries_family_id ON scheduled_push_deliveries (family_id)",
    ]

    inspector = inspect(target_engine)
    existing_columns = {
        table_name: {column["name"] for column in inspector.get_columns(table_name)}
        for table_name in inspector.get_table_names()
    }
    pending_columns = []
    for stmt in alter_statements:
        parts = stmt.split()
        table_name = parts[2]
        column_name = parts[5]
        if table_name in existing_columns and column_name not in existing_columns[table_name]:
            pending_columns.append((table_name, column_name))

    backup_path = None
    if create_backup and pending_columns:
        backup_path = _backup_sqlite_database(target_engine)

    with target_engine.begin() as conn:
        for stmt in alter_statements:
            try:
                conn.execute(text(stmt))
            except Exception as exc:
                # Повторный запуск миграций штатен; остальные ошибки нельзя скрывать.
                if "duplicate column name" not in str(exc).lower():
                    raise
        # Attach legacy family-level car history to the family's first existing vehicle.
        # New records always carry an explicit car_id; this one-time backfill preserves
        # the historical association without copying or deleting any log rows.
        conn.execute(text(
            "UPDATE car_logs SET car_id = ("
            "SELECT car_profiles.id FROM car_profiles "
            "WHERE car_profiles.family_id = car_logs.family_id "
            "ORDER BY car_profiles.id LIMIT 1"
            ") WHERE car_id IS NULL AND EXISTS ("
            "SELECT 1 FROM car_profiles WHERE car_profiles.family_id = car_logs.family_id"
            ")"
        ))
        # Preserve the originally selected day for reminders created before this field existed.
        conn.execute(text(
            "UPDATE calendar_reminders "
            "SET repeat_anchor_day = CAST(substr(remind_at, 9, 2) AS INTEGER) "
            "WHERE repeat_anchor_day IS NULL AND remind_at IS NOT NULL AND length(remind_at) >= 10"
        ))
        for stmt in index_statements:
            conn.execute(text(stmt))

class FamilyConnectionManager:
    """Менеджер WebSocket-подключений для мгновенного обновления чатов и бюджета"""
    def __init__(self):
        self.active_connections: dict[int, list[tuple[int, WebSocket]]] = {}

    async def connect(self, family_id: int, user_id: int, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.setdefault(family_id, []).append((user_id, websocket))

    def disconnect(self, family_id: int, websocket: WebSocket):
        connections = self.active_connections.get(family_id)
        if connections is None:
            return
        remaining = [pair for pair in connections if pair[1] != websocket]
        if remaining:
            self.active_connections[family_id] = remaining
        else:
            self.active_connections.pop(family_id, None)

    async def disconnect_user(self, user_id: int):
        """Close and remove every live socket for a user whose family membership changed."""
        stale = [
            (family_id, websocket)
            for family_id, connections in list(self.active_connections.items())
            for connected_user_id, websocket in list(connections)
            if connected_user_id == user_id
        ]
        for family_id, websocket in stale:
            self.disconnect(family_id, websocket)
            try:
                await websocket.close(code=1008, reason="Family membership changed")
            except Exception:
                # The connection may already be closing; it is still removed from broadcasts.
                pass

    async def broadcast_to_users(self, family_id: int, user_ids: set[int], payload: dict):
        if family_id not in self.active_connections or not user_ids:
            return
        msg_str = json.dumps(payload, default=str)
        dead = []
        for uid, ws in list(self.active_connections[family_id]):
            if uid not in user_ids:
                continue
            try:
                await ws.send_text(msg_str)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(family_id, ws)

    async def broadcast_to_family(self, family_id: int, payload: dict):
        if family_id not in self.active_connections:
            return
        await self.broadcast_to_users(
            family_id,
            {uid for uid, _ in self.active_connections[family_id]},
            payload
        )

manager = FamilyConnectionManager()
