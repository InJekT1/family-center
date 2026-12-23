import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.database import Base
from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User
from .model import EnglishProgress, merge_records, read_records


class EnglishProgressPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(ge=0)
    records: dict[str, str] = Field(default_factory=dict, max_length=200)

    @field_validator("records")
    @classmethod
    def validate_records(cls, value):
        total = 0
        for key, content in value.items():
            if not key.startswith("fc-v2-english-") or len(key) > 180:
                raise ValueError("Недопустимый ключ прогресса")
            if len(content) > 16000:
                raise ValueError("Одна запись прогресса слишком велика")
            total += len(key.encode("utf-8")) + len(content.encode("utf-8"))
        if total > 250000:
            raise ValueError("Общий объём прогресса превышает 250 КБ")
        return value


def _key_belongs_to_user(key: str, user_id: int) -> bool:
    profile = str(user_id)
    exact = {
        f"fc-v2-english-progress-v3:{profile}",
        f"fc-v2-english-assessments:{profile}",
        f"fc-v2-english-practice-v1:{profile}",
        f"fc-v2-english-practice-skills:{profile}",
    }
    return (
        key in exact
        or key.startswith(f"fc-v2-english-practice-skills:{profile}:")
        or key.startswith(f"fc-v2-english-writing-a2:{profile}:")
    )


def build_english_progress_router(session_dependency):
    router = APIRouter(prefix="/api/v2/english/progress", tags=["english"])
    current_user = build_current_user_dependency(session_dependency)

    @router.get("")
    def get_progress(user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        row = db.scalar(select(EnglishProgress).where(EnglishProgress.user_id == user.id))
        return {
            "revision": row.revision if row else 0,
            "records": read_records(row),
            "updated_at": row.updated_at.isoformat() if row else None,
        }

    @router.get("/summary")
    def get_summary(request: Request, user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        row = db.scalar(select(EnglishProgress).where(EnglishProgress.user_id == user.id))
        records = read_records(row)
        progress_key = f"fc-v2-english-progress-v3:{user.id}"
        try:
            progress = json.loads(records.get(progress_key, "{}"))
        except (TypeError, ValueError):
            progress = {}
        known = progress.get("known", []) if isinstance(progress, dict) else []
        if not isinstance(known, list):
            known = []
        # Count unique vocabulary identifiers, not rows or duplicated lesson entries.
        unique_words = {str(item) for item in known if isinstance(item, (str, int))}
        lessons = progress.get("lessons", 0) if isinstance(progress, dict) else 0
        if isinstance(lessons, bool) or not isinstance(lessons, (int, float)):
            lessons = 0
        daily = progress.get("daily", {}) if isinstance(progress, dict) else {}
        completed_dates = daily.get("completedDates", []) if isinstance(daily, dict) else []
        study_dates = set()
        if isinstance(completed_dates, list):
            for value in completed_dates:
                if not isinstance(value, str):
                    continue
                try:
                    parsed = date.fromisoformat(value)
                    if parsed.isoformat() == value:
                        study_dates.add(parsed)
                except ValueError:
                    continue
        today = datetime.now(ZoneInfo(request.app.state.settings.timezone_name)).date()
        ordered_dates = sorted(day for day in study_dates if day <= today)
        longest_streak = current_run = 0
        previous = None
        for day in ordered_dates:
            current_run = current_run + 1 if previous and day == previous + timedelta(days=1) else 1
            longest_streak = max(longest_streak, current_run)
            previous = day
        anchor = today if today in study_dates else today - timedelta(days=1)
        current_streak = 0
        cursor = anchor
        while cursor in study_dates:
            current_streak += 1
            cursor -= timedelta(days=1)
        review = progress.get("review", {}) if isinstance(progress, dict) else {}
        mistakes = progress.get("mistakes", {}) if isinstance(progress, dict) else {}
        now_ms = datetime.now(ZoneInfo(request.app.state.settings.timezone_name)).timestamp() * 1000
        review_items = list(review.values()) if isinstance(review, dict) else []
        due_reviews = [
            item for item in review_items
            if isinstance(item, dict) and isinstance(item.get("dueAt"), (int, float))
            and not isinstance(item.get("dueAt"), bool) and item["dueAt"] <= now_ms
        ]
        next_review_at = min(
            (int(item["dueAt"]) for item in review_items
             if isinstance(item, dict) and isinstance(item.get("dueAt"), (int, float))
             and not isinstance(item.get("dueAt"), bool) and item["dueAt"] > now_ms),
            default=None,
        )
        mistake_count = sum(
            1 for item in (mistakes.values() if isinstance(mistakes, dict) else [])
            if isinstance(item, dict) and isinstance(item.get("count"), (int, float))
            and not isinstance(item.get("count"), bool) and item["count"] > 0
        )
        return {
            "level": progress.get("level", "A1") if isinstance(progress, dict) else "A1",
            "review_due_count": len(due_reviews),
            "review_mistake_count": mistake_count,
            "next_review_at": next_review_at,
            "unique_words_learned": len(unique_words),
            "completed_lessons": max(0, int(lessons)),
            "study_days_total": len(ordered_dates),
            "current_streak": current_streak,
            "best_streak": longest_streak,
            "last_study_date": max(ordered_dates).isoformat() if ordered_dates else None,
            "last_7_days": [
                {"date": (today - timedelta(days=offset)).isoformat(),
                 "studied": (today - timedelta(days=offset)) in study_dates}
                for offset in range(6, -1, -1)
            ],
            "study_days_last_7": sum(1 for offset in range(7) if today - timedelta(days=offset) in study_dates),
            "revision": row.revision if row else 0,
            "updated_at": row.updated_at.isoformat() if row else None,
        }

    @router.put("")
    def put_progress(payload: EnglishProgressPayload, _csrf=Depends(require_csrf),
                     user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        if any(not _key_belongs_to_user(key, user.id) for key in payload.records):
            raise HTTPException(status_code=422, detail="Запись прогресса относится к другому профилю")
        row = db.scalar(select(EnglishProgress).where(EnglishProgress.user_id == user.id))
        if row is None:
            row = EnglishProgress(user_id=user.id, revision=0, records_json="{}")
            db.add(row)
            db.flush()
        current = read_records(row)
        # A stale device never replaces the server snapshot wholesale. Merge by
        # key and retain unique arrays / highest monotonic counters.
        merged = merge_records(current, payload.records)
        encoded = json.dumps(merged, ensure_ascii=False, separators=(",", ":"))
        row.records_json = encoded
        row.revision += 1
        row.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(row)
        return {
            "revision": row.revision,
            "records": read_records(row),
            "updated_at": row.updated_at.isoformat(),
            "merged": payload.revision != row.revision - 1,
        }

    return router
