#!/usr/bin/env python3
"""Build the Computational Economics (Springer Nature) submission .docx files.

Usage:
    python3 build_docx.py

Writes (all in this directory):
    manuscript_CompEcon.docx   anonymized manuscript (double-anonymous review)
    title_page_CompEcon.docx   title page with author details (separate file)
    COVER_LETTER_CompEcon.docx cover letter

Computational Economics formatting notes (Submission guidelines, accessed 2026-12-23):
- double-anonymous review: author details only on the title page;
- editable .docx, single-column layout;
- abstract 150-250 words; 4-6 keywords; JEL classification codes (conventional in the journal);
- references cited by name and year, reference list alphabetized (APA 7 style),
  journal names and book titles italicized, DOIs as full links;
- Statements and Declarations section placed after the References section;
- tables numbered with Arabic numerals and captions; figures named Fig1, Fig2, ...
- submission portal: Snapp (Springer Nature Article Processing Platform).
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
FONT = "Times New Roman"
MONO = "Courier New"

TITLE = (
    "Simulation-Based Verification of Accounting-Integrity Invariants for "
    "On-Chain Insurance: Circular Premium Financing, Solvency Gates, "
    "and a 7+3 Business Case"
)
KEYWORDS = (
    "computational finance; smart-contract insurance; invariant testing; "
    "Monte Carlo simulation; premium financing; circular collateral"
)


def set_run_font(run, name=FONT, size=None, bold=None, italic=None):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def add_inline(paragraph, text, size=10, base_bold=False):
    """Parse **bold**, *italic* and `code` markers into runs."""
    tokens = re.split(r"(\*\*.+?\*\*|\*[^*]+?\*|`.+?`)", text)
    for token in tokens:
        if not token:
            continue
        if token.startswith("**") and token.endswith("**") and len(token) >= 4:
            run = paragraph.add_run(token[2:-2])
            set_run_font(run, FONT, size, bold=True)
        elif token.startswith("*") and token.endswith("*") and len(token) >= 2:
            run = paragraph.add_run(token[1:-1])
            set_run_font(run, FONT, size, bold=base_bold, italic=True)
        elif token.startswith("`") and token.endswith("`") and len(token) >= 2:
            run = paragraph.add_run(token[1:-1])
            set_run_font(run, MONO, max(size - 1, 8), bold=base_bold)
        else:
            run = paragraph.add_run(token)
            set_run_font(run, FONT, size, bold=base_bold)
    return paragraph


def set_table_horizontal_borders(table):
    """ECRA: avoid vertical rules and shading inside table cells."""
    tbl_pr = table._tbl.tblPr
    for old in tbl_pr.findall(qn("w:tblBorders")):
        tbl_pr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for edge, val in (
        ("top", "single"),
        ("left", "nil"),
        ("bottom", "single"),
        ("right", "nil"),
        ("insideH", "single"),
        ("insideV", "nil"),
    ):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), val)
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    # CT_TblPr child order: tblBorders precedes shd/tblLayout/tblCellMar/tblLook.
    successors = {qn("w:shd"), qn("w:tblLayout"), qn("w:tblCellMar"), qn("w:tblLook"),
                  qn("w:tblCaption"), qn("w:tblDescription")}
    insert_at = len(tbl_pr)
    for idx, child in enumerate(tbl_pr):
        if child.tag in successors:
            insert_at = idx
            break
    tbl_pr.insert(insert_at, borders)


def add_page_number_footer(section):
    footer = section.footer
    paragraph = footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    set_run_font(run, FONT, 9)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)


def setup_document():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.left_margin = Mm(25)
    sec.right_margin = Mm(25)
    sec.top_margin = Mm(25)
    sec.bottom_margin = Mm(25)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(10)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)

    for name, size, before, after in (
        ("Title", 16, 0, 6),
        ("Heading 1", 13, 14, 6),
        ("Heading 2", 11, 10, 4),
    ):
        st = styles[name]
        st.font.name = FONT
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = RGBColor(0, 0, 0)
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.keep_with_next = True
        r = st.element.get_or_add_rPr()
        rf = r.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            r.append(rf)
        for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf.set(qn(attr), FONT)

    for list_name in ("List Bullet", "List Number"):
        st = styles[list_name]
        st.font.name = FONT
        st.font.size = Pt(10)

    add_page_number_footer(sec)
    return doc


def add_table(doc, rows):
    ncols = len(rows[0])
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    set_table_horizontal_borders(table)
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            cell = table.cell(i, j)
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            add_inline(p, text, size=9, base_bold=(i == 0))
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def add_code_block(doc, lines):
    for idx, line in enumerate(lines):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Inches(0.2)
        p.paragraph_format.keep_with_next = idx < len(lines) - 1
        run = p.add_run(line if line else " ")
        set_run_font(run, MONO, 9)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(2)


def convert_markdown(md_path: Path, docx_path: Path, *, anonymized: bool,
                     doc_title: str, doc_subject: str):
    text = md_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    doc = setup_document()
    i = 0
    seen_title = False
    in_front = True  # between title and first ## heading: centered front block

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped.startswith("```"):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i].rstrip())
                i += 1
            i += 1
            add_code_block(doc, code_lines)
            continue

        if stripped.startswith("### "):
            p = doc.add_paragraph(style="Heading 2")
            add_inline(p, stripped[4:].strip(), size=11, base_bold=True)
            i += 1
            continue

        if stripped.startswith("## "):
            heading = stripped[3:].strip()
            in_front = False
            p = doc.add_paragraph(style="Heading 1")
            add_inline(p, heading, size=13, base_bold=True)
            i += 1
            continue

        if stripped.startswith("# ") and not seen_title:
            title = stripped[2:].strip()
            p = doc.add_paragraph(style="Title")
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_inline(p, title, size=16, base_bold=True)
            seen_title = True
            i += 1
            continue

        image_match = re.match(r"^!\[(.*?)\]\((.*?)\)$", stripped)
        if image_match:
            rel_path = image_match.group(2)
            img_path = (md_path.parent / rel_path).resolve()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            run = p.add_run()
            run.add_picture(str(img_path), width=Inches(6.0))
            i += 1
            continue

        if stripped.startswith("|"):
            table_rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if all(re.match(r"^:?-+:?$", c) for c in cells):
                    i += 1
                    continue
                table_rows.append(cells)
                i += 1
            add_table(doc, table_rows)
            continue

        if stripped.startswith("* "):
            p = doc.add_paragraph(style="List Bullet")
            add_inline(p, stripped[2:].strip(), size=10)
            i += 1
            continue

        if re.match(r"^\d+\.\s", stripped):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.3)
            p.paragraph_format.first_line_indent = Inches(-0.3)
            add_inline(p, stripped, size=10)
            i += 1
            continue

        # Front block: centered lines between the title and the first ## heading.
        if in_front and seen_title:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(2)
            is_author_name = stripped == "Jongjae Lee"
            add_inline(p, stripped, size=11 if is_author_name else 10, base_bold=is_author_name)
            i += 1
            continue

        paragraph_lines = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith("#") or nxt.startswith("```") or nxt.startswith("|")
                    or nxt.startswith("* ") or re.match(r"^\d+\.\s", nxt)
                    or re.match(r"^!\[.*\]\(.*\)$", nxt)):
                break
            paragraph_lines.append(nxt)
            i += 1
        p = doc.add_paragraph()
        add_inline(p, " ".join(paragraph_lines), size=10)

    # fallback font enforcement on all runs
    for p in doc.paragraphs:
        for r in p.runs:
            if r.font.name not in (FONT, MONO):
                set_run_font(r, FONT, r.font.size.pt if r.font.size else 10)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    for r in p.runs:
                        if r.font.name not in (FONT, MONO):
                            set_run_font(r, FONT, 9)

    cp = doc.core_properties
    cp.title = doc_title
    cp.subject = doc_subject
    cp.author = "" if anonymized else "Jongjae Lee"
    cp.last_modified_by = "" if anonymized else "Jongjae Lee"
    cp.comments = ""
    cp.keywords = KEYWORDS if anonymized else ""
    doc.save(str(docx_path))
    return docx_path


if __name__ == "__main__":
    print("wrote", convert_markdown(
        HERE / "draft_compecon.md", HERE / "manuscript_CompEcon.docx",
        anonymized=True, doc_title=TITLE,
        doc_subject="Anonymized manuscript for double-anonymous review"))
    print("wrote", convert_markdown(
        HERE / "title_page_CompEcon.md", HERE / "title_page_CompEcon.docx",
        anonymized=False, doc_title=TITLE, doc_subject="Title page"))
    print("wrote", convert_markdown(
        HERE / "COVER_LETTER_CompEcon.md", HERE / "COVER_LETTER_CompEcon.docx",
        anonymized=False, doc_title="Cover letter",
        doc_subject="Computational Economics submission"))
