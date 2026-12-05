"""PostgreSQL integration tests for member personal training operations."""

from datetime import timedelta

import pytest

from app.members.member_pt_service import (
    book_member_pt_session,
    cancel_member_pt_session,
    list_future_availability,
    list_member_pt_sessions,
    list_trainers,
    reschedule_member_pt_session,
)
from app.models.trainer import PTSession
from app.trainers.trainer_service import (
    add_trainer_availability,
    current_utc_time,
)
from tests.test_admin import admin_session as admin_session  # noqa: PLC0414
from tests.test_admin import data as data  # noqa: PLC0414


def make_booking(session, data):
    """Create a valid PT booking for the first fixture member."""
    members, trainers, rooms, start = data

    return book_member_pt_session(
        session,
        members[0].member_id,
        trainers[0].trainer_id,
        start,
        start + timedelta(hours=1),
        rooms[0].room_id,
    )


def test_list_trainers(admin_session, data):
    _, trainers, _, _ = data

    results = list_trainers(admin_session)

    assert {trainer.trainer_id for trainer in results} == {
        trainer.trainer_id for trainer in trainers
    }

    names = [(trainer.last_name, trainer.first_name) for trainer in results]

    assert names == sorted(names)


def test_future_availability_excludes_expired_slots(
    admin_session,
    data,
):
    _, trainers, _, _ = data

    trainer_id = trainers[0].trainer_id
    now = current_utc_time()

    expired = add_trainer_availability(
        admin_session,
        trainer_id,
        now - timedelta(days=2),
        now - timedelta(days=1),
    )

    results = list_future_availability(
        admin_session,
        trainer_id,
    )

    assert results
    assert expired.availability_id not in {slot.availability_id for slot in results}
    assert all(slot.end_time > now for slot in results)


def test_availability_rejects_unknown_trainer(admin_session):
    with pytest.raises(ValueError, match="does not exist"):
        list_future_availability(admin_session, 999999)


def test_member_can_book_pt_session(admin_session, data):
    members, trainers, rooms, start = data

    booking = make_booking(admin_session, data)

    assert booking.member_id == members[0].member_id
    assert booking.trainer_id == trainers[0].trainer_id
    assert booking.room_id == rooms[0].room_id
    assert booking.start_time == start.replace(tzinfo=None)
    assert booking.status == "scheduled"


def test_member_schedule_is_isolated(admin_session, data):
    members, _, _, _ = data

    booking = make_booking(admin_session, data)

    own = list_member_pt_sessions(
        admin_session,
        members[0].member_id,
    )

    other = list_member_pt_sessions(
        admin_session,
        members[1].member_id,
    )

    assert [item.session_id for item in own] == [booking.session_id]

    assert other == []


def test_member_can_reschedule_own_session(admin_session, data):
    members, _, _, start = data

    booking = make_booking(admin_session, data)

    new_start = start + timedelta(hours=2)
    new_end = start + timedelta(hours=3)

    result = reschedule_member_pt_session(
        admin_session,
        members[0].member_id,
        booking.session_id,
        new_start,
        new_end,
    )

    assert result.session_id == booking.session_id
    assert result.start_time == new_start.replace(tzinfo=None)
    assert result.end_time == new_end.replace(tzinfo=None)


def test_member_cannot_reschedule_another_members_session(
    admin_session,
    data,
):
    members, _, _, start = data

    booking = make_booking(admin_session, data)
    original_start = booking.start_time
    original_end = booking.end_time

    with pytest.raises(ValueError, match="does not belong"):
        reschedule_member_pt_session(
            admin_session,
            members[1].member_id,
            booking.session_id,
            start + timedelta(hours=2),
            start + timedelta(hours=3),
        )

    admin_session.refresh(booking)

    assert booking.start_time == original_start
    assert booking.end_time == original_end
    assert booking.status == "scheduled"


def test_member_can_cancel_own_session(admin_session, data):
    members, _, _, _ = data

    booking = make_booking(admin_session, data)

    result = cancel_member_pt_session(
        admin_session,
        members[0].member_id,
        booking.session_id,
    )

    assert result.status == "cancelled"

    history = list_member_pt_sessions(
        admin_session,
        members[0].member_id,
    )

    assert len(history) == 1
    assert history[0].status == "cancelled"


def test_member_cannot_cancel_another_members_session(
    admin_session,
    data,
):
    members, _, _, _ = data

    booking = make_booking(admin_session, data)

    with pytest.raises(ValueError, match="does not belong"):
        cancel_member_pt_session(
            admin_session,
            members[1].member_id,
            booking.session_id,
        )

    admin_session.refresh(booking)

    assert booking.status == "scheduled"


def test_member_booking_reuses_conflict_validation(
    admin_session,
    data,
):
    members, trainers, rooms, start = data

    make_booking(admin_session, data)

    with pytest.raises(ValueError, match="already has a booking"):
        book_member_pt_session(
            admin_session,
            members[0].member_id,
            trainers[1].trainer_id,
            start,
            start + timedelta(hours=1),
            rooms[1].room_id,
        )


def test_member_cannot_cancel_nonexistent_session(
    admin_session,
    data,
):
    members, _, _, _ = data

    with pytest.raises(ValueError, match="does not belong"):
        cancel_member_pt_session(
            admin_session,
            members[0].member_id,
            999999,
        )


def test_member_booking_rejects_unknown_member(
    admin_session,
    data,
):
    _, trainers, rooms, start = data

    with pytest.raises(ValueError, match="does not exist"):
        book_member_pt_session(
            admin_session,
            999999,
            trainers[0].trainer_id,
            start,
            start + timedelta(hours=1),
            rooms[0].room_id,
        )


def test_member_booking_persists(admin_session, data):
    booking = make_booking(admin_session, data)
    session_id = booking.session_id

    admin_session.commit()
    admin_session.expire_all()

    persisted = admin_session.get(PTSession, session_id)

    assert persisted is not None
    assert persisted.status == "scheduled"
