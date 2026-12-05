"""Regression tests for consistent CLI formatting and validation."""

from datetime import UTC, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.admin import admin_cli
from app.members import member_cli, member_pt_cli
from app.trainers import trainer_cli
from app.trainers.schedule import format_schedule_time


@pytest.mark.parametrize(
    "reader",
    [
        admin_cli.read_integer,
        member_cli._id,
        member_pt_cli._read_id,
        trainer_cli.read_integer,
    ],
)
@pytest.mark.parametrize(
    "value",
    ["0", "-1", "2147483648", "abc", "1.5", ""],
)
def test_cli_rejects_invalid_integer(
    monkeypatch,
    reader,
    value,
):
    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": value,
    )

    with pytest.raises(ValueError):
        reader("Member ID: ")


@pytest.mark.parametrize(
    "reader",
    [
        admin_cli.read_integer,
        member_cli._id,
        member_pt_cli._read_id,
        trainer_cli.read_integer,
    ],
)
@pytest.mark.parametrize("value", ["1", "2147483647"])
def test_cli_accepts_valid_integer(
    monkeypatch,
    reader,
    value,
):
    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": value,
    )

    assert reader("Member ID: ") == int(value)


@pytest.mark.parametrize(
    "timestamp",
    [
        datetime(2026, 12, 5, 20, 0),
        datetime(2026, 12, 5, 20, 0, tzinfo=UTC),
        datetime(
            2026,
            12,
            5,
            15,
            0,
            tzinfo=timezone(timedelta(hours=-5)),
        ),
        datetime(
            2026,
            12,
            6,
            1,
            30,
            tzinfo=timezone(timedelta(hours=5, minutes=30)),
        ),
    ],
)
def test_schedule_timestamp_normalizes_to_utc(timestamp):
    assert format_schedule_time(timestamp) == "2026-12-05 20:00:00 UTC"


@pytest.fixture
def sample_class():
    """Represent a class returned in a non-UTC database timezone."""
    offset = timezone(timedelta(hours=-5))

    return SimpleNamespace(
        class_id=8,
        name="Audit Yoga",
        trainer_id=1,
        room_id=2,
        capacity=10,
        start_time=datetime(2026, 12, 5, 15, 0, tzinfo=offset),
        end_time=datetime(2026, 12, 5, 16, 0, tzinfo=offset),
        status="completed",
    )


def test_admin_detailed_class_display(
    monkeypatch,
    capsys,
    sample_class,
):
    monkeypatch.setattr(
        admin_cli,
        "list_classes",
        lambda session: [sample_class],
    )

    admin_cli.print_classes(object())

    output = capsys.readouterr().out

    assert "Class 8: Audit Yoga" in output
    assert "Trainer ID: 1" in output
    assert "Room ID: 2" in output
    assert "Capacity: 10" in output
    assert "Start: 2026-12-05 20:00:00 UTC" in output
    assert "End: 2026-12-05 21:00:00 UTC" in output
    assert "-05:00" not in output


def test_admin_compact_class_display(
    monkeypatch,
    capsys,
    sample_class,
):
    monkeypatch.setattr(
        admin_cli,
        "list_classes",
        lambda session: [sample_class],
    )

    admin_cli.print_classes(object(), compact=True)

    output = capsys.readouterr().out

    assert (
        "Class 8: Audit Yoga | 2026-12-05 20:00:00 UTC | Status: completed"
    ) in output

    assert "Trainer ID:" not in output
    assert "Room ID:" not in output
    assert "Capacity:" not in output
    assert len(output.strip().splitlines()) == 1


@pytest.mark.parametrize("compact", [True, False])
def test_empty_class_listing(
    monkeypatch,
    capsys,
    compact,
):
    monkeypatch.setattr(
        admin_cli,
        "list_classes",
        lambda session: [],
    )

    admin_cli.print_classes(object(), compact=compact)

    assert "No group classes found." in capsys.readouterr().out


def test_member_health_timestamp_display(capsys):
    metric = SimpleNamespace(
        metric_id=1,
        recorded_at=datetime(
            2026,
            12,
            5,
            15,
            0,
            tzinfo=timezone(timedelta(hours=-5)),
        ),
        weight_kg=75,
        height_cm=180,
        heart_rate_bpm=65,
    )

    member_cli._show_metrics(metric)

    output = capsys.readouterr().out

    assert "2026-12-05 20:00:00 UTC" in output
    assert "-05:00" not in output


def test_trainer_management_heading(
    monkeypatch,
    capsys,
):
    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": "0",
    )

    admin_cli.trainer_management_menu()

    output = capsys.readouterr().out

    assert "\n=== Trainer Management ===" in output
    assert "\\n=== Trainer Management ===" not in output
