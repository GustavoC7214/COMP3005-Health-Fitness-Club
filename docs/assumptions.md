# Integrated System Assumptions

## 1. System scope

The Health and Fitness Club Management System is a PostgreSQL-backed
application implemented using Python and SQLAlchemy.

The application supports three operational roles:

- Members: registration, profile management, fitness goals, health
  history, dashboards, personal training and group class registration.
- Trainers: availability management, personal training scheduling,
  combined schedules and assigned member lookup.
- Administrators: facility scheduling, class management, trainer
  management, attendance recording, invoicing and simulated payments.

The integrated database contains 12 entities, 68 attributes and
13 foreign-key relationships.

The application uses a classroom command-line interface. Role menus
and record ownership checks provide functional separation, but the
system does not implement authenticated user accounts or production
role-based access control.

## 2. Member management

1. Every member has a unique generated identifier.
2. First name, last name, email and date of birth are required.
3. Gender and telephone number are optional.
4. Member emails are normalized and unique.
5. Email validation does not establish ownership of an email address.
6. Members may exist without fitness goals, health measurements,
   bookings, registrations or invoices.
7. Historical records are protected through foreign-key constraints.
8. Member deletion is not exposed as a normal CLI operation.

## 3. Fitness goals

1. Every fitness goal belongs to exactly one member.
2. Members may have multiple goals, including multiple active goals.
3. The implemented goal type is target body weight.
4. Target weight must be greater than zero and no more than 500 kg.
5. Baseline weight is an optional historical snapshot established
   when the goal is created.
6. Editing the target does not replace the original baseline.
7. Target dates are optional and cannot precede the UTC creation date.
8. Goal status is active, completed or abandoned.
9. Reaching a target does not automatically complete a goal.
10. Goal progress is calculated from baseline, target and current
    weight rather than stored as a separate database attribute.
11. Progress is clamped between zero and 100 percent.
12. Missing measurements may make progress unavailable.

## 4. Health history

1. Each health observation belongs to exactly one member.
2. Every observation has its own identifier and timestamp.
3. An observation must contain at least one measurement.
4. Weight is measured in kilograms, height in centimeters and
   heart rate in beats per minute.
5. Weight must be greater than zero and no more than 500 kg.
6. Height must be greater than zero and no more than 300 cm.
7. Heart rate must be between 1 and 300 bpm.
8. These ranges are engineering validation limits, not medical advice.
9. Historical observations are appended rather than overwritten
   through the member service.
10. Backdated observations are permitted, but future observations
    are rejected by the member service.
11. The latest observation is determined by timestamp and then
    measurement identifier.
12. Goal progress uses the latest non-null weight independently
    of the latest general observation.

## 5. Trainers and availability

1. Every trainer has a generated identifier, first name, last name,
   unique email and specialization.
2. Trainers may exist without availability or assigned sessions.
3. Every availability interval belongs to exactly one trainer.
4. Availability intervals must have a positive duration.
5. Availability intervals belonging to the same trainer cannot overlap.
6. Adjacent intervals are permitted.
7. Availability represents a working interval, not a guarantee that
   the entire interval is free from existing bookings.
8. Trainers may conduct both personal training sessions and
   group classes.

## 6. Personal training sessions

1. Every personal training session belongs to exactly one member
   and exactly one trainer.
2. A session may have zero or one assigned room at the schema level.
3. The member booking interface requires room selection.
4. Session start time must precede session end time.
5. New bookings and rescheduled bookings must start in the future.
6. Bookings must fit within trainer availability.
7. Scheduled sessions cannot overlap for the same trainer or member.
8. Room assignments must satisfy capacity and scheduling requirements.
9. Personal training requires room capacity for at least two people.
10. Scheduling services check conflicts with group classes.
11. Sessions have scheduled, completed or cancelled status.
12. Only scheduled sessions can be rescheduled or cancelled.
13. Cancellation changes status rather than deleting history.
14. Member-facing rescheduling and cancellation require the selected
    member to own the session.
15. Ownership checks do not replace authenticated identity verification.

## 7. Rooms and facilities

1. Every room has a generated identifier, unique name and positive
   capacity.
2. A room may host multiple personal training sessions and group
   classes at different times.
