"""CLI regression tests for trainer management and attendance."""

from contextlib import contextmanager
from types import SimpleNamespace

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.admin import admin_cli as cli
from app.models.member_attendance import ClassAttendance
from app.models.trainer import Trainer
from tests.test_admin import admin_session as admin_session  # noqa: PLC0414
from tests.test_admin import data as data  # noqa: PLC0414
from tests.test_admin_personnel import make_completed_class


def feed(monkeypatch, answers):
    """Supply scripted CLI input."""
    responses = iter(answers)

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(responses),
    )


def connect_cli(monkeypatch, engine):
    """Connect the CLI to the isolated PostgreSQL test schema."""

    @contextmanager
    def test_session():
        with Session(
            engine,
            expire_on_commit=False,
            autoflush=False,
        ) as session:
            try:
                yield session
                session.commit()
            except Exception:
                session.rollback()
                raise

    monkeypatch.setattr(
        cli,
        "get_db_session",
        test_session,
    )


def test_admin_menu_exposes_trainer_management(capsys):
    cli.show_menu()

    output = capsys.readouterr().out

    assert "4. Trainer Management" in output


def test_create_and_list_trainer(
    admin_session,
    monkeypatch,
    capsys,
):
    engine = admin_session.get_bind()

    connect_cli(monkeypatch, engine)

    feed(
        monkeypatch,
        [
            "4",
            "1",
            "Taylor",
            "Coach",
            "taylor@example.com",
            "Strength Training",
            "2",
            "0",
            "0",
        ],
    )

    cli.run_admin_cli()

    output = capsys.readouterr().out

    assert "created successfully" in output
    assert "Taylor Coach" in output
    assert "Strength Training" in output

    with Session(engine) as other:
        trainer = other.scalar(
            select(Trainer).where(Trainer.email == "taylor@example.com")
        )

        assert trainer is not None
        assert trainer.first_name == "Taylor"
        assert trainer.specialization == "Strength Training"


def test_invalid_trainer_email(
    admin_session,
    monkeypatch,
    capsys,
):
    engine = admin_session.get_bind()

    connect_cli(monkeypatch, engine)

    feed(
        monkeypatch,
        [
            "4",
            "1",
            "Taylor",
            "Coach",
            "invalid-email",
            "Fitness",
            "0",
            "0",
        ],
    )

    cli.run_admin_cli()

    output = capsys.readouterr().out

    assert "valid email address" in output
    assert "created successfully" not in output

    with Session(engine) as other:
        assert list(other.scalars(select(Trainer))) == []


def test_duplicate_trainer_email(
    admin_session,
    monkeypatch,
    capsys,
):
    engine = admin_session.get_bind()

    connect_cli(monkeypatch, engine)

    feed(
        monkeypatch,
        [
            "4",
            "1",
            "Taylor",
            "Coach",
            "taylor@example.com",
            "Fitness",
            "1",
            "Another",
            "Coach",
            "TAYLOR@example.com",
            "Yoga",
            "0",
            "0",
        ],
    )

    cli.run_admin_cli()

    output = capsys.readouterr().out

    assert "already exists" in output
    assert output.count("created successfully") == 1

    with Session(engine) as other:
        assert len(list(other.scalars(select(Trainer)))) == 1


def test_view_roster_and_record_attendance(
    admin_session,
    data,
    monkeypatch,
    capsys,
):
    members = data[0]

    group_class = make_completed_class(
        admin_session,
        members[:2],
    )

    class_id = group_class.class_id
    first_member_id = members[0].member_id
    second_member_id = members[1].member_id

    engine = admin_session.get_bind()
    admin_session.commit()

    connect_cli(monkeypatch, engine)

    feed(
        monkeypatch,
        [
            "2",
            "6",
            str(class_id),
            "7",
            str(class_id),
            str(first_member_id),
            "attended",
            "7",
            str(class_id),
            str(second_member_id),
            "absent",
            "6",
            str(class_id),
            "0",
            "0",
        ],
    )

    cli.run_admin_cli()

    output = capsys.readouterr().out

    assert f"Class {class_id} Roster" in output

    assert (f"Attendance recorded for member {first_member_id}: attended.") in output

    assert (f"Attendance recorded for member {second_member_id}: absent.") in output

    with Session(engine) as other:
        attended = other.get(
            ClassAttendance,
            (first_member_id, class_id),
        )

        absent = other.get(
            ClassAttendance,
            (second_member_id, class_id),
        )

        assert attended.status == "attended"
        assert absent.status == "absent"


def test_reject_unregistered_attendance(
    admin_session,
    data,
    monkeypatch,
    capsys,
):
    members = data[0]

    group_class = make_completed_class(
        admin_session,
        members[:1],
    )

    class_id = group_class.class_id
    member_id = members[1].member_id

    engine = admin_session.get_bind()
    admin_session.commit()

    connect_cli(monkeypatch, engine)

    feed(
        monkeypatch,
        [
            "2",
            "7",
            str(class_id),
            str(member_id),
            "attended",
            "0",
            "0",
        ],
    )

    cli.run_admin_cli()

    output = capsys.readouterr().out

    assert "not registered" in output
    assert "Attendance recorded for member" not in output

    with Session(engine) as other:
        assert (
            other.get(
                ClassAttendance,
                (member_id, class_id),
            )
            is None
        )


def test_trainer_commit_failure(
    monkeypatch,
    capsys,
):
    @contextmanager
    def failing_session():
        yield object()
        raise SQLAlchemyError("Simulated commit failure")

    monkeypatch.setattr(
        cli,
        "get_db_session",
        failing_session,
    )

    monkeypatch.setattr(
        cli,
        "create_trainer",
        lambda *args, **kwargs: SimpleNamespace(
            trainer_id=12,
        ),
    )

    feed(
        monkeypatch,
        [
            "1",
            "Taylor",
            "Coach",
            "taylor@example.com",
            "Fitness",
            "0",
        ],
    )

    cli.trainer_management_menu()

    output = capsys.readouterr().out

    assert "Simulated commit failure" in output
    assert "Trainer 12 created successfully" not in output


def test_attendance_commit_failure(
    monkeypatch,
    capsys,
):
    @contextmanager
    def failing_session():
        yield object()
        raise SQLAlchemyError("Simulated commit failure")

    monkeypatch.setattr(
        cli,
        "get_db_session",
        failing_session,
    )

    monkeypatch.setattr(
        cli,
        "print_classes",
        lambda session, **kwargs: None,
    )

    monkeypatch.setattr(
        cli,
        "print_class_roster",
        lambda session, class_id: None,
    )

    monkeypatch.setattr(
        cli,
        "record_class_attendance",
        lambda *args, **kwargs: SimpleNamespace(
            member_id=1,
            status="attended",
        ),
    )

    feed(
        monkeypatch,
        [
            "7",
            "1",
            "1",
            "attended",
            "0",
        ],
    )

    cli.class_management_menu()

    output = capsys.readouterr().out

    assert "Simulated commit failure" in output
    assert "Attendance recorded for member" not in output
