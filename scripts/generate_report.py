"""Generate the integrated database design submission report."""

import argparse
import re
import subprocess
import sys
from html import escape
from io import BytesIO
from pathlib import Path
from textwrap import wrap
from urllib.parse import urlparse

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    LongTable,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUTPUT = DOCS / "ERD.pdf"

NAVY = colors.HexColor("#173653")
BLUE = colors.HexColor("#25476B")
GRAY = colors.HexColor("#475569")
LIGHT = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#CBD5E1")

PAGE_WIDTH, PAGE_HEIGHT = letter
MARGIN = 48
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN - 12

DOCUMENTS = [
    ("2. System Assumptions", "assumptions.md"),
    ("3. Relational Mapping", "relational_mapping.md"),
    ("4. Database Normalization", "normalization.md"),
    ("5. SQLAlchemy ORM Implementation", "orm_usage.md"),
]

STYLES = getSampleStyleSheet()

STYLES.add(
    ParagraphStyle(
        name="ReportBody",
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        spaceAfter=7,
        textColor=colors.HexColor("#1E293B"),
        splitLongWords=True,
    )
)

STYLES.add(
    ParagraphStyle(
        name="ReportTitle",
        fontName="Helvetica-Bold",
        fontSize=26,
        leading=32,
        textColor=NAVY,
        spaceAfter=18,
    )
)

STYLES.add(
    ParagraphStyle(
        name="SectionTitle",
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=25,
        textColor=NAVY,
        spaceAfter=18,
        keepWithNext=True,
    )
)

STYLES.add(
    ParagraphStyle(
        name="ReportH2",
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=BLUE,
        spaceBefore=13,
        spaceAfter=8,
        keepWithNext=True,
    )
)

STYLES.add(
    ParagraphStyle(
        name="ReportH3",
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=NAVY,
        spaceBefore=10,
        spaceAfter=6,
        keepWithNext=True,
    )
)

STYLES.add(
    ParagraphStyle(
        name="ReportSmall",
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=GRAY,
        spaceAfter=7,
    )
)

STYLES.add(
    ParagraphStyle(
        name="ReportList",
        parent=STYLES["ReportBody"],
        leftIndent=18,
        firstLineIndent=-12,
        spaceAfter=4,
    )
)

STYLES.add(
    ParagraphStyle(
        name="ReportCode",
        fontName="Courier",
        fontSize=7.5,
        leading=10,
        leftIndent=8,
        rightIndent=8,
        spaceBefore=5,
        spaceAfter=10,
        backColor=LIGHT,
        borderPadding=6,
    )
)

STYLES.add(
    ParagraphStyle(
        name="ReportCell",
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#1E293B"),
        splitLongWords=True,
    )
)

STYLES.add(
    ParagraphStyle(
        name="ReportTableHeader",
        parent=STYLES["ReportCell"],
        fontName="Helvetica-Bold",
        textColor=colors.white,
    )
)

STYLES.add(
    ParagraphStyle(
        name="ReportMetric",
        fontName="Helvetica-Bold",
        fontSize=25,
        leading=30,
        textColor=NAVY,
        alignment=TA_CENTER,
    )
)

STYLES.add(
    ParagraphStyle(
        name="ReportMetricLabel",
        parent=STYLES["ReportSmall"],
        alignment=TA_CENTER,
    )
)


def inline_markdown(value: str) -> str:
    """Convert supported inline Markdown to ReportLab markup."""
    value = escape(value)

    value = re.sub(
        r"`([^`]+)`",
        r'<font name="Courier">\1</font>',
        value,
    )

    value = re.sub(
        r"\*\*(.+?)\*\*",
        r"<b>\1</b>",
        value,
    )

    return value


def paragraph(value: str, style: str = "ReportBody") -> Paragraph:
    """Create a safely escaped paragraph."""
    return Paragraph(inline_markdown(value), STYLES[style])


def table_cells(line: str) -> list[str]:
    """Extract Markdown table cells."""
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_table_separator(line: str) -> bool:
    """Identify Markdown table alignment rows."""
    cells = table_cells(line)

    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells)


