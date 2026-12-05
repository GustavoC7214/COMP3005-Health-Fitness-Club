"""Administrative trainer management and class attendance operations."""

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.admin.admin_queries import to_aware_utc
from app.database.attendance_setup import set_class_attendance
from app.models.member import Member
from app.models.member_attendance import ClassAttendance, GroupClass
from app.models.trainer import Trainer
from app.utils.validators import (
    email_address,
    positive_id,
    required_text,
)


def create_trainer(
    session: Session,
    first_name: str,
    last_name: str,
    email: str,
    specialization: str,
) -> Trainer:
    """Create a trainer using validated and normalized personal details."""
    first_name = required_text(first_name, "First name", 100)
    last_name = required_text(last_name, "Last name", 100)
    email = email_address(email)
    specialization = required_text(
        specialization,
        "Specialization",
        255,
    )

    existing = session.scalar(select(Trainer).where(func.lower(Trainer.email) == email))

    if existing is not None:
        raise ValueError("A trainer with this email already exists.")

    trainer = Trainer(
        first_name=first_name,
        last_name=last_name,
        email=email,
        specialization=specialization,
    )

    try:
        with session.begin_nested():
            session.add(trainer)
            session.flush()
    except IntegrityError as exc:
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise ValueError("A trainer with this email already exists.") from exc
        raise

    return trainer


def get_class_roster(
    session: Session,
    class_id: int,
) -> list[dict]:
    """Return all registrations and attendance outcomes for a class."""
    class_id = positive_id(class_id, "Class ID")

    if session.get(GroupClass, class_id) is None:
        raise ValueError(f"Class {class_id} does not exist.")

    rows = session.execute(
        select(ClassAttendance, Member)
        .join(
            Member,
            Member.member_id == ClassAttendance.member_id,
        )
        .where(ClassAttendance.class_id == class_id)
        .order_by(
            Member.last_name,
            Member.first_name,
            Member.member_id,
        )
    )

    return [
        {
            "member_id": member.member_id,
            "first_name": member.first_name,
            "last_name": member.last_name,
            "status": attendance.status,
            "recorded_at": attendance.recorded_at,
        }
        for attendance, member in rows
    ]


def record_class_attendance(
    session: Session,
    member_id: int,
    class_id: int,
    status: str,
) -> ClassAttendance:
    """Record or correct attendance for an existing class registration."""
    member_id = positive_id(member_id)
    class_id = positive_id(class_id, "Class ID")

    if status not in ("attended", "absent"):
        raise ValueError("Attendance outcome must be attended or absent.")

    # Coordinate with class completion and cancellation operations.
    group_class = session.scalar(
        select(GroupClass)
        .where(GroupClass.class_id == class_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if group_class is None:
        raise ValueError(f"Class {class_id} does not exist.")

    if group_class.status != "completed":
        raise ValueError("Attendance can only be recorded for completed classes.")

    if to_aware_utc(group_class.end_time) >= datetime.now(UTC):
        raise ValueError("Attendance cannot be recorded before the class ends.")

    if session.get(Member, member_id) is None:
        raise ValueError(f"Member {member_id} does not exist.")

    registration = session.scalar(
        select(ClassAttendance)
        .where(
            ClassAttendance.member_id == member_id,
            ClassAttendance.class_id == class_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if registration is None:
        raise ValueError("Member is not registered for this class.")

    if registration.status == "cancelled":
        raise ValueError("Cannot record attendance for a cancelled registration.")

    if registration.status == status:
        return registration

    return set_class_attendance(
        session,
        member_id,
        class_id,
        status=status,
    )
