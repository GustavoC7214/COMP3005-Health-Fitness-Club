# Member 1 - Member Management

**GitHub username:** BensonDing

## Primary Responsibilities

Member 1 was responsible for the original member
management module and its supporting database design.

## Implementation Contributions

- Member registration.
- Member profile management.
- Fitness goal management.
- Health metric recording.
- Historical health measurement retrieval.
- Member dashboard queries.
- Member attendance data modelling.
- Member-related database validation.
- Member management testing.
- Original member database design documentation.

## Database Entities

The primary member-related entities are:

| Entity | Responsibility |
|---|---|
| Member | Member identity and profile information |
| FitnessGoal | Member fitness objectives |
| HealthMetric | Historical health measurements |
| ClassAttendance | Member registration and attendance records |

The group class and attendance models subsequently
received administrative and scheduling integration
changes from Members 2 and 3.

## Relevant Source Files

- `app/models/member.py`
- `app/models/member_attendance.py`
- `app/members/`
- Member-related tests under `tests/`

These paths identify the relevant implementation areas
rather than exclusive authorship of every file.

## Testing and Verification

Member 1 developed verification materials for member
management and attendance functionality.

The original verification records are preserved below.

The final integrated regression was subsequently expanded
by the team, including additional integration tests
introduced during Member 2's final audit.

## Historical Contribution Documents

- [Original ER Diagram](Member1_ERD.pdf)
- [Original Assumptions](assumptions.md)
- [Original Relational Mapping](relational_mapping.md)
- [Original Normalization Analysis](normalization.md)
- [Attendance Implementation](member1_attendance.md)
- [Original Verification Results](member1_verification.md)

These documents describe earlier development milestones.
Their original schema descriptions, assumptions, file
references, and test results are retained as historical
contribution records.

## Current Integrated Documentation

- [Integrated Database Design Report](../../ERD.pdf)
- [System Assumptions](../../assumptions.md)
- [Relational Mapping](../../relational_mapping.md)
- [Normalization](../../normalization.md)
- [ORM Implementation](../../orm_usage.md)
- [Project README](../../../README.md)
- [Team Contributions](../README.md)
