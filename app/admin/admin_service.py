"""Business logic for administrative operations."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.admin.admin_queries import (
    get_all_rooms,
    get_room,
    get_room_by_name,
    get_room_class_conflict,
    get_room_pt_conflict,
    get_room_schedule,
    to_aware_utc,
)
from app.models.admin import Room
from app.models.member_attendance import GroupClass
from app.models.trainer import PTSession


def create_room(
        session: Session,
        name: str,
        capacity: int,
) -> Room:
    """Create a room after validating its name and capacity."""

    name = name.strip()

    if not name:
        raise ValueError("Room name cannot be empty.")

    if len(name) > 100:
        raise ValueError(
            "Room name cannot exceed 100 characters."
        )

    if capacity <= 0:
        raise ValueError(
            "Room capacity must be greater than zero."
        )

    if get_room_by_name(session, name) is not None:
        raise ValueError(
            f"A room named '{name}' already exists."
        )

    room = Room(
        name=name,
        capacity=capacity,
    )

    session.add(room)
    session.flush()

    return room


def list_rooms(session: Session) -> list[Room]:
    """Return all rooms."""
    return get_all_rooms(session)


def validate_room_booking(
        session: Session,
        room_id: int,
        start_time: datetime,
        end_time: datetime,
        required_capacity: int = 1,
        exclude_class_id: int | None = None,
        exclude_session_id: int | None = None,
) -> Room:
    """Validate room capacity and scheduling conflicts."""

    start_time = to_aware_utc(start_time)
    end_time = to_aware_utc(end_time)

    if end_time <= start_time:
        raise ValueError(
            "End time must be after start time."
        )

    if required_capacity <= 0:
        raise ValueError(
            "Required capacity must be greater than zero."
        )

    # Lock the room while checking and assigning bookings.
    room = session.scalar(
        select(Room)
        .where(Room.room_id == room_id)
        .with_for_update()
    )

    if room is None:
        raise ValueError(
            f"Room {room_id} does not exist."
        )

    if required_capacity > room.capacity:
        raise ValueError(
            f"Room capacity is {room.capacity}, "
            f"but {required_capacity} spaces are required."
        )

    class_conflict = get_room_class_conflict(
        session,
        room_id,
        start_time,
        end_time,
        exclude_class_id,
    )

    if class_conflict is not None:
        raise ValueError(
            f"Room is already booked for class "
            f"'{class_conflict.name}'."
        )

    pt_conflict = get_room_pt_conflict(
        session,
        room_id,
        start_time,
        end_time,
        exclude_session_id,
    )

    if pt_conflict is not None:
        raise ValueError(
            f"Room is already booked for PT session "
            f"{pt_conflict.session_id}."
        )

    return room


def assign_room_to_class(
        session: Session,
        class_id: int,
        room_id: int,
) -> GroupClass:
    """Assign an available room to an existing group class."""

    group_class = session.scalar(
        select(GroupClass)
        .where(GroupClass.class_id == class_id)
        .with_for_update()
    )

    if group_class is None:
        raise ValueError(
            f"Class {class_id} does not exist."
        )

    if group_class.status != "scheduled":
        raise ValueError(
            "Only scheduled classes can be assigned rooms."
        )

    validate_room_booking(
        session=session,
        room_id=room_id,
        start_time=group_class.start_time,
        end_time=group_class.end_time,
        required_capacity=group_class.capacity,
        exclude_class_id=class_id,
    )

    group_class.room_id = room_id

    session.flush()

    return group_class


def assign_room_to_pt_session(
        session: Session,
        session_id: int,
        room_id: int,
) -> PTSession:
    """Assign an available room to a personal training session."""

    booking = session.scalar(
        select(PTSession)
        .where(PTSession.session_id == session_id)
        .with_for_update()
    )

    if booking is None:
        raise ValueError(
            f"PT session {session_id} does not exist."
        )

    if booking.status != "scheduled":
        raise ValueError(
            "Only scheduled PT sessions can be assigned rooms."
        )

    validate_room_booking(
        session=session,
        room_id=room_id,
        start_time=booking.start_time,
        end_time=booking.end_time,
        required_capacity=2,
        exclude_session_id=session_id,
    )

    booking.room_id = room_id

    session.flush()

    return booking


def view_room_schedule(
        session: Session,
        room_id: int,
) -> list[dict]:
    """View the schedule for a specific room."""

    if get_room(session, room_id) is None:
        raise ValueError(
            f"Room {room_id} does not exist."
        )

    return get_room_schedule(session, room_id)