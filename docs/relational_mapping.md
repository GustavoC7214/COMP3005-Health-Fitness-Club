# Integrated Relational Mapping

## 1. Mapping overview

The integrated ER model maps to 12 PostgreSQL relations.
The schema contains 68 attributes and 13 foreign keys.

Each entity maps to a relation. One-to-many relationships
are implemented using foreign keys on the many side.
Nullable foreign keys represent optional participation.

ClassAttendance resolves the many-to-many relationship
between Member and GroupClass through a composite primary key.

The remaining 11 relations use generated integer primary keys.

InvoiceItem is existence-dependent on Invoice, but uses
its own surrogate primary key rather than a composite key.

## 2. Relation definitions

### 2.1 Member (members)

ORM entity: `Member`

| Attribute | PostgreSQL type | Key | Nullable |
|---|---|---|---|
| `member_id` | `INTEGER` | PK | No |
| `first_name` | `VARCHAR(100)` | - | No |
| `last_name` | `VARCHAR(100)` | - | No |
| `email` | `VARCHAR(255)` | UK | No |
| `date_of_birth` | `DATE` | - | No |
| `gender` | `VARCHAR(50)` | - | Yes |
| `phone` | `VARCHAR(30)` | - | Yes |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | - | No |

Primary key: `(member_id)`.

Alternate unique keys:
- `(email)`

CHECK constraints:

`ck_members_birth_date`

```sql
date_of_birth <= CURRENT_DATE
```

`ck_members_email`

```sql
email = lower(trim(email)) AND email ~ '^[^[:space:]@]+@[^[:space:]@]+[.][^[:space:]@]+$'
```

`ck_members_first_name`

```sql
length(trim(first_name)) > 0
```

`ck_members_gender`

```sql
gender IS NULL OR length(trim(gender)) > 0
```

`ck_members_last_name`

```sql
length(trim(last_name)) > 0
```

`ck_members_phone`

```sql
phone IS NULL OR length(trim(phone)) > 0
```

### 2.2 FitnessGoal (fitness_goals)

ORM entity: `FitnessGoal`

| Attribute | PostgreSQL type | Key | Nullable |
|---|---|---|---|
| `goal_id` | `INTEGER` | PK | No |
| `member_id` | `INTEGER` | FK | No |
| `target_weight_kg` | `NUMERIC(6, 2)` | - | No |
| `baseline_weight_kg` | `NUMERIC(6, 2)` | - | Yes |
| `target_date` | `DATE` | - | Yes |
| `status` | `VARCHAR(20)` | - | No |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | - | No |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | - | No |

Primary key: `(goal_id)`.

Foreign keys:
- `member_id` references `members.member_id`; ON DELETE RESTRICT; mandatory.

CHECK constraints:

`ck_goals_baseline`

```sql
baseline_weight_kg IS NULL OR (baseline_weight_kg > 0 AND baseline_weight_kg <= 500)
```

`ck_goals_date`

```sql
target_date IS NULL OR target_date >= CAST(created_at AT TIME ZONE 'UTC' AS date)
```

`ck_goals_status`

```sql
status IN ('active', 'completed', 'abandoned')
```

`ck_goals_target`

```sql
target_weight_kg > 0 AND target_weight_kg <= 500
```

Explicit indexes:

```sql
CREATE INDEX ix_fitness_goals_member_status ON fitness_goals (member_id, status)
```

### 2.3 HealthMetric (health_metrics)

ORM entity: `HealthMetric`

| Attribute | PostgreSQL type | Key | Nullable |
|---|---|---|---|
| `metric_id` | `INTEGER` | PK | No |
| `member_id` | `INTEGER` | FK | No |
| `recorded_at` | `TIMESTAMP WITH TIME ZONE` | - | No |
| `weight_kg` | `NUMERIC(6, 2)` | - | Yes |
| `height_cm` | `NUMERIC(5, 2)` | - | Yes |
| `heart_rate_bpm` | `INTEGER` | - | Yes |

Primary key: `(metric_id)`.

