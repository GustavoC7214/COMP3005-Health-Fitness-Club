"""Generate the complete ER diagram from SQLAlchemy metadata."""

import subprocess
from pathlib import Path

from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects import postgresql

import app.models  # noqa: F401
from app.database.base import Base

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "ERD.puml"

ENTITIES = {
    "members": ("Member", "Member Management", "#E8F1FA"),
    "fitness_goals": ("FitnessGoal", "Member Management", "#E8F1FA"),
    "health_metrics": ("HealthMetric", "Member Management", "#E8F1FA"),
    "trainers": ("Trainer", "Trainer Scheduling", "#E8F5E9"),
    "trainer_availability": ("TrainerAvailability", "Trainer Scheduling", "#E8F5E9"),
    "pt_sessions": ("PTSession", "Trainer Scheduling", "#E8F5E9"),
    "rooms": ("Room", "Facilities and Classes", "#FFF3E0"),
    "group_classes": ("GroupClass", "Facilities and Classes", "#FFF3E0"),
    "class_attendance": ("ClassAttendance", "Facilities and Classes", "#FFF3E0"),
    "invoices": ("Invoice", "Billing and Payments", "#F3E8FA"),
    "invoice_items": ("InvoiceItem", "Billing and Payments", "#F3E8FA"),
    "payments": ("Payment", "Billing and Payments", "#F3E8FA"),
}

RELATIONSHIPS = {
    ("members", "fitness_goals"): "sets",
    ("members", "health_metrics"): "records",
    ("members", "pt_sessions"): "books",
    ("members", "class_attendance"): "registers",
    ("members", "invoices"): "receives",
    ("trainers", "trainer_availability"): "provides",
    ("trainers", "pt_sessions"): "conducts",
    ("trainers", "group_classes"): "instructs",
    ("rooms", "pt_sessions"): "hosts",
    ("rooms", "group_classes"): "hosts",
    ("group_classes", "class_attendance"): "tracks",
    ("invoices", "invoice_items"): "contains",
    ("invoices", "payments"): "receives",
}


def generate() -> None:
    """Render entity attributes, keys and relationship cardinalities."""
    tables = Base.metadata.tables
    dialect = postgresql.dialect()

    assert set(tables) == set(ENTITIES), "Entity inventory differs from ORM."

    lines = [
        "@startuml",
        (
            "title Health and Fitness Club Management System\\n"
            "Integrated Entity-Relationship Diagram"
        ),
        "hide circle",
        "hide methods",
        "skinparam linetype polyline",
        "skinparam shadowing false",
        "skinparam backgroundColor white",
        "skinparam defaultFontName Helvetica",
        "skinparam defaultFontSize 13",
        "skinparam ArrowColor #475569",
        "skinparam nodesep 40",
        "skinparam ranksep 65",
        "skinparam roundcorner 8",
        "skinparam classAttributeIconSize 0",
        "top to bottom direction",
        "",
    ]

    for table_name, (entity, _, color) in ENTITIES.items():
        table = tables[table_name]

        unique_columns = {
            next(iter(constraint.columns)).name
            for constraint in table.constraints
            if isinstance(constraint, UniqueConstraint) and len(constraint.columns) == 1
        }

        lines.append(f'entity "{entity}\\n({table_name})" as {entity} {color} {{')

        ordered_columns = [
            *[column for column in table.columns if column.primary_key],
            *[column for column in table.columns if not column.primary_key],
        ]

        primary_section = True

        for column in ordered_columns:
            if not column.primary_key and primary_section:
                lines.append("  --")
                primary_section = False

            tags = []

            if column.primary_key:
                tags.append("PK")

            if column.foreign_keys:
                tags.append("FK")

            if column.name in unique_columns:
                tags.append("UK")

            if column.nullable:
                tags.append("optional")

            datatype = column.type.compile(dialect=dialect)

            datatype = {
                "TIMESTAMP WITHOUT TIME ZONE": "TIMESTAMP",
                "TIMESTAMP WITH TIME ZONE": "TIMESTAMPTZ",
            }.get(datatype, datatype)
            required = "*" if not column.nullable else " "
            suffix = f" <<{', '.join(tags)}>>" if tags else ""

            lines.append(f"  {required} {column.name} : {datatype}{suffix}")

        lines.extend(["}", ""])

    actual_relationships = set()

    for child_name in ENTITIES:
        table = tables[child_name]
        child = ENTITIES[child_name][0]

        for fk in sorted(
            table.foreign_keys,
            key=lambda item: item.parent.name,
        ):
            parent_name = fk.column.table.name
            parent = ENTITIES[parent_name][0]

            pair = (parent_name, child_name)
            actual_relationships.add(pair)

            parent_cardinality = "|o" if fk.parent.nullable else "||"

            lines.append(
                f"{parent} {parent_cardinality}--o{{ {child} : {RELATIONSHIPS[pair]}"
            )

    assert actual_relationships == set(RELATIONSHIPS)

    lines.extend(
        [
            "",
            "legend bottom",
            "PK = Primary key",
            "FK = Foreign key",
            "UK = Unique alternate key",
            "Required attribute (NOT NULL) = *",
            "optional = Nullable attribute",
            "TIMESTAMP = Without time zone (stored as UTC)",
            "TIMESTAMPTZ = With time zone",
            "",
            "Double bar = Exactly one",
            "Circle and bar = Zero or one",
            "Circle and crow's foot = Zero or many",
            "",
            "ClassAttendance has a composite primary key:",
            "(member_id, class_id)",
            "",
            "Blue: Member management",
            "Green: Trainer scheduling",
            "Orange: Facilities and classes",
            "Purple: Billing and payments",
            "endlegend",
            "",
            "@enduml",
        ]
    )

    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Render every diagram format from the current PlantUML source.
    for output_format in ("svg", "png", "pdf"):
        subprocess.run(
            ["plantuml", f"-t{output_format}", str(OUTPUT)],
            check=True,
        )

    # Keep the standalone diagram separate from the submission report.
    OUTPUT.with_suffix(".pdf").replace(OUTPUT.with_name("ERD-diagram.pdf"))

    for filename in ("ERD.svg", "ERD.png", "ERD-diagram.pdf"):
        generated = OUTPUT.parent / filename

        if not generated.is_file() or generated.stat().st_size == 0:
            raise RuntimeError(f"Diagram generation failed: {generated}")

        print(f"Rendered: {generated}")

    print(f"Generated: {OUTPUT}")
    print(f"Entities: {len(tables)}")
    print(f"Relationships: {len(actual_relationships)}")
    print(
        "Attributes:",
        sum(len(table.columns) for table in tables.values()),
    )


if __name__ == "__main__":
    generate()
