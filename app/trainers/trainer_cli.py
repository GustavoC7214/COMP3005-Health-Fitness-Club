"""Command-line interface for trainer operations."""

from datetime import datetime

from sqlalchemy.exc import SQLAlchemyError

from app.admin.admin_service import list_rooms
from app.database.connection import get_db_session
from app.trainers.schedule import (
    build_trainer_schedule,
    format_schedule_time,
)
from app.trainers.trainer_queries import get_trainer_group_classes
from app.trainers.trainer_service import (
    add_trainer_availability,
    book_pt_session,
    cancel_pt_session,
    get_trainer_assigned_members,
    get_trainer_availability,
    get_trainer_schedule,
    reschedule_pt_session,
)
from app.utils.validators import positive_id


def read_integer(prompt: str) -> int:
    """Read and validate a positive integer identifier."""
    label = prompt.strip().rstrip(":")
    try:
        value = int(input(prompt).strip())
    except ValueError as exc:
        raise ValueError(f"{label} must be a positive 32-bit integer.") from exc

    return positive_id(value, label)


def read_datetime(prompt: str) -> datetime:
    """Read a UTC date and time as a naive datetime for database storage."""
    return datetime.strptime(
        input(f"{prompt} (YYYY-MM-DD HH:MM, UTC): ").strip(),
        "%Y-%m-%d %H:%M",
    )


def show_menu() -> None:
    """Display trainer operations."""
    print("\n=== Trainer Management ===")
    print("All scheduling times are in UTC.")
    print("1. Add trainer availability")
    print("2. View trainer availability")
    print("3. Book personal training session")
    print("4. Reschedule personal training session")
    print("5. Cancel personal training session")
    print("6. View trainer schedule")
    print("7. View assigned members")
    print("0. Return to main menu")


def run_trainer_cli() -> None:
    """Run the trainer management menu."""
    while True:
        show_menu()
        choice = input("Select an option: ").strip()

        if choice == "0":
            return

        if choice not in {"1", "2", "3", "4", "5", "6", "7"}:
            print("Invalid option.")
            continue

        try:
            success_messages: list[str] = []

            with get_db_session() as session:
                if choice == "1":
                    trainer_id = read_integer("Trainer ID: ")
                    start = read_datetime("Start time")
                    end = read_datetime("End time")

                    availability = add_trainer_availability(
                        session, trainer_id, start, end
                    )
                    success_messages.append(
                        f"Availability {availability.availability_id} created."
                    )

                elif choice == "2":
                    trainer_id = read_integer("Trainer ID: ")
                    slots = get_trainer_availability(session, trainer_id)

                    if not slots:
                        print("No availability found.")

                    for slot in slots:
                        print(
                            f"{slot.availability_id}: "
                            f"{format_schedule_time(slot.start_time)} - "
                            f"{format_schedule_time(slot.end_time)}"
                        )

                elif choice == "3":
                    trainer_id = read_integer("Trainer ID: ")
                    member_id = read_integer("Member ID: ")
                    start = read_datetime("Start time")
                    end = read_datetime("End time")

                    rooms = list_rooms(session)

                    if not rooms:
                        print("No rooms have been configured.")
                        continue

                    print("\nConfigured rooms:")

                    for room in rooms:
                        print(
                            f"Room {room.room_id}: "
                            f"{room.name} "
                            f"(Capacity: {room.capacity})"
                        )

                    room_id = read_integer("Room ID: ")

                    booking = book_pt_session(
                        session,
                        member_id,
                        trainer_id,
                        start,
                        end,
                        room_id=room_id,
                    )

                    success_messages.append(f"PT session {booking.session_id} booked.")
                    success_messages.append(f"Assigned room: {booking.room_id}")

                elif choice == "4":
                    session_id = read_integer("PT session ID: ")
                    start = read_datetime("New start time")
                    end = read_datetime("New end time")

                    booking = reschedule_pt_session(session, session_id, start, end)
                    success_messages.append(
                        f"PT session {booking.session_id} rescheduled."
                    )

                elif choice == "5":
                    session_id = read_integer("PT session ID: ")
                    booking = cancel_pt_session(session, session_id)
                    success_messages.append(
                        f"PT session {booking.session_id} cancelled."
                    )

                elif choice == "6":
                    trainer_id = read_integer("Trainer ID: ")
                    bookings = get_trainer_schedule(session, trainer_id)
                    group_classes = get_trainer_group_classes(session, trainer_id)

                    schedule = build_trainer_schedule(
                        bookings,
                        group_classes,
                    )

                    if not schedule:
                        print("No scheduled activities.")

                    for entry in schedule:
                        activity = (
                            "PT Session"
                            if entry.entry_type == "pt_session"
                            else "Group Class"
                        )

                        print(
                            f"{activity} {entry.entry_id}: "
                            f"{entry.description}, "
                            f"{format_schedule_time(entry.start_time)} - "
                            f"{format_schedule_time(entry.end_time)}"
                        )

                elif choice == "7":
                    trainer_id = read_integer("Trainer ID: ")
                    search_name = input(
                        "Search member name (leave blank for all): "
                    ).strip()

                    members = get_trainer_assigned_members(
                        session,
                        trainer_id,
                        search_name or None,
                    )

                    if not members:
                        print("No assigned members.")

                    for member in members:
                        print(
                            f"\n{member['first_name']} "
                            f"{member['last_name']} "
                            f"(Member {member['member_id']})"
                        )

                        print(
                            f"Session {member['session_id']}: "
                            f"{format_schedule_time(member['start_time'])} - "
                            f"{format_schedule_time(member['end_time'])}"
                        )

                        metric = member["latest_health_metric"]

                        print("Latest health metrics:")

                        if metric is None:
                            print("  No health metrics recorded.")
                        else:
                            print(
                                f"  Recorded at: {format_schedule_time(metric['recorded_at'])}"
                            )

                            if metric["weight_kg"] is not None:
                                print(f"  Weight: {metric['weight_kg']} kg")

                            if metric["height_cm"] is not None:
                                print(f"  Height: {metric['height_cm']} cm")

                            if metric["heart_rate_bpm"] is not None:
                                print(f"  Heart rate: {metric['heart_rate_bpm']} bpm")

                        print("Active fitness goals:")

                        if not member["active_goals"]:
                            print("  No active fitness goals.")

                        for goal in member["active_goals"]:
                            print(f"  Goal {goal['goal_id']}")
                            print(f"    Target weight: {goal['target_weight_kg']} kg")

                            if goal["baseline_weight_kg"] is not None:
                                print(
                                    f"    Baseline weight: "
                                    f"{goal['baseline_weight_kg']} kg"
                                )

                            if goal["target_date"] is not None:
                                print(f"    Target date: {goal['target_date']}")

            for message in success_messages:
                print(message)

        except (ValueError, OverflowError) as exc:
            print(f"Error: {exc}")
        except SQLAlchemyError as exc:
            print(f"Database operation failed: {exc}")


if __name__ == "__main__":
    run_trainer_cli()
