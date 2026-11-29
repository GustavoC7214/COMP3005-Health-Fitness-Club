"""Database queries for administrative operations."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.admin import Room
from app.models.member_attendance import GroupClass
from app.models.trainer import PTSession


def to_aware_utc(value: datetime) -> datetime:
    """Convert a timestamp to timezone-aware UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)


def to_naive_utc(value: datetime) -> datetime:
    """Convert a timestamp to timezone-naive UTC."""
    return to_aware_utc(value).replace(tzinfo=None)


def get_room(session: Session, room_id: int) -> Room | None:
    """Retrieve a room by its ID."""
    return session.get(Room, room_id)


def get_room_by_name(session: Session, name: str) -> Room | None:
    """Retrieve a room by its name."""
    return session.scalar(
        select(Room).where(Room.name == name)
    )


def get_all_rooms(session: Session) -> list[Room]:
    """Return all rooms ordered by room ID."""
    return list(
        session.scalars(
            select(Room).order_by(Room.room_id)
        )
    )


def get_room_class_conflict(
        session: Session,
        room_id: int,
        start_time: datetime,
        end_time: datetime,
        exclude_class_id: int | None = None,
) -> GroupClass | None:
    """Find an overlapping group class in the requested room."""

    start_time = to_aware_utc(start_time)
    end_time = to_aware_utc(end_time)

    query = select(GroupClass).where(
        GroupClass.room_id == room_id,
        GroupClass.status != "cancelled",
        GroupClass.start_time < end_time,
        GroupClass.end_time > start_time,
        )

    if exclude_class_id is not None:
        query = query.where(
            GroupClass.class_id != exclude_class_id
        )

    return session.scalar(query.limit(1))


def get_room_pt_conflict(
        session: Session,
        room_id: int,
        start_time: datetime,
        end_time: datetime,
        exclude_session_id: int | None = None,
) -> PTSession | None:
    """Find an overlapping PT session in the requested room."""

    start_time = to_naive_utc(start_time)
    end_time = to_naive_utc(end_time)

    query = select(PTSession).where(
        PTSession.room_id == room_id,
        PTSession.status != "cancelled",
        PTSession.start_time < end_time,
        PTSession.end_time > start_time,
        )

    if exclude_session_id is not None:
        query = query.where(
            PTSession.session_id != exclude_session_id
        )

    return session.scalar(query.limit(1))


def get_room_schedule(
        session: Session,
        room_id: int,
) -> list[dict]:
    """Return group classes and PT sessions assigned to a room."""

    classes = session.scalars(
        select(GroupClass).where(
            GroupClass.room_id == room_id,
            GroupClass.status != "cancelled",
            )
    )

    pt_sessions = session.scalars(
        select(PTSession).where(
            PTSession.room_id == room_id,
            PTSession.status != "cancelled",
            )
    )

    bookings = []

    for group_class in classes:
        bookings.append({
            "type": "Group Class",
            "id": group_class.class_id,
            "name": group_class.name,
            "start_time": to_aware_utc(group_class.start_time),
            "end_time": to_aware_utc(group_class.end_time),
            "status": group_class.status,
        })

    for booking in pt_sessions:
        bookings.append({
            "type": "PT Session",
            "id": booking.session_id,
            "name": f"PT Session {booking.session_id}",
            "start_time": to_aware_utc(booking.start_time),
            "end_time": to_aware_utc(booking.end_time),
            "status": booking.status,
        })

    return sorted(
        bookings,
        key=lambda booking: booking["start_time"],
    )