from datetime import datetime

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from .models import CalendarEvent


def _workspace_scope(family_id: int | None, owner_id: int | None, include_private: bool):
    personal = and_(
        CalendarEvent.family_id.is_(None),
        func.coalesce(CalendarEvent.workspace_owner_id, CalendarEvent.created_by) == owner_id,
    )
    if not include_private:
        personal = and_(personal, CalendarEvent.is_shared.is_(True))
    if family_id is None:
        return personal
    family = CalendarEvent.family_id == family_id
    if not include_private:
        family = and_(family, CalendarEvent.is_shared.is_(True))
    else:
        family = and_(family, or_(
            CalendarEvent.is_shared.is_(True), CalendarEvent.created_by == owner_id
        ))
    return or_(family, personal)


def list_events(db: Session, family_id: int | None, from_at: datetime | None = None,
                to_at: datetime | None = None, owner_id: int | None = None,
                include_private: bool = True) -> list[CalendarEvent]:
    query = select(CalendarEvent).where(_workspace_scope(family_id, owner_id, include_private))
    if from_at:
        # Include events that began before the visible range but overlap it.
        query = query.where(or_(
            CalendarEvent.starts_at >= from_at,
            CalendarEvent.ends_at >= from_at,
        ))
    if to_at:
        query = query.where(CalendarEvent.starts_at <= to_at)
    return list(db.scalars(query.order_by(CalendarEvent.starts_at.asc(), CalendarEvent.id.asc())).all())


def get_event(db: Session, family_id: int | None, event_id: int,
              owner_id: int | None = None, include_private: bool = True) -> CalendarEvent | None:
    query = select(CalendarEvent).where(
        CalendarEvent.id == event_id, _workspace_scope(family_id, owner_id, include_private)
    )
    return db.scalar(query)


def list_series(db: Session, family_id: int | None, root_id: int,
                owner_id: int | None = None, include_private: bool = True) -> list[CalendarEvent]:
    query = select(CalendarEvent).where(
        or_(CalendarEvent.id == root_id, CalendarEvent.recurrence_root_id == root_id),
        _workspace_scope(family_id, owner_id, include_private),
    )
    return list(db.scalars(query.order_by(CalendarEvent.starts_at.asc(), CalendarEvent.id.asc())).all())


def family_member_ids(db: Session, family_id: int, user_ids: list[int]) -> set[int]:
    if not user_ids:
        return set()
    from ..identity.models import User
    return set(db.scalars(select(User.id).where(
        User.family_id == family_id, User.id.in_(user_ids)
    )).all())


def save_event(db: Session, event: CalendarEvent) -> CalendarEvent:
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def delete_event(db: Session, event: CalendarEvent) -> None:
    db.delete(event)
    db.commit()
