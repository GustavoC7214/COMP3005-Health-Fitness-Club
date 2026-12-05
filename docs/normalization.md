# Integrated Database Normalization

## 1. Introduction

The Health and Fitness Club Management System uses 12 normalized
base relations implemented in PostgreSQL through SQLAlchemy.

Normalization reduces unnecessary duplication, prevents common
insertion, deletion and update anomalies, and separates independent
business concepts into appropriate relations.

This analysis considers the functional dependencies implied by the
implemented schema and the documented business assumptions.

The notation X -> Y means that attribute set X functionally
determines attribute set Y.

## 2. Normalization criteria

### First Normal Form (1NF)

A relation satisfies 1NF when its attributes contain atomic values
within their defined domains and there are no repeating groups.

Multiple observations, goals, bookings, registrations, invoice
items and payments are represented by separate rows rather than
repeating columns or embedded collections.

### Second Normal Form (2NF)

A relation satisfies 2NF when it satisfies 1NF and every non-prime
attribute is fully functionally dependent on every candidate key.

A non-prime attribute must not depend on only a proper subset of
a composite candidate key.

### Third Normal Form (3NF)

A relation satisfies 3NF when, for every nontrivial functional
dependency X -> A, either:

- X is a superkey; or
- A is a prime attribute belonging to a candidate key.

In practical terms, non-key attributes should not depend
transitively on candidate keys through other non-key attributes.

## 3. Candidate keys

| Relation | Primary key | Additional candidate keys |
|---|---|---|
| members | member_id | email |
| fitness_goals | goal_id | None identified |
| health_metrics | metric_id | None identified |
| trainers | trainer_id | email |
| trainer_availability | availability_id | (trainer_id, start_time), (trainer_id, end_time) |
| pt_sessions | session_id | None across all statuses |
| rooms | room_id | name |
| group_classes | class_id | None identified |
| class_attendance | (member_id, class_id) | None identified |
| invoices | invoice_id | None identified |
| invoice_items | item_id | None identified |
| payments | payment_id | None identified |

Member email, trainer email and room name are explicitly declared
unique and non-null.

The trainer availability exclusion constraint, combined with the
positive-duration constraint, prevents two intervals belonging to
the same trainer from sharing the same start or end time.

Therefore, (trainer_id, start_time) and (trainer_id, end_time)
are additional candidate keys implied by the implemented constraints,
even though they are not separately declared UNIQUE.

The personal training exclusion constraints apply only to scheduled
sessions. They do not establish additional candidate keys across
all session statuses.

## 4. Relation-by-relation analysis

### 4.1 Member (members)

Relation:

members(member_id, first_name, last_name, email, date_of_birth,
gender, phone, created_at)

Candidate keys:

- member_id
- email

Functional dependencies:

    member_id -> first_name, last_name, email, date_of_birth,
                 gender, phone, created_at

    email -> member_id, first_name, last_name, date_of_birth,
             gender, phone, created_at

1NF:

Every attribute represents a single member property. Goals,
measurements, bookings and invoices are stored separately.

2NF:

Both candidate keys contain a single attribute. Partial
dependencies cannot occur.

3NF:

All identified nontrivial dependencies have candidate keys
as determinants. Member names, phone numbers and demographic
attributes are not assumed to uniquely identify members.

Conclusion: Member satisfies 3NF.

### 4.2 FitnessGoal (fitness_goals)

Relation:

fitness_goals(goal_id, member_id, target_weight_kg,
baseline_weight_kg, target_date, status, created_at, updated_at)

Candidate key:

- goal_id

Functional dependency:

    goal_id -> member_id, target_weight_kg, baseline_weight_kg,
               target_date, status, created_at, updated_at

1NF:

Each row describes one fitness goal with atomic attributes.

2NF:

The candidate key contains one attribute. Partial dependencies
cannot occur.

3NF:

A member can have multiple goals with different targets,
baselines, dates and statuses.

Consequently, member_id does not determine the remaining
goal attributes.

The baseline is a historical snapshot associated with the
individual goal rather than a copy of the member's current weight.

