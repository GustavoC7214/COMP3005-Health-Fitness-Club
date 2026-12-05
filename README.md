# COMP 3005 - Health and Fitness Club Management System

## Project Overview

The Health and Fitness Club Management System is a
database-driven application developed for COMP 3005
at Carleton University.

The application provides separate command-line interfaces
for members, trainers, and administrative staff.

PostgreSQL provides relational data storage, while SQLAlchemy
ORM provides entity mapping, database queries, persistence,
and transaction management.

## Technologies

- Python
- PostgreSQL
- SQLAlchemy ORM
- Psycopg
- Python-dotenv
- Pytest
- Ruff

Documentation generation additionally uses PlantUML,
Graphviz, ReportLab, and pypdf.

## System Features

### Member Management

- Register new members.
- View and update member profiles.
- Create and manage fitness goals.
- Record health measurements without overwriting history.
- Retrieve historical health measurements.
- View a personalized dashboard containing:
  - Latest health measurements.
  - Active fitness goals.
  - Past attended class count.
  - Upcoming personal training sessions.
- View and register for group fitness classes.
- Browse available trainers.
- View trainer availability.
- Book personal training sessions with room selection.
- View personal training booking history.
- Reschedule personal training sessions.
- Cancel personal training sessions.
- Prevent modification of another member's PT sessions
  through the member scheduling interface.

### Trainer Management

- Add and view trainer availability.
- Reject invalid and overlapping availability intervals.
- Book personal training sessions.
- Select rooms for personal training sessions.
- Reschedule and cancel scheduled PT sessions.
- Reject PT bookings and rescheduling into the past.
- View combined personal training and group class schedules.
- Search assigned members using case-insensitive name matching.
- View assigned members' latest health measurements.
- View assigned members' active fitness goals.
- Prevent conflicting trainer, member, and room bookings.
- Provide read-only access to assigned member health information.

### Administrative Management

- Create and list rooms.
- Assign rooms to personal training sessions and group classes.
- Validate room capacity and scheduling conflicts.
- Create, view, update, complete, and cancel group fitness classes.
- Assign trainers and rooms to group classes.
- Manage class registrations and enforce class capacity.
- View class rosters.
- Record and correct attendance for completed classes.
- Create and list trainers.
- Generate member invoices.
- Add individual invoice charges.
- Record simulated successful and failed payments.
- Calculate invoice totals, completed payments, and balances.
- Maintain unpaid, partial, and paid invoice statuses.

## Database Design

The integrated database contains 12 entities, 13 foreign-key
relationships, and 68 mapped attributes.

| Table | Description |
|---|---|
| members | Member profiles |
| fitness_goals | Member fitness goals |
| health_metrics | Historical health measurements |
| trainers | Trainer profiles |
| trainer_availability | Trainer availability intervals |
| pt_sessions | Personal training appointments |
| rooms | Training and fitness rooms |
| group_classes | Group fitness classes |
| class_attendance | Member registrations and attendance |
| invoices | Member invoices |
| invoice_items | Individual invoice charges |
| payments | Payment transaction records |

The ClassAttendance entity resolves the many-to-many
relationship between members and group fitness classes
using a composite primary key.

The database schema is defined programmatically using
SQLAlchemy ORM models. All 12 relations satisfy Third
Normal Form under the documented functional dependencies.

### Entity-Relationship Diagram and Report

The complete database design and implementation report is
available here:

**[Final Database Design Report (ERD.pdf)](docs/ERD.pdf)**

The report includes:

- Integrated entity-relationship diagram.
- Entity attributes, keys, and participation constraints.
- System assumptions.
- Relational mapping.
- Functional dependencies and normalization analysis.
- SQLAlchemy ORM implementation and code examples.
- Verification and demonstration information.

A standalone version of the diagram is available as
[PDF](docs/ERD-diagram.pdf),
[SVG](docs/ERD.svg), and
[PNG](docs/ERD.png).

### Database Integrity

The system implements:

- Primary and foreign keys.
- Composite primary keys.
- Unique constraints.
- Check constraints.
- PostgreSQL exclusion constraints.
- Database indexes.
- Transaction management.
- Row-level locking.
- A database view.
- A database trigger.

### Database View

The `member_dashboard` view supports member dashboard
information retrieval.

Additional ORM queries retrieve attendance counts,
active goals, and upcoming personal training sessions.

The view definition is stored in `sql/views.sql`.

### Database Trigger

The `trg_class_capacity` trigger prevents group fitness
class registrations from exceeding class capacity.

The trigger is installed programmatically during database
initialization.

