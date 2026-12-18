#!/usr/bin/env python3
"""Validate the ECRA submission package.

Checks performed (printed as PASS/FAIL lines):
- manuscript_ecra.docx: 7 tables, 4 embedded figures, <=250-word abstract,
  1-7 keywords, 29 Crossref-verified references cited in first-appearance order,
  anonymized text and metadata (no author/ORCID/email/GitHub handle),
  no vertical table rules and no cell shading;
- title_page_ecra.docx contains the author details and repository URL;
- highlights.docx: 3-5 bullet points, each <= 85 characters including spaces;
- docx and figure files are byte-identical (SHA-256) between paper/ecra and
  documents/ecra-upload-20261218;
- figure files are 300 dpi and at least 1063 px wide.

Usage:
    python3 paper/ecra/verify_ecra_package.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

from docx import Document
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
WORKSPACE = REPO.parents[1]
UPLOAD = WORKSPACE / "documents" / "ecra-upload-20261218"
CROSSREF = WORKSPACE / "work"

results: list[tuple[bool, str]] = []


def check(ok: bool, label: str, detail: str = "") -> None:
    results.append((bool(ok), label + (f" — {detail}" if detail else "")))
    print(("PASS" if ok else "FAIL"), label, ("— " + detail) if detail else "")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def docx_text(path: Path) -> str:
    doc = Document(str(path))
    parts = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(parts)


def main() -> int:
    ms = HERE / "manuscript_ecra.docx"
    tp = HERE / "title_page_ecra.docx"
    cl = HERE / "cover_letter_ecra.docx"
    hl = HERE / "highlights.docx"

    # 1. Manuscript structure
    doc = Document(str(ms))
    check(len(doc.tables) == 7, "manuscript tables == 7", str(len(doc.tables)))
    check(len(doc.inline_shapes) == 4, "manuscript embedded figures == 4", str(len(doc.inline_shapes)))

    text = docx_text(ms)
    paragraphs = [p.text.strip() for p in doc.paragraphs]
    abs_idx = paragraphs.index("Abstract")
    kw_idx = next(i for i, p in enumerate(paragraphs) if p.startswith("Keywords:"))
    abstract = " ".join(p for p in paragraphs[abs_idx + 1:kw_idx] if p).strip()
    abs_words = len(abstract.split())
    check(abs_words <= 250, "abstract <= 250 words", f"{abs_words} words")
    kw_line = paragraphs[kw_idx].split(":", 1)[1].strip()
    kws = [k.strip() for k in kw_line.split(";") if k.strip()]
    check(1 <= len(kws) <= 7, "keywords in 1..7", f"{len(kws)}: {kw_line}")
    check(all(" and " not in k.lower() and " of " not in k.lower() for k in kws),
          "keywords avoid 'and'/'of'")

    # 2. References and citation order
    body_text = text.split("References", 1)[0]
    cites = re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", body_text)
    order: list[int] = []
    for c in cites:
        for n in [int(x) for x in c.split(",")]:
            if n not in order:
                order.append(n)
    refs_block = text.split("References", 1)[1].split("Appendix A", 1)[0]
    ref_entries = re.findall(r"^\s*(\d+)\.\s", refs_block, re.M)
    n_refs = len(ref_entries)
    check(n_refs == 29, "reference count == 29", str(n_refs))
    check(order == list(range(1, n_refs + 1)),
          "citations numbered in order of first appearance", str(order[:5]) + "...")
    ref_dois = re.findall(r"https://doi\.org/(\S+)", refs_block)
    check(len(ref_dois) == n_refs and len(set(d.lower() for d in ref_dois)) == n_refs,
          "one distinct DOI per reference", f"{len(ref_dois)} DOIs")
    j = json.loads((CROSSREF / "crossref_jnsm_refs.json").read_text(encoding="utf-8"))
    e = json.loads((CROSSREF / "crossref_ecra_refs.json").read_text(encoding="utf-8"))
    known = {k.lower() for k in list(j) + list(e)}
    unknown = [d for d in ref_dois if d.lower() not in known]
    check(not unknown, "all reference DOIs present in Crossref records", str(unknown))

    # 3. Anonymization (text + zip parts + core properties)
    forbidden = ["leeyonsei78", "Jongjae", "0009-0001-2693-1482", "privat@naver.com",
                 "capstone_project_delta", "5b703822a146de27240cef2b1065d02c84fa5d15"]
    with zipfile.ZipFile(ms) as z:
        xml_blob = "\n".join(
            z.read(name).decode("utf-8", errors="ignore")
            for name in z.namelist() if name.endswith(".xml") or name.endswith(".rels")
        )
    hits = [f for f in forbidden if f in xml_blob]
    check(not hits, "manuscript anonymized (text, XML parts, metadata)", str(hits))
    cp = doc.core_properties
    check((cp.author or "") == "" and (cp.last_modified_by or "") == "",
          "manuscript core properties author empty", f"author={cp.author!r}")

    # 4. Table rule compliance: no vertical borders, no shading
    with zipfile.ZipFile(ms) as z:
        document_xml = z.read("word/document.xml").decode("utf-8")
    check("w:shd" not in document_xml, "no cell shading in manuscript tables")
    check('w:insideV w:val="nil"' in document_xml.replace(" w:", " w:"),
          "vertical table borders set to nil", "insideV=nil")
    check('w:left w:val="nil"' in document_xml and 'w:right w:val="nil"' in document_xml,
          "outer vertical table borders set to nil")

    # 5. Title page
    tp_text = docx_text(tp)
    for needle in ["Jongjae Lee", "ORCID: https://orcid.org/0009-0001-2693-1482",
                   "privat@naver.com", "https://github.com/leeyonsei78/capstone_project_delta",
                   "Declaration of competing interests"]:
        check(needle in tp_text, f"title page contains {needle[:45]}")

    # 6. Highlights
    hdoc = Document(str(hl))
    bullets = [p.text.strip() for p in hdoc.paragraphs
               if p.style.name == "List Bullet" and p.text.strip()]
    lengths = [len(b) for b in bullets]
    check(3 <= len(bullets) <= 5, "highlights has 3-5 bullets", str(len(bullets)))
    check(all(n <= 85 for n in lengths), "each highlight <= 85 chars", str(lengths))

    # 7. Cover letter
    cl_text = docx_text(cl)
    check("Electronic Commerce Research and Applications" in cl_text and
          "subscription (non-Open Access)" in cl_text and
          "double-anonymized" in cl_text,
          "cover letter states ECRA scope fit and subscription option")

    # 8. Upload copy identity
    expected = ["manuscript_ecra.docx", "title_page_ecra.docx",
                "cover_letter_ecra.docx", "highlights.docx"]
    for name in expected:
        a = HERE / name
        b = UPLOAD / name
        ok = b.exists() and sha256(a) == sha256(b)
        check(ok, f"SHA-256 identical: {name}", sha256(a)[:16] if b.exists() else "missing")
    fig_names = ["Figure_1.png", "Figure_2.png", "Figure_3.png", "Figure_4.png"]
    for name in fig_names:
        a = HERE / "figures" / name
        b = UPLOAD / "figures" / name
        ok = b.exists() and sha256(a) == sha256(b)
        check(ok, f"SHA-256 identical: figures/{name}", sha256(a)[:16] if b.exists() else "missing")
        if a.exists():
            im = Image.open(a)
            dpi = im.info.get("dpi", (0, 0))[0]
            check(im.size[0] >= 1063, f"{name} width >= 1063 px", f"{im.size[0]} px")
            check(abs(float(dpi) - 300) < 2, f"{name} dpi ~ 300", f"{dpi:.1f}")

    # 9. Source encoding
    for md in ["draft_ecra.md", "title_page_ecra.md", "cover_letter_ecra.md", "highlights.md"]:
        raw = (HERE / md).read_bytes()
        try:
            raw.decode("utf-8")
            check(True, f"UTF-8: {md}")
        except UnicodeDecodeError as exc:  # pragma: no cover
            check(False, f"UTF-8: {md}", str(exc))

    failed = [r for r in results if not r[0]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