Goal progress is calculated instead of stored as a redundant
attribute.

Conclusion: FitnessGoal satisfies 3NF.

### 4.3 HealthMetric (health_metrics)

Relation:

health_metrics(metric_id, member_id, recorded_at, weight_kg,
height_cm, heart_rate_bpm)

Candidate key:

- metric_id

Functional dependency:

    metric_id -> member_id, recorded_at, weight_kg,
                 height_cm, heart_rate_bpm

1NF:

Each row represents one timestamped health observation.
Measurements are stored as individual scalar values.

2NF:

The candidate key contains one attribute.

3NF:

A member may have multiple observations with different
measurements. Member identity does not determine a single
weight, height or heart rate across the observation history.

The combination of member_id and recorded_at is not declared
unique. The metric identifier distinguishes observations that
share a timestamp.

The latest observation is derived through a query.

Conclusion: HealthMetric satisfies 3NF.

### 4.4 Trainer (trainers)

Relation:

trainers(trainer_id, first_name, last_name, email, specialization)

Candidate keys:

- trainer_id
- email

Functional dependencies:

    trainer_id -> first_name, last_name, email, specialization

    email -> trainer_id, first_name, last_name, specialization

1NF:

Each trainer property is represented by a scalar value.
Specialization is treated as one descriptive attribute rather
than a collection of separately managed qualifications.

2NF:

Both candidate keys contain one attribute.

3NF:

Trainer names and specializations are not assumed to uniquely
identify trainers or determine other trainer attributes.

Availability and bookings are stored in separate relations.

Conclusion: Trainer satisfies 3NF.

### 4.5 TrainerAvailability (trainer_availability)

Relation:

trainer_availability(availability_id, trainer_id,
start_time, end_time)

Candidate keys:

- availability_id
- (trainer_id, start_time)
- (trainer_id, end_time)

Functional dependencies:

    availability_id -> trainer_id, start_time, end_time

    (trainer_id, start_time) -> availability_id, end_time

    (trainer_id, end_time) -> availability_id, start_time

1NF:

Each row represents one availability interval with atomic
start and end timestamps.

2NF:

The surrogate primary key contains one attribute.

For the composite candidate keys, neither trainer_id nor an
individual timestamp determines the complete availability record.

The exclusion constraint prevents overlapping intervals for
the same trainer. It therefore also prevents duplicate start
or end times for that trainer.

No partial dependency of a non-prime attribute is identified.

3NF:

The identified determinants are candidate keys.

Trainer names, emails and specializations are stored in the
Trainer relation rather than repeated for every interval.

Interval duration is not stored as an additional attribute.

Conclusion: TrainerAvailability satisfies 3NF.

### 4.6 PTSession (pt_sessions)

Relation:

pt_sessions(session_id, trainer_id, member_id, room_id,
start_time, end_time, status)

Candidate key:

- session_id

Functional dependency:

    session_id -> trainer_id, member_id, room_id,
                  start_time, end_time, status

1NF:

Each row represents one personal training session.

2NF:

The candidate key contains one attribute.

3NF:

A trainer, member or room may participate in multiple sessions.

Trainer identity does not determine member identity, room
assignment or session time.

Member identity does not determine trainer identity or session
time across all bookings.

Room identity does not determine a session's start or end time.

Trainer, member and room descriptions are stored in their own
relations and referenced through foreign keys.

Conditional exclusion constraints restrict overlapping scheduled
sessions but do not introduce an unconditional dependency between
non-key attributes.

Conclusion: PTSession satisfies 3NF.

### 4.7 Room (rooms)

Relation:

rooms(room_id, name, capacity)

Candidate keys:

- room_id
- name

Functional dependencies:

    room_id -> name, capacity

    name -> room_id, capacity

1NF:

Each row describes one room with atomic attributes.

2NF:

Both candidate keys contain one attribute.

3NF:

Room capacity depends on the room's identity. Capacity is not
assumed to determine room identity or name.

Room schedules are represented through personal training and
group class foreign keys rather than repeated room records.

Conclusion: Room satisfies 3NF.

### 4.8 GroupClass (group_classes)

