"""Business logic for administrative operations."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.admin.admin_queries import (
    get_all_classes,
    get_all_trainers,
    get_class_enrollment_count,
    get_trainer_available_slot,
    get_trainer_class_conflict,
    get_trainer_pt_conflict,
)

from app.models.member_attendance import ClassAttendance
from app.models.trainer import Trainer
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

def list_trainers(session: Session) -> list[Trainer]:
    """Return all trainers."""
    return get_all_trainers(session)


def list_classes(session: Session) -> list[GroupClass]:
    """Return all group fitness classes."""
    return get_all_classes(session)


def validate_trainer_booking(
        session: Session,
        trainer_id: int,
        start_time: datetime,
        end_time: datetime,
        exclude_class_id: int | None = None,
) -> Trainer:
    """Validate trainer availability and scheduling conflicts."""

    start_time = to_aware_utc(start_time)
    end_time = to_aware_utc(end_time)

    if end_time <= start_time:
        raise ValueError(
            "End time must be after start time."
        )

    # Lock the trainer during scheduling validation.
    trainer = session.scalar(
        select(Trainer)
        .where(Trainer.trainer_id == trainer_id)
        .with_for_update()
    )

    if trainer is None:
        raise ValueError(
            f"Trainer {trainer_id} does not exist."
        )

    available_slot = get_trainer_available_slot(
        session,
        trainer_id,
        start_time,
        end_time,
    )

    if available_slot is None:
        raise ValueError(
            "The trainer is not available during this time."
        )

    class_conflict = get_trainer_class_conflict(
        session,
        trainer_id,
        start_time,
        end_time,
        exclude_class_id,
    )

    if class_conflict is not None:
        raise ValueError(
            f"Trainer is already assigned to class "
            f"'{class_conflict.name}'."
        )

    pt_conflict = get_trainer_pt_conflict(
        session,
        trainer_id,
        start_time,
        end_time,
    )

    if pt_conflict is not None:
        raise ValueError(
            f"Trainer already has PT session "
            f"{pt_conflict.session_id} during this time."
        )

    return trainer


def create_group_class(
        session: Session,
        name: str,
        trainer_id: int,
        room_id: int,
        capacity: int,
        start_time: datetime,
        end_time: datetime,
) -> GroupClass:
    """Create a group fitness class."""

    name = name.strip()
    start_time = to_aware_utc(start_time)
    end_time = to_aware_utc(end_time)

    if not name:
        raise ValueError("Class name cannot be empty.")

    if len(name) > 150:
        raise ValueError(
            "Class name cannot exceed 150 characters."
        )

    if capacity <= 0:
        raise ValueError(
            "Class capacity must be greater than zero."
        )

    if end_time <= start_time:
        raise ValueError(
            "End time must be after start time."
        )

    validate_trainer_booking(
        session,
        trainer_id,
        start_time,
        end_time,
    )

    validate_room_booking(
        session=session,
        room_id=room_id,
        start_time=start_time,
        end_time=end_time,
        required_capacity=capacity,
    )

    group_class = GroupClass(
        name=name,
        trainer_id=trainer_id,
        room_id=room_id,
        capacity=capacity,
        start_time=start_time,
        end_time=end_time,
        status="scheduled",
    )

    session.add(group_class)
    session.flush()

    return group_class


def update_group_class(
        session: Session,
        class_id: int,
        name: str,
        trainer_id: int,
        room_id: int,
        capacity: int,
        start_time: datetime,
        end_time: datetime,
) -> GroupClass:
    """Update an existing scheduled group class."""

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
            "Only scheduled classes can be updated."
        )

    name = name.strip()
    start_time = to_aware_utc(start_time)
    end_time = to_aware_utc(end_time)

    if not name:
        raise ValueError("Class name cannot be empty.")

    if len(name) > 150:
        raise ValueError(
            "Class name cannot exceed 150 characters."
        )

    if capacity <= 0:
        raise ValueError(
            "Class capacity must be greater than zero."
        )

    if end_time <= start_time:
        raise ValueError(
            "End time must be after start time."
        )

    enrollment_count = get_class_enrollment_count(
        session,
        class_id,
    )

    if capacity < enrollment_count:
        raise ValueError(
            f"Cannot reduce capacity below "
            f"{enrollment_count} existing registrations."
        )

    validate_trainer_booking(
        session,
        trainer_id,
        start_time,
        end_time,
        exclude_class_id=class_id,
    )

    validate_room_booking(
        session=session,
        room_id=room_id,
        start_time=start_time,
        end_time=end_time,
        required_capacity=capacity,
        exclude_class_id=class_id,
    )

    group_class.name = name
    group_class.trainer_id = trainer_id
    group_class.room_id = room_id
    group_class.capacity = capacity
    group_class.start_time = start_time
    group_class.end_time = end_time

    session.flush()

    return group_class


def cancel_group_class(
        session: Session,
        class_id: int,
) -> GroupClass:
    """Cancel a class and its active registrations."""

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
            "Only scheduled classes can be cancelled."
        )

    group_class.status = "cancelled"

    registrations = session.scalars(
        select(ClassAttendance).where(
            ClassAttendance.class_id == class_id,
            ClassAttendance.status == "registered",
            )
    )

    for registration in registrations:
        registration.status = "cancelled"

    session.flush()

    return group_class


def complete_group_class(
        session: Session,
        class_id: int,
) -> GroupClass:
    """Mark a finished group class as completed."""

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
            "Only scheduled classes can be completed."
        )

    from datetime import UTC

    if to_aware_utc(group_class.end_time) > datetime.now(UTC):
        raise ValueError(
            "Cannot complete a class before it ends."
        )

    group_class.status = "completed"

    session.flush()

    return group_class