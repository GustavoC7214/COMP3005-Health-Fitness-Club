# Object-Relational Mapping Implementation

## 1. ORM Architecture

The Health and Fitness Club Management System uses SQLAlchemy
2.x as its primary database interaction layer, with PostgreSQL
as the relational database and psycopg as the database driver.

All 12 base relations are represented by declarative Python
classes. These classes define columns, primary keys, foreign
keys, data types, uniqueness constraints, validation constraints,
indexes and navigation relationships.

Application services operate on mapped Python objects using
SQLAlchemy sessions. Registration, profile management, health
measurements, trainer scheduling, class registration, attendance,
room allocation, invoicing and payment operations primarily
use ORM queries and object persistence.

PostgreSQL-specific SQL is retained where appropriate for
database views, triggers and extension installation. This
complements the ORM rather than replacing it.

## 2. Mapped Entities

| ORM class | PostgreSQL table |
|---|---|
| Member | members |
| FitnessGoal | fitness_goals |
| HealthMetric | health_metrics |
| Trainer | trainers |
| TrainerAvailability | trainer_availability |
| PTSession | pt_sessions |
| Room | rooms |
| GroupClass | group_classes |
| ClassAttendance | class_attendance |
| Invoice | invoices |
| InvoiceItem | invoice_items |
| Payment | payments |

The integrated SQLAlchemy metadata contains:

- 12 mapped entities.
- 68 mapped attributes.
- 12 primary key constraints.
- 13 foreign key constraints.
- 3 unique constraints.
- 31 CHECK constraints.
- 3 PostgreSQL exclusion constraints.
- 10 explicitly declared indexes.
- 18 ORM navigation relationships.

## 3. Entity Mapping Example

Source: app/models/admin.py

```python
class Room(Base):
    """A room used for group classes or personal training."""

    __tablename__ = "rooms"

    room_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
```

This excerpt demonstrates declarative mapping, typed
attributes, primary keys, uniqueness and required columns.

The complete Room model additionally declares CHECK
constraints requiring a positive capacity and a nonempty name.

## 4. Relationship Mapping

SQLAlchemy relationship properties provide navigation
between related mapped objects.

The following table lists all 18 configured navigation
properties.

| Source entity | Property | Target entity |
|---|---|---|
| Member | fitness_goals | FitnessGoal |
| Member | health_metrics | HealthMetric |
| FitnessGoal | member | Member |
| HealthMetric | member | Member |
| Trainer | availability_slots | TrainerAvailability |
| Trainer | pt_sessions | PTSession |
| TrainerAvailability | trainer | Trainer |
| PTSession | trainer | Trainer |
| PTSession | room | Room |
| GroupClass | attendance | ClassAttendance |
| GroupClass | trainer | Trainer |
| GroupClass | room | Room |
| ClassAttendance | member | Member |
| ClassAttendance | group_class | GroupClass |
| Invoice | items | InvoiceItem |
| Invoice | payments | Payment |
| InvoiceItem | invoice | Invoice |
| Payment | invoice | Invoice |

Bidirectional relationships use back_populates to coordinate
navigation between related objects.

For example, the Invoice model declares:

```python
items: Mapped[list["InvoiceItem"]] = relationship(
    back_populates="invoice",
    cascade="all, delete-orphan",
)

payments: Mapped[list["Payment"]] = relationship(
    back_populates="invoice",
    passive_deletes="all",
)
```

Source: app/models/admin.py

The InvoiceItem model provides the corresponding inverse:

```python
invoice: Mapped["Invoice"] = relationship(back_populates="items")
```

The default relationship loading strategy is select-based
lazy loading. Related objects can be loaded when their
navigation properties are accessed.

The application also uses explicit ORM queries and joins
where filtering, ordering or access restrictions are required.

Database foreign keys do not require a corresponding ORM
navigation property. For example, PTSession.member_id and
Invoice.member_id are accessed through explicit ORM queries.

## 5. ORM Insertion

Source: app/admin/admin_service.py

```python
def create_invoice(
    session: Session,
    member_id: int,
) -> Invoice:
    """Generate a new invoice for an existing member."""

    member = session.get(Member, member_id)

    if member is None:
        raise ValueError(f"Member {member_id} does not exist.")

    invoice = Invoice(
        member_id=member_id,
        status="unpaid",
    )

    session.add(invoice)
    session.flush()

    return invoice
```

The service retrieves an existing Member object, constructs
an Invoice object and adds it to the session.

Flushing sends pending changes to PostgreSQL and makes the
generated identifier available without independently
committing the surrounding transaction.

## 6. ORM Selection and Ordering

Source: app/members/member_queries.py

```python
def health_history(
    session: Session,
    member_id: int,
) -> list[HealthMetric]:
    return list(
        session.scalars(
            select(HealthMetric)
            .where(HealthMetric.member_id == member_id)
            .order_by(
                HealthMetric.recorded_at.desc(),
                HealthMetric.metric_id.desc(),
            )
        )
    )
```

This query retrieves mapped HealthMetric objects belonging
to the selected member.

The timestamp and metric identifier provide deterministic
ordering when measurements share the same timestamp.

Health measurements are inserted as separate records,
preserving historical measurements instead of overwriting
previous observations.

## 7. ORM Joins and Access Restrictions

Source: app/trainers/trainer_service.py

```python
query = (
    select(Member, PTSession)
    .join(
        PTSession,
        PTSession.member_id == Member.member_id,
    )
    .where(
        PTSession.trainer_id == trainer_id,
        PTSession.status == "scheduled",
    )
)
```

