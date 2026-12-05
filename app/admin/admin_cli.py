"""Command-line interface for administrative operations."""

from datetime import datetime

from sqlalchemy.exc import SQLAlchemyError

from app.admin.admin_service import (
    add_invoice_item,
    assign_room_to_class,
    assign_room_to_pt_session,
    calculate_balance_due,
    cancel_group_class,
    complete_group_class,
    create_group_class,
    create_invoice,
    create_room,
    list_classes,
    list_invoices,
    list_outstanding_invoices,
    list_rooms,
    list_trainers,
    record_payment,
    update_group_class,
    view_invoice,
    view_payment_history,
    view_room_schedule,
)
from app.admin.personnel_service import (
    create_trainer,
    get_class_roster,
    record_class_attendance,
)
from app.database.connection import get_db_session
from app.trainers.schedule import format_schedule_time
from app.utils.validators import positive_id


def read_integer(prompt: str) -> int:
    """Read and validate a positive 32-bit integer."""
    label = prompt.strip().rstrip(":")

    try:
        value = int(input(prompt).strip())
    except ValueError as exc:
        raise ValueError("Enter a positive integer.") from exc

    if value <= 0:
        raise ValueError("Enter a positive integer.")

    return positive_id(value, label)


def read_datetime(prompt: str) -> datetime:
    """Read a date and time in UTC."""

    return datetime.strptime(
        input(f"{prompt} (YYYY-MM-DD HH:MM, UTC): ").strip(),
        "%Y-%m-%d %H:%M",
    )


def print_rooms(session) -> None:
    """Display all rooms."""

    rooms = list_rooms(session)

    if not rooms:
        print("No rooms found.")
        return

    for room in rooms:
        print(f"Room {room.room_id}: {room.name} | Capacity: {room.capacity}")


def print_trainers(session) -> None:
    """Display available trainer records."""

    trainers = list_trainers(session)

    if not trainers:
        print("No trainers found.")
        return

    for trainer in trainers:
        print(
            f"Trainer {trainer.trainer_id}: "
            f"{trainer.first_name} {trainer.last_name} | "
            f"{trainer.specialization}"
        )


def print_classes(session, *, compact: bool = False) -> None:
    """Display group classes in detailed or compact form."""

    classes = list_classes(session)

    if not classes:
        print("No group classes found.")
        return

    for group_class in classes:
        if compact:
            print(
                f"Class {group_class.class_id}: "
                f"{group_class.name} | "
                f"{format_schedule_time(group_class.start_time)} | "
                f"Status: {group_class.status}"
            )
            continue

        print(f"\nClass {group_class.class_id}: {group_class.name}")

        print(f"Trainer ID: {group_class.trainer_id}")
        print(f"Room ID: {group_class.room_id}")
        print(f"Capacity: {group_class.capacity}")
        print(f"Start: {format_schedule_time(group_class.start_time)}")
        print(f"End: {format_schedule_time(group_class.end_time)}")
        print(f"Status: {group_class.status}")


