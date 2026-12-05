# Member 2 - Trainers, Scheduling and System Integration

**GitHub username:** GustavoC7214

## Primary Responsibilities

Member 2 was responsible for the trainer management
module, personal training scheduling, cross-module
integration, and the final integrated system audit.

## 1. Repository Foundation

- Established the initial repository structure.
- Configured project dependencies.
- Configured Git ignore rules.
- Integrated member and trainer role menus into the
  main application.
- Coordinated trainer and administrative module integration.

## 2. Trainer Database Design

Implemented the trainer-related SQLAlchemy ORM models.

| Entity | Responsibility |
|---|---|
| Trainer | Trainer identity and specialization |
| TrainerAvailability | Trainer working intervals |
| PTSession | Personal training appointments |

Database integrity mechanisms include:

- Primary and foreign keys.
- Unique trainer email constraints.
- Valid scheduling interval constraints.
- Valid personal training status constraints.
- PostgreSQL exclusion constraints.
- Scheduling indexes.
- ORM relationships.

## 3. Trainer Availability Management

- Create trainer availability intervals.
- Retrieve trainer availability.
- Validate scheduling intervals.
- Reject overlapping availability.
- Enforce availability integrity through PostgreSQL
  exclusion constraints.

## 4. Personal Training Scheduling

- Book personal training sessions.
- Reschedule existing sessions.
- Cancel scheduled sessions.
- Validate trainer availability.
- Validate member and trainer scheduling conflicts.
- Integrate room assignment and room conflict validation
  with the administrative module.
- Reject bookings and rescheduling into the past.
- Coordinate scheduling operations through transactions
  and row-level locking.

## 5. Trainer Schedule View

- Combine personal training appointments and group
  fitness classes into one schedule.
- Sort schedule entries chronologically.
- Normalize timezone-aware and timezone-naive timestamps.
- Display scheduling information consistently in UTC.

## 6. Assigned Member Lookup

- Restrict lookup results to assigned members.
- Support case-insensitive name searches.
- Retrieve assigned members' latest health measurements.
- Retrieve assigned members' active fitness goals.
- Provide read-only access to member health information.

## 7. Cross-Module Integration

Worked with Member 3 to coordinate trainer and
administrative scheduling functionality.

Integration work included:

- Trainer and member scheduling conflict validation.
- Room capacity and reservation validation.
- Group class scheduling compatibility.
- Member dashboard integration with upcoming PT sessions.
- Shared timestamp conventions.
- Transaction management.
- Integrated application menus.
- Repository-wide linting and formatting corrections.

## 8. Final Integrated System Audit

After the original modules were integrated, Member 2
performed a comprehensive audit of the entire application.

### Scheduling Integrity

- Strengthened transaction locking during PT rescheduling.
- Coordinated member locking during group class registration.
- Strengthened group class update conflict validation.
- Added concurrent scheduling regression tests.
- Verified competing registrations for the final class spot.
- Prevented success messages from appearing before a
  successful database transaction commit.

### Member-Facing PT Scheduling

Extended the original member management module with:

- Trainer browsing.
- Trainer availability retrieval.
- Personal training booking.
- Personal training booking history.
- Personal training rescheduling.
- Personal training cancellation.
- Booking ownership validation.

The original member management functionality remains
attributed to Member 1.

### Administrative Extensions

Extended the original administrative module with:

- Trainer profile creation.
- Trainer listing.
- Group class roster retrieval.
- Attendance recording for completed classes.
- Attendance correction and validation.

The original administrative functionality remains
attributed to Member 3.

### CLI Consistency

- Standardized scheduling timestamps in UTC.
- Standardized identifier validation.
- Improved menu output and class selection.
- Verified invalid input handling.
- Improved transaction success and failure feedback.

### Integrated Demonstration Data

