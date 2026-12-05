"""CLI integration tests for member personal training scheduling."""

from contextlib import contextmanager
from datetime import timedelta
from unittest.mock import Mock

from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.database import connection
from app.members import member_cli as cli
from app.members.member_pt_service import book_member_pt_session
from app.models.trainer import PTSession
from tests.test_admin import admin_session as admin_session  # noqa: PLC0414
from tests.test_admin import data as data  # noqa: PLC0414


def feed(monkeypatch, answers):
    """Provide simulated terminal input."""
    responses = iter(answers)

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(responses),
    )


def configure_cli(monkeypatch, admin_session):
    """Expose committed fixture records to independent CLI transactions."""
    engine = admin_session.get_bind()
    admin_session.commit()

    monkeypatch.setattr(
        connection,
        "SessionLocal",
        sessionmaker(
            bind=engine,
            expire_on_commit=False,
            autoflush=False,
        ),
    )

    return engine


def format_input(value):
    """Format a timestamp for the UTC CLI prompt."""
    return value.strftime("%Y-%m-%d %H:%M")


def test_member_pt_menu_returns(monkeypatch, capsys, admin_session):
    configure_cli(monkeypatch, admin_session)

    feed(monkeypatch, ["6", "0", "0"])

    cli.run_member_cli()

    output = capsys.readouterr().out

    assert "6. Personal Training Scheduling" in output
    assert "All scheduling times are in UTC." in output


def test_member_pt_lists_trainers(
    monkeypatch,
    capsys,
    admin_session,
    data,
):
    _, trainers, _, _ = data

    expected_names = [
        f"{trainer.first_name} {trainer.last_name}" for trainer in trainers
    ]

    configure_cli(monkeypatch, admin_session)

    feed(monkeypatch, ["6", "1", "0"])

    cli.run_member_cli()

    output = capsys.readouterr().out

    for name in expected_names:
        assert name in output


def test_member_pt_lists_availability(
    monkeypatch,
    capsys,
    admin_session,
    data,
):
    _, trainers, _, _ = data

    trainer_id = trainers[0].trainer_id

    configure_cli(monkeypatch, admin_session)

    feed(
        monkeypatch,
        ["6", "2", str(trainer_id), "0"],
    )

    cli.run_member_cli()

    output = capsys.readouterr().out

    assert "Trainer availability intervals:" in output
    assert "Appointments remain subject to booking conflict checks." in output


def test_member_pt_complete_booking_lifecycle(
    monkeypatch,
    capsys,
    admin_session,
    data,
):
    members, trainers, rooms, start = data

    member_id = members[0].member_id
    trainer_id = trainers[0].trainer_id
    room_id = rooms[0].room_id

    # Round up to a whole minute without moving before availability.
    start = (start + timedelta(minutes=1)).replace(
        second=0,
        microsecond=0,
    )

    end = start + timedelta(hours=1)

    new_start = start + timedelta(hours=2)
    new_end = new_start + timedelta(hours=1)

    engine = configure_cli(monkeypatch, admin_session)

    feed(
        monkeypatch,
        [
            "6",
            "3",
            str(member_id),
            str(trainer_id),
            str(room_id),
            format_input(start),
            format_input(end),
            "6",
            "4",
            str(member_id),
            "6",
            "5",
            str(member_id),
            "1",
            format_input(new_start),
            format_input(new_end),
            "6",
            "6",
            str(member_id),
            "1",
            "6",
            "4",
            str(member_id),
            "0",
        ],
    )

    cli.run_member_cli()

    output = capsys.readouterr().out

    assert "PT session 1 booked successfully." in output
    assert "PT session 1 rescheduled successfully." in output
    assert "PT session 1 cancelled successfully." in output
    assert "Status: scheduled" in output
    assert "Status: cancelled" in output

    with Session(engine) as session:
        booking = session.get(PTSession, 1)

        assert booking is not None
        assert booking.member_id == member_id
        assert booking.trainer_id == trainer_id
        assert booking.room_id == room_id
        assert booking.start_time == new_start.replace(tzinfo=None)
        assert booking.end_time == new_end.replace(tzinfo=None)
        assert booking.status == "cancelled"


def test_member_pt_cli_rejects_another_members_appointment(
    monkeypatch,
    capsys,
    admin_session,
    data,
):
    members, trainers, rooms, start = data

    owner_id = members[0].member_id
    other_id = members[1].member_id

    owner_booking = book_member_pt_session(
        admin_session,
        owner_id,
        trainers[0].trainer_id,
        start,
        start + timedelta(hours=1),
        rooms[0].room_id,
    )

    other_booking = book_member_pt_session(
        admin_session,
        other_id,
        trainers[1].trainer_id,
        start,
        start + timedelta(hours=1),
        rooms[1].room_id,
    )

    owner_session_id = owner_booking.session_id
    other_session_id = other_booking.session_id

    original_start = owner_booking.start_time
    original_end = owner_booking.end_time

    engine = configure_cli(monkeypatch, admin_session)

    feed(
        monkeypatch,
        [
            "6",
            "5",
            str(other_id),
            str(owner_session_id),
            format_input(start + timedelta(hours=2)),
            format_input(start + timedelta(hours=3)),
            "6",
            "6",
            str(other_id),
            str(owner_session_id),
            "0",
        ],
    )

    cli.run_member_cli()

    output = capsys.readouterr().out

    assert output.count("does not belong to member") == 2
    assert "rescheduled successfully" not in output
    assert "cancelled successfully" not in output

    with Session(engine) as session:
        owner_booking = session.get(PTSession, owner_session_id)
        other_booking = session.get(PTSession, other_session_id)

        assert owner_booking.start_time == original_start
        assert owner_booking.end_time == original_end
        assert owner_booking.status == "scheduled"
        assert other_booking.status == "scheduled"


def test_member_pt_cli_handles_invalid_action(
    monkeypatch,
    capsys,
    admin_session,
):
    configure_cli(monkeypatch, admin_session)

    feed(monkeypatch, ["6", "invalid", "0"])

    cli.run_member_cli()

    output = capsys.readouterr().out

    assert "Select a listed personal training action." in output


def test_member_pt_cli_handles_invalid_member_id(
    monkeypatch,
    capsys,
    admin_session,
):
    configure_cli(monkeypatch, admin_session)

    feed(monkeypatch, ["6", "4", "invalid", "0"])

    cli.run_member_cli()

    output = capsys.readouterr().out

    assert "Member ID must be a positive 32-bit integer." in output


def test_member_pt_cli_does_not_report_success_before_commit(
    monkeypatch,
    capsys,
):
    @contextmanager
    def failing_commit():
        yield Mock()

        raise OperationalError(
            "COMMIT",
            {},
            Exception("connection lost"),
        )

    monkeypatch.setattr(
        cli,
        "get_db_session",
        failing_commit,
    )

    monkeypatch.setattr(
        cli,
        "run_member_pt_menu",
        lambda session: "PT session 1 booked successfully.",
    )

    feed(monkeypatch, ["6", "0"])

    cli.run_member_cli()

    output = capsys.readouterr().out

    assert "Database operation failed" in output
    assert "PT session 1 booked successfully." not in output