3. Conflicting room assignments are rejected by scheduling services.
4. Room capacity must accommodate the activity being scheduled.
5. Room assignments may be absent in the database for compatibility
   with historical and partially assigned records.
6. Equipment maintenance is outside the selected implementation scope.

## 8. Group classes and attendance

1. Every group class has a generated identifier, name, capacity,
   start time, end time and status.
2. Trainer and room assignments are optional at the schema level.
3. Class registration requires an assigned trainer and room.
4. Class capacity must be positive.
5. Class status is scheduled, completed or cancelled.
6. Class registration is represented by ClassAttendance.
7. A member may register for multiple classes.
8. A class may contain multiple members.
9. Each member/class pair has at most one attendance record.
10. Attendance status is registered, attended, absent or cancelled.
11. Registration does not establish actual attendance.
12. Registration requires a future scheduled class with available
    capacity and no conflicting member booking.
13. A PostgreSQL trigger protects class registration capacity.
14. Class updates cannot reduce capacity below active enrollment.
15. Cancelling a class cancels its active registrations.
16. Administrators record attendance for completed classes.
17. Members cannot certify their own attendance.
18. Attendance recording requires an existing non-cancelled
    registration.
19. Administrators may correct an attended or absent outcome.
20. Attendance corrections update the current record; a separate
    attendance revision history is not implemented.
21. The dashboard counts actual past attendance, not registrations.

## 9. Billing and payments

1. Every invoice belongs to exactly one member.
2. An invoice may contain zero or more line items and payment attempts.
3. Every invoice item belongs to exactly one invoice.
4. Every payment belongs to exactly one invoice.
5. Invoice item descriptions must be nonempty.
6. Item quantities and unit prices must be positive.
7. Payment amounts must be positive.
8. Monetary values use fixed-precision decimal types.
9. Supported payment methods are cash, credit and debit.
10. Payment status is completed or failed.
11. Only completed payments contribute to the amount paid.
12. Failed payment attempts remain available as historical records.
13. Invoice status is unpaid, partial or paid.
14. Invoice status is maintained by the billing service.
15. Invoice totals, line subtotals, paid amounts and balances are
    calculated rather than stored as redundant monetary columns.
16. Payments are simulated; no external payment processor is used.
17. Payment and invoice-item operations use transactional validation.

## 10. Time representation

1. UTC is the common scheduling convention.
2. Trainer availability and personal training sessions use PostgreSQL
   TIMESTAMP WITHOUT TIME ZONE, interpreted as UTC.
3. Group classes, health observations, attendance, invoice creation
   and payment timestamps use TIMESTAMP WITH TIME ZONE.
4. Fitness goal creation and update timestamps also use
   TIMESTAMP WITH TIME ZONE.
5. Timezone-aware inputs are normalized when crossing module boundaries.
6. CLI scheduling displays use UTC.
7. The integrated member dashboard uses PT_SESSION_TIMEZONE=UTC
   to interpret personal training timestamps.
8. Scheduling intervals use half-open boundaries, allowing an
   activity to start when another activity ends.

## 11. Integrity and concurrency

1. Primary keys uniquely identify database records.
2. Foreign keys enforce valid references between entities.
3. Unique constraints protect alternate identifiers.
4. CHECK constraints enforce supported values and valid ranges.
5. PostgreSQL exclusion constraints prevent overlapping trainer
   availability and overlapping scheduled personal training sessions.
6. A database trigger protects group class registration capacity.
7. Application services enforce additional cross-table business rules.
8. Scheduling operations use row-level locking to coordinate
   conflicting changes.
9. Transactions commit on successful completion and roll back
   when an operation fails.
10. CLI success messages are displayed after successful transaction
    completion.
11. Application-level rules are not claimed to be enforced against
    arbitrary privileged SQL writes.
12. Concurrency tests cover selected competing scheduling operations;
    they do not constitute a formal proof of deadlock freedom.

## 12. Demonstration and implementation limitations

1. Demonstration records are fictional.
2. Demonstration seeding is intended for an isolated database.
3. Repeated seeding preserves existing demonstration records.
4. A fresh database is recommended before recording the project video.
5. Equipment maintenance, authenticated accounts, external payment
   processing and production deployment are outside the selected scope.
6. The application is an academic implementation rather than a
   production healthcare or financial system.