def make_table(rows: list[list[str]]) -> LongTable:
    """Create a wrapped table with repeating column headers."""
    columns = len(rows[0])

    if any(len(row) != columns for row in rows):
        raise ValueError(f"Inconsistent table columns: {rows[0]}")

    header = rows[0]

    if header == [
        "Attribute",
        "PostgreSQL type",
        "Key",
        "Nullable",
    ]:
        weights = [0.32, 0.35, 0.20, 0.13]
    else:
        weights = [
            min(
                36,
                max(10, max(len(row[i]) for row in rows)),
            )
            for i in range(columns)
        ]

    total = sum(weights)
    widths = [CONTENT_WIDTH * weight / total for weight in weights]

    data = [
        [
            paragraph(
                cell,
                "ReportTableHeader" if index == 0 else "ReportCell",
            )
            for cell in row
        ]
        for index, row in enumerate(rows)
    ]

    table = LongTable(
        data,
        colWidths=widths,
        repeatRows=1,
        hAlign="LEFT",
    )

    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BLUE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [colors.white, LIGHT],
                ),
                ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
            ]
        )
    )

    return table


def code_block(lines: list[str]) -> Preformatted:
    """Wrap long code lines without removing their content."""
    output = []

    for line in lines:
        if len(line) <= 96:
            output.append(line)
        else:
            output.extend(
                wrap(
                    line,
                    width=96,
                    subsequent_indent="    ",
                    replace_whitespace=False,
                    drop_whitespace=False,
                    break_long_words=True,
                    break_on_hyphens=False,
                )
            )

    return Preformatted(
        "\n".join(output),
        STYLES["ReportCode"],
    )


def markdown_story(source: str) -> list:
    """Convert project Markdown into report flowables."""
    lines = source.splitlines()
    story = []
    buffer = []
    index = 0

    def flush() -> None:
        if buffer:
            story.append(paragraph(" ".join(buffer)))
            buffer.clear()

    while index < len(lines):
        line = lines[index]
        stripped = line.strip()

        if not stripped:
            flush()
            index += 1
            continue

        if stripped.startswith("```"):
            flush()
            index += 1
            code = []

            while index < len(lines):
                if lines[index].strip().startswith("```"):
                    break

                code.append(lines[index])
                index += 1

            if index == len(lines):
                raise ValueError("Unclosed Markdown code fence.")

            story.append(code_block(code))
            index += 1
            continue

        if stripped.startswith("|"):
            flush()
            rows = []

            while index < len(lines):
                current = lines[index].strip()

                if not current.startswith("|"):
                    break

                if not is_table_separator(current):
                    rows.append(table_cells(current))

                index += 1

            if rows:
                story.append(make_table(rows))
                story.append(Spacer(1, 10))

            continue

        heading = re.match(r"^(#{1,6})\s+(.+)$", stripped)

        if heading:
            flush()
            level = len(heading.group(1))

            if level > 1:
                style = "ReportH2" if level == 2 else "ReportH3"
                story.append(paragraph(heading.group(2), style))

            index += 1
            continue

        if re.fullmatch(r"[-*_]{3,}", stripped):
            flush()
            story.append(Spacer(1, 8))
            index += 1
            continue

        item = re.match(r"^(-|\*|\d+\.)\s+(.+)$", stripped)

        if item:
            flush()
            marker = item.group(1)
            content = item.group(2)
            index += 1

            while index < len(lines):
                continuation = lines[index]

                if not continuation.strip():
                    break

                if not continuation.startswith("  "):
                    break

                if re.match(
                    r"^\s*(-|\*|\d+\.)\s+",
                    continuation,
                ):
                    break

                content += " " + continuation.strip()
                index += 1

            marker = "\u2022" if marker in ("-", "*") else marker

            story.append(
                paragraph(
                    f"{marker} {content}",
                    "ReportList",
                )
            )
            continue

        buffer.append(stripped)
        index += 1

    flush()

    return story


def page_decoration(canvas, document) -> None:
    """Draw the academic report header and footer."""
    canvas.saveState()

    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.6)

    canvas.line(
        MARGIN,
        PAGE_HEIGHT - 36,
        PAGE_WIDTH - MARGIN,
        PAGE_HEIGHT - 36,
    )

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GRAY)

    canvas.drawString(
        MARGIN,
        PAGE_HEIGHT - 28,
        "COMP 3005 | Health and Fitness Club Management System",
    )

    canvas.line(
        MARGIN,
        35,
        PAGE_WIDTH - MARGIN,
        35,
    )

    canvas.drawString(
        MARGIN,
        23,
        "Database Design and Implementation Report",
    )

    canvas.restoreState()


