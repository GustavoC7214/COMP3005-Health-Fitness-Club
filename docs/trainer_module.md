# Trainer Management and Scheduling Module

## 1. Overview

The Trainer Management and Scheduling module provides
trainer availability management, personal training
session scheduling, combined trainer schedules, and
read-only access to assigned member information.

The module integrates with the Member Management and
Administrative Management modules using SQLAlchemy ORM
and PostgreSQL.

## 2. Database Entities

The trainer module implements three primary entities:

- Trainer
- TrainerAvailability
- PTSession

The module also integrates with:

- Member
- FitnessGoal
- HealthMetric
- GroupClass
- ClassAttendance
- Room

## 3. Database Relationships

- A trainer can have multiple availability intervals.
- A trainer can conduct multiple personal training sessions.
- A member can book multiple personal training sessions.
- A room can accommodate multiple non-overlapping sessions.
- A trainer can conduct multiple group fitness classes.
- A member can have multiple fitness goals.
- A member can have multiple health metric records.

## 4. Supported Operations

### Trainer Availability

- Add trainer availability intervals.
- View existing availability intervals.
- Reject invalid time intervals.
- Reject overlapping availability intervals.

### Personal Training Sessions

- Book personal training sessions.
- Select a configured room during booking.
- Reschedule existing sessions.
- Cancel scheduled sessions.
- Validate trainer availability.
- Validate member and trainer existence.
- Validate room existence and capacity.
- Prevent conflicting trainer, member, and room bookings.

### Trainer Schedule

- Retrieve scheduled personal training sessions.
- Retrieve scheduled group fitness classes.
- Combine both activity types into one chronological schedule.
- Display room assignments.
- Exclude cancelled and completed activities.

### Assigned Member Information

- Retrieve members with scheduled PT sessions
  assigned to the selected trainer.
- Search members by name using case-insensitive matching.
- Display the latest recorded health metrics.
- Display active fitness goals.
- Provide read-only access to member information.
- Exclude members without a scheduled session
  assigned to the selected trainer.

## 5. Database Integrity

The module uses PostgreSQL constraints and application-level
validation to maintain scheduling integrity.

Database-level mechanisms include:

- Primary keys.
- Foreign keys.
- Unique constraints.
- Check constraints.
- PostgreSQL exclusion constraints.
- Scheduling indexes.
- The btree_gist PostgreSQL extension.

Exclusion constraints prevent overlapping trainer
availability intervals and overlapping scheduled PT
sessions for the same trainer or member.

Application-level validation prevents conflicts between
personal training sessions and group fitness classes,
including shared room conflicts.

## 6. Transaction Management

SQLAlchemy transactions are used for database operations.

Row-level locking coordinates scheduling operations
involving trainers, members, PT sessions, and rooms.

Concurrent PT room booking was verified using independent
PostgreSQL transactions.

When two different trainers and members attempt to reserve
the same room for overlapping sessions, one booking succeeds
and the other is rejected.

This verification covers concurrent PT room booking.
It does not establish concurrency safety for every
administrative scheduling operation.

## 7. Timestamp Convention

All scheduling inputs are interpreted as UTC.

Trainer availability and PT session timestamps are stored
as timezone-naive UTC values.

Group class timestamps are stored as timezone-aware values.

Schedule construction normalizes timestamps for comparison,
allowing both activity types to be sorted correctly.

The PT_SESSION_TIMEZONE environment variable must be set
to UTC for member dashboard integration.

## 8. Module Integration

### Member Management Integration

The trainer module uses actual member records, fitness goals,
and health metrics.

Scheduled PT sessions appear in the member dashboard.

Rescheduling updates the appointment displayed in the
member dashboard.

Cancelled PT sessions are excluded from upcoming sessions.

### Administrative Management Integration

The trainer module uses administrative room records and
shared room booking validation.

PT bookings are checked against existing group classes
and personal training sessions.

The combined trainer schedule displays both personal
training sessions and group fitness classes.

## 9. File Structure

app/models/trainer.py
    Trainer ORM models and database constraints.

app/trainers/trainer_service.py
    Trainer availability and PT scheduling operations.

app/trainers/trainer_queries.py
    Group class schedule retrieval.

app/trainers/schedule.py
    Combined schedule construction and UTC normalization.

app/trainers/trainer_cli.py
    Trainer management command-line interface.

tests/test_trainers.py
    Trainer backend and database integrity tests.

tests/test_trainer_cli.py
    Trainer CLI tests.

tests/test_trainer_schedule.py
    Schedule construction and timestamp tests.

tests/test_scheduling_integration.py
    Cross-module and concurrent scheduling tests.

## 10. Testing

The trainer implementation includes:

- 54 trainer backend tests.
- 18 trainer CLI tests.
- 16 trainer schedule tests.
- 9 cross-module scheduling integration tests.

Total: 97 trainer-related tests.

The complete project regression suite reported:

- 275 passed.
- 0 failed.
- 2 skipped.

The skipped tests are optional PostgreSQL checks that
require the PG_SINGLE_BIN environment variable.

The concurrent room booking test also passed five
additional independent executions.

All Ruff checks passed for the trainer implementation
and its associated test files.

## 11. Running the Application

Activate the virtual environment:

    source .venv/bin/activate

Initialize the configured PostgreSQL database:

    python main.py --init-db

Populate demonstration records:

    python main.py --seed-demo
    python main.py --seed-admin-demo

Launch the application:

    python main.py

Select option 2 to access Trainer Management.

## 12. Live Demonstration Results

The following operations were successfully verified
against a freshly initialized PostgreSQL database:

1. Add trainer availability.
2. View trainer availability.
3. Reject overlapping availability.
4. Book a PT session with a room assignment.
5. View the combined trainer schedule.
6. Reject a conflicting PT booking.
7. Search assigned members and view health information.
8. Reschedule a PT session.
9. Verify the updated session in the member dashboard.
10. Cancel the PT session.

## 13. Scope and Limitations

The application uses role-specific command-line menus.

Trainer information access is scoped by the selected
trainer ID rather than authenticated user accounts.

The PT booking service supports optional room assignments
for compatibility with existing integrations, while the
trainer CLI requires room selection.

Room conflict protection is implemented through shared
service validation and transaction locking.

Concurrent administrative class updates have not been
exhaustively verified.

## 14. Implementation Status

The assigned trainer management and scheduling functionality
has been implemented, integrated, and tested.

The module is ready for final repository review and
project submission preparation.