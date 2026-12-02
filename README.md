# COMP 3005 - Health and Fitness Club Management System

## Project Overview

The Health and Fitness Club Management System is a
database-driven application developed for COMP 3005
at Carleton University.

The application provides separate command-line interfaces
for members, trainers, and administrative staff.

The system uses PostgreSQL for relational data storage
and SQLAlchemy ORM for database modelling, queries,
and transaction management.

## Technologies

- Python
- PostgreSQL
- SQLAlchemy ORM
- Psycopg
- Python-dotenv
- Pytest
- Ruff
- PlantUML

## System Features

### Member Management

- Member registration.
- Member profile management.
- Fitness goal management.
- Health metric tracking.
- Historical health records.
- Member dashboard.
- Upcoming personal training sessions.
- Group fitness class registration.

### Trainer Management

- Add and view trainer availability.
- Prevent overlapping availability intervals.
- Book personal training sessions.
- Select rooms for personal training sessions.
- Reschedule personal training sessions.
- Cancel personal training sessions.
- View combined personal training and group class schedules.
- Search assigned members by name.
- View assigned members' latest health metrics.
- View assigned members' active fitness goals.
- Prevent conflicting trainer, member, and room bookings.

### Administrative Management

- Room management.
- Room capacity validation.
- Group fitness class management.
- Trainer and room assignments.
- Class registration management.
- Class capacity enforcement.
- Invoice generation.
- Simulated payment processing.
- Billing status management.

## Database Design

The system contains 12 relational database tables:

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
| class_attendance | Member class registrations and attendance |
| invoices | Member invoices |
| invoice_items | Individual invoice charges |
| payments | Payment transaction records |

The database schema is defined programmatically using
SQLAlchemy ORM models.

### Database Integrity

The system implements:

- Primary keys and foreign keys.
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

### Database Trigger

The `trg_class_capacity` trigger prevents group fitness
class registrations from exceeding class capacity.

### Exclusion Constraints

PostgreSQL exclusion constraints prevent:

- Overlapping availability intervals for the same trainer.
- Overlapping scheduled PT sessions for the same trainer.
- Overlapping scheduled PT sessions for the same member.

The PostgreSQL `btree_gist` extension supports these
constraints.

### Scheduling Conflict Protection

Application-level validation prevents conflicting
personal training and group fitness class bookings.

Room validation checks room existence, capacity,
and overlapping reservations.

Concurrent PT room booking protection has been verified
using independent PostgreSQL transactions.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/GustavoC7214/COMP3005-Health-Fitness-Club.git
cd COMP3005-Health-Fitness-Club
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure PostgreSQL

Install PostgreSQL and ensure the database server is running.

Create a database using an existing PostgreSQL account:

```bash
createdb -h localhost -p 5432 -U postgres health_fitness_club
```

Replace `postgres` with your PostgreSQL username if necessary.

### 5. Configure environment variables

Copy the example environment configuration:

```bash
cp .env.example .env
```

Update `.env` with your PostgreSQL connection settings:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=health_fitness_club
DB_USER=postgres
DB_PASSWORD=
PT_SESSION_TIMEZONE=UTC
```

The database username and password must match your
local PostgreSQL configuration.

Do not commit `.env` or database credentials.

### 6. Initialize the database

```bash
python main.py --init-db
```

This creates the database tables, installs the required
database view and trigger, and configures the PostgreSQL
extension required by the exclusion constraints.

The configured PostgreSQL account must have the necessary
permissions to perform these operations.

Use a fresh database for initial setup. Database
initialization is not a schema migration mechanism.

### 7. Populate demonstration data

```bash
python main.py --seed-demo
python main.py --seed-admin-demo
```

These commands populate demonstration records for
testing the application.

### 8. Launch the application

```bash
python main.py
```

The main menu provides access to:

1. Member Management
2. Trainer Management
3. Administrative Management
0. Exit

## Running Tests

Create a separate PostgreSQL test database:

```bash
createdb -h localhost -p 5432 -U postgres health_fitness_club_test
```

Configure the test database connection:

```bash
export TEST_DATABASE_URL="postgresql+psycopg://postgres@localhost:5432/health_fitness_club_test"
```

Adjust the connection URL to match your local PostgreSQL
username, password, and database configuration.

The test database must be separate from the application
database.

Run the complete test suite:

```bash
python -m pytest tests/ -q -rs
```

Run the trainer-specific tests:

```bash
python -m pytest \
    tests/test_trainers.py \
    tests/test_trainer_cli.py \
    tests/test_trainer_schedule.py \
    tests/test_scheduling_integration.py -q
```

### Test Results

The final integration regression reported:

| Result | Count |
|---|---:|
| Passed | 275 |
| Failed | 0 |
| Skipped | 2 |

The two skipped tests are optional PostgreSQL checks
that require the `PG_SINGLE_BIN` environment variable.

The trainer-related test suite contains 97 tests,
including cross-module integration and concurrent
room booking verification.

## Code Quality

The project uses Ruff for linting and formatting.

Run linting checks:

```bash
python -m ruff check .
```

Check formatting:

```bash
python -m ruff format --check .
```

All 52 Python files passed the final repository-wide
linting and formatting checks.

## Project Structure

```text
COMP3005-Health-Fitness-Club/
├── app/
│   ├── admin/
│   ├── database/
│   ├── members/
│   ├── models/
│   └── trainers/
├── docs/
├── tests/
├── .env.example
├── .gitignore
├── main.py
├── README.md
└── requirements.txt
```

## Documentation

The `docs/` directory contains database design diagrams
and implementation documentation.

Trainer module documentation is available at:

[Trainer Management and Scheduling](docs/trainer_module.md)

## Team Responsibilities

### Member 1 - Member Management

Responsible for member profiles, fitness goals,
health metrics, member dashboards, and related
database operations.

### Member 2 - Trainers and Scheduling

Responsible for trainer models, availability management,
personal training scheduling, combined trainer schedules,
assigned member lookup, scheduling conflict validation,
and trainer integration testing.

### Member 3 - Administrative Management

Responsible for room management, group fitness classes,
class capacity enforcement, billing, payments,
and administrative database operations.

## Timestamp Convention

Trainer scheduling inputs are interpreted as UTC.

Trainer availability and personal training timestamps
are stored as timezone-naive UTC values.

Group fitness class timestamps are timezone-aware.

The application normalizes timestamps when constructing
combined trainer schedules.

## Scope and Limitations

The application uses role-specific command-line menus
rather than authenticated user accounts.

Payments are simulated and do not connect to external
payment processing services.

The trainer CLI requires room selection for PT bookings,
while the underlying service supports optional room
assignments for compatibility.

Concurrent PT room booking has been tested.
Concurrency safety for every administrative scheduling
operation has not been exhaustively verified.

## Course Information

- Course: COMP 3005 - Database Systems
- Institution: Carleton University
- Project: Health and Fitness Club Management System