def room_booking_menu() -> None:
    """Run the room booking submenu."""

    while True:
        print("\n=== Room Booking ===")
        print("1. Create room")
        print("2. List rooms")
        print("3. Assign room to group class")
        print("4. Assign room to PT session")
        print("5. View room schedule")
        print("0. Return to admin menu")

        choice = input("Select an option: ").strip()

        if choice == "0":
            return

        try:
            message = None

            with get_db_session() as session:
                if choice == "1":
                    name = input("Room name: ")
                    capacity = read_integer("Room capacity: ")

                    room = create_room(
                        session,
                        name,
                        capacity,
                    )

                    message = f"Room {room.room_id} created successfully."

                elif choice == "2":
                    print_rooms(session)

                elif choice == "3":
                    print_classes(session)
                    print_rooms(session)

                    class_id = read_integer("Class ID: ")
                    room_id = read_integer("Room ID: ")

                    group_class = assign_room_to_class(
                        session,
                        class_id,
                        room_id,
                    )

                    message = (
                        f"Room {room_id} assigned to class {group_class.class_id}."
                    )

                elif choice == "4":
                    print_rooms(session)

                    session_id = read_integer("PT session ID: ")
                    room_id = read_integer("Room ID: ")

                    booking = assign_room_to_pt_session(
                        session,
                        session_id,
                        room_id,
                    )

                    message = (
                        f"Room {room_id} assigned to PT session {booking.session_id}."
                    )

                elif choice == "5":
                    print_rooms(session)

                    room_id = read_integer("Room ID: ")

                    bookings = view_room_schedule(
                        session,
                        room_id,
                    )

                    if not bookings:
                        print("No bookings found.")

                    for booking in bookings:
                        print(f"\n{booking['type']}: {booking['name']}")

                        print(f"Start: {format_schedule_time(booking['start_time'])}")
                        print(f"End: {format_schedule_time(booking['end_time'])}")
                        print(f"Status: {booking['status']}")

                else:
                    print("Invalid option.")

            if message:
                print(message)

        except (ValueError, SQLAlchemyError) as exc:
            print(f"Error: {exc}")


def class_management_menu() -> None:
    """Run the group class management submenu."""

    while True:
        print("\n=== Class Management ===")
        print("All scheduling times are in UTC.")
        print("1. Create group class")
        print("2. List group classes")
        print("3. Update group class")
        print("4. Cancel group class")
        print("5. Complete group class")
        print("6. View class roster")
        print("7. Record class attendance")
        print("0. Return to admin menu")

        choice = input("Select an option: ").strip()

        if choice == "0":
            return

        try:
            message = None

            with get_db_session() as session:
                if choice == "1":
                    print_trainers(session)
                    print_rooms(session)

                    name = input("Class name: ")
                    trainer_id = read_integer("Trainer ID: ")
                    room_id = read_integer("Room ID: ")
                    capacity = read_integer("Class capacity: ")

                    start_time = read_datetime("Start time")
                    end_time = read_datetime("End time")

                    group_class = create_group_class(
                        session=session,
                        name=name,
                        trainer_id=trainer_id,
                        room_id=room_id,
                        capacity=capacity,
                        start_time=start_time,
                        end_time=end_time,
                    )

                    message = f"Class {group_class.class_id} created successfully."

                elif choice == "2":
                    print_classes(session)

                elif choice == "3":
                    print_classes(session, compact=True)

                    class_id = read_integer("Class ID: ")

                    print_trainers(session)
                    print_rooms(session)

                    name = input("New class name: ")
                    trainer_id = read_integer("Trainer ID: ")
                    room_id = read_integer("Room ID: ")
                    capacity = read_integer("Class capacity: ")

                    start_time = read_datetime("New start time")
                    end_time = read_datetime("New end time")

                    group_class = update_group_class(
                        session=session,
                        class_id=class_id,
                        name=name,
                        trainer_id=trainer_id,
                        room_id=room_id,
                        capacity=capacity,
                        start_time=start_time,
                        end_time=end_time,
                    )

                    message = f"Class {group_class.class_id} updated successfully."

                elif choice == "4":
                    print_classes(session, compact=True)

                    class_id = read_integer("Class ID: ")

                    group_class = cancel_group_class(
                        session,
                        class_id,
                    )

                    message = f"Class {group_class.class_id} cancelled successfully."

                elif choice == "5":
                    print_classes(session, compact=True)

                    class_id = read_integer("Class ID: ")

                    group_class = complete_group_class(
                        session,
                        class_id,
                    )

                    message = f"Class {group_class.class_id} marked as completed."

                elif choice == "6":
                    print_classes(session, compact=True)

                    class_id = read_integer("Class ID: ")
                    print_class_roster(session, class_id)

                elif choice == "7":
                    print_classes(session, compact=True)

                    class_id = read_integer("Class ID: ")
                    print_class_roster(session, class_id)

                    member_id = read_integer("Member ID: ")

                    status = (
                        input("Attendance outcome (attended/absent): ").strip().lower()
                    )

                    attendance = record_class_attendance(
                        session,
                        member_id,
                        class_id,
                        status,
                    )

                    message = (
                        f"Attendance recorded for member "
                        f"{attendance.member_id}: {attendance.status}."
                    )

                else:
                    print("Invalid option.")

            if message:
                print(message)

        except (ValueError, SQLAlchemyError) as exc:
            print(f"Error: {exc}")