Relation:

group_classes(class_id, name, trainer_id, room_id, capacity,
start_time, end_time, status)

Candidate key:

- class_id

Functional dependency:

    class_id -> name, trainer_id, room_id, capacity,
                start_time, end_time, status

1NF:

Each row represents one scheduled class occurrence.

2NF:

The candidate key contains one attribute.

3NF:

Class names may be reused across multiple scheduled occurrences.

A class name does not determine a unique trainer, room, time
or capacity.

Room capacity and class capacity represent different concepts.
A class may have a lower enrollment limit than its assigned
room's maximum capacity.

Therefore, room_id does not functionally determine class capacity.

Trainer and room descriptive information is maintained in
separate relations.

Participants are represented through ClassAttendance rather
than stored as a repeating group.

Conclusion: GroupClass satisfies 3NF.

### 4.9 ClassAttendance (class_attendance)

Relation:

class_attendance(member_id, class_id, status, recorded_at)

Candidate key:

- (member_id, class_id)

Functional dependency:

    (member_id, class_id) -> status, recorded_at

1NF:

Each row represents one member's registration or attendance
outcome for one group class.

2NF:

The relation has a composite candidate key.

A member can have different attendance outcomes for different
classes. A class can have different attendance outcomes for
different members.

Neither member_id nor class_id alone determines status or
recorded_at.

Both non-key attributes depend on the complete composite key.

3NF:

Attendance status does not determine the recording timestamp,
and the timestamp does not determine attendance status.

Member names, class names and class schedules are not duplicated
in this relation.

No transitive dependency between non-key attributes is identified.

Conclusion: ClassAttendance satisfies 3NF.

### 4.10 Invoice (invoices)

Relation:

invoices(invoice_id, member_id, created_at, status)

Candidate key:

- invoice_id

Functional dependency:

    invoice_id -> member_id, created_at, status

1NF:

Each row represents one invoice. Invoice items and payment
attempts are stored in separate relations.

2NF:

The candidate key contains one attribute.

3NF:

A member may have multiple invoices with different creation
timestamps and payment statuses.

The member identifier does not determine invoice status.

Invoice status is a stored summary of the invoice's financial
state. Its calculation depends on related invoice items and
completed payments, not on another non-key attribute within
the Invoice relation.

This introduces controlled cross-relation derived redundancy,
which must be maintained by the billing service, but does not
introduce a non-key determinant within the Invoice relation.

Invoice totals, paid amounts and balances are calculated rather
than stored as additional monetary columns.

Conclusion: Invoice satisfies 3NF under the stated dependencies.

### 4.11 InvoiceItem (invoice_items)

Relation:

invoice_items(item_id, invoice_id, description, quantity,
unit_price)

Candidate key:

- item_id

Functional dependency:

    item_id -> invoice_id, description, quantity, unit_price

1NF:

Each row represents one invoice line item.

2NF:

The candidate key contains one attribute.

3NF:

An invoice can contain multiple line items.

A description is not a product identifier and does not determine
a universal unit price.

Unit price represents the price charged for the particular
invoice item and may vary between invoices.

The line subtotal is calculated as quantity multiplied by
unit_price rather than stored.

Invoice member details and invoice status are not duplicated.

Conclusion: InvoiceItem satisfies 3NF.

### 4.12 Payment (payments)

Relation:

payments(payment_id, invoice_id, amount, payment_method,
payment_date, status)

Candidate key:

- payment_id

Functional dependency:

    payment_id -> invoice_id, amount, payment_method,
                  payment_date, status

1NF:

Each row represents one payment attempt with atomic attributes.

2NF:

The candidate key contains one attribute.

3NF:

An invoice may have multiple payment attempts.

Payment method does not determine payment amount, date or status.

The invoice identifier does not determine a single payment
amount or payment status.

Failed and completed payment attempts are retained independently.

Invoice totals and member details are not duplicated in the
Payment relation.

Conclusion: Payment satisfies 3NF.

## 5. Associative and existence-dependent entities

### ClassAttendance

ClassAttendance resolves the many-to-many relationship between
Member and GroupClass.

