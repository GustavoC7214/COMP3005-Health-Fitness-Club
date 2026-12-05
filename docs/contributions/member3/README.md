# Member 3 - Administrative Management

**GitHub username:** dhiks

## Primary Responsibilities

Member 3 was responsible for administrative management,
room reservations, group fitness classes, class capacity
enforcement, billing, and simulated payment processing.

## 1. Administrative Database Design

Implemented the administrative SQLAlchemy ORM models.

| Entity | Responsibility |
|---|---|
| Room | Training room identity and capacity |
| Invoice | Member billing records |
| InvoiceItem | Individual invoice charges |
| Payment | Simulated payment transactions |

Extended the existing group class and attendance models
to support administrative operations and scheduling
integration.

## 2. Room Management

- Create and retrieve training rooms.
- Validate room capacity.
- Validate overlapping room reservations.
- Assign rooms to personal training sessions.
- Assign rooms to group fitness classes.
- Integrate room reservation checks with trainer scheduling.

## 3. Group Fitness Class Management

- Create group fitness classes.
- Retrieve class information.
- Update class scheduling information.
- Assign trainers and rooms.
- Validate trainer scheduling conflicts.
- Manage class completion and cancellation.
- Coordinate class capacity and registration rules.

## 4. Group Class Registration

- Implement group class registration services.
- Integrate class registration into the member CLI.
- Enforce registration capacity.
- Validate class registration requests.
- Support historical attendance records.

## 5. PostgreSQL Capacity Trigger

Implemented the class capacity trigger to prevent
registrations from exceeding group class capacity.

Related work included:

- PostgreSQL trigger implementation.
- Trigger installation during database initialization.
- Support for historical attendance records.
- Automated capacity enforcement tests.

## 6. Billing and Payment Processing

- Generate member invoices.
- Create individual invoice charges.
- Record simulated payments.
- Support successful and failed payment records.
- Calculate invoice totals and outstanding balances.
- Maintain invoice payment statuses.

Payment processing is simulated and does not connect
to external payment services.

## 7. Administrative CLI

- Implement administrative room management menus.
- Implement group fitness class management menus.
- Implement billing and payment menus.
- Integrate administrative management into the main
  application.
- Provide administrative demonstration data.

## 8. Cross-Module Integration

Worked with Member 2 to coordinate:

- Trainer scheduling and administrative class management.
- Room assignments for classes and PT sessions.
- Scheduling conflict validation.
- Database fixtures and integration tests.
- Application startup and menu execution.

## 9. Testing and Verification

Developed administrative operation tests and PostgreSQL
capacity trigger tests.

Additional work included:

- Updating existing tests for administrative integration.
- Updating shared database fixtures.
- Testing scheduling conflicts.
- Verifying billing and payment operations.
- Verifying room reservation validation.
- Verifying class capacity enforcement.

The final integrated project regression includes these
original administrative tests and additional tests
introduced during Member 2's final audit.

## 10. Relevant Source Files

- `app/models/admin.py`
- `app/admin/`
- `app/database/triggers.py`
- `app/database/init_db.py`
- Administrative and capacity-related tests under `tests/`

These paths identify the relevant implementation areas
rather than exclusive authorship of every file.

## 11. Selected Git History

| Commit | Contribution |
|---|---|
| 737f5cf | Room and billing ORM models |
| eda372c | Room management and booking validation |
| 2162acc | Group class management and trainer validation |
| 3c5fa5b | Group class registration and capacity trigger |
| 11c348a | Invoice generation and simulated payments |
| 832d08b | Administrative CLI |
| 90859e8 | Capacity trigger initialization |
| 5c7d2e6 | Member CLI class registration integration |
| cc52a3d | Administrative CLI integration |
| cf07c1f | Historical attendance trigger correction |
| c63e369 | Administrative demonstration data |
| a5d614e | Main menu execution correction |
| 456ccda | Integration tests and fixtures |
| 9f6fe0c | Administrative and capacity trigger tests |
| f5dca4c | Administrative and trainer scheduling integration |
| 559129f | Project setup and testing documentation |

## 12. Subsequent Integration Extensions

During the final integrated audit, Member 2 extended
the administrative module with trainer profile
management, class roster retrieval, attendance
recording, additional concurrency protection, and
additional regression tests.

These subsequent extensions build upon the original
administrative implementation contributed by Member 3.

## Supporting Documentation

- [Integrated Database Design Report](../../ERD.pdf)
- [System Assumptions](../../assumptions.md)
- [Relational Mapping](../../relational_mapping.md)
- [Normalization](../../normalization.md)
- [ORM Implementation](../../orm_usage.md)
- [Project README](../../../README.md)
- [Team Contributions](../README.md)