### Exclusion Constraints

PostgreSQL exclusion constraints prevent:

- Overlapping availability intervals for the same trainer.
- Overlapping scheduled PT sessions for the same trainer.
- Overlapping scheduled PT sessions for the same member.

The PostgreSQL `btree_gist` extension supports these
constraints.

### Scheduling Conflict Protection

Application-level validation coordinates personal training
sessions, group classes, trainer availability, member
schedules, and room reservations.

Row-level locking protects shared scheduling resources
during transactional operations.

Concurrent integration tests cover:

- Competing PT bookings for the same room.
- PT rescheduling versus group class registration.
- Group class updates versus PT booking.
- Competing registrations for the final class spot.

These tests verify specific concurrent scenarios rather
than proving correctness for every possible transaction
interleaving.

## Installation and Setup

### 1. Prerequisites

Install:

- Python 3.11 or newer.
- PostgreSQL with a running database server.
- Git.

The integrated regression was verified using Python 3.14
and PostgreSQL 18.

The configured PostgreSQL account must have permission to
create tables, indexes, views, triggers, and the required
extension.

### 2. Clone the repository

```bash
git clone https://github.com/GustavoC7214/COMP3005-Health-Fitness-Club.git
cd COMP3005-Health-Fitness-Club
```

### 3. Create a virtual environment

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Create a PostgreSQL database

```bash
createdb -h localhost -p 5432 -U postgres health_fitness_club
```

Replace `postgres` with your PostgreSQL username.

Alternatively, create the database using pgAdmin or another
PostgreSQL administration tool.

### 6. Configure environment variables

macOS or Linux:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Update `.env` to match your local PostgreSQL configuration:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=health_fitness_club
DB_USER=postgres
DB_PASSWORD=
PT_SESSION_TIMEZONE=UTC
```

Do not commit `.env` or database credentials.

### 7. Initialize the database

```bash
python main.py --init-db
```

Initialization:

1. Installs the required PostgreSQL extension.
2. Creates the registered SQLAlchemy ORM tables.
3. Creates database constraints and indexes.
4. Installs the member dashboard view.
5. Installs the class capacity trigger.

Initialization can be repeated without replacing existing
application records.

Use a fresh database for initial setup. Initialization
is not a general-purpose schema migration mechanism.

### 8. Populate demonstration data

For a complete integrated demonstration, run:

```bash
python main.py --seed-trainer-demo
```

This command includes member and administrative
demonstration data and adds personal training examples.

A freshly initialized and seeded database contains:

| Table | Demonstration records |
|---|---:|
| members | 3 |
| fitness_goals | 1 |
| health_metrics | 2 |
| trainers | 2 |
| trainer_availability | 5 |
| pt_sessions | 3 |
| rooms | 3 |
| group_classes | 7 |
| class_attendance | 8 |
| invoices | 3 |
| invoice_items | 3 |
| payments | 3 |
| Total | 43 |

The personal training examples include scheduled,
cancelled, and completed sessions.

The invoice examples include unpaid, partially paid,
and fully paid invoices.

The seed command prints identifiers for the demonstration
records. Use these identifiers when navigating the menus.

The original module-specific seed commands remain available:

```bash
python main.py --seed-demo
python main.py --seed-admin-demo
```

Running all three seed commands is not necessary for the
integrated demonstration.

The seed functions are designed to avoid duplicating their
existing demonstration records when rerun.

Use a fresh demonstration database before recording the
project video. Existing fixture dates and modified booking
statuses are not automatically reset.

### 9. Launch the application

```bash
python main.py
```

The main menu provides access to:

```text
=== Health & Fitness Club Management ===
1. Member Management
2. Trainer Management
3. Administrative Management
0. Exit
```

Each management role provides its own operations and
navigation menus.

### Command-Line Options

```bash
python main.py --help
```

| Option | Purpose |
|---|---|
| `--init-db` | Initialize database tables, views, and triggers |
| `--seed-demo` | Populate member demonstration data |
| `--seed-admin-demo` | Populate administrative demonstration data |
| `--seed-trainer-demo` | Populate integrated demonstration data |
| No arguments | Launch the interactive application |

## Running Tests

### 1. Create a separate test database

```bash
createdb -h localhost -p 5432 -U postgres health_fitness_club_test
```

The test database must be separate from the application
database.

### 2. Configure the test connection

macOS or Linux:

```bash
export TEST_DATABASE_URL="postgresql+psycopg://postgres@localhost:5432/health_fitness_club_test"
```

Windows PowerShell:

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://postgres@localhost:5432/health_fitness_club_test"
```