Its composite primary key prevents duplicate member/class
pairs. Both key attributes are mandatory foreign keys.

Attendance status and recording timestamp describe the
association itself.

### InvoiceItem

InvoiceItem cannot exist without a parent Invoice.

It uses a generated surrogate primary key and a mandatory
invoice foreign key rather than an identifying composite key.

The foreign key uses ON DELETE CASCADE.

Existence dependence does not require a composite primary key
in the implemented relational design.

### Other dependent records

FitnessGoal, HealthMetric, TrainerAvailability, PTSession
and Payment also depend on referenced parent records.

They use independent surrogate primary keys and mandatory
foreign keys where required.

## 6. Prevention of modification anomalies

### Insertion anomalies

A member can be registered without creating a fitness goal,
health observation, training session or invoice.

A trainer can be created without availability or bookings.

A room can be created without a scheduled activity.

### Update anomalies

Updating a member's name does not require changes to health
observations, attendance records or invoices.

Updating a trainer's specialization does not require changes
to existing availability or session records.

Updating room capacity does not duplicate the room's physical
capacity across booking records.

Application services remain responsible for validating
business rules affected by such updates.

### Deletion anomalies

Removing an individual dependent record does not inherently
remove its parent record.

Foreign-key constraints prevent orphaned records.

Historical records are protected by restrictive foreign keys
and status-based cancellation where appropriate.

Invoice items are intentionally deleted with their parent
invoice when a permitted invoice deletion occurs.

## 7. Derived attributes and controlled redundancy

| Derived information | Source |
|---|---|
| Member age, if required | date_of_birth and reference date |
| Latest health observation | health_metrics ordered by timestamp and identifier |
| Current weight | Latest non-null weight measurement |
| Goal progress | Baseline, target and current weight |
| Past attendance count | Attendance records and class history |
| Upcoming personal training | Scheduled future PTSession records |
| Trainer schedule | Personal training and group class records |
| Class enrollment count | Active class registrations |
| Invoice line subtotal | quantity multiplied by unit_price |
| Invoice total | Sum of invoice line subtotals |
| Amount paid | Sum of completed payments |
| Outstanding balance | Invoice total minus completed payments |
| Invoice status | Invoice totals and completed payments |

The member_dashboard view exposes derived information without
creating an additional base relation.

The Invoice status attribute is intentionally persisted and
maintained by the billing service.

Its consistency is a cross-relation business invariant.
Normalization alone does not enforce that invariant.

Similarly, fitness goal baselines and invoice item prices are
historical snapshots rather than redundant copies of current
values.

## 8. Constraints beyond normalization

Normalization does not independently prevent:

- Overlapping trainer availability.
- Double-booked personal training sessions.
- Room scheduling conflicts.
- Class capacity violations.
- Invalid payment amounts.
- Unauthorized operations.

The implementation combines primary keys, foreign keys, unique
constraints, CHECK constraints, PostgreSQL exclusion constraints,
a class capacity trigger and application service validation.

These mechanisms complement the normalized relational design.

## 9. Final normalization assessment

| Relation | 1NF | 2NF | 3NF |
|---|---|---|---|
| Member | Yes | Yes | Yes |
| FitnessGoal | Yes | Yes | Yes |
| HealthMetric | Yes | Yes | Yes |
| Trainer | Yes | Yes | Yes |
| TrainerAvailability | Yes | Yes | Yes |
| PTSession | Yes | Yes | Yes |
| Room | Yes | Yes | Yes |
| GroupClass | Yes | Yes | Yes |
| ClassAttendance | Yes | Yes | Yes |
| Invoice | Yes | Yes | Yes |
| InvoiceItem | Yes | Yes | Yes |
| Payment | Yes | Yes | Yes |

All 12 base relations satisfy Third Normal Form under the
identified functional dependencies and documented business
assumptions.

No further decomposition is required to satisfy the assignment's
3NF requirement.

This conclusion concerns relational normalization. It does not
claim that all cross-relation business rules are automatically
enforced by normalization or by arbitrary direct SQL writes.