def print_invoice_details(session, invoice_id: int) -> None:
    """Display invoice details and payment history."""

    details = view_invoice(session, invoice_id)

    print("\n========== INVOICE ==========")

    print(f"Invoice ID: {details['invoice_id']}")
    print(f"Member ID: {details['member_id']}")
    print(f"Created: {format_schedule_time(details['created_at'])}")
    print(f"Status: {details['status']}")

    print("\n--- Line Items ---")

    if not details["items"]:
        print("No line items.")

    for item in details["items"]:
        subtotal = item.quantity * item.unit_price

        print(
            f"{item.description} | "
            f"Quantity: {item.quantity} | "
            f"Unit price: ${item.unit_price:.2f} | "
            f"Subtotal: ${subtotal:.2f}"
        )

    print("\n--- Invoice Summary ---")

    print(f"Total: ${details['total']:.2f}")
    print(f"Amount paid: ${details['amount_paid']:.2f}")
    print(f"Balance due: ${details['balance_due']:.2f}")

    print("\n--- Payment History ---")

    if not details["payments"]:
        print("No payments recorded.")

    for payment in details["payments"]:
        print(
            f"Payment {payment.payment_id} | "
            f"${payment.amount:.2f} | "
            f"{payment.payment_method} | "
            f"{payment.status} | "
            f"{format_schedule_time(payment.payment_date)}"
        )

    print("=============================")


def print_invoice_list(session, invoices) -> None:
    """Display a list of invoices."""

    if not invoices:
        print("No invoices found.")
        return

    for invoice in invoices:
        balance = calculate_balance_due(
            session,
            invoice.invoice_id,
        )

        print(
            f"Invoice {invoice.invoice_id} | "
            f"Member {invoice.member_id} | "
            f"Status: {invoice.status} | "
            f"Balance: ${balance:.2f}"
        )


