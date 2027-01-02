import json
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ...core.database import Base


class EnglishProgress(Base):
    __tablename__ = "english_progress_v2"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("user_id", name="uq_english_progress_v2_user"),)


def _merge_values(left, right):
    if isinstance(left, dict) and isinstance(right, dict):
        result = dict(left)
        for key, value in right.items():
            result[key] = _merge_values(result[key], value) if key in result else value
        return result
    if isinstance(left, list) and isinstance(right, list):
        result = list(left)
        seen = {json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":")) for item in result}
        for item in right:
            marker = json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            if marker not in seen:
                result.append(item)
                seen.add(marker)
        return result[-10000:]
    if isinstance(left, (int, float)) and not isinstance(left, bool) and isinstance(right, (int, float)) and not isinstance(right, bool):
        return max(left, right)
    return right


def merge_records(left: dict[str, str], right: dict[str, str]) -> dict[str, str]:
    merged = dict(left)
    for key, raw in right.items():
        try:
            incoming = json.loads(raw)
        except (TypeError, ValueError):
            incoming = raw
        if key not in merged:
            value = incoming
        else:
            try:
                existing = json.loads(merged[key])
            except (TypeError, ValueError):
                existing = merged[key]
            value = _merge_values(existing, incoming)
        merged[key] = json.dumps(value, ensure_ascii=False, separators=(",", ":")) if not isinstance(value, str) else value
    return merged


def read_records(row: EnglishProgress | None) -> dict[str, str]:
    if row is None:
        return {}
    try:
        value = json.loads(row.records_json)
    except (TypeError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}