Adjust the username, password, host, and database name to
match your local configuration.

URL-encode special characters in passwords.

The test account must have permission to create and remove
isolated test schemas and install the required extension.

### 3. Enable PostgreSQL single-user tests

Two additional PostgreSQL smoke tests require the path to
the PostgreSQL server executable.

For PostgreSQL 18 installed using Homebrew:

```bash
export PG_SINGLE_BIN="$(brew --prefix postgresql@18)/bin/postgres"
```

For other installations, set `PG_SINGLE_BIN` to the
absolute path of the installed PostgreSQL server executable.

The smoke tests also require the associated PostgreSQL
installation utilities and permission to initialize a
temporary database cluster.

If this variable is not configured, the two single-user
tests are skipped.

### 4. Run the complete test suite

```bash
python -m pytest tests/ -q -rs --tb=short
```

### 5. Run module-specific tests

Member management:

```bash
python -m pytest \
    tests/test_members.py \
    tests/test_member_validation.py \
    tests/test_member_cli.py \
    tests/test_member_attendance.py \
    tests/test_member_pt.py \
    tests/test_member_pt_cli.py \
    tests/test_member_trainer_integration.py -q
```

Trainer management and scheduling:

```bash
python -m pytest \
    tests/test_trainers.py \
    tests/test_trainer_cli.py \
    tests/test_trainer_schedule.py \
    tests/test_scheduling_integration.py \
    tests/test_trainer_setup.py -q
```

Administrative management:

```bash
python -m pytest \
    tests/test_admin.py \
    tests/test_admin_personnel.py \
    tests/test_admin_personnel_cli.py -q
```

### Integrated Regression Results

The integrated regression on December 5, 2026 reported:

| Result | Count |
|---|---:|
| Passed | 392 |
| Failed | 0 |
| Skipped | 0 |

Both PostgreSQL single-user smoke tests were enabled.

The regression covers ORM persistence, database constraints,
input validation, role-specific menus, scheduling conflicts,
concurrent transactions, attendance, billing, demonstration
data, and cross-module integration.

## Code Quality

The project uses Ruff for linting and formatting.

```bash
python -m ruff check .
python -m ruff format --check .
```

The integrated audit passed repository-wide Ruff linting
and formatting checks, with 73 files already formatted.

## Project Structure

```text
COMP3005-Health-Fitness-Club/
├── app/
│   ├── admin/
│   ├── database/
│   ├── members/
│   ├── models/
│   ├── trainers/
│   └── utils/
├── docs/
│   ├── contributions/
│   ├── ERD.pdf
│   ├── ERD-diagram.pdf
│   ├── ERD.puml
│   ├── ERD.png
│   ├── ERD.svg
│   ├── assumptions.md
│   ├── normalization.md
│   ├── orm_usage.md
│   ├── relational_mapping.md
│   └── trainer_module.md
├── scripts/
│   ├── generate_erd.py
│   ├── generate_relational_mapping.py
│   └── generate_report.py
├── sql/
│   └── views.sql
├── tests/
├── .env.example
├── .gitignore
├── main.py
├── README.md
├── requirements.txt
└── requirements-docs.txt
```

### Application Architecture

- `app/models/`: SQLAlchemy ORM entities and constraints.
- `app/database/`: Database configuration, initialization,
  triggers, views, and demonstration data.
- `app/members/`: Member services, queries, and menus.
- `app/trainers/`: Trainer services, queries, scheduling,
  and menus.
- `app/admin/`: Administrative services, queries, and menus.
- `app/utils/`: Shared input validation.
- `tests/`: Unit, integration, concurrency, CLI, and SQL tests.
- `scripts/`: Database documentation generation.
- `docs/`: Integrated report and supporting documentation.

## Documentation

### Integrated Documentation

| Document | Description |
|---|---|
| [ERD.pdf](docs/ERD.pdf) | Complete database design and implementation report |
| [System Assumptions](docs/assumptions.md) | Business rules and implementation assumptions |
| [Relational Mapping](docs/relational_mapping.md) | Relations, keys, constraints, and indexes |
| [Normalization](docs/normalization.md) | Functional dependencies and 3NF analysis |
| [ORM Implementation](docs/orm_usage.md) | SQLAlchemy mappings, queries, and transactions |
| [Trainer Module](docs/trainer_module.md) | Trainer scheduling and integration documentation |
| [Team Contributions](docs/contributions/README.md) | Individual responsibilities and contribution records |
| [Member 1 Contributions](docs/contributions/member1/README.md) | Member management and original design documentation |
| [Member 2 Contributions](docs/contributions/member2/README.md) | Trainer management, scheduling, integration, and final audit |
| [Member 3 Contributions](docs/contributions/member3/README.md) | Administrative management, rooms, classes, and billing |