Foreign keys:
- `member_id` references `members.member_id`; ON DELETE RESTRICT; mandatory.

CHECK constraints:

`ck_metrics_heart_rate`

```sql
heart_rate_bpm IS NULL OR (heart_rate_bpm > 0 AND heart_rate_bpm <= 300)
```

`ck_metrics_height`

```sql
height_cm IS NULL OR (height_cm > 0 AND height_cm <= 300)
```

`ck_metrics_nonempty`

```sql
weight_kg IS NOT NULL OR height_cm IS NOT NULL OR heart_rate_bpm IS NOT NULL
```

`ck_metrics_weight`

```sql
weight_kg IS NULL OR (weight_kg > 0 AND weight_kg <= 500)
```

Explicit indexes:

```sql
CREATE INDEX ix_health_metrics_member_latest ON health_metrics (member_id, recorded_at DESC, metric_id DESC)
```

### 2.4 Trainer (trainers)

ORM entity: `Trainer`

| Attribute | PostgreSQL type | Key | Nullable |
|---|---|---|---|
| `trainer_id` | `INTEGER` | PK | No |
| `first_name` | `VARCHAR(100)` | - | No |
| `last_name` | `VARCHAR(100)` | - | No |
| `email` | `VARCHAR(255)` | UK | No |
| `specialization` | `VARCHAR(255)` | - | No |

Primary key: `(trainer_id)`.

Alternate unique keys:
- `(email)`

### 2.5 TrainerAvailability (trainer_availability)

ORM entity: `TrainerAvailability`

| Attribute | PostgreSQL type | Key | Nullable |
|---|---|---|---|
| `availability_id` | `INTEGER` | PK | No |
| `trainer_id` | `INTEGER` | FK | No |
| `start_time` | `TIMESTAMP WITHOUT TIME ZONE` | - | No |
| `end_time` | `TIMESTAMP WITHOUT TIME ZONE` | - | No |

Primary key: `(availability_id)`.

Foreign keys:
- `trainer_id` references `trainers.trainer_id`; ON DELETE NO ACTION; mandatory.

CHECK constraints:

`ck_trainer_availability_valid_time`

```sql
end_time > start_time
```

Exclusion constraints:

```sql
CONSTRAINT ex_trainer_availability_no_overlap EXCLUDE USING gist (trainer_id WITH =, tsrange(start_time, end_time, '[)') WITH &&)
```

Explicit indexes:

```sql
CREATE INDEX ix_trainer_availability_trainer_start ON trainer_availability (trainer_id, start_time)
```

### 2.6 PTSession (pt_sessions)

ORM entity: `PTSession`

| Attribute | PostgreSQL type | Key | Nullable |
|---|---|---|---|
| `session_id` | `INTEGER` | PK | No |
| `trainer_id` | `INTEGER` | FK | No |
| `member_id` | `INTEGER` | FK | No |
| `room_id` | `INTEGER` | FK | Yes |
| `start_time` | `TIMESTAMP WITHOUT TIME ZONE` | - | No |
| `end_time` | `TIMESTAMP WITHOUT TIME ZONE` | - | No |
| `status` | `VARCHAR(20)` | - | No |

Primary key: `(session_id)`.

Foreign keys:
- `member_id` references `members.member_id`; ON DELETE NO ACTION; mandatory.
- `room_id` references `rooms.room_id`; ON DELETE RESTRICT; optional.
- `trainer_id` references `trainers.trainer_id`; ON DELETE NO ACTION; mandatory.

CHECK constraints:

`ck_pt_session_status`

```sql
status IN ('scheduled', 'completed', 'cancelled')
```

`ck_pt_session_valid_time`

```sql
end_time > start_time
```

Exclusion constraints:

```sql
CONSTRAINT ex_pt_sessions_member_no_overlap EXCLUDE USING gist (member_id WITH =, tsrange(start_time, end_time, '[)') WITH &&) WHERE (status = 'scheduled')
```

```sql
CONSTRAINT ex_pt_sessions_trainer_no_overlap EXCLUDE USING gist (trainer_id WITH =, tsrange(start_time, end_time, '[)') WITH &&) WHERE (status = 'scheduled')
```