- Implemented the integrated trainer demonstration seed.
- Combined member, trainer, and administrative fixtures.
- Added scheduled, cancelled, and completed PT examples.
- Verified repeatable seeding without duplicate records.
- Verified 43 demonstration records across all 12 tables
  in a freshly initialized database.

## 9. Integrated Database Documentation

Member 2 consolidated the database design documentation
for the complete application.

Deliverables include:

- Integrated ER diagram containing all 12 entities.
- Documentation of all 13 foreign-key relationships.
- Documentation of all 68 mapped attributes.
- Complete system assumptions.
- Integrated relational mapping.
- Functional dependency and candidate key analysis.
- Third Normal Form verification for all 12 relations.
- SQLAlchemy ORM implementation documentation.
- Automated ER diagram generation.
- Automated relational mapping generation.
- Automated PDF report generation.
- Complete 38-page database design report.
- Updated installation and testing instructions.
- Preservation of original Member 1 design documents.
- Consolidated team contribution documentation.

## 10. Testing and Verification

Member 2 developed trainer-specific tests and expanded
the integrated regression during the final audit.

| Verification milestone | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Before final audit | 275 | 0 | 2 |
| After final audit | 392 | 0 | 0 |
| Independent clean installation | 392 | 0 | 0 |

The final audit increased the number of passing tests
by 117, including two previously skipped PostgreSQL
smoke tests.

Additional verification covered:

- PostgreSQL database initialization.
- Database constraints and indexes.
- Concurrent scheduling transactions.
- Member-facing PT operations.
- Administrative personnel and attendance operations.
- CLI validation.
- Integrated demonstration data.
- Repository-wide Ruff linting and formatting.
- Dependency consistency.
- Independent installation in a fresh virtual environment.
- Independent documentation generation.

The complete regression includes contributions from
all three project members.

## 11. Relevant Source Files

Original trainer implementation:

- `app/models/trainer.py`
- `app/trainers/trainer_service.py`
- `app/trainers/trainer_cli.py`
- `app/trainers/schedule.py`

Final audit extensions:

- `app/members/member_pt_service.py`
- `app/members/member_pt_cli.py`
- `app/admin/personnel_service.py`
- `app/database/trainer_setup.py`
- `app/admin/admin_service.py`
- `app/admin/admin_cli.py`
- `app/members/member_cli.py`
- `main.py`

Documentation generation:

- `scripts/generate_erd.py`
- `scripts/generate_relational_mapping.py`
- `scripts/generate_report.py`

Relevant tests:

- `tests/test_trainers.py`
- `tests/test_trainer_cli.py`
- `tests/test_trainer_schedule.py`
- `tests/test_scheduling_integration.py`
- `tests/test_member_pt.py`
- `tests/test_member_pt_cli.py`
- `tests/test_admin_personnel.py`
- `tests/test_admin_personnel_cli.py`
- `tests/test_cli_consistency.py`
- `tests/test_trainer_setup.py`

## 12. Selected Git History

| Commit | Contribution |
|---|---|
| 947a5d7 | Initial project structure |
| e2191e4 | Git configuration and dependencies |
| ecb2798 | Trainer management and PT scheduling |
| 5923498 | Assigned member health and goal integration |
| f63cb18 | Dashboard integration and timestamp normalization |
| d7e83b9 | Member and trainer menu integration |
| 3028980 | Trainer scheduling and cross-module integration |
| d6e7cb0 | Repository-wide linting and formatting |
| adb80e9 | Project setup and trainer documentation |

The final integrated audit is recorded separately in
the consolidated technical correction commit.

## Supporting Documentation

- [Trainer Module](../../trainer_module.md)
- [Integrated Database Design Report](../../ERD.pdf)
- [System Assumptions](../../assumptions.md)
- [Relational Mapping](../../relational_mapping.md)
- [Normalization](../../normalization.md)
- [ORM Implementation](../../orm_usage.md)
- [Project README](../../../README.md)
- [Team Contributions](../README.md)
