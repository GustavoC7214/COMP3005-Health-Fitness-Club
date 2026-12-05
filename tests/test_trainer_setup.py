"""Integration tests for the trainer demonstration dataset."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select

from app.database.base import Base
from app.database.trainer_setup import seed_trainer_demo
from app.models.trainer import PTSession, TrainerAvailability
from app.trainers.trainer_service import (
    book_pt_session,
    cancel_pt_session,
    get_trainer_assigned_members,
    get_trainer_schedule,
    reschedule_pt_session,
)
from tests.test_admin import admin_session as admin_session  # noqa: PLC0414


def table_counts(session):
    """Return persisted row counts for every ORM table."""
    return {
        table.name: session.scalar(select(func.count()).select_from(table))
        for table in Base.metadata.sorted_tables
    }


def test_seed_populates_every_table(admin_session):
    seed_trainer_demo(admin_session)

    counts = table_counts(admin_session)

    assert len(counts) == 12
    assert all(count > 0 for count in counts.values())
    assert counts["pt_sessions"] == 3
    assert counts["trainer_availability"] == 5


def test_seed_is_repeatable(admin_session):
    first = seed_trainer_demo(admin_session)
    counts_before = table_counts(admin_session)

    second = seed_trainer_demo(admin_session)

    assert first == second
    assert table_counts(admin_session) == counts_before


def test_seed_session_statuses(admin_session):
    demo = seed_trainer_demo(admin_session)
    ids = demo["pt_session_ids"]

    expected = {
        "Scheduled example": "scheduled",
        "Cancelled example": "cancelled",
        "Completed example": "completed",
    }

    for label, status in expected.items():
        booking = admin_session.get(PTSession, ids[label])

        assert booking.status == status
        assert booking.room_id == demo["room_ids"][2]
        assert booking.end_time > booking.start_time


def test_seed_session_dates(admin_session):
    demo = seed_trainer_demo(admin_session)
    ids = demo["pt_session_ids"]

    now = datetime.now(UTC).replace(tzinfo=None)

    scheduled = admin_session.get(
        PTSession,
        ids["Scheduled example"],
    )

    completed = admin_session.get(
        PTSession,
        ids["Completed example"],
    )

    assert scheduled.start_time > now
    assert completed.end_time < now


def test_seed_sessions_have_trainer_availability(admin_session):
    demo = seed_trainer_demo(admin_session)

    for session_id in demo["pt_session_ids"].values():
        booking = admin_session.get(PTSession, session_id)

        availability = admin_session.scalar(
            select(TrainerAvailability).where(
                TrainerAvailability.trainer_id == booking.trainer_id,
                TrainerAvailability.start_time <= booking.start_time,
                TrainerAvailability.end_time >= booking.end_time,
            )
        )

        assert availability is not None


def test_seed_trainer_schedule(admin_session):
    demo = seed_trainer_demo(admin_session)

    schedule = get_trainer_schedule(
        admin_session,
        demo["trainer_ids"][0],
    )

    assert len(schedule) == 1
    assert schedule[0].session_id == demo["pt_session_ids"]["Scheduled example"]


def test_seed_assigned_member_has_health_information(admin_session):
    demo = seed_trainer_demo(admin_session)

    members = get_trainer_assigned_members(
        admin_session,
        demo["trainer_ids"][0],
        search_name="DEMO MEMBER",
    )

    assert len(members) == 1

    member = members[0]

    assert member["member_id"] == demo["member_ids"][0]
    assert member["latest_health_metric"] is not None
    assert len(member["active_goals"]) == 1


def test_seed_booking_conflict(admin_session):
    demo = seed_trainer_demo(admin_session)

    booking = admin_session.get(
        PTSession,
        demo["pt_session_ids"]["Scheduled example"],
    )

    with pytest.raises(ValueError, match="already has a booking"):
        book_pt_session(
            admin_session,
            member_id=demo["member_ids"][1],
            trainer_id=booking.trainer_id,
            room_id=booking.room_id,
            start_time=booking.start_time,
            end_time=booking.end_time,
        )


def test_seed_preserves_rescheduled_appointment(admin_session):
    demo = seed_trainer_demo(admin_session)

    booking = admin_session.get(
        PTSession,
        demo["pt_session_ids"]["Scheduled example"],
    )

    new_start = booking.start_time + timedelta(hours=3)
    new_end = new_start + timedelta(hours=1)

    reschedule_pt_session(
        admin_session,
        booking.session_id,
        new_start,
        new_end,
    )

    assert seed_trainer_demo(admin_session) == demo
    assert booking.start_time == new_start
    assert booking.end_time == new_end


def test_seed_preserves_cancelled_appointment(admin_session):
    demo = seed_trainer_demo(admin_session)

    booking = cancel_pt_session(
        admin_session,
        demo["pt_session_ids"]["Scheduled example"],
    )

    counts_before = table_counts(admin_session)

    assert seed_trainer_demo(admin_session) == demo
    assert booking.status == "cancelled"
    assert table_counts(admin_session) == counts_before
