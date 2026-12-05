"""Administrative trainer and attendance integration tests."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.admin import admin_service as svc
from app.admin.personnel_service import (
    create_trainer,
    get_class_roster,
    record_class_attendance,
)
from app.members.member_service import get_member_dashboard
from app.models.member_attendance import ClassAttendance, GroupClass
from app.models.trainer import Trainer
from tests.test_admin import admin_session as admin_session  # noqa: PLC0414
from tests.test_admin import data as data  # noqa: PLC0414


def make_completed_class(session, members):
    """Create historical registrations and complete their class."""
    now = datetime.now(UTC)

    group_class = GroupClass(
        name="Attendance Test",
        start_time=now - timedelta(hours=2),
        end_time=now - timedelta(hours=1),
        status="scheduled",
        capacity=10,
    )

    session.add(group_class)
    session.flush()

    for member in members:
        session.add(
            ClassAttendance(
                member_id=member.member_id,
                class_id=group_class.class_id,
                status="registered",
            )
        )

    session.flush()

    return svc.complete_group_class(
        session,
        group_class.class_id,
    )


def test_create_trainer_and_persist(admin_session):
    trainer = create_trainer(
        admin_session,
        " Taylor ",
        " Coach ",
        "TAYLOR@example.com",
        " Strength Training ",
    )

    assert trainer.first_name == "Taylor"
    assert trainer.last_name == "Coach"
    assert trainer.email == "taylor@example.com"
    assert trainer.specialization == "Strength Training"

    trainer_id = trainer.trainer_id

    admin_session.commit()

    with Session(admin_session.get_bind()) as other:
        persisted = other.get(Trainer, trainer_id)

        assert persisted is not None
        assert persisted.email == "taylor@example.com"


@pytest.mark.parametrize(
    "changes",
    [
        {"first_name": ""},
        {"first_name": "x" * 101},
        {"last_name": " "},
        {"last_name": "x" * 101},
        {"email": "invalid-email"},
        {"specialization": ""},
        {"specialization": "x" * 256},
    ],
)
def test_invalid_trainer(admin_session, changes):
    values = {
        "first_name": "Taylor",
        "last_name": "Coach",
        "email": "taylor@example.com",
        "specialization": "Fitness",
    }

    values.update(changes)

    with pytest.raises(ValueError):
        create_trainer(admin_session, **values)

    assert svc.list_trainers(admin_session) == []


def test_duplicate_trainer_email(admin_session):
    create_trainer(
        admin_session,
        "Taylor",
        "Coach",
        "taylor@example.com",
        "Fitness",
    )

    with pytest.raises(ValueError, match="already exists"):
        create_trainer(
            admin_session,
            "Another",
            "Coach",
            "TAYLOR@example.com",
            "Yoga",
        )

    assert len(svc.list_trainers(admin_session)) == 1


def test_class_roster(admin_session, data):
    members = data[0]

    group_class = make_completed_class(
        admin_session,
        members[:2],
    )

    roster = get_class_roster(
        admin_session,
        group_class.class_id,
    )

    assert len(roster) == 2

    assert {entry["member_id"] for entry in roster} == {
        member.member_id for member in members[:2]
    }

    assert all(entry["status"] == "registered" for entry in roster)


def test_record_attended_and_absent(admin_session, data):
    members = data[0]

    group_class = make_completed_class(
        admin_session,
        members[:2],
    )

    attended = record_class_attendance(
        admin_session,
        members[0].member_id,
        group_class.class_id,
        "attended",
    )

    absent = record_class_attendance(
        admin_session,
        members[1].member_id,
        group_class.class_id,
        "absent",
    )

    assert attended.status == "attended"
    assert absent.status == "absent"

    roster = get_class_roster(
        admin_session,
        group_class.class_id,
    )

    assert {entry["status"] for entry in roster} == {
        "attended",
        "absent",
    }


def test_attendance_dashboard_integration(admin_session, data):
    members = data[0]
    member_id = members[0].member_id

    group_class = make_completed_class(
        admin_session,
        members[:1],
    )

    assert (
        get_member_dashboard(
            admin_session,
            member_id,
        ).past_class_count
        == 0
    )

    record_class_attendance(
        admin_session,
        member_id,
        group_class.class_id,
        "attended",
    )

    admin_session.commit()

    with Session(admin_session.get_bind()) as other:
        assert (
            get_member_dashboard(
                other,
                member_id,
            ).past_class_count
            == 1
        )

        assert (
            get_member_dashboard(
                other,
                members[1].member_id,
            ).past_class_count
            == 0
        )


def test_attendance_correction_and_idempotency(admin_session, data):
    members = data[0]
    member_id = members[0].member_id

    group_class = make_completed_class(
        admin_session,
        members[:1],
    )

    class_id = group_class.class_id

    attendance = record_class_attendance(
        admin_session,
        member_id,
        class_id,
        "attended",
    )

    recorded_at = attendance.recorded_at

    repeated = record_class_attendance(
        admin_session,
        member_id,
        class_id,
        "attended",
    )

    assert repeated.recorded_at == recorded_at

    corrected = record_class_attendance(
        admin_session,
        member_id,
        class_id,
        "absent",
    )

    assert corrected.status == "absent"
    assert len(get_class_roster(admin_session, class_id)) == 1

    assert (
        get_member_dashboard(
            admin_session,
            member_id,
        ).past_class_count
        == 0
    )


def test_cannot_record_unregistered_member(admin_session, data):
    members = data[0]

    group_class = make_completed_class(
        admin_session,
        members[:1],
    )

    with pytest.raises(ValueError, match="not registered"):
        record_class_attendance(
            admin_session,
            members[1].member_id,
            group_class.class_id,
            "attended",
        )


def test_cannot_record_cancelled_registration(admin_session, data):
    members = data[0]

    group_class = make_completed_class(
        admin_session,
        members[:1],
    )

    registration = admin_session.get(
        ClassAttendance,
        (members[0].member_id, group_class.class_id),
    )

    registration.status = "cancelled"
    admin_session.flush()

    with pytest.raises(ValueError, match="cancelled registration"):
        record_class_attendance(
            admin_session,
            members[0].member_id,
            group_class.class_id,
            "attended",
        )


@pytest.mark.parametrize("class_status", ["scheduled", "cancelled"])
def test_attendance_requires_completed_class(
    admin_session,
    data,
    class_status,
):
    members = data[0]

    group_class = make_completed_class(
        admin_session,
        members[:1],
    )

    group_class.status = class_status
    admin_session.flush()

    with pytest.raises(ValueError, match="completed classes"):
        record_class_attendance(
            admin_session,
            members[0].member_id,
            group_class.class_id,
            "absent",
        )


def test_cannot_record_future_attendance(admin_session, data):
    members = data[0]

    group_class = make_completed_class(
        admin_session,
        members[:1],
    )

    group_class.start_time = datetime.now(UTC) + timedelta(hours=1)
    group_class.end_time = group_class.start_time + timedelta(hours=1)

    admin_session.flush()

    with pytest.raises(ValueError, match="before the class ends"):
        record_class_attendance(
            admin_session,
            members[0].member_id,
            group_class.class_id,
            "attended",
        )


@pytest.mark.parametrize(
    "status",
    ["registered", "cancelled", "invalid"],
)
def test_invalid_attendance_outcome(admin_session, data, status):
    members = data[0]

    group_class = make_completed_class(
        admin_session,
        members[:1],
    )

    with pytest.raises(ValueError, match="attended or absent"):
        record_class_attendance(
            admin_session,
            members[0].member_id,
            group_class.class_id,
            status,
        )


def test_missing_class_roster(admin_session):
    with pytest.raises(ValueError, match="does not exist"):
        get_class_roster(admin_session, 999999)


def test_attendance_missing_member(admin_session, data):
    group_class = make_completed_class(
        admin_session,
        data[0][:1],
    )

    with pytest.raises(ValueError, match="Member .* does not exist"):
        record_class_attendance(
            admin_session,
            999999,
            group_class.class_id,
            "attended",
        )


def test_attendance_missing_class(admin_session, data):
    with pytest.raises(ValueError, match="Class .* does not exist"):
        record_class_attendance(
            admin_session,
            data[0][0].member_id,
            999999,
            "attended",
        )
