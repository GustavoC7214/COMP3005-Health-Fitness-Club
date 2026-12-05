"""Optional ORM demonstration data for trainer scheduling."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.admin_setup import (
    ensure_trainer_availability,
    seed_admin_demo,
)
from app.models.trainer import PTSession
from app.trainers.trainer_service import (
    book_pt_session,
    cancel_pt_session,
)


def find_demo_session(
    session: Session,
    member_id: int,
    trainer_id: int,
    room_id: int,
) -> PTSession | None:
    """Find an existing appointment for a reserved demo combination."""
    return session.scalar(
        select(PTSession)
        .where(
            PTSession.member_id == member_id,
            PTSession.trainer_id == trainer_id,
            PTSession.room_id == room_id,
        )
        .order_by(PTSession.session_id)
        .limit(1)
    )


def seed_trainer_demo(session: Session) -> dict:
    """Populate trainer appointments using existing demo entities."""
    demo = seed_admin_demo(session)

    member1_id, member2_id, member3_id = demo["member_ids"]
    trainer1_id, trainer2_id = demo["trainer_ids"]
    pt_room_id = demo["room_ids"][2]

    now = datetime.now(UTC).replace(
        minute=0,
        second=0,
        microsecond=0,
    )

    future_start = now + timedelta(days=1)
    future_end = future_start + timedelta(hours=1)

    cancelled_start = future_start + timedelta(hours=2)
    cancelled_end = cancelled_start + timedelta(hours=1)

    past_start = now - timedelta(days=1)
    past_end = past_start + timedelta(hours=1)

    scheduled = find_demo_session(
        session,
        member1_id,
        trainer1_id,
        pt_room_id,
    )

    cancelled = find_demo_session(
        session,
        member2_id,
        trainer1_id,
        pt_room_id,
    )

    if scheduled is None or cancelled is None:
        ensure_trainer_availability(
            session,
            trainer1_id,
            future_start,
            future_start + timedelta(hours=6),
        )

    if scheduled is None:
        scheduled = book_pt_session(
            session,
            member_id=member1_id,
            trainer_id=trainer1_id,
            room_id=pt_room_id,
            start_time=future_start,
            end_time=future_end,
        )

    if cancelled is None:
        cancelled = book_pt_session(
            session,
            member_id=member2_id,
            trainer_id=trainer1_id,
            room_id=pt_room_id,
            start_time=cancelled_start,
            end_time=cancelled_end,
        )

        cancel_pt_session(session, cancelled.session_id)

    completed = find_demo_session(
        session,
        member3_id,
        trainer2_id,
        pt_room_id,
    )

    if completed is None:
        ensure_trainer_availability(
            session,
            trainer2_id,
            past_start,
            past_end,
        )

        # Historical fixture only. The normal booking service
        # correctly rejects new appointments in the past.
        completed = PTSession(
            member_id=member3_id,
            trainer_id=trainer2_id,
            room_id=pt_room_id,
            start_time=past_start.replace(tzinfo=None),
            end_time=past_end.replace(tzinfo=None),
            status="completed",
        )

        session.add(completed)
        session.flush()

    return {
        **demo,
        "pt_session_ids": {
            "Scheduled example": scheduled.session_id,
            "Cancelled example": cancelled.session_id,
            "Completed example": completed.session_id,
        },
    }