Explicit indexes:

```sql
CREATE INDEX ix_pt_sessions_member_start ON pt_sessions (member_id, start_time)
```

```sql
CREATE INDEX ix_pt_sessions_room_start ON pt_sessions (room_id, start_time)
```

```sql
CREATE INDEX ix_pt_sessions_trainer_start ON pt_sessions (trainer_id, start_time)
```

### 2.7 Room (rooms)

ORM entity: `Room`

| Attribute | PostgreSQL type | Key | Nullable |
|---|---|---|---|
| `room_id` | `INTEGER` | PK | No |
| `name` | `VARCHAR(100)` | UK | No |
| `capacity` | `INTEGER` | - | No |

Primary key: `(room_id)`.

Alternate unique keys:
- `(name)`

CHECK constraints:

`ck_rooms_capacity`

```sql
capacity > 0
```

`ck_rooms_name`

```sql
length(trim(name)) > 0
```

### 2.8 GroupClass (group_classes)

ORM entity: `GroupClass`

| Attribute | PostgreSQL type | Key | Nullable |
|---|---|---|---|
| `class_id` | `INTEGER` | PK | No |
| `name` | `VARCHAR(150)` | - | No |
| `trainer_id` | `INTEGER` | FK | Yes |
| `room_id` | `INTEGER` | FK | Yes |
| `capacity` | `INTEGER` | - | No |
| `start_time` | `TIMESTAMP WITH TIME ZONE` | - | No |
| `end_time` | `TIMESTAMP WITH TIME ZONE` | - | No |
| `status` | `VARCHAR(20)` | - | No |

Primary key: `(class_id)`.

Foreign keys:
- `room_id` references `rooms.room_id`; ON DELETE RESTRICT; optional.
- `trainer_id` references `trainers.trainer_id`; ON DELETE RESTRICT; optional.

CHECK constraints:

`ck_group_classes_capacity`

```sql
capacity > 0
```

`ck_group_classes_name`

```sql
length(trim(name)) > 0
```

`ck_group_classes_status`

```sql
status IN ('scheduled', 'completed', 'cancelled')
```

`ck_group_classes_time`

```sql
end_time > start_time
```

Explicit indexes:

```sql
CREATE INDEX ix_group_classes_room_start ON group_classes (room_id, start_time)
```

```sql
CREATE INDEX ix_group_classes_trainer_start ON group_classes (trainer_id, start_time)
```

### 2.9 ClassAttendance (class_attendance)

ORM entity: `ClassAttendance`

| Attribute | PostgreSQL type | Key | Nullable |
|---|---|---|---|
| `member_id` | `INTEGER` | PK, FK | No |
| `class_id` | `INTEGER` | PK, FK | No |
| `status` | `VARCHAR(20)` | - | No |
| `recorded_at` | `TIMESTAMP WITH TIME ZONE` | - | No |

Primary key: `(member_id, class_id)`.

Foreign keys:
- `class_id` references `group_classes.class_id`; ON DELETE RESTRICT; mandatory.
- `member_id` references `members.member_id`; ON DELETE RESTRICT; mandatory.

CHECK constraints:

`ck_class_attendance_status`

```sql
status IN ('registered', 'attended', 'absent', 'cancelled')
```

Explicit indexes:

```sql
CREATE INDEX ix_class_attendance_class ON class_attendance (class_id)
```

```sql
CREATE INDEX ix_class_attendance_member_status ON class_attendance (member_id, status)
```

### 2.10 Invoice (invoices)

ORM entity: `Invoice`

| Attribute | PostgreSQL type | Key | Nullable |
|---|---|---|---|
| `invoice_id` | `INTEGER` | PK | No |
| `member_id` | `INTEGER` | FK | No |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | - | No |
| `status` | `VARCHAR(20)` | - | No |

Primary key: `(invoice_id)`.

Foreign keys:
- `member_id` references `members.member_id`; ON DELETE RESTRICT; mandatory.

CHECK constraints:

`ck_invoices_status`

