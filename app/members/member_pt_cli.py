"""Command-line interface for member personal training scheduling."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.admin.admin_service import list_rooms
from app.members.member_pt_service import (
    book_member_pt_session,
    cancel_member_pt_session,
    list_future_availability,
    list_member_pt_sessions,
    list_trainers,
    reschedule_member_pt_session,
)
from app.trainers.schedule import format_schedule_time
from app.utils.validators import positive_id


def _read_id(prompt: str) -> int:
    """Read and validate a positive integer identifier."""
    label = prompt.strip().rstrip(":")

    try:
        value = int(input(prompt).strip())
    except ValueError as exc:
        raise ValueError(f"{label} must be a positive 32-bit integer.") from exc

    return positive_id(value, label)


def _read_datetime(prompt: str) -> datetime:
    """Read a scheduling timestamp interpreted as UTC."""
    try:
        return datetime.strptime(
            input(f"{prompt} (YYYY-MM-DD HH:MM, UTC): ").strip(),
            "%Y-%m-%d %H:%M",
        )
    except ValueError as exc:
        raise ValueError(
            "Enter a valid date and time in YYYY-MM-DD HH:MM format."
        ) from exc


def _show_trainers(session: Session) -> bool:
    """Display trainers and their specializations."""
    trainers = list_trainers(session)

    if not trainers:
        print("No trainers are currently configured.")
        return False

    for trainer in trainers:
        print(
            f"Trainer {trainer.trainer_id}: "
            f"{trainer.first_name} {trainer.last_name} | "
            f"{trainer.specialization}"
        )

    return True


def _show_availability(session: Session, trainer_id: int) -> bool:
    """Display the trainer's future availability intervals."""
    slots = list_future_availability(session, trainer_id)

    if not slots:
        print("No future availability found.")
        return False

    print("Trainer availability intervals:")

    for slot in slots:
        print(
            f"Availability {slot.availability_id}: "
            f"{format_schedule_time(slot.start_time)} - "
            f"{format_schedule_time(slot.end_time)}"
        )

    print("Appointments remain subject to booking conflict checks.")

    return True


def _show_member_sessions(
    session: Session,
    member_id: int,
    *,
    scheduled_only: bool = False,
) -> bool:
    """Display appointments belonging to the selected member."""
    bookings = list_member_pt_sessions(session, member_id)

    if scheduled_only:
        bookings = [booking for booking in bookings if booking.status == "scheduled"]

    if not bookings:
        print("No PT sessions found.")
        return False

    for booking in bookings:
        room = str(booking.room_id) if booking.room_id is not None else "Not assigned"

        print(
            f"PT session {booking.session_id} | "
            f"Trainer {booking.trainer_id} | "
            f"Room {room} | "
            f"{format_schedule_time(booking.start_time)} - "
            f"{format_schedule_time(booking.end_time)} | "
            f"Status: {booking.status}"
        )

    return True


def run_member_pt_menu(session: Session) -> str | None:
    """Perform one member PT operation within the caller's transaction."""
    print("\n=== Personal Training Scheduling ===")
    print("All scheduling times are in UTC.")
    print("1. View trainers")
    print("2. View trainer availability")
    print("3. Book a PT session")
    print("4. View my PT sessions")
    print("5. Reschedule my PT session")
    print("6. Cancel my PT session")
    print("0. Return to member menu")

    choice = input("Select an action: ").strip()

    if choice == "0":
        return None

    if choice == "1":
        _show_trainers(session)
        return None

    if choice == "2":
        if _show_trainers(session):
            trainer_id = _read_id("Trainer ID: ")
            _show_availability(session, trainer_id)

        return None

    if choice == "3":
        member_id = _read_id("Member ID: ")

        if not _show_trainers(session):
            return None

        trainer_id = _read_id("Trainer ID: ")

        if not _show_availability(session, trainer_id):
            return None

        rooms = [room for room in list_rooms(session) if room.capacity >= 2]

        if not rooms:
            print("No suitable PT rooms are configured.")
            return None

        for room in rooms:
            print(f"Room {room.room_id}: {room.name} | Capacity: {room.capacity}")

        room_id = _read_id("Room ID: ")
        start_time = _read_datetime("Start time")
        end_time = _read_datetime("End time")

        booking = book_member_pt_session(
            session,
            member_id,
            trainer_id,
            start_time,
            end_time,
            room_id,
        )

        return f"PT session {booking.session_id} booked successfully."

    if choice == "4":
        member_id = _read_id("Member ID: ")
        _show_member_sessions(session, member_id)
        return None

    if choice == "5":
        member_id = _read_id("Member ID: ")

        if not _show_member_sessions(
            session,
            member_id,
            scheduled_only=True,
        ):
            return None

        session_id = _read_id("PT session ID to reschedule: ")
        start_time = _read_datetime("New start time")
        end_time = _read_datetime("New end time")

        booking = reschedule_member_pt_session(
            session,
            member_id,
            session_id,
            start_time,
            end_time,
        )

        return f"PT session {booking.session_id} rescheduled successfully."

    if choice == "6":
        member_id = _read_id("Member ID: ")

        if not _show_member_sessions(
            session,
            member_id,
            scheduled_only=True,
        ):
            return None

        session_id = _read_id("PT session ID to cancel: ")

        booking = cancel_member_pt_session(
            session,
            member_id,
            session_id,
        )

        return f"PT session {booking.session_id} cancelled successfully."

    raise ValueError("Select a listed personal training action.")