def billing_payment_menu() -> None:
    """Run the billing and payment submenu."""

    while True:
        print("\n=== Billing & Payment ===")
        print("1. Create invoice")
        print("2. Add invoice line item")
        print("3. Record simulated payment")
        print("4. View invoice details")
        print("5. List all invoices")
        print("6. List member invoices")
        print("7. List outstanding invoices")
        print("8. View payment history")
        print("0. Return to admin menu")

        choice = input("Select an option: ").strip()

        if choice == "0":
            return

        try:
            message = None

            with get_db_session() as session:
                if choice == "1":
                    member_id = read_integer("Member ID: ")

                    invoice = create_invoice(
                        session,
                        member_id,
                    )

                    message = f"Invoice {invoice.invoice_id} created successfully."

                elif choice == "2":
                    invoice_id = read_integer("Invoice ID: ")
                    description = input("Item description: ")
                    quantity = read_integer("Quantity: ")
                    unit_price = input("Unit price: $").strip()

                    item = add_invoice_item(
                        session,
                        invoice_id,
                        description,
                        quantity,
                        unit_price,
                    )

                    message = f"Line item {item.item_id} added successfully."

                elif choice == "3":
                    invoice_id = read_integer("Invoice ID: ")

                    print_invoice_details(
                        session,
                        invoice_id,
                    )

                    amount = input("Payment amount: $").strip()

                    method = input("Payment method (cash/credit/debit): ").strip()

                    result = (
                        input("Simulate successful payment? (y/n): ").strip().lower()
                    )

                    if result not in {"y", "n"}:
                        raise ValueError("Enter y or n.")

                    payment = record_payment(
                        session=session,
                        invoice_id=invoice_id,
                        amount=amount,
                        payment_method=method,
                        successful=(result == "y"),
                    )

                    message = (
                        f"Payment {payment.payment_id} recorded. "
                        f"Status: {payment.status}"
                    )

                elif choice == "4":
                    invoice_id = read_integer("Invoice ID: ")

                    print_invoice_details(
                        session,
                        invoice_id,
                    )

                elif choice == "5":
                    invoices = list_invoices(session)

                    print_invoice_list(
                        session,
                        invoices,
                    )

                elif choice == "6":
                    member_id = read_integer("Member ID: ")

                    invoices = list_invoices(
                        session,
                        member_id,
                    )

                    print_invoice_list(
                        session,
                        invoices,
                    )

                elif choice == "7":
                    invoices = list_outstanding_invoices(
                        session,
                    )

                    print_invoice_list(
                        session,
                        invoices,
                    )

                elif choice == "8":
                    invoice_id = read_integer("Invoice ID: ")

                    payments = view_payment_history(
                        session,
                        invoice_id,
                    )

                    if not payments:
                        print("No payments found.")

                    for payment in payments:
                        print(
                            f"Payment {payment.payment_id} | "
                            f"${payment.amount:.2f} | "
                            f"{payment.payment_method} | "
                            f"{payment.status} | "
                            f"{format_schedule_time(payment.payment_date)}"
                        )

                else:
                    print("Invalid option.")

            if message:
                print(message)

        except (ValueError, SQLAlchemyError) as exc:
            print(f"Error: {exc}")


def print_class_roster(session, class_id: int) -> None:
    """Display registration and attendance records for a class."""
    roster = get_class_roster(session, class_id)

    if not roster:
        print("No registrations found.")
        return

    print(f"\n=== Class {class_id} Roster ===")

    for entry in roster:
        print(
            f"Member {entry['member_id']}: "
            f"{entry['first_name']} {entry['last_name']} | "
            f"Status: {entry['status']}"
        )


def trainer_management_menu() -> None:
    """Run administrative trainer creation and discovery."""
    while True:
        print("\n=== Trainer Management ===")
        print("1. Create trainer")
        print("2. List trainers")
        print("0. Return to admin menu")

        choice = input("Select an option: ").strip()

        if choice == "0":
            return

        try:
            message = None

            with get_db_session() as session:
                if choice == "1":
                    first_name = input("First name: ")
                    last_name = input("Last name: ")
                    email = input("Email: ")
                    specialization = input("Specialization: ")

                    trainer = create_trainer(
                        session,
                        first_name,
                        last_name,
                        email,
                        specialization,
                    )

                    message = f"Trainer {trainer.trainer_id} created successfully."

                elif choice == "2":
                    print_trainers(session)

                else:
                    print("Invalid option.")

            if message:
                print(message)

        except (ValueError, SQLAlchemyError) as exc:
            print(f"Error: {exc}")


def show_menu() -> None:
    """Display the main administrative menu."""

    print("\n========== ADMIN MENU ==========")
    print("1. Room Booking")
    print("2. Class Management")
    print("3. Billing & Payment")
    print("4. Trainer Management")
    print("0. Return to Main Menu")


def run_admin_cli() -> None:
    """Run the administrative command-line interface."""

    while True:
        show_menu()

        choice = input("Select an option: ").strip()

        if choice == "1":
            room_booking_menu()

        elif choice == "2":
            class_management_menu()

        elif choice == "3":
            billing_payment_menu()

        elif choice == "4":
            trainer_management_menu()

        elif choice == "0":
            return

        else:
            print("Invalid option.")


if __name__ == "__main__":
    run_admin_cli()
