"""Cross-module scheduling integration tests."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.admin.admin_service import (
    cancel_group_class,
    create_group_class,
    register_for_class,
)
from app.models.trainer import PTSession
from app.trainers.trainer_service import (
    book_pt_session,
    get_trainer_schedule,
    reschedule_pt_session,
)

# Re-export shared pytest fixtures for integration testing.
from tests.test_admin import admin_session as admin_session  # noqa: PLC0414
from tests.test_admin import data as data  # noqa: PLC0414


def test_pt_room_conflict(admin_session, data):
    """Different trainers and members cannot double-book a room."""
    members, trainers, rooms, start = data
    end = start + timedelta(hours=1)

    book_pt_session(
        admin_session,
        members[0].member_id,
        trainers[0].trainer_id,
        start,
        end,
        room_id=rooms[0].room_id,
    )

    with pytest.raises(ValueError, match="already booked"):
        book_pt_session(
            admin_session,
            members[1].member_id,
            trainers[1].trainer_id,
            start,
            end,
            room_id=rooms[0].room_id,
        )

    assert get_trainer_schedule(admin_session, trainers[1].trainer_id) == []


def test_pt_group_class_room_conflict(admin_session, data):
    """PT sessions cannot occupy a room reserved for a class."""
    members, trainers, rooms, start = data
    end = start + timedelta(hours=1)

    create_group_class(
        admin_session,
        "Yoga",
        trainers[0].trainer_id,
        rooms[0].room_id,
        5,
        start,
        end,
    )

    with pytest.raises(ValueError, match="already booked"):
        book_pt_session(
            admin_session,
            members[0].member_id,
            trainers[1].trainer_id,
            start,
            end,
            room_id=rooms[0].room_id,
        )


def test_pt_group_class_trainer_conflict(admin_session, data):
    """A trainer cannot teach a class and a PT session simultaneously."""
    members, trainers, rooms, start = data
    end = start + timedelta(hours=1)

    create_group_class(
        admin_session,
        "Yoga",
        trainers[0].trainer_id,
        rooms[0].room_id,
        5,
        start,
        end,
    )

    with pytest.raises(ValueError, match="trainer already has a group class"):
        book_pt_session(
            admin_session,
            members[0].member_id,
            trainers[0].trainer_id,
            start,
            end,
            room_id=rooms[1].room_id,
        )


def test_pt_group_class_member_conflict(admin_session, data):
    """A registered member cannot book PT during their class."""
    members, trainers, rooms, start = data
    end = start + timedelta(hours=1)

    group_class = create_group_class(
        admin_session,
        "Yoga",
        trainers[0].trainer_id,
        rooms[0].room_id,
        5,
        start,
        end,
    )

    register_for_class(
        admin_session,
        members[0].member_id,
        group_class.class_id,
    )

    with pytest.raises(ValueError, match="member already has a group class"):
        book_pt_session(
            admin_session,
            members[0].member_id,
            trainers[1].trainer_id,
            start,
            end,
            room_id=rooms[1].room_id,
        )


def test_reschedule_pt_into_occupied_room(admin_session, data):
    """Rescheduling must preserve room conflict protection."""
    members, trainers, rooms, start = data

    create_group_class(
        admin_session,
        "Yoga",
        trainers[0].trainer_id,
        rooms[0].room_id,
        5,
        start,
        start + timedelta(hours=1),
    )

    booking = book_pt_session(
        admin_session,
        members[0].member_id,
        trainers[1].trainer_id,
        start + timedelta(hours=2),
        start + timedelta(hours=3),
        room_id=rooms[0].room_id,
    )

    original_start = booking.start_time
    original_end = booking.end_time

    with pytest.raises(ValueError, match="already booked"):
        reschedule_pt_session(
            admin_session,
            booking.session_id,
            start,
            start + timedelta(hours=1),
        )

    assert booking.start_time == original_start
    assert booking.end_time == original_end
    assert booking.status == "scheduled"


def test_adjacent_pt_and_class_room_bookings(admin_session, data):
    """A PT session may begin exactly when a class ends."""
    members, trainers, rooms, start = data

    group_class = create_group_class(
        admin_session,
        "Yoga",
        trainers[0].trainer_id,
        rooms[0].room_id,
        5,
        start,
        start + timedelta(hours=1),
    )

    booking = book_pt_session(
        admin_session,
        members[0].member_id,
        trainers[1].trainer_id,
        start + timedelta(hours=1),
        start + timedelta(hours=2),
        room_id=rooms[0].room_id,
    )

    assert booking.room_id == group_class.room_id
    assert booking.status == "scheduled"


def test_cancelled_group_class_releases_room(admin_session, data):
    """Cancelling a class makes its room available for PT."""
    members, trainers, rooms, start = data
    end = start + timedelta(hours=1)

    group_class = create_group_class(
        admin_session,
        "Yoga",
        trainers[0].trainer_id,
        rooms[0].room_id,
        5,
        start,
        end,
    )

    cancel_group_class(
        admin_session,
        group_class.class_id,
    )

    booking = book_pt_session(
        admin_session,
        members[0].member_id,
        trainers[1].trainer_id,
        start,
        end,
        room_id=rooms[0].room_id,
    )

    assert group_class.status == "cancelled"
    assert booking.status == "scheduled"
    assert booking.room_id == group_class.room_id


def test_reschedule_pt_in_same_room(admin_session, data):
    """A booking must not conflict with itself when rescheduled."""
    members, trainers, rooms, start = data

    booking = book_pt_session(
        admin_session,
        members[0].member_id,
        trainers[0].trainer_id,
        start,
        start + timedelta(hours=1),
        room_id=rooms[0].room_id,
    )

    new_start = start + timedelta(minutes=30)
    new_end = start + timedelta(minutes=90)

    result = reschedule_pt_session(
        admin_session,
        booking.session_id,
        new_start,
        new_end,
    )

    assert result.session_id == booking.session_id
    assert result.room_id == rooms[0].room_id
    assert result.start_time == new_start.replace(tzinfo=None)
    assert result.end_time == new_end.replace(tzinfo=None)


def test_concurrent_pt_room_booking(admin_session, data):
    """Only one concurrent PT booking may reserve the same room."""
    members, trainers, rooms, start = data

    member_ids = [member.member_id for member in members]
    trainer_ids = [trainer.trainer_id for trainer in trainers]
    room_id = rooms[0].room_id
    end = start + timedelta(hours=1)

    engine = admin_session.get_bind()

    # Make fixture records visible to independent transactions.
    admin_session.commit()

    barrier = Barrier(2, timeout=10)

    def attempt_booking(index):
        with Session(
            engine,
            expire_on_commit=False,
            autoflush=False,
        ) as session:
            session.execute(text("SET LOCAL lock_timeout = '5s'"))

            barrier.wait()

            try:
                booking = book_pt_session(
                    session,
                    member_ids[index],
                    trainer_ids[index],
                    start,
                    end,
                    room_id=room_id,
                )

                session.commit()

                return ("booked", booking.session_id)

            except ValueError as exc:
                session.rollback()

                return ("rejected", str(exc))

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(attempt_booking, index) for index in range(2)]

        results = [future.result(timeout=15) for future in futures]

    statuses = sorted(result[0] for result in results)

    assert statuses == ["booked", "rejected"]

    rejection = next(result[1] for result in results if result[0] == "rejected")

    assert "already booked" in rejection

    with Session(engine) as session:
        bookings = session.scalars(
            select(PTSession).where(
                PTSession.room_id == room_id,
                PTSession.status == "scheduled",
            )
        ).all()

        assert len(bookings) == 1