Historical contribution records describe earlier development
milestones and should not be interpreted as the current
integrated implementation or regression results.

### Regenerating Database Documentation

The generated report and diagrams are included in the
repository. Regeneration is not required to run the
application.

Install the optional documentation dependencies:

```bash
python -m pip install -r requirements-docs.txt
```

Install PlantUML and Graphviz.

For macOS using Homebrew:

```bash
brew install plantuml graphviz
```

Regenerate the relational mapping from the ORM metadata:

```bash
python -m scripts.generate_relational_mapping
```

Regenerate the ER diagram and complete PDF report:

```bash
python -m scripts.generate_report
```

The report generator automatically regenerates the ER
diagram before assembling the final report.

The resulting files are written to `docs/`.

## Demonstration Video

**Video URL: PENDING**

The final demonstration will cover:

- Integrated entity-relationship diagram and assumptions.
- Relational mapping and normalization.
- SQLAlchemy ORM entity definitions.
- Database initialization and demonstration data.
- Member management operations.
- Trainer management and scheduling operations.
- Administrative management operations.
- Successful operations and rejected invalid requests.
- Database constraints and application architecture.

The final publicly accessible or unlisted video URL must
be added to this README and the generated PDF report
before submission.

## Team Responsibilities

### Member 1 - Member Management

**GitHub username:** BensonDing

Responsible for member profiles, fitness goals, health
measurements, member dashboards, attendance data modelling,
and related database operations.

[Detailed Member 1 Contributions](docs/contributions/member1/README.md)

### Member 2 - Trainers, Scheduling and System Integration

**GitHub username:** GustavoC7214

Responsible for the initial repository structure,
trainer models, availability management, personal
training scheduling, combined trainer schedules,
assigned member lookup, scheduling conflict validation,
and trainer integration testing.

Additionally responsible for the final integrated
system audit, including:

- Cross-module scheduling integrity corrections.
- Member-facing personal training scheduling.
- Administrative trainer management and attendance additions.
- CLI consistency and transaction handling.
- Integrated demonstration data.
- Expanded regression testing.
- Integrated ER diagram and database design report.
- Integrated relational mapping and normalization.
- SQLAlchemy ORM implementation documentation.
- Independent installation and verification.
- Final documentation consolidation.

[Detailed Member 2 Contributions](docs/contributions/member2/README.md)

### Member 3 - Administrative Management

**GitHub username:** dhiks

Responsible for room management, group fitness classes,
class registration integration, class capacity enforcement,
billing, payments, administrative menus, and related
database operations and tests.

[Detailed Member 3 Contributions](docs/contributions/member3/README.md)

### Shared Integration

The team collaborated through shared database models,
service interfaces, scheduling validation, integration
tests, and repository merges.

The original module contributions are distinguished
from subsequent extensions introduced during the final
integration audit.

See the [complete team contribution overview](docs/contributions/README.md)
for the responsibility matrix and individual contribution records.

## Timestamp Convention

Scheduling inputs are interpreted as UTC.

Trainer availability and personal training timestamps
are stored as timezone-naive UTC values.

Group classes and other timestamped records use
timezone-aware database fields where specified by the
ORM models.

The application normalizes timestamps when comparing
schedules and displays scheduling times in UTC.

Set `PT_SESSION_TIMEZONE=UTC` for member dashboard
integration.

## Scope and Limitations

- The application uses role-specific command-line menus
  rather than authenticated user accounts.
- Member and trainer identifiers scope application
  operations but do not provide authenticated authorization.
- Payments are simulated and do not contact external
  payment processing services.
- Equipment maintenance is outside the selected scope.
- The PT booking service permits optional room assignments
  for compatibility, while the member and trainer booking
  interfaces require room selection.
- Trainer availability represents working intervals,
  not guaranteed unoccupied appointment slots.
- Attendance corrections update the existing attendance
  record rather than maintaining a separate revision history.
- Concurrent scheduling tests verify specific scenarios;
  every possible transaction interleaving has not been
  exhaustively verified.
- Database initialization is not a schema migration system.
- Demonstration data is intended for development and
  evaluation rather than production use.

## Course Information

- Course: COMP 3005 - Database Systems
- Institution: Carleton University
- Project: Health and Fitness Club Management System
