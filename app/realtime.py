import json
from datetime import datetime
import pytz
from fastapi import WebSocket
from sqlalchemy import text
from .database import engine

MSK_TZ = pytz.timezone("Europe/Moscow")

def now_msk() -> datetime:
    """Возвращает текущее время по Москве (без tzinfo для совместимости с SQLite)"""
    return datetime.now(MSK_TZ).replace(tzinfo=None)

def run_auto_migrations():
    """Безопасно добавляет новые столбцы в существующую БД без потери данных"""
    alter_statements = [
        "ALTER TABLE families ADD COLUMN food_fund_budget FLOAT DEFAULT 0.0",
        "ALTER TABLE families ADD COLUMN food_fund_spent FLOAT DEFAULT 0.0",
        "ALTER TABLE families ADD COLUMN household_fund_budget FLOAT DEFAULT 0.0",
        "ALTER TABLE families ADD COLUMN household_fund_spent FLOAT DEFAULT 0.0",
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
        "ALTER TABLE car_profiles ADD COLUMN last_mileage_check DATETIME",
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
        "ALTER TABLE quick_status_buttons ADD COLUMN is_active BOOLEAN DEFAULT 1",
        "ALTER TABLE shopping_items ADD COLUMN weight VARCHAR DEFAULT ''",
        "ALTER TABLE tasks ADD COLUMN due_date VARCHAR DEFAULT ''",

    ]

    with engine.begin() as conn:
        for stmt in alter_statements:
            try:
                conn.execute(text(stmt))
            except Exception:
                pass

class FamilyConnectionManager:
    """Менеджер WebSocket-подключений для мгновенного обновления чатов и бюджета"""
    def __init__(self):
        self.active_connections: dict[int, list[tuple[int, WebSocket]]] = {}

    async def connect(self, family_id: int, user_id: int, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.setdefault(family_id, []).append((user_id, websocket))

    def disconnect(self, family_id: int, websocket: WebSocket):
        if family_id in self.active_connections:
            self.active_connections[family_id] = [
                pair for pair in self.active_connections[family_id] if pair[1] != websocket
            ]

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
