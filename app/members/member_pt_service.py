"""Member-facing personal training scheduling operations."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.members.member_service import get_member
from app.models.trainer import PTSession, Trainer, TrainerAvailability
from app.trainers.trainer_service import (
    book_pt_session,
    cancel_pt_session,
    current_utc_time,
    reschedule_pt_session,
)
from app.utils.validators import positive_id


def list_trainers(session: Session) -> list[Trainer]:
    """Return trainers ordered by name."""
    return list(
        session.scalars(
            select(Trainer).order_by(
                Trainer.last_name,
                Trainer.first_name,
                Trainer.trainer_id,
            )
        )
    )


def list_future_availability(
    session: Session,
    trainer_id: int,
) -> list[TrainerAvailability]:
    """Return availability intervals that have not ended."""
    positive_id(trainer_id, "Trainer ID")

    if session.get(Trainer, trainer_id) is None:
        raise ValueError(f"Trainer {trainer_id} does not exist.")

    return list(
        session.scalars(
            select(TrainerAvailability)
            .where(
                TrainerAvailability.trainer_id == trainer_id,
                TrainerAvailability.end_time > current_utc_time(),
            )
            .order_by(
                TrainerAvailability.start_time,
                TrainerAvailability.availability_id,
            )
        )
    )


def book_member_pt_session(
    session: Session,
    member_id: int,
    trainer_id: int,
    start_time: datetime,
    end_time: datetime,
    room_id: int,
) -> PTSession:
    """Book a PT appointment using the shared scheduling service."""
    get_member(session, member_id)
    positive_id(trainer_id, "Trainer ID")
    positive_id(room_id, "Room ID")

    return book_pt_session(
        session,
        member_id,
        trainer_id,
        start_time,
        end_time,
        room_id=room_id,
    )


def list_member_pt_sessions(
    session: Session,
    member_id: int,
) -> list[PTSession]:
    """Return only the selected member's PT appointments."""
    get_member(session, member_id)

    return list(
        session.scalars(
            select(PTSession)
            .where(PTSession.member_id == member_id)
            .order_by(
                PTSession.start_time,
                PTSession.session_id,
            )
        )
    )


def _get_owned_pt_session(
    session: Session,
    member_id: int,
    session_id: int,
) -> PTSession:
    """Lock and retrieve an appointment belonging to the selected member."""
    get_member(session, member_id)
    positive_id(session_id, "PT session ID")

    booking = session.scalar(
        select(PTSession)
        .where(
            PTSession.session_id == session_id,
            PTSession.member_id == member_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if booking is None:
        raise ValueError(
            f"PT session {session_id} does not belong to member {member_id}."
        )

    return booking


def reschedule_member_pt_session(
    session: Session,
    member_id: int,
    session_id: int,
    new_start_time: datetime,
    new_end_time: datetime,
) -> PTSession:
    """Reschedule an appointment after checking member ownership."""
    _get_owned_pt_session(session, member_id, session_id)

    return reschedule_pt_session(
        session,
        session_id,
        new_start_time,
        new_end_time,
    )


def cancel_member_pt_session(
    session: Session,
    member_id: int,
    session_id: int,
) -> PTSession:
    """Cancel an appointment after checking member ownership."""
    _get_owned_pt_session(session, member_id, session_id)

    return cancel_pt_session(session, session_id)
