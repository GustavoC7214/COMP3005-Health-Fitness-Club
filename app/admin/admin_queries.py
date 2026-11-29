"""Database queries for administrative operations."""

from datetime import UTC, datetime
from sqlalchemy import func
from app.models.member_attendance import ClassAttendance
from app.models.trainer import Trainer, TrainerAvailability
from app.models.admin import Invoice, InvoiceItem, Payment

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

def get_group_class(
        session: Session,
        class_id: int,
) -> GroupClass | None:
    """Retrieve a group class by ID."""
    return session.get(GroupClass, class_id)


def get_all_classes(session: Session) -> list[GroupClass]:
    """Return all group classes ordered by start time."""
    return list(
        session.scalars(
            select(GroupClass)
            .order_by(GroupClass.start_time)
        )
    )


def get_all_trainers(session: Session) -> list[Trainer]:
    """Return all trainers."""
    return list(
        session.scalars(
            select(Trainer)
            .order_by(Trainer.trainer_id)
        )
    )


def get_trainer_available_slot(
        session: Session,
        trainer_id: int,
        start_time: datetime,
        end_time: datetime,
) -> TrainerAvailability | None:
    """Check whether availability covers the entire class."""

    start_time = to_naive_utc(start_time)
    end_time = to_naive_utc(end_time)

    return session.scalar(
        select(TrainerAvailability).where(
            TrainerAvailability.trainer_id == trainer_id,
            TrainerAvailability.start_time <= start_time,
            TrainerAvailability.end_time >= end_time,
            ).limit(1)
    )


def get_trainer_class_conflict(
        session: Session,
        trainer_id: int,
        start_time: datetime,
        end_time: datetime,
        exclude_class_id: int | None = None,
) -> GroupClass | None:
    """Find overlapping group classes assigned to a trainer."""

    start_time = to_aware_utc(start_time)
    end_time = to_aware_utc(end_time)

    query = select(GroupClass).where(
        GroupClass.trainer_id == trainer_id,
        GroupClass.status != "cancelled",
        GroupClass.start_time < end_time,
        GroupClass.end_time > start_time,
        )

    if exclude_class_id is not None:
        query = query.where(
            GroupClass.class_id != exclude_class_id
        )

    return session.scalar(query.limit(1))


def get_trainer_pt_conflict(
        session: Session,
        trainer_id: int,
        start_time: datetime,
        end_time: datetime,
) -> PTSession | None:
    """Find overlapping personal training sessions."""

    start_time = to_naive_utc(start_time)
    end_time = to_naive_utc(end_time)

    return session.scalar(
        select(PTSession).where(
            PTSession.trainer_id == trainer_id,
            PTSession.status != "cancelled",
            PTSession.start_time < end_time,
            PTSession.end_time > start_time,
            ).limit(1)
    )


def get_class_enrollment_count(
        session: Session,
        class_id: int,
) -> int:
    """Count class registrations that have not been cancelled."""

    return session.scalar(
        select(func.count())
        .select_from(ClassAttendance)
        .where(
            ClassAttendance.class_id == class_id,
            ClassAttendance.status != "cancelled",
            )
    ) or 0

def get_member_registration(
        session: Session,
        member_id: int,
        class_id: int,
) -> ClassAttendance | None:
    """Retrieve a member's registration for a class."""

    return session.scalar(
        select(ClassAttendance).where(
            ClassAttendance.member_id == member_id,
            ClassAttendance.class_id == class_id,
            )
    )


def get_member_class_conflict(
        session: Session,
        member_id: int,
        start_time: datetime,
        end_time: datetime,
        exclude_class_id: int | None = None,
) -> GroupClass | None:
    """Find overlapping classes registered by a member."""

    start_time = to_aware_utc(start_time)
    end_time = to_aware_utc(end_time)

    query = (
        select(GroupClass)
        .join(
            ClassAttendance,
            GroupClass.class_id == ClassAttendance.class_id,
            )
        .where(
            ClassAttendance.member_id == member_id,
            ClassAttendance.status == "registered",
            GroupClass.status == "scheduled",
            GroupClass.start_time < end_time,
            GroupClass.end_time > start_time,
            )
    )

    if exclude_class_id is not None:
        query = query.where(
            GroupClass.class_id != exclude_class_id
        )

    return session.scalar(query.limit(1))


def get_member_pt_conflict(
        session: Session,
        member_id: int,
        start_time: datetime,
        end_time: datetime,
) -> PTSession | None:
    """Find overlapping personal training sessions."""

    start_time = to_naive_utc(start_time)
    end_time = to_naive_utc(end_time)

    return session.scalar(
        select(PTSession).where(
            PTSession.member_id == member_id,
            PTSession.status == "scheduled",
            PTSession.start_time < end_time,
            PTSession.end_time > start_time,
            ).limit(1)
    )


def get_available_classes(
        session: Session,
) -> list[GroupClass]:
    """Return upcoming classes with available spaces."""

    now = datetime.now(UTC)

    enrollment_count = (
        select(func.count())
        .select_from(ClassAttendance)
        .where(
            ClassAttendance.class_id == GroupClass.class_id,
            ClassAttendance.status != "cancelled",
            )
        .correlate(GroupClass)
        .scalar_subquery()
    )

    return list(
        session.scalars(
            select(GroupClass)
            .where(
                GroupClass.status == "scheduled",
                GroupClass.start_time > now,
                GroupClass.room_id.is_not(None),
                GroupClass.trainer_id.is_not(None),
                enrollment_count < GroupClass.capacity,
                )
            .order_by(GroupClass.start_time)
        )
    )


def get_member_registrations(
        session: Session,
        member_id: int,
) -> list[ClassAttendance]:
    """Return a member's class registration history."""

    return list(
        session.scalars(
            select(ClassAttendance)
            .join(GroupClass)
            .where(
                ClassAttendance.member_id == member_id
            )
            .order_by(GroupClass.start_time)
        )
    )

def get_invoice(
        session: Session,
        invoice_id: int,
) -> Invoice | None:
    """Retrieve an invoice by its ID."""

    return session.get(Invoice, invoice_id)


def get_all_invoices(
        session: Session,
) -> list[Invoice]:
    """Retrieve all invoices."""

    return list(
        session.scalars(
            select(Invoice)
            .order_by(Invoice.invoice_id)
        )
    )


def get_member_invoices(
        session: Session,
        member_id: int,
) -> list[Invoice]:
    """Retrieve invoices belonging to a member."""

    return list(
        session.scalars(
            select(Invoice)
            .where(Invoice.member_id == member_id)
            .order_by(Invoice.invoice_id)
        )
    )


def get_invoice_items(
        session: Session,
        invoice_id: int,
) -> list[InvoiceItem]:
    """Retrieve all line items for an invoice."""

    return list(
        session.scalars(
            select(InvoiceItem)
            .where(InvoiceItem.invoice_id == invoice_id)
            .order_by(InvoiceItem.item_id)
        )
    )


def get_invoice_payments(
        session: Session,
        invoice_id: int,
) -> list[Payment]:
    """Retrieve the payment history of an invoice."""

    return list(
        session.scalars(
            select(Payment)
            .where(Payment.invoice_id == invoice_id)
            .order_by(Payment.payment_id)
        )
    )


def get_outstanding_invoices(
        session: Session,
) -> list[Invoice]:
    """Retrieve invoices that have not been fully paid."""

    return list(
        session.scalars(
            select(Invoice)
            .where(
                Invoice.status.in_(["unpaid", "partial"])
            )
            .order_by(Invoice.invoice_id)
        )
    )