def build_pages(story: list) -> BytesIO:
    """Render a report section into an in-memory PDF."""
    stream = BytesIO()

    document = SimpleDocTemplate(
        stream,
        pagesize=letter,
        rightMargin=MARGIN,
        leftMargin=MARGIN,
        topMargin=52,
        bottomMargin=50,
        title="Health and Fitness Club Management System",
        author="COMP 3005 Project Team",
        allowSplitting=True,
    )

    document.build(
        story,
        onFirstPage=page_decoration,
        onLaterPages=page_decoration,
    )

    stream.seek(0)

    return stream


def cover_story() -> list:
    """Create the report cover page."""
    story = [
        Spacer(1, 45),
        paragraph("CARLETON UNIVERSITY", "ReportSmall"),
        Spacer(1, 18),
        paragraph(
            "Health and Fitness Club Management System",
            "ReportTitle",
        ),
        paragraph(
            "Database Design and Implementation Report",
            "SectionTitle",
        ),
        paragraph(
            "COMP 3005 - Database Systems",
            "ReportH2",
        ),
        paragraph("December 2026", "ReportSmall"),
        Spacer(1, 28),
        make_table(
            [
                ["Entities", "Relationships", "Attributes"],
                ["12", "13", "68"],
            ]
        ),
        Spacer(1, 25),
        paragraph("Project Overview", "ReportH2"),
        paragraph(
            "An integrated PostgreSQL database application "
            "supporting member management, health tracking, "
            "trainer scheduling, facility allocation, group "
            "classes, attendance, invoicing and simulated payments."
        ),
        paragraph(
            "The implementation uses Python and SQLAlchemy "
            "with a role-based command-line interface."
        ),
        Spacer(1, 20),
        paragraph("Report Scope", "ReportH2"),
        paragraph(
            "Entity-relationship model, relational mapping, "
            "database constraints, functional dependencies, "
            "Third Normal Form and object-relational mapping."
        ),
    ]

    return story


def verification_story(video_url: str | None) -> list:
    """Create the verification and video section."""
    story = [
        paragraph(
            "6. Verification and Demonstration",
            "SectionTitle",
        ),
        paragraph("Database design inventory", "ReportH2"),
        make_table(
            [
                ["Component", "Verified inventory"],
                ["Base relations", "12"],
                ["Mapped attributes", "68"],
                ["Primary keys", "12"],
                ["Foreign keys", "13"],
                ["Unique constraints", "3"],
                ["CHECK constraints", "31"],
                ["Exclusion constraints", "3"],
                ["Explicit model indexes", "10"],
                ["ORM navigation properties", "18"],
                ["Database views", "1"],
                ["Application-defined triggers", "1"],
                ["Normalized base relations", "12"],
            ]
        ),
        Spacer(1, 12),
        paragraph("Verification approach", "ReportH2"),
        paragraph(
            "The project uses automated PostgreSQL-backed tests "
            "for database integrity, persistence, service validation, "
            "CLI operations, transaction handling and selected "
            "concurrent scheduling scenarios."
        ),
        paragraph(
            "The integrated demonstration seed populates all "
            "12 base relations. Fresh database initialization "
            "and repeated seed execution are included in the "
            "project verification workflow."
        ),
        paragraph("Implementation limitations", "ReportH2"),
        paragraph(
            "The application is a classroom database system. "
            "It uses selected identifiers and role-specific menus "
            "rather than authenticated user accounts. Payments "
            "are simulated, and not every service-level business "
            "rule is independently enforced against direct SQL."
        ),
        paragraph("Demonstration video", "ReportH2"),
    ]

    if video_url:
        safe_url = escape(video_url, quote=True)

        story.append(
            Paragraph(
                f'<link href="{safe_url}" color="#25476B">{safe_url}</link>',
                STYLES["ReportBody"],
            )
        )
    else:
        story.append(
            paragraph(
                "PENDING: Insert the final accessible "
                "demonstration video URL before submission."
            )
        )

    return story


