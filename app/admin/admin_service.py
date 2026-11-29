"""Business logic for administrative operations."""

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.admin import Room, Invoice, InvoiceItem, Payment
from app.models.member import Member
from app.models.member_attendance import GroupClass, ClassAttendance
from app.models.trainer import Trainer, PTSession

from app.admin.admin_queries import (
    # Room Booking
    to_aware_utc,
    to_naive_utc,
    get_room,
    get_room_by_name,
    get_all_rooms,
    get_room_class_conflict,
    get_room_pt_conflict,
    get_room_schedule,

    # Class Management
    get_group_class,
    get_all_classes,
    get_all_trainers,
    get_trainer_available_slot,
    get_trainer_class_conflict,
    get_trainer_pt_conflict,
    get_class_enrollment_count,

    # Group Class Registration
    get_member_registration,
    get_member_class_conflict,
    get_member_pt_conflict,
    get_available_classes,
    get_member_registrations,

    # Billing & Payment
    get_invoice,
    get_all_invoices,
    get_member_invoices,
    get_invoice_items,
    get_invoice_payments,
    get_outstanding_invoices,
)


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

    # Ensure registered members are available
    # at the requested new time.
    registrations = session.scalars(
        select(ClassAttendance).where(
            ClassAttendance.class_id == class_id,
            ClassAttendance.status == "registered",
            )
    )

    for registration in registrations:
        member_id = registration.member_id

        if get_member_class_conflict(
                session,
                member_id,
                start_time,
                end_time,
                exclude_class_id=class_id,
        ) is not None:
            raise ValueError(
                f"Member {member_id} has another group class "
                "during the requested time."
            )

        if get_member_pt_conflict(
                session,
                member_id,
                start_time,
                end_time,
        ) is not None:
            raise ValueError(
                f"Member {member_id} has a PT session "
                "during the requested time."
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

def list_available_classes(
        session: Session,
) -> list[GroupClass]:
    """Return upcoming classes with available spaces."""

    return get_available_classes(session)


def register_for_class(
        session: Session,
        member_id: int,
        class_id: int,
) -> ClassAttendance:
    """Register a member for a group fitness class."""

    # Lock the member to serialize registration requests.
    member = session.scalar(
        select(Member)
        .where(Member.member_id == member_id)
        .with_for_update()
    )

    if member is None:
        raise ValueError(
            f"Member {member_id} does not exist."
        )

    # Lock the class to prevent concurrent overbooking.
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
            "This class is not open for registration."
        )

    if group_class.room_id is None:
        raise ValueError(
            "This class has not been assigned a room."
        )

    if group_class.trainer_id is None:
        raise ValueError(
            "This class has not been assigned a trainer."
        )

    if to_aware_utc(group_class.start_time) <= datetime.now(UTC):
        raise ValueError(
            "Registration is closed because the class has started."
        )

    existing_registration = get_member_registration(
        session,
        member_id,
        class_id,
    )

    if (
            existing_registration is not None
            and existing_registration.status != "cancelled"
    ):
        raise ValueError(
            "Member is already registered for this class."
        )

    enrollment_count = get_class_enrollment_count(
        session,
        class_id,
    )

    if enrollment_count >= group_class.capacity:
        raise ValueError(
            "This class has reached maximum capacity."
        )

    class_conflict = get_member_class_conflict(
        session,
        member_id,
        group_class.start_time,
        group_class.end_time,
        exclude_class_id=class_id,
    )

    if class_conflict is not None:
        raise ValueError(
            f"Member is already registered for "
            f"'{class_conflict.name}' during this time."
        )

    pt_conflict = get_member_pt_conflict(
        session,
        member_id,
        group_class.start_time,
        group_class.end_time,
    )

    if pt_conflict is not None:
        raise ValueError(
            f"Member has PT session "
            f"{pt_conflict.session_id} during this time."
        )

    # Reuse a previously cancelled registration.
    if existing_registration is not None:
        existing_registration.status = "registered"
        existing_registration.recorded_at = datetime.now(UTC)

        session.flush()

        return existing_registration

    registration = ClassAttendance(
        member_id=member_id,
        class_id=class_id,
        status="registered",
    )

    session.add(registration)
    session.flush()

    return registration


