"""Convert SRS.md into a formatted Word document (SRS.docx)."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

BASE = Path(__file__).resolve().parent
SOURCE = BASE / "SRS.md"
TARGET = BASE / (sys.argv[1] if len(sys.argv) > 1 else "SRS.docx")

ACCENT = RGBColor(0x1F, 0x3A, 0x5F)
ACCENT_LIGHT = RGBColor(0x25, 0x63, 0xEB)
MUTED = RGBColor(0x64, 0x74, 0x8B)
BODY_FONT = "Calibri"
MONO_FONT = "Consolas"


# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------
def set_cell_shading(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def set_cell_margins(cell, top=60, bottom=60, left=90, right=90) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def add_page_number_footer(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run("Page ")
    run.font.size = Pt(9)
    run.font.color.rgb = MUTED

    _add_field(paragraph, "PAGE")

    run = paragraph.add_run(" of ")
    run.font.size = Pt(9)
    run.font.color.rgb = MUTED

    _add_field(paragraph, "NUMPAGES")


def _add_field(paragraph, field: str) -> None:
    run = paragraph.add_run()
    run.font.size = Pt(9)
    run.font.color.rgb = MUTED
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {field} "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(placeholder)
    run._r.append(fld_end)


INLINE = re.compile(
    r"(\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\)|\*[^*]+\*)"
)


def add_inline(paragraph, text: str, *, size: int | None = None, bold: bool = False,
               color: RGBColor | None = None) -> None:
    """Add text to a paragraph, honouring **bold**, `code`, *italic* and links."""
    text = text.replace("&nbsp;", " ")
    for part in INLINE.split(text):
        if not part:
            continue
        run = None
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            run.font.name = MONO_FONT
            run.font.size = Pt((size or 10.5) - 0.5)
        elif part.startswith("[") and "](" in part:
            label = part[1:part.index("]")]
            run = paragraph.add_run(label)
            run.font.color.rgb = ACCENT_LIGHT
            run.underline = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            run = paragraph.add_run(part[1:-1])
            run.italic = True
        else:
            run = paragraph.add_run(part)

        if run is None:
            continue
        if size and run.font.size is None:
            run.font.size = Pt(size)
        if bold:
            run.bold = True
        if color is not None and run.font.color.rgb is None:
            run.font.color.rgb = color


def add_paragraph(doc, text: str, *, style: str | None = None, size: int = 10.5,
                  space_after: int = 6, space_before: int = 0,
                  align=None, color: RGBColor | None = None, bold: bool = False,
                  italic: bool = False, left_indent=None):
    paragraph = doc.add_paragraph(style=style)
    add_inline(paragraph, text, size=size, bold=bold, color=color)
    paragraph.paragraph_format.space_after = Pt(space_after)
    paragraph.paragraph_format.space_before = Pt(space_before)
    if align is not None:
        paragraph.alignment = align
    if italic:
        for run in paragraph.runs:
            run.italic = True
    if left_indent is not None:
        paragraph.paragraph_format.left_indent = left_indent
    return paragraph


# ---------------------------------------------------------------------------
# Table rendering
# ---------------------------------------------------------------------------
def parse_table_row(line: str) -> list[str]:
    cells = line.strip().strip("|").split("|")
    return [cell.strip() for cell in cells]


def is_separator_row(cells: list[str]) -> bool:
    return all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells if cell)


def add_table(doc, rows: list[list[str]]) -> None:
    if not rows:
        return
    columns = max(len(row) for row in rows)
    rows = [row + [""] * (columns - len(row)) for row in rows]

    table = doc.add_table(rows=len(rows), cols=columns)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True

    for row_index, row in enumerate(rows):
        for col_index, value in enumerate(row):
            cell = table.cell(row_index, col_index)
            cell.text = ""
            set_cell_margins(cell)

            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.space_before = Pt(0)
            add_inline(paragraph, value, size=9.5,
                       bold=(row_index == 0),
                       color=RGBColor(0xFF, 0xFF, 0xFF) if row_index == 0 else None)

            if row_index == 0:
                set_cell_shading(cell, "1F3A5F")
            elif row_index % 2 == 0:
                set_cell_shading(cell, "F2F5F9")

    doc.add_paragraph().paragraph_format.space_after = Pt(2)


# ---------------------------------------------------------------------------
# Cover page
# ---------------------------------------------------------------------------
def build_cover(doc) -> None:
    for _ in range(3):
        doc.add_paragraph()

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("DRAIE")
    run.font.name = BODY_FONT
    run.font.size = Pt(48)
    run.font.bold = True
    run.font.color.rgb = ACCENT
    title.paragraph_format.space_after = Pt(4)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitle.add_run("Disaster Resource Allocator & Inventory Engine")
    run.font.size = Pt(20)
    run.font.color.rgb = ACCENT
    subtitle.paragraph_format.space_after = Pt(28)

    rule = doc.add_paragraph()
    rule.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = rule.add_run("─" * 46)
    run.font.color.rgb = ACCENT_LIGHT
    rule.paragraph_format.space_after = Pt(24)

    heading = doc.add_paragraph()
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = heading.add_run("Software Requirements Specification")
    run.font.size = Pt(20)
    run.bold = True
    heading.paragraph_format.space_after = Pt(6)

    edition = doc.add_paragraph()
    edition.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = edition.add_run("Web Application Edition")
    run.font.size = Pt(14)
    run.italic = True
    run.font.color.rgb = MUTED
    edition.paragraph_format.space_after = Pt(4)

    version = doc.add_paragraph()
    version.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = version.add_run("Version 1.0")
    run.font.size = Pt(12)
    version.paragraph_format.space_after = Pt(40)

    info = [
        ("Project Title", "DRAIE — Disaster Resource Allocator & Inventory Engine"),
        ("Document Type", "Software Requirements Specification (SRS)"),
        ("Application Type", "Web-based Disaster Relief Resource Management System"),
        ("Course", "Software Engineering"),
        ("Submitted By", "Saad Bin Riaz"),
        ("Roll / Registration No.", "______________________________"),
        ("Instructor", "______________________________"),
        ("Department", "______________________________"),
        ("University / Institute", "______________________________"),
        ("Semester / Session", "______________________________"),
        ("Submission Date", "______________________________"),
        ("Document Version", "1.0"),
    ]

    table = doc.add_table(rows=len(info), cols=2)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for index, (label, value) in enumerate(info):
        left, right = table.rows[index].cells
        left.text = ""
        right.text = ""
        set_cell_margins(left, top=70, bottom=70, left=110, right=110)
        set_cell_margins(right, top=70, bottom=70, left=110, right=110)
        set_cell_shading(left, "EDF2F8")

        p = left.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(label)
        run.bold = True
        run.font.size = Pt(10)
        run.font.color.rgb = ACCENT

        p = right.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        add_inline(p, value, size=10)

    doc.add_page_break()


# ---------------------------------------------------------------------------
# Markdown reader
# ---------------------------------------------------------------------------
def build_document() -> None:
    lines = SOURCE.read_text(encoding="utf-8").splitlines()

    doc = Document()

    # Page setup
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.5)
    section.footer_distance = Inches(0.5)

    # Base styles
    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.12
    normal.paragraph_format.space_after = Pt(6)

    for name, size, color in (
        ("Heading 1", 18, ACCENT),
        ("Heading 2", 14, ACCENT),
        ("Heading 3", 12, ACCENT_LIGHT),
        ("Heading 4", 11, ACCENT),
    ):
        style = doc.styles[name]
        style.font.name = BODY_FONT
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = color
        style.paragraph_format.space_before = Pt(14)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True

    # Header and footer
    header = section.header.paragraphs[0]
    header.text = ""
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = header.add_run("DRAIE  |  Software Requirements Specification  |  v1.0")
    run.font.size = Pt(8)
    run.font.color.rgb = MUTED
    add_page_number_footer(section.footer.paragraphs[0])

    # Cover page
    build_cover(doc)

    # Start after the markdown cover block; the cover is rendered above.
    try:
        lines = lines[lines.index("## Document Information"):]
    except ValueError:
        pass

    # Body
    index = 0
    while index < len(lines):
        line = lines[index].rstrip()
        stripped = line.strip()

        # Tables
        if stripped.startswith("|"):
            block: list[str] = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                block.append(lines[index].strip())
                index += 1
            rows = [parse_table_row(row) for row in block]
            rows = [row for row in rows if not is_separator_row(row)]
            add_table(doc, rows)
            continue

        # Horizontal rule -> light spacing
        if stripped == "---":
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
            index += 1
            continue

        # Headings
        if stripped.startswith("# "):
            if stripped.startswith("# 1."):
                doc.add_page_break()
            doc.add_heading(stripped[2:].strip(), level=1)
            index += 1
            continue
        if stripped.startswith("## "):
            doc.add_heading(stripped[3:].strip(), level=2)
            index += 1
            continue
        if stripped.startswith("### "):
            doc.add_heading(stripped[4:].strip(), level=3)
            index += 1
            continue
        if stripped.startswith("#### "):
            doc.add_heading(stripped[5:].strip(), level=4)
            index += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            text = stripped.lstrip(">").strip()
            if text:
                paragraph = add_paragraph(
                    doc, text, size=10, italic=True, color=MUTED,
                    space_after=8, left_indent=Cm(0.6),
                )
                paragraph.paragraph_format.right_indent = Cm(0.4)
            index += 1
            continue

        # Bullet / numbered lists
        if re.match(r"^[-*] ", stripped):
            add_paragraph(doc, stripped[2:].strip(), style="List Bullet",
                          size=10.5, space_after=3)
            index += 1
            continue
        if re.match(r"^\d+\. ", stripped):
            text = re.sub(r"^\d+\. ", "", stripped)
            add_paragraph(doc, text, style="List Number", size=10.5, space_after=3)
            index += 1
            continue

        # Blank line
        if not stripped:
            index += 1
            continue

        # Normal paragraph
        add_paragraph(doc, stripped)
        index += 1

    # Remove an accidental leading empty paragraph on the cover
    doc.save(TARGET)
    print(f"Created {TARGET}")


if __name__ == "__main__":
    build_document()
