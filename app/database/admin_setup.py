"""Optional ORM demonstration data for Member 3 operations."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.admin.admin_service import (
    create_room,
    create_group_class,
    register_for_class,
    cancel_class_registration,
    create_invoice,
    add_invoice_item,
    record_payment,
)

from app.database.member_setup import seed_member_demo
from app.members.member_service import register_member

from app.models.admin import Room, Invoice, InvoiceItem
from app.models.member import Member
from app.models.member_attendance import GroupClass
from app.models.trainer import Trainer, TrainerAvailability


def get_or_create_demo_member(
        session: Session,
        first_name: str,
        last_name: str,
        email: str,
) -> Member:
    """Reuse an existing demonstration member or create one."""

    member = session.scalar(
        select(Member).where(Member.email == email)
    )

    if member is None:
        member = register_member(
            session,
            first_name=first_name,
            last_name=last_name,
            email=email,
            date_of_birth="2000-01-01",
        )

    return member


def get_or_create_demo_room(
        session: Session,
        name: str,
        capacity: int,
) -> Room:
    """Reuse an existing demonstration room or create one."""

    room = session.scalar(
        select(Room).where(Room.name == name)
    )

    if room is None:
        room = create_room(session, name, capacity)

    return room


def get_or_create_demo_trainer(
        session: Session,
        first_name: str,
        last_name: str,
        email: str,
        specialization: str,
) -> Trainer:
    """Create trainer records required by demonstration classes."""

    trainer = session.scalar(
        select(Trainer).where(Trainer.email == email)
    )

    if trainer is None:

        trainer = Trainer(
            first_name=first_name,
            last_name=last_name,
            email=email,
            specialization=specialization,
        )

        session.add(trainer)
        session.flush()

    return trainer


def ensure_trainer_availability(
        session: Session,
        trainer_id: int,
        start_time: datetime,
        end_time: datetime,
) -> None:
    """Ensure a trainer has an available demonstration time slot."""

    start = start_time.astimezone(UTC).replace(tzinfo=None)
    end = end_time.astimezone(UTC).replace(tzinfo=None)

    existing = session.scalar(
        select(TrainerAvailability)
        .where(
            TrainerAvailability.trainer_id == trainer_id,
            TrainerAvailability.start_time <= start,
            TrainerAvailability.end_time >= end,
            )
        .limit(1)
    )

    if existing is None:

        availability = TrainerAvailability(
            trainer_id=trainer_id,
            start_time=start,
            end_time=end,
        )

        session.add(availability)
        session.flush()


def get_or_create_demo_class(
        session: Session,
        name: str,
        trainer_id: int,
        room_id: int,
        capacity: int,
        start_time: datetime,
        end_time: datetime,
) -> tuple[GroupClass, bool]:
    """Return a demonstration class and whether it was created."""

    group_class = session.scalar(
        select(GroupClass)
        .where(GroupClass.name == name)
        .order_by(GroupClass.class_id)
        .limit(1)
    )

    if group_class is not None:
        return group_class, False

    ensure_trainer_availability(
        session,
        trainer_id,
        start_time,
        end_time,
    )

    group_class = create_group_class(
        session=session,
        name=name,
        trainer_id=trainer_id,
        room_id=room_id,
        capacity=capacity,
        start_time=start_time,
        end_time=end_time,
    )

    return group_class, True


def create_demo_invoice(
        session: Session,
        member_id: int,
        description: str,
        amount: str,
        payment_amount: str | None = None,
        failed_payment: bool = False,
) -> Invoice:
    """Create an invoice and optional simulated payments."""

    existing = session.scalar(
        select(Invoice)
        .join(
            InvoiceItem,
            Invoice.invoice_id == InvoiceItem.invoice_id,
            )
        .where(
            Invoice.member_id == member_id,
            InvoiceItem.description == description,
            )
        .order_by(Invoice.invoice_id)
        .limit(1)
    )

    if existing is not None:
        return existing

    invoice = create_invoice(session, member_id)

    add_invoice_item(
        session,
        invoice.invoice_id,
        description,
        1,
        amount,
    )

    if failed_payment:
        record_payment(
            session,
            invoice.invoice_id,
            "10.00",
            "credit",
            successful=False,
        )

    if payment_amount is not None:
        record_payment(
            session,
            invoice.invoice_id,
            payment_amount,
            "credit",
            successful=True,
        )

    return invoice


def seed_admin_demo(session: Session) -> dict:
    """Populate demonstration data for Member 3 operations."""

    # Reuse Member 1's existing demonstration member.
    member1_id = seed_member_demo(session)

    member2 = get_or_create_demo_member(
        session,
        "Alex",
        "Demo",
        "member3.alex@example.com",
    )

    member3 = get_or_create_demo_member(
        session,
        "Jordan",
        "Demo",
        "member3.jordan@example.com",
    )

    # Room booking demonstration records.
    yoga_room = get_or_create_demo_room(
        session,
        "Member3 Demo - Yoga Studio",
        20,
    )

    fitness_room = get_or_create_demo_room(
        session,
        "Member3 Demo - Fitness Studio",
        30,
    )

    pt_room = get_or_create_demo_room(
        session,
        "Member3 Demo - Personal Training Room",
        2,
    )

    # Trainers required for group class scheduling.
    yoga_trainer = get_or_create_demo_trainer(
        session,
        "Taylor",
        "Demo",
        "member3.yoga.trainer@example.com",
        "Yoga and Pilates",
    )

    fitness_trainer = get_or_create_demo_trainer(
        session,
        "Morgan",
        "Demo",
        "member3.fitness.trainer@example.com",
        "Strength and HIIT",
    )

    # Future dates make the classes eligible for registration.
    now = datetime.now(UTC).replace(
        minute=0,
        second=0,
        microsecond=0,
    )

    yoga_start = now + timedelta(days=2)
    hiit_start = now + timedelta(days=3)
    pilates_start = now + timedelta(days=4)

    # Morning Yoga.
    yoga, yoga_created = get_or_create_demo_class(
        session,
        "Member3 Demo - Morning Yoga",
        yoga_trainer.trainer_id,
        yoga_room.room_id,
        15,
        yoga_start,
        yoga_start + timedelta(hours=1),
        )

    # HIIT Training.
    hiit, hiit_created = get_or_create_demo_class(
        session,
        "Member3 Demo - HIIT Training",
        fitness_trainer.trainer_id,
        fitness_room.room_id,
        25,
        hiit_start,
        hiit_start + timedelta(hours=1),
        )

    # Pilates intentionally has a small capacity.
    pilates, pilates_created = get_or_create_demo_class(
        session,
        "Member3 Demo - Pilates",
        yoga_trainer.trainer_id,
        yoga_room.room_id,
        2,
        pilates_start,
        pilates_start + timedelta(hours=1),
        )

    # Create registrations only for newly seeded classes.
    if yoga_created:
        register_for_class(
            session,
            member3.member_id,
            yoga.class_id,
        )

    if hiit_created:

        register_for_class(
            session,
            member1_id,
            hiit.class_id,
        )

        cancel_class_registration(
            session,
            member1_id,
            hiit.class_id,
        )

    if pilates_created:

        register_for_class(
            session,
            member1_id,
            pilates.class_id,
        )

        register_for_class(
            session,
            member2.member_id,
            pilates.class_id,
        )

    # Unpaid invoice.
    unpaid_invoice = create_demo_invoice(
        session,
        member1_id,
        "Member3 Demo - Monthly Membership",
        "50.00",
    )

    # Partially paid invoice with a failed payment attempt.
    partial_invoice = create_demo_invoice(
        session,
        member2.member_id,
        "Member3 Demo - Personal Training Package",
        "100.00",
        payment_amount="40.00",
        failed_payment=True,
    )

    # Fully paid invoice.
    paid_invoice = create_demo_invoice(
        session,
        member3.member_id,
        "Member3 Demo - Group Class Package",
        "80.00",
        payment_amount="80.00",
    )

    session.flush()

    return {
        "member_ids": [
            member1_id,
            member2.member_id,
            member3.member_id,
        ],
        "trainer_ids": [
            yoga_trainer.trainer_id,
            fitness_trainer.trainer_id,
        ],
        "room_ids": [
            yoga_room.room_id,
            fitness_room.room_id,
            pt_room.room_id,
        ],
        "class_ids": {
            "Morning Yoga": yoga.class_id,
            "HIIT Training": hiit.class_id,
            "Pilates": pilates.class_id,
        },
        "invoice_ids": {
            "Unpaid": unpaid_invoice.invoice_id,
            "Partial": partial_invoice.invoice_id,
            "Paid": paid_invoice.invoice_id,
        },
    }