This excerpt from get_trainer_assigned_members joins mapped
Member and PTSession entities.

The trainer identifier and scheduled status restrict the
results to members with scheduled appointments assigned
to the selected trainer.

The complete function also supports case-insensitive name
search, duplicate elimination, latest health measurements
and active fitness goals.

This operation is read-only. The trainer lookup does not
provide access to member profile modification.

The application uses selected identifiers and role-specific
menus rather than authenticated user accounts.

## 8. ORM Updates

Source: app/database/attendance_setup.py

```python
attendance = session.get(ClassAttendance, (member_id, class_id))
if attendance is None:
    attendance = ClassAttendance(
        member_id=member_id,
        class_id=class_id,
        status=status,
    )
    session.add(attendance)
else:
    attendance.status = status
    attendance.recorded_at = datetime.now(UTC)

session.flush()
```

This example demonstrates composite-primary-key retrieval,
object insertion and modification of existing mapped objects.

SQLAlchemy tracks changes to persistent objects and
generates the required UPDATE statements when flushed.

The administrative attendance service applies additional
business rules before calling this helper.

## 9. Transactions and Concurrency

The application manages database transactions through
the shared session context manager in
app/database/connection.py.

Successful operations are committed by the transaction
owner. Exceptions cause rollback.

Service functions generally flush changes rather than
committing independently, allowing related operations
to remain part of one transaction.

Scheduling operations use row-level locking through
SQLAlchemy's with_for_update method.

Source: app/trainers/trainer_service.py

```python
trainer = session.scalar(
    select(Trainer).where(Trainer.trainer_id == trainer_id).with_for_update()
)
```

The booking service also locks the selected member and
validates trainer availability, scheduling conflicts
and room allocation.

The member-side appointment ownership query filters
by both session_id and member_id before permitting
rescheduling or cancellation.

Administrative trainer creation uses a nested transaction
to handle duplicate-email integrity errors.

PostgreSQL exclusion constraints provide additional
protection against overlapping trainer availability
and scheduled personal training appointments.

Application-level locking and database constraints
complement each other. The implementation does not
claim exhaustive deadlock prevention for every possible
concurrent operation.

## 10. Schema Creation and Database Constraints

The database initialization process uses the integrated
SQLAlchemy metadata to create the base relations.

Primary keys, foreign keys, unique constraints, CHECK
constraints, exclusion constraints and explicit indexes
are defined through SQLAlchemy model declarations.

The PostgreSQL btree_gist extension supports the GiST
exclusion constraints used by trainer scheduling.

The application uses both service-level validation and
database-level integrity enforcement.

Service-level rules include trainer availability,
cross-module scheduling conflicts, attendance eligibility,
room capacity and invoice balance validation.

Not every application-level rule is independently enforced
against arbitrary direct SQL writes.

## 11. PostgreSQL View and Trigger

The member_dashboard view is defined in sql/views.sql.

It retrieves one summary row per member, including:

- Latest health measurement.
- Latest available weight measurement.
- Number of active fitness goals.

LEFT JOIN LATERAL queries preserve members without
measurements and select the most recent relevant records.

The dashboard service reads the view using SQLAlchemy
Core and combines the results with ORM entity retrieval,
fitness goals, attendance and upcoming PT appointments.

The trg_class_capacity trigger is installed by
app/database/triggers.py.

It executes the enforce_class_capacity function before
insertion or modification of class attendance records.

The trigger locks the associated class when an additional
occupied space must be allocated, checks registration
eligibility for that allocation and prevents enrollment
from exceeding capacity.

Cancelled registrations do not consume capacity.

These PostgreSQL-specific features are intentionally
implemented using SQL executed through SQLAlchemy.

## 12. Programmatic Sample Data

The application provides explicit optional seed commands.

- python main.py --seed-member-demo
- python main.py --seed-admin-demo
- python main.py --seed-trainer-demo

The integrated trainer seed includes the member and
administrative demonstration fixtures.

Sample data is persisted through mapped objects and
existing application services.

The integrated seed populates all 12 base relations and
includes scheduled, cancelled and completed PT sessions.

The historical completed PT appointment is inserted
directly as an ORM fixture because the normal booking
service rejects new appointments in the past.

Repeated seed execution preserves existing demonstration
records rather than duplicating them.

A fresh demonstration database is recommended before
recording the final video because existing fixture dates
and statuses are preserved.

## 13. Derived Values

Invoice totals, line-item subtotals, successful payment
totals and outstanding balances are calculated rather
than stored as duplicate numeric attributes.

Source: app/models/admin.py

```python
@property
def balance_due(self) -> Decimal:
    """Calculate the outstanding invoice balance."""
    return self.total_amount - self.amount_paid
```

Failed payment attempts do not contribute to the
successful payment total.

Invoice status is persisted and maintained by the
administrative billing services.

## 14. ORM Verification

SQLAlchemy mapper configuration successfully resolves
all 12 mapped entities and 18 navigation relationships.

The automated tests exercise ORM insertion, retrieval,
updates, persistence, validation, relationship integrity,
scheduling conflicts, transaction rollback and selected
concurrent scheduling operations.

PostgreSQL-specific tests additionally verify schema,
view and attendance constraints.

The implementation uses ORM as its primary persistence
mechanism while retaining targeted PostgreSQL SQL for
database-specific integrity and reporting features.