def cancel_class_registration(
        session: Session,
        member_id: int,
        class_id: int,
) -> ClassAttendance:
    """Cancel a member's registration for a class."""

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
            "Only scheduled class registrations can be cancelled."
        )

    if to_aware_utc(group_class.start_time) <= datetime.now(UTC):
        raise ValueError(
            "Cannot cancel a registration after the class starts."
        )

    registration = get_member_registration(
        session,
        member_id,
        class_id,
    )

    if registration is None:
        raise ValueError(
            "Member is not registered for this class."
        )

    if registration.status != "registered":
        raise ValueError(
            "This registration is not active."
        )

    registration.status = "cancelled"

    session.flush()

    return registration


def view_member_registrations(
        session: Session,
        member_id: int,
) -> list[ClassAttendance]:
    """View a member's registration history."""

    if session.get(Member, member_id) is None:
        raise ValueError(
            f"Member {member_id} does not exist."
        )

    return get_member_registrations(
        session,
        member_id,
    )

def validate_money(value) -> Decimal:
    """Validate and convert a monetary amount."""

    try:
        amount = Decimal(str(value))

        if not amount.is_finite():
            raise ValueError("Amount must be a finite number.")

        if amount <= 0:
            raise ValueError(
                "Amount must be greater than zero."
            )

        rounded = amount.quantize(Decimal("0.01"))

        if rounded != amount:
            raise ValueError(
                "Amount cannot have more than two decimal places."
            )

        return rounded

    except (InvalidOperation, TypeError):
        raise ValueError("Invalid monetary amount.")


def get_locked_invoice(
        session: Session,
        invoice_id: int,
) -> Invoice:
    """Retrieve and lock an invoice during modifications."""

    invoice = session.scalar(
        select(Invoice)
        .where(Invoice.invoice_id == invoice_id)
        .with_for_update()
    )

    if invoice is None:
        raise ValueError(
            f"Invoice {invoice_id} does not exist."
        )

    return invoice


def calculate_invoice_total(
        session: Session,
        invoice_id: int,
) -> Decimal:
    """Calculate the total value of invoice line items."""

    items = get_invoice_items(
        session,
        invoice_id,
    )

    return sum(
        (
            item.unit_price * item.quantity
            for item in items
        ),
        Decimal("0.00"),
    )


def calculate_amount_paid(
        session: Session,
        invoice_id: int,
) -> Decimal:
    """Calculate the total of successful payments."""

    payments = get_invoice_payments(
        session,
        invoice_id,
    )

    return sum(
        (
            payment.amount
            for payment in payments
            if payment.status == "completed"
        ),
        Decimal("0.00"),
    )


def calculate_balance_due(
        session: Session,
        invoice_id: int,
) -> Decimal:
    """Calculate the outstanding invoice balance."""

    total = calculate_invoice_total(
        session,
        invoice_id,
    )

    paid = calculate_amount_paid(
        session,
        invoice_id,
    )

    return total - paid


def update_invoice_status(
        session: Session,
        invoice: Invoice,
) -> None:
    """Update invoice status based on successful payments."""

    total = calculate_invoice_total(
        session,
        invoice.invoice_id,
    )

    paid = calculate_amount_paid(
        session,
        invoice.invoice_id,
    )

    if paid == 0:
        invoice.status = "unpaid"

    elif paid >= total:
        invoice.status = "paid"

    else:
        invoice.status = "partial"

    session.flush()


def create_invoice(
        session: Session,
        member_id: int,
) -> Invoice:
    """Generate a new invoice for an existing member."""

    member = session.get(Member, member_id)

    if member is None:
        raise ValueError(
            f"Member {member_id} does not exist."
        )

    invoice = Invoice(
        member_id=member_id,
        status="unpaid",
    )

    session.add(invoice)
    session.flush()

    return invoice