```sql
status IN ('unpaid', 'partial', 'paid')
```

### 2.11 InvoiceItem (invoice_items)

ORM entity: `InvoiceItem`

| Attribute | PostgreSQL type | Key | Nullable |
|---|---|---|---|
| `item_id` | `INTEGER` | PK | No |
| `invoice_id` | `INTEGER` | FK | No |
| `description` | `VARCHAR(255)` | - | No |
| `quantity` | `INTEGER` | - | No |
| `unit_price` | `NUMERIC(10, 2)` | - | No |

Primary key: `(item_id)`.

Foreign keys:
- `invoice_id` references `invoices.invoice_id`; ON DELETE CASCADE; mandatory.

CHECK constraints:

`ck_invoice_items_description`

```sql
length(trim(description)) > 0
```

`ck_invoice_items_price`

```sql
unit_price > 0
```

`ck_invoice_items_quantity`

```sql
quantity > 0
```

### 2.12 Payment (payments)

ORM entity: `Payment`

| Attribute | PostgreSQL type | Key | Nullable |
|---|---|---|---|
| `payment_id` | `INTEGER` | PK | No |
| `invoice_id` | `INTEGER` | FK | No |
| `amount` | `NUMERIC(10, 2)` | - | No |
| `payment_method` | `VARCHAR(20)` | - | No |
| `payment_date` | `TIMESTAMP WITH TIME ZONE` | - | No |
| `status` | `VARCHAR(20)` | - | No |

Primary key: `(payment_id)`.

Foreign keys:
- `invoice_id` references `invoices.invoice_id`; ON DELETE RESTRICT; mandatory.

CHECK constraints:

`ck_payments_amount`

```sql
amount > 0
```

`ck_payments_method`

```sql
payment_method IN ('cash', 'credit', 'debit')
```

`ck_payments_status`

```sql
status IN ('completed', 'failed')
```

## 3. Relationship mapping and participation

| Parent relation | Child relation | Foreign key | Parents per child | Children per parent |
|---|---|---|---|---|
| `members` | `fitness_goals` | `member_id` | 1 | 0..N |
| `members` | `health_metrics` | `member_id` | 1 | 0..N |
| `trainers` | `trainer_availability` | `trainer_id` | 1 | 0..N |
| `members` | `pt_sessions` | `member_id` | 1 | 0..N |
| `rooms` | `pt_sessions` | `room_id` | 0..1 | 0..N |
| `trainers` | `pt_sessions` | `trainer_id` | 1 | 0..N |
| `rooms` | `group_classes` | `room_id` | 0..1 | 0..N |
| `trainers` | `group_classes` | `trainer_id` | 0..1 | 0..N |
| `group_classes` | `class_attendance` | `class_id` | 1 | 0..N |
| `members` | `class_attendance` | `member_id` | 1 | 0..N |
| `members` | `invoices` | `member_id` | 1 | 0..N |
| `invoices` | `invoice_items` | `invoice_id` | 1 | 0..N |
| `invoices` | `payments` | `invoice_id` | 1 | 0..N |

## 4. Associative relation

ClassAttendance implements the Member-to-GroupClass
many-to-many relationship.

Its primary key is (member_id, class_id). Both attributes
are also mandatory foreign keys. Status and recorded_at
describe the relationship rather than either parent alone.

## 5. Derived data and database objects

The member_dashboard view is a derived database object,
not an additional base entity. It provides member summary
information without duplicating health history or goals.

The class capacity trigger protects class registration
capacity independently of the CLI.

The btree_gist extension supports PostgreSQL exclusion
constraints used for scheduling integrity.

Primary keys, unique constraints and exclusion constraints
also create supporting PostgreSQL indexes. These are
distinct from explicitly declared ORM indexes.

Invoice totals, balances, goal progress and dashboard
attendance counts are derived rather than stored as
additional base-table attributes.

## 6. Implementation

SQLAlchemy metadata is the authoritative schema definition.
Database initialization creates the relations and installs
the required view and trigger.

This document is generated from the actual ORM metadata.
Regenerate it after any schema modification.