def add_page_number(page, number: int, total: int) -> None:
    """Overlay the final page number on an existing PDF page."""
    from reportlab.pdfgen import canvas

    width = float(page.mediabox.width)
    height = float(page.mediabox.height)

    stream = BytesIO()

    overlay = canvas.Canvas(
        stream,
        pagesize=(width, height),
    )

    overlay.setFont("Helvetica", 8)
    overlay.setFillColor(GRAY)

    overlay.drawRightString(
        width - 48,
        23,
        f"Page {number} of {total}",
    )

    overlay.save()
    stream.seek(0)

    page.merge_page(PdfReader(stream).pages[0])


def generate(video_url: str | None = None) -> None:
    """Assemble the complete submission PDF."""
    if video_url:
        parsed = urlparse(video_url)

        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("Video URL must be an HTTP or HTTPS URL.")

    # Regenerate the ER diagram before assembling the report.
    subprocess.run(
        [sys.executable, "-m", "scripts.generate_erd"],
        cwd=ROOT,
        check=True,
    )

    diagram_path = DOCS / "ERD-diagram.pdf"

    if not diagram_path.is_file():
        raise FileNotFoundError(diagram_path)

    diagram = PdfReader(diagram_path)

    if len(diagram.pages) != 1:
        raise ValueError("Expected a one-page standalone ER diagram.")

    cover = PdfReader(build_pages(cover_story()))

    if len(cover.pages) != 1:
        raise ValueError("The report cover must occupy one page.")

    sections = []

    for title, filename in DOCUMENTS:
        path = DOCS / filename
        source = path.read_text(encoding="utf-8")

        story = [
            paragraph(title, "SectionTitle"),
            *markdown_story(source),
        ]

        reader = PdfReader(build_pages(story))
        sections.append((title, reader))

    verification = PdfReader(build_pages(verification_story(video_url)))

    sections.append(("6. Verification and Demonstration", verification))

    entries = [
        ("Cover page", 1),
        ("Contents", 2),
        ("1. Integrated Entity-Relationship Diagram", 3),
    ]

    next_page = 4

    for title, reader in sections:
        entries.append((title, next_page))
        next_page += len(reader.pages)

    contents_story = [
        paragraph("Contents", "SectionTitle"),
        Spacer(1, 10),
        make_table(
            [
                ["Section", "Page"],
                *[[title, str(page)] for title, page in entries],
            ]
        ),
        Spacer(1, 20),
        paragraph(
            "The integrated ER diagram is preserved as a "
            "full-size vector PDF page. Use the PDF zoom controls "
            "to inspect individual entities and relationships.",
            "ReportSmall",
        ),
    ]

    contents = PdfReader(build_pages(contents_story))

    if len(contents.pages) != 1:
        raise ValueError("The contents must occupy one page.")

    writer = PdfWriter()

    for reader in [
        cover,
        contents,
        diagram,
        *[reader for _, reader in sections],
    ]:
        for page in reader.pages:
            writer.add_page(page)

    total_pages = len(writer.pages)

    for index, page in enumerate(writer.pages, start=1):
        add_page_number(page, index, total_pages)

    for title, page in entries:
        writer.add_outline_item(title=title, page_number=page - 1)

    writer.add_metadata(
        {
            "/Title": "Health and Fitness Club Management System",
            "/Author": "COMP 3005 Project Team",
            "/Subject": "Database Design and Implementation Report",
            "/Keywords": "PostgreSQL, SQLAlchemy, ERD, 3NF, COMP 3005",
        }
    )

    temporary = OUTPUT.with_suffix(".tmp.pdf")

    with temporary.open("wb") as output:
        writer.write(output)

    temporary.replace(OUTPUT)

    print(f"Generated: {OUTPUT}")
    print(f"Total pages: {total_pages}")

    for title, page in entries:
        print(f"Page {page}: {title}")

    print("Video URL:", video_url or "PENDING")


def main() -> None:
    """Parse report generation options."""
    parser = argparse.ArgumentParser(
        description="Generate the integrated database design report."
    )

    parser.add_argument(
        "--video-url",
        default=None,
        help="Accessible demonstration video URL.",
    )

    arguments = parser.parse_args()
    generate(arguments.video_url)


if __name__ == "__main__":
    main()
