"""Database schema initialization using SQLAlchemy ORM."""

from sqlalchemy import text

from app.database.base import Base
from app.database.connection import engine
from app.database.member_setup import install_member_view
from app.database.triggers import install_triggers


def init_db() -> None:
    """Create ORM tables and install database views and triggers."""
    import app.models  # noqa: F401

    with engine.begin() as connection:
        connection.execute(
            text("CREATE EXTENSION IF NOT EXISTS btree_gist")
        )

    Base.metadata.create_all(bind=engine)

    install_member_view(engine)

    install_triggers(engine)

    print("Database tables initialized successfully.")
    print("Database views installed successfully.")
    print("Database triggers installed successfully.")


if __name__ == "__main__":
    init_db()