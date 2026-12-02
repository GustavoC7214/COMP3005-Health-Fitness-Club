"""Database queries for trainer schedules."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.member_attendance import GroupClass
from app.trainers.schedule import ScheduleEntry


def get_trainer_group_classes(
    session: Session,
    trainer_id: int,
) -> list[ScheduleEntry]:
    """Retrieve scheduled group classes assigned to a trainer."""
    classes = session.scalars(
        select(GroupClass)
        .where(
            GroupClass.trainer_id == trainer_id,
            GroupClass.status == "scheduled",
        )
        .order_by(
            GroupClass.start_time,
            GroupClass.class_id,
        )
    )

    return [
        ScheduleEntry(
            entry_type="group_class",
            entry_id=group_class.class_id,
            start_time=group_class.start_time,
            end_time=group_class.end_time,
            description=(
                f"{group_class.name}, Room {group_class.room_id}"
                if group_class.room_id is not None
                else f"{group_class.name}, No room assigned"
            ),
        )
        for group_class in classes
    ]
