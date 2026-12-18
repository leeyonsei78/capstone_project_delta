#!/usr/bin/env python3
"""Build JNSM submission .docx files from the Markdown sources.

Usage:
    python build_docx.py            # writes manuscript_jnsm.docx and cover_letter_jnsm.docx
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
FONT = "Times New Roman"
MONO = "Courier New"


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
    """Parse **bold** and `code` markers into runs."""
    tokens = re.split(r"(\*\*.+?\*\*|`.+?`)", text)
    for token in tokens:
        if not token:
            continue
        if token.startswith("**") and token.endswith("**") and len(token) >= 4:
            run = paragraph.add_run(token[2:-2])
            set_run_font(run, FONT, size, bold=True)
        elif token.startswith("`") and token.endswith("`") and len(token) >= 2:
            run = paragraph.add_run(token[1:-1])
            set_run_font(run, MONO, max(size - 1, 8), bold=base_bold)
        else:
            run = paragraph.add_run(token)
            set_run_font(run, FONT, size, bold=base_bold)
    return paragraph


def shade_cell(cell, fill="D9E2F3"):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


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
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            cell = table.cell(i, j)
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            add_inline(p, text, size=9, base_bold=(i == 0))
            if i == 0:
                shade_cell(cell)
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


def convert_markdown(md_path: Path, docx_path: Path):
    text = md_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    doc = setup_document()
    i = 0
    seen_title = False
    in_front = True  # between title and Abstract: author block
    last_caption_paragraph = None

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
            if heading == "Abstract":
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

        # Regular paragraph. Join consecutive non-special lines.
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
        if re.match(r"^\*\*(Table|Fig\.)\s", stripped):
            p.paragraph_format.keep_with_next = stripped.startswith("**Table")
            if stripped.startswith("**Fig."):
                p.runs[0].bold = True
            last_caption_paragraph = p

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

    doc.save(str(docx_path))
    return docx_path


if __name__ == "__main__":
    out1 = convert_markdown(HERE / "draft_jnsm.md", HERE / "manuscript_jnsm.docx")
    out2 = convert_markdown(HERE / "cover_letter_jnsm.md", HERE / "cover_letter_jnsm.docx")
    print(f"wrote {out1}")
    print(f"wrote {out2}")