def add_invoice_item(
        session: Session,
        invoice_id: int,
        description: str,
        quantity: int,
        unit_price,
) -> InvoiceItem:
    """Add a charge to an existing invoice."""

    invoice = get_locked_invoice(
        session,
        invoice_id,
    )

    if invoice.status == "paid":
        raise ValueError(
            "Cannot add charges to a fully paid invoice."
        )

    description = description.strip()

    if not description:
        raise ValueError(
            "Item description cannot be empty."
        )

    if len(description) > 255:
        raise ValueError(
            "Description cannot exceed 255 characters."
        )

    if (
            not isinstance(quantity, int)
            or isinstance(quantity, bool)
            or quantity <= 0
    ):
        raise ValueError(
            "Quantity must be a positive integer."
        )

    unit_price = validate_money(unit_price)

    item = InvoiceItem(
        invoice_id=invoice_id,
        description=description,
        quantity=quantity,
        unit_price=unit_price,
    )

    session.add(item)
    session.flush()

    update_invoice_status(
        session,
        invoice,
    )

    return item


def record_payment(
        session: Session,
        invoice_id: int,
        amount,
        payment_method: str,
        successful: bool = True,
) -> Payment:
    """Simulate and record a payment against an invoice."""

    invoice = get_locked_invoice(
        session,
        invoice_id,
    )

    amount = validate_money(amount)

    payment_method = payment_method.strip().lower()

    allowed_methods = {
        "cash",
        "credit",
        "debit",
    }

    if payment_method not in allowed_methods:
        raise ValueError(
            "Payment method must be cash, credit or debit."
        )

    if invoice.status == "paid":
        raise ValueError(
            "This invoice has already been fully paid."
        )

    total = calculate_invoice_total(
        session,
        invoice_id,
    )

    if total <= 0:
        raise ValueError(
            "Cannot pay an invoice without line items."
        )

    balance = calculate_balance_due(
        session,
        invoice_id,
    )

    if amount > balance:
        raise ValueError(
            f"Payment exceeds the outstanding balance "
            f"of ${balance:.2f}."
        )

    payment = Payment(
        invoice_id=invoice_id,
        amount=amount,
        payment_method=payment_method,
        status="completed" if successful else "failed",
    )

    session.add(payment)
    session.flush()

    update_invoice_status(
        session,
        invoice,
    )

    return payment


def view_invoice(
        session: Session,
        invoice_id: int,
) -> dict:
    """Return invoice details, charges and payment history."""

    invoice = get_invoice(
        session,
        invoice_id,
    )

    if invoice is None:
        raise ValueError(
            f"Invoice {invoice_id} does not exist."
        )

    total = calculate_invoice_total(
        session,
        invoice_id,
    )

    paid = calculate_amount_paid(
        session,
        invoice_id,
    )

    return {
        "invoice_id": invoice.invoice_id,
        "member_id": invoice.member_id,
        "created_at": invoice.created_at,
        "status": invoice.status,
        "total": total,
        "amount_paid": paid,
        "balance_due": total - paid,
        "items": get_invoice_items(
            session,
            invoice_id,
        ),
        "payments": get_invoice_payments(
            session,
            invoice_id,
        ),
    }


def list_invoices(
        session: Session,
        member_id: int | None = None,
) -> list[Invoice]:
    """List all invoices or invoices for a specific member."""

    if member_id is None:
        return get_all_invoices(session)

    if session.get(Member, member_id) is None:
        raise ValueError(
            f"Member {member_id} does not exist."
        )

    return get_member_invoices(
        session,
        member_id,
    )


def list_outstanding_invoices(
        session: Session,
) -> list[Invoice]:
    """List invoices with an outstanding balance."""

    return [
        invoice
        for invoice in get_outstanding_invoices(session)
        if calculate_balance_due(
            session,
            invoice.invoice_id,
        ) > 0
    ]


def view_payment_history(
        session: Session,
        invoice_id: int,
) -> list[Payment]:
    """Return all successful and failed payment attempts."""

    if get_invoice(session, invoice_id) is None:
        raise ValueError(
            f"Invoice {invoice_id} does not exist."
        )

    return get_invoice_payments(
        session,
        invoice_id,
    )