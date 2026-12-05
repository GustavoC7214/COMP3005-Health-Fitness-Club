"""Generate relational mapping documentation from ORM metadata."""

from pathlib import Path

from sqlalchemy import (
    CheckConstraint,
    UniqueConstraint,
)
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.schema import CreateIndex

import app.models  # noqa: F401
from app.database.base import Base

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "relational_mapping.md"

ENTITY_NAMES = {
    "members": "Member",
    "fitness_goals": "FitnessGoal",
    "health_metrics": "HealthMetric",
    "trainers": "Trainer",
    "trainer_availability": "TrainerAvailability",
    "pt_sessions": "PTSession",
    "rooms": "Room",
    "group_classes": "GroupClass",
    "class_attendance": "ClassAttendance",
    "invoices": "Invoice",
    "invoice_items": "InvoiceItem",
    "payments": "Payment",
}


def generate() -> None:
    """Write the integrated relational mapping document."""
    tables = Base.metadata.tables
    dialect = postgresql.dialect()

    assert set(tables) == set(ENTITY_NAMES)

    lines = [
        "# Integrated Relational Mapping",
        "",
        "## 1. Mapping overview",
        "",
        "The integrated ER model maps to 12 PostgreSQL relations.",
        "The schema contains 68 attributes and 13 foreign keys.",
        "",
        "Each entity maps to a relation. One-to-many relationships",
        "are implemented using foreign keys on the many side.",
        "Nullable foreign keys represent optional participation.",
        "",
        "ClassAttendance resolves the many-to-many relationship",
        "between Member and GroupClass through a composite primary key.",
        "",
        "The remaining 11 relations use generated integer primary keys.",
        "",
        "InvoiceItem is existence-dependent on Invoice, but uses",
        "its own surrogate primary key rather than a composite key.",
        "",
        "## 2. Relation definitions",
        "",
    ]

    for number, (name, entity) in enumerate(
        ENTITY_NAMES.items(),
        start=1,
    ):
        table = tables[name]

        unique_constraints = [
            constraint
            for constraint in table.constraints
            if isinstance(constraint, UniqueConstraint)
        ]

        unique_columns = {
            next(iter(constraint.columns)).name
            for constraint in unique_constraints
            if len(constraint.columns) == 1
        }

        lines.extend(
            [
                f"### 2.{number} {entity} ({name})",
                "",
                f"ORM entity: `{entity}`",
                "",
                "| Attribute | PostgreSQL type | Key | Nullable |",
                "|---|---|---|---|",
            ]
        )

        for column in table.columns:
            keys = []

            if column.primary_key:
                keys.append("PK")

            if column.foreign_keys:
                keys.append("FK")

            if column.name in unique_columns:
                keys.append("UK")

            datatype = column.type.compile(dialect=dialect)
            key_text = ", ".join(keys) or "-"
            nullable = "Yes" if column.nullable else "No"

            lines.append(
                f"| `{column.name}` | `{datatype}` | {key_text} | {nullable} |"
            )

        primary_key = ", ".join(column.name for column in table.primary_key.columns)

        lines.extend(
            [
                "",
                f"Primary key: `({primary_key})`.",
                "",
            ]
        )

        if unique_constraints:
            lines.append("Alternate unique keys:")

            for constraint in sorted(
                unique_constraints,
                key=lambda item: tuple(item.columns.keys()),
            ):
                columns = ", ".join(constraint.columns.keys())
                lines.append(f"- `({columns})`")

            lines.append("")

        if table.foreign_keys:
            lines.append("Foreign keys:")

            for fk in sorted(
                table.foreign_keys,
                key=lambda item: item.parent.name,
            ):
                deletion = fk.ondelete or "NO ACTION"
                participation = "optional" if fk.parent.nullable else "mandatory"

                lines.append(
                    f"- `{fk.parent.name}` references "
                    f"`{fk.target_fullname}`; "
                    f"ON DELETE {deletion}; {participation}."
                )

            lines.append("")

        checks = sorted(
            (
                constraint
                for constraint in table.constraints
                if isinstance(constraint, CheckConstraint)
            ),
            key=lambda item: str(item.name),
        )

        if checks:
            lines.append("CHECK constraints:")
            lines.append("")

            for constraint in checks:
                lines.extend(
                    [
                        f"`{constraint.name}`",
                        "",
                        "```sql",
                        str(constraint.sqltext),
                        "```",
                        "",
                    ]
                )

        exclusions = sorted(
            (
                constraint
                for constraint in table.constraints
                if isinstance(constraint, ExcludeConstraint)
            ),
            key=lambda item: str(item.name),
        )

        if exclusions:
            lines.append("Exclusion constraints:")
            lines.append("")

            for constraint in exclusions:
                definition = dialect.ddl_compiler(
                    dialect,
                    None,
                ).process(constraint)

                lines.extend(
                    [
                        "```sql",
                        definition,
                        "```",
                        "",
                    ]
                )

        if table.indexes:
            lines.append("Explicit indexes:")
            lines.append("")

            for index in sorted(
                table.indexes,
                key=lambda item: item.name,
            ):
                definition = str(CreateIndex(index).compile(dialect=dialect))

                lines.extend(
                    [
                        "```sql",
                        definition,
                        "```",
                        "",
                    ]
                )

    lines.extend(
        [
            "## 3. Relationship mapping and participation",
            "",
            (
                "| Parent relation | Child relation | Foreign key | "
                "Parents per child | Children per parent |"
            ),
            "|---|---|---|---|---|",
        ]
    )

    for name in ENTITY_NAMES:
        table = tables[name]

        for fk in sorted(
            table.foreign_keys,
            key=lambda item: item.parent.name,
        ):
            parent = fk.column.table.name
            participation = "0..1" if fk.parent.nullable else "1"

            lines.append(
                f"| `{parent}` | `{name}` | "
                f"`{fk.parent.name}` | {participation} | 0..N |"
            )

    lines.extend(
        [
            "",
            "## 4. Associative relation",
            "",
            "ClassAttendance implements the Member-to-GroupClass",
            "many-to-many relationship.",
            "",
            "Its primary key is (member_id, class_id). Both attributes",
            "are also mandatory foreign keys. Status and recorded_at",
            "describe the relationship rather than either parent alone.",
            "",
            "## 5. Derived data and database objects",
            "",
            "The member_dashboard view is a derived database object,",
            "not an additional base entity. It provides member summary",
            "information without duplicating health history or goals.",
            "",
            "The class capacity trigger protects class registration",
            "capacity independently of the CLI.",
            "",
            "The btree_gist extension supports PostgreSQL exclusion",
            "constraints used for scheduling integrity.",
            "",
            "Primary keys, unique constraints and exclusion constraints",
            "also create supporting PostgreSQL indexes. These are",
            "distinct from explicitly declared ORM indexes.",
            "",
            "Invoice totals, balances, goal progress and dashboard",
            "attendance counts are derived rather than stored as",
            "additional base-table attributes.",
            "",
            "## 6. Implementation",
            "",
            "SQLAlchemy metadata is the authoritative schema definition.",
            "Database initialization creates the relations and installs",
            "the required view and trigger.",
            "",
            "This document is generated from the actual ORM metadata.",
            "Regenerate it after any schema modification.",
            "",
        ]
    )

    OUTPUT.write_text("\n".join(lines), encoding="utf-8")

    constraints = [
        constraint for table in tables.values() for constraint in table.constraints
    ]

    print(f"Generated: {OUTPUT}")
    print("Relations:", len(tables))
    print("Attributes:", sum(len(t.columns) for t in tables.values()))
    print("Foreign keys:", sum(len(t.foreign_keys) for t in tables.values()))
    print("Primary keys:", len(tables))
    print(
        "Unique constraints:",
        sum(isinstance(c, UniqueConstraint) for c in constraints),
    )
    print(
        "CHECK constraints:",
        sum(isinstance(c, CheckConstraint) for c in constraints),
    )
    print(
        "Exclusion constraints:",
        sum(isinstance(c, ExcludeConstraint) for c in constraints),
    )
    print(
        "Explicit indexes:",
        sum(len(t.indexes) for t in tables.values()),
    )


if __name__ == "__main__":
    generate()
