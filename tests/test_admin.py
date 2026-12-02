"""Member 3 service, CLI and PostgreSQL integrity tests."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app.admin import admin_cli as cli
from app.admin import admin_service as svc
from app.admin.admin_queries import get_class_enrollment_count
from app.database.admin_setup import seed_admin_demo
from app.database.triggers import install_triggers
from app.members.member_service import register_member
from app.models.admin import Room
from app.models.member_attendance import ClassAttendance, GroupClass
from app.models.trainer import PTSession, Trainer, TrainerAvailability


@pytest.fixture
def admin_session(m1_engine):
    """Use the existing isolated schema, with the real capacity trigger."""
    install_triggers(m1_engine)
    with Session(m1_engine, expire_on_commit=False, autoflush=False) as session:
        yield session
        session.rollback()


@pytest.fixture
def data(admin_session):
    s = admin_session
    start = datetime.now(UTC).replace(microsecond=0) + timedelta(days=2)
    members = [
        register_member(
            s,
            first_name="Test",
            last_name="Member",
            email=f"member{i}@example.com",
            date_of_birth="2000-01-01",
        )
        for i in range(3)
    ]
    trainers = []
    for i in range(2):
        trainer = Trainer(
            first_name="Test",
            last_name="Coach",
            email=f"coach{i}@example.com",
            specialization="Fitness",
        )
        s.add(trainer)
        s.flush()
        s.add(
            TrainerAvailability(
                trainer_id=trainer.trainer_id,
                start_time=start.replace(tzinfo=None),
                end_time=(start + timedelta(hours=8)).replace(tzinfo=None),
            )
        )
        trainers.append(trainer)
    rooms = [svc.create_room(s, "Studio A", 20), svc.create_room(s, "Studio B", 10)]
    s.flush()
    return members, trainers, rooms, start


def make_class(s, data, *, name="Yoga", trainer=0, room=0, capacity=2, offset=0):
    _, trainers, rooms, start = data
    start += timedelta(hours=offset)
    return svc.create_group_class(
        s,
        name,
        trainers[trainer].trainer_id,
        rooms[room].room_id,
        capacity,
        start,
        start + timedelta(hours=1),
    )


def make_pt(s, data, *, member=0, trainer=1, offset=0):
    members, trainers, _, start = data
    start = (start + timedelta(hours=offset)).replace(tzinfo=None)
    pt = PTSession(
        member_id=members[member].member_id,
        trainer_id=trainers[trainer].trainer_id,
        start_time=start,
        end_time=start + timedelta(hours=1),
        status="scheduled",
    )
    s.add(pt)
    s.flush()
    return pt


# Room Booking


def test_create_room_and_list(admin_session):
    s = admin_session
    room = svc.create_room(s, " Studio ", 20)
    assert room.name == "Studio"
    assert room.capacity == 20
    assert [r.room_id for r in svc.list_rooms(s)] == [room.room_id]
    s.commit()
    with Session(s.bind) as other:
        assert other.get(Room, room.room_id).capacity == 20


@pytest.mark.parametrize(
    "name,capacity", [("", 10), (" ", 10), ("X" * 101, 10), ("A", 0), ("A", -1)]
)
def test_invalid_room(admin_session, name, capacity):
    with pytest.raises(ValueError):
        svc.create_room(admin_session, name, capacity)


def test_duplicate_room(admin_session):
    svc.create_room(admin_session, "Studio", 10)
    with pytest.raises(ValueError, match="already exists"):
        svc.create_room(admin_session, "Studio", 20)


def test_room_assignment_and_schedule(admin_session, data):
    s = admin_session
    c = make_class(s, data)
    room = data[2][1]
    svc.assign_room_to_class(s, c.class_id, room.room_id)
    pt = make_pt(s, data, offset=2)
    svc.assign_room_to_pt_session(s, pt.session_id, room.room_id)
    assert c.room_id == pt.room_id == room.room_id
    schedule = svc.view_room_schedule(s, room.room_id)
    assert [(b["type"], b["id"]) for b in schedule] == [
        ("Group Class", c.class_id),
        ("PT Session", pt.session_id),
    ]
    svc.cancel_group_class(s, c.class_id)
    assert len(svc.view_room_schedule(s, room.room_id)) == 1


def test_room_conflicts_and_adjacent_booking(admin_session, data):
    s = admin_session
    c = make_class(s, data)
    pt = make_pt(s, data)
    with pytest.raises(ValueError, match="already booked"):
        svc.assign_room_to_pt_session(s, pt.session_id, c.room_id)
    svc.assign_room_to_pt_session(s, pt.session_id, data[2][1].room_id)
    with pytest.raises(ValueError, match="already booked"):
        svc.assign_room_to_class(s, c.class_id, pt.room_id)
    assert make_class(s, data, name="Adjacent", offset=1).class_id != c.class_id


def test_room_capacity_and_missing_room(admin_session, data):
    s = admin_session
    c = make_class(s, data, capacity=15)
    with pytest.raises(ValueError, match="Room capacity"):
        svc.assign_room_to_class(s, c.class_id, data[2][1].room_id)
    with pytest.raises(ValueError, match="does not exist"):
        svc.view_room_schedule(s, 999999)


# Class Management


def test_create_update_cancel_class(admin_session, data):
    s = admin_session
    c = make_class(s, data)
    assert c.status == "scheduled"
    assert c in svc.list_classes(s)
    assert len(svc.list_trainers(s)) == 2
    start = data[3] + timedelta(hours=2)
    svc.update_group_class(
        s,
        c.class_id,
        "Updated",
        data[1][0].trainer_id,
        data[2][1].room_id,
        5,
        start,
        start + timedelta(hours=1),
    )
    assert (c.name, c.capacity, c.start_time) == ("Updated", 5, start)
    registration = svc.register_for_class(s, data[0][0].member_id, c.class_id)
    svc.cancel_group_class(s, c.class_id)
    assert c.status == registration.status == "cancelled"
    with pytest.raises(ValueError, match="Only scheduled"):
        svc.cancel_group_class(s, c.class_id)


def test_class_trainer_conflict(admin_session, data):
    make_class(admin_session, data)
    with pytest.raises(ValueError, match="already assigned"):
        make_class(admin_session, data, name="Conflict", room=1)


def test_class_room_conflict(admin_session, data):
    make_class(admin_session, data)
    with pytest.raises(ValueError, match="already booked"):
        make_class(admin_session, data, name="Conflict", trainer=1)


def test_class_trainer_pt_conflict(admin_session, data):
    make_pt(admin_session, data, trainer=0)
    with pytest.raises(ValueError, match="PT session"):
        make_class(admin_session, data)


@pytest.mark.parametrize(
    "changes,match",
    [
        ({"offset": 9}, "not available"),
        ({"capacity": 21}, "Room capacity"),
        ({"capacity": 0}, "capacity"),
        ({"name": ""}, "name"),
    ],
)
def test_invalid_class(admin_session, data, changes, match):
    with pytest.raises(ValueError, match=match):
        make_class(admin_session, data, **changes)


def test_invalid_class_time(admin_session, data):
    start = data[3]
    with pytest.raises(ValueError, match="End time"):
        svc.create_group_class(
            admin_session,
            "Invalid",
            data[1][0].trainer_id,
            data[2][0].room_id,
            2,
            start,
            start,
        )


def test_cannot_reduce_capacity_below_enrollment(admin_session, data):
    s = admin_session
    c = make_class(s, data)
    for m in data[0][:2]:
        svc.register_for_class(s, m.member_id, c.class_id)
    with pytest.raises(ValueError, match="Cannot reduce capacity"):
        svc.update_group_class(
            s, c.class_id, c.name, c.trainer_id, c.room_id, 1, c.start_time, c.end_time
        )
    assert c.capacity == 2


def test_complete_class(admin_session, data):
    s = admin_session
    future = make_class(s, data)
    with pytest.raises(ValueError, match="before it ends"):
        svc.complete_group_class(s, future.class_id)
    now = datetime.now(UTC)
    past = GroupClass(
        name="Past",
        start_time=now - timedelta(hours=2),
        end_time=now - timedelta(hours=1),
        status="scheduled",
        capacity=2,
    )
    s.add(past)
    s.flush()
    assert svc.complete_group_class(s, past.class_id).status == "completed"


# Group Class Registration


def test_registration_lifecycle(admin_session, data):
    s = admin_session
    c = make_class(s, data, capacity=1)
    m = data[0][0]
    assert c in svc.list_available_classes(s)
    reg = svc.register_for_class(s, m.member_id, c.class_id)
    assert reg.status == "registered"
    assert c not in svc.list_available_classes(s)
    with pytest.raises(ValueError, match="already registered"):
        svc.register_for_class(s, m.member_id, c.class_id)
    with pytest.raises(ValueError, match="maximum capacity"):
        svc.register_for_class(s, data[0][1].member_id, c.class_id)
    svc.cancel_class_registration(s, m.member_id, c.class_id)
    assert reg.status == "cancelled"
    assert c in svc.list_available_classes(s)
    svc.register_for_class(s, m.member_id, c.class_id)
    assert reg.status == "registered"
    assert svc.view_member_registrations(s, m.member_id) == [reg]


def test_member_class_conflict(admin_session, data):
    s = admin_session
    a = make_class(s, data)
    b = make_class(s, data, name="Other", trainer=1, room=1)
    member_id = data[0][0].member_id
    svc.register_for_class(s, member_id, a.class_id)
    with pytest.raises(ValueError, match="already registered"):
        svc.register_for_class(s, member_id, b.class_id)


def test_member_pt_conflict(admin_session, data):
    s = admin_session
    c = make_class(s, data)
    make_pt(s, data)
    with pytest.raises(ValueError, match="PT session"):
        svc.register_for_class(s, data[0][0].member_id, c.class_id)


def test_registration_missing_and_cancelled(admin_session, data):
    s = admin_session
    c = make_class(s, data)
    member_id = data[0][0].member_id
    with pytest.raises(ValueError, match="Member .* does not exist"):
        svc.register_for_class(s, 999999, c.class_id)
    with pytest.raises(ValueError, match="Class .* does not exist"):
        svc.register_for_class(s, member_id, 999999)
    with pytest.raises(ValueError, match="not registered"):
        svc.cancel_class_registration(s, member_id, c.class_id)
    svc.cancel_group_class(s, c.class_id)
    with pytest.raises(ValueError, match="not open"):
        svc.register_for_class(s, member_id, c.class_id)


def test_registration_past_class(admin_session, data):
    s = admin_session
    now = datetime.now(UTC)
    c = GroupClass(
        name="Past",
        trainer_id=data[1][0].trainer_id,
        room_id=data[2][0].room_id,
        capacity=2,
        status="scheduled",
        start_time=now - timedelta(hours=2),
        end_time=now - timedelta(hours=1),
    )
    s.add(c)
    s.flush()
    with pytest.raises(ValueError, match="has started"):
        svc.register_for_class(s, data[0][0].member_id, c.class_id)


# Billing and Payment


def test_invoice_payment_lifecycle(admin_session, data):
    s = admin_session
    invoice = svc.create_invoice(s, data[0][0].member_id)
    i = invoice.invoice_id
    svc.add_invoice_item(s, i, "Membership", 1, "50.00")
    svc.add_invoice_item(s, i, "PT", 2, "25.00")
    assert svc.view_invoice(s, i)["total"] == Decimal("100.00")
    assert invoice.status == "unpaid"
    svc.record_payment(s, i, "40", "credit")
    assert invoice.status == "partial"
    failed = svc.record_payment(s, i, "20", "debit", successful=False)
    assert failed.status == "failed"
    assert svc.calculate_balance_due(s, i) == Decimal("60.00")
    assert invoice in svc.list_outstanding_invoices(s)
    with pytest.raises(ValueError, match="exceeds"):
        svc.record_payment(s, i, "70", "cash")
    svc.record_payment(s, i, "60", "cash")
    assert invoice.status == "paid"
    assert svc.calculate_balance_due(s, i) == 0
    assert invoice not in svc.list_outstanding_invoices(s)
    assert [p.status for p in svc.view_payment_history(s, i)] == [
        "completed",
        "failed",
        "completed",
    ]
    with pytest.raises(ValueError, match="fully paid"):
        svc.record_payment(s, i, "1", "cash")
    with pytest.raises(ValueError, match="fully paid"):
        svc.add_invoice_item(s, i, "Extra", 1, "10")


@pytest.mark.parametrize("amount", ["0", "-1", "NaN", "Infinity", "abc", "1.001"])
def test_invalid_money(amount):
    with pytest.raises(ValueError):
        svc.validate_money(amount)


@pytest.mark.parametrize(
    "description,quantity,price",
    [("", 1, "10"), ("Item", 0, "10"), ("Item", True, "10"), ("Item", 1, "-1")],
)
def test_invalid_invoice_item(admin_session, data, description, quantity, price):
    s = admin_session
    invoice = svc.create_invoice(s, data[0][0].member_id)
    with pytest.raises(ValueError):
        svc.add_invoice_item(s, invoice.invoice_id, description, quantity, price)
    assert svc.view_invoice(s, invoice.invoice_id)["items"] == []


def test_invalid_payment_and_invoice_lookup(admin_session, data):
    s = admin_session
    invoice = svc.create_invoice(s, data[0][0].member_id)
    i = invoice.invoice_id
    with pytest.raises(ValueError, match="without line items"):
        svc.record_payment(s, i, "1", "cash")
    svc.add_invoice_item(s, i, "Membership", 1, "10")
    with pytest.raises(ValueError, match="Payment method"):
        svc.record_payment(s, i, "1", "bitcoin")
    with pytest.raises(ValueError, match="does not exist"):
        svc.create_invoice(s, 999999)
    with pytest.raises(ValueError, match="does not exist"):
        svc.view_invoice(s, 999999)
    other = svc.create_invoice(s, data[0][1].member_id)
    assert svc.list_invoices(s, data[0][0].member_id) == [invoice]
    assert svc.list_invoices(s) == [invoice, other]


# Database integrity: bypass the service deliberately.


def test_trigger_rejects_overbooking(admin_session, data):
    s = admin_session
    c = make_class(s, data, capacity=1)
    svc.register_for_class(s, data[0][0].member_id, c.class_id)
    with (
        pytest.raises(DBAPIError, match="Class capacity exceeded"),
        s.begin_nested(),
    ):
        s.add(
            ClassAttendance(
                member_id=data[0][1].member_id,
                class_id=c.class_id,
                status="registered",
            )
        )
        s.flush()
    assert get_class_enrollment_count(s, c.class_id) == 1


def test_trigger_rejects_reactivation_when_full(admin_session, data):
    s = admin_session
    c = make_class(s, data, capacity=1)
    m = data[0][0]
    reg = svc.register_for_class(s, m.member_id, c.class_id)
    svc.cancel_class_registration(s, m.member_id, c.class_id)
    svc.register_for_class(s, data[0][1].member_id, c.class_id)
    with (
        pytest.raises(DBAPIError, match="Class capacity exceeded"),
        s.begin_nested(),
    ):
        reg.status = "registered"
        s.flush()
    assert reg.status == "cancelled"
    assert get_class_enrollment_count(s, c.class_id) == 1


def test_room_database_constraint(admin_session):
    s = admin_session
    with pytest.raises(IntegrityError), s.begin_nested():
        s.add(Room(name="Invalid", capacity=0))
        s.flush()


def test_demo_seed_is_repeatable(admin_session):
    first = seed_admin_demo(admin_session)
    second = seed_admin_demo(admin_session)
    assert first == second
    assert [
        svc.view_invoice(admin_session, first["invoice_ids"][key])["status"]
        for key in ("Unpaid", "Partial", "Paid")
    ] == ["unpaid", "partial", "paid"]


# CLI routing and input validation (no database required).


@pytest.mark.parametrize(
    "choice,menu",
    [
        ("1", "room_booking_menu"),
        ("2", "class_management_menu"),
        ("3", "billing_payment_menu"),
    ],
)
def test_admin_menu_routing(choice, menu):
    with (
        patch("builtins.input", side_effect=[choice, "0"]),
        patch.object(cli, menu) as submenu,
    ):
        cli.run_admin_cli()
    submenu.assert_called_once_with()


def test_admin_invalid_menu(capsys):
    with patch("builtins.input", side_effect=["99", "0"]):
        cli.run_admin_cli()
    assert "Invalid option." in capsys.readouterr().out


@pytest.mark.parametrize("value", ["0", "-1", "abc"])
def test_admin_invalid_integer(value):
    with patch("builtins.input", return_value=value), pytest.raises(ValueError):
        cli.read_integer("ID: ")
