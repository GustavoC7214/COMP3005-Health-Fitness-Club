"""PostgreSQL triggers for database integrity."""

from sqlalchemy import text
from sqlalchemy.engine import Engine


CLASS_CAPACITY_FUNCTION = """
                          CREATE OR REPLACE FUNCTION enforce_class_capacity()
RETURNS TRIGGER AS $$
DECLARE
                          maximum_capacity INTEGER;
    current_enrollment INTEGER;
    class_status VARCHAR;
                          BEGIN
    -- Cancelled registrations do not occupy a space.
    IF NEW.status = 'cancelled' THEN
        RETURN NEW;
                          END IF;

    -- Updates that do not add a new occupied space are allowed.
    IF TG_OP = 'UPDATE' THEN
        IF OLD.status <> 'cancelled'
           AND OLD.class_id = NEW.class_id THEN
            RETURN NEW;
                          END IF;
                          END IF;

    -- Lock the class to prevent concurrent overbooking.
                          SELECT capacity, status
                          INTO maximum_capacity, class_status
                          FROM group_classes
                          WHERE class_id = NEW.class_id
                              FOR UPDATE;

                          IF NOT FOUND THEN
        RAISE EXCEPTION 'Group class does not exist.';
                          END IF;

    IF NEW.status = 'registered' AND class_status <> 'scheduled' THEN
        RAISE EXCEPTION 'Class is not open for registration.';
    END IF;

                          SELECT COUNT(*)
                          INTO current_enrollment
                          FROM class_attendance
                          WHERE class_id = NEW.class_id
                            AND status <> 'cancelled';

                          IF current_enrollment >= maximum_capacity THEN
        RAISE EXCEPTION
            'Class capacity exceeded. Maximum capacity is %.',
            maximum_capacity;
                          END IF;

                          RETURN NEW;
                          END;
$$ LANGUAGE plpgsql; \
                          """


DROP_CLASS_CAPACITY_TRIGGER = """
DROP TRIGGER IF EXISTS trg_class_capacity
ON class_attendance;
"""


CREATE_CLASS_CAPACITY_TRIGGER = """
                                CREATE TRIGGER trg_class_capacity
                                    BEFORE INSERT OR UPDATE
                                                         ON class_attendance
                                                         FOR EACH ROW
                                                         EXECUTE FUNCTION enforce_class_capacity(); \
                                """


def install_triggers(engine: Engine) -> None:
    """Install all required PostgreSQL triggers."""

    with engine.begin() as connection:

        connection.execute(
            text(CLASS_CAPACITY_FUNCTION)
        )

        connection.execute(
            text(DROP_CLASS_CAPACITY_TRIGGER)
        )

        connection.execute(
            text(CREATE_CLASS_CAPACITY_TRIGGER)
        )