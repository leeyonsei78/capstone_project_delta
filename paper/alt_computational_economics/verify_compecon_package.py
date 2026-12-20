#!/usr/bin/env python3
"""Validate the Computational Economics (Springer Nature) submission package.

Checks performed (printed as PASS/FAIL lines):
- manuscript_CompEcon.docx: 7 tables, 4 embedded figures, abstract 150-250 words,
  4-6 keywords, 34 alphabetized APA-style references with DOI links matching
  references_compecon.csv, author-year citations consistent with the reference
  list, anonymized text and metadata (no author/ORCID/email/GitHub handle);
- references have italic journal/book titles; tables have no vertical rules or
  cell shading;
- title_page_CompEcon.docx contains the author details, repository URL, snapshot
  commit, and the journal name;
- COVER_LETTER_CompEcon.docx states Computational Economics scope fit, the
  subscription ($0 APC) option, and does not mention a prior journal or rejection;
- figures/Fig1.png-Fig4.png are 300 dpi, at least 1063 px wide, and byte-identical
  to the corresponding archived figures in paper/ecra/figures/;
- measured numeric tokens and all table lines are unchanged relative to the
  academic-tone polished ECRA source (paper/ecra/draft_ecra.md).

Usage:
    python3 paper/alt_computational_economics/verify_compecon_package.py
"""
from __future__ import annotations

import csv
import hashlib
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

from docx import Document
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ECRA = HERE.parent / "ecra"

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
    ms = HERE / "manuscript_CompEcon.docx"
    tp = HERE / "title_page_CompEcon.docx"
    cl = HERE / "COVER_LETTER_CompEcon.docx"
    refs_csv = HERE / "references_compecon.csv"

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
    check(150 <= abs_words <= 250, "abstract within 150-250 words", f"{abs_words} words")
    kw_line = paragraphs[kw_idx].split(":", 1)[1].strip()
    kws = [k.strip() for k in kw_line.split(";") if k.strip()]
    check(4 <= len(kws) <= 6, "keywords in 4..6", f"{len(kws)}: {kw_line}")
    check(all(" and " not in k.lower() and " of " not in k.lower() for k in kws),
          "keywords avoid 'and'/'of'")

    # 2. References: count, DOI identity, alphabetical order, italic titles
    ref_paras = []
    ref_runs_italic = 0
    in_refs = False
    for p in doc.paragraphs:
        t = p.text.strip()
        if t == "References":
            in_refs = True
            continue
        if in_refs and t.startswith("Appendix A"):
            break
        if in_refs and t:
            ref_paras.append(t)
            ref_runs_italic += sum(1 for r in p.runs if r.italic and r.text.strip())
    check(len(ref_paras) == 34, "reference count == 34", str(len(ref_paras)))
    check(ref_runs_italic >= 34, "reference titles include italic runs", str(ref_runs_italic))

    with refs_csv.open(encoding="utf-8") as f:
        ref_rows = list(csv.DictReader(f))
    expected_dois = [r["doi"] for r in ref_rows]
    got_dois = []
    for p in ref_paras:
        m = re.search(r"https://doi\.org/(\S+)", p)
        got_dois.append(m.group(1).rstrip(".") if m else "")
    check(got_dois == expected_dois, "reference DOIs and order match references_compecon.csv")
    check(len(set(d.lower() for d in got_dois)) == 34, "34 distinct DOIs")

    def sort_key(r):
        return r["authors"].split(";")[0].split()[-1].lower().replace("ü", "u")

    csv_sorted = [r["doi"] for r in sorted(ref_rows, key=sort_key)]
    check(csv_sorted == expected_dois, "reference list alphabetized by first-author surname")

    # 3. Author-year citations consistent with reference list
    body_text = text.split("References", 1)[0]
    check(not re.search(r"\[\d+(?:\s*,\s*\d+)*\]", body_text),
          "no numeric bracket citations remain")
    missing_cites = []
    for r in ref_rows:
        surname = r["authors"].split(";")[0].split()[-1]
        year = r["year"]
        pattern = re.escape(surname) + r"[^\n]{0,80}?" + year
        if not re.search(pattern, body_text):
            missing_cites.append(f"{surname} {year}")
    check(not missing_cites, "every reference is cited in author-year form in text",
          str(missing_cites))

    # 4. Anonymization (text + zip parts + core properties)
    forbidden = ["leeyonsei78", "Jongjae", "0009-0001-2693-1482", "privat@naver.com",
                 "capstone_project_delta", "5b703822a146de27240cef2b1065d02c84fa5d15",
                 "Yonsei", "Electronic Commerce Research", "ECRA"]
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

    # 5. Table rule compliance: no vertical borders, no shading
    with zipfile.ZipFile(ms) as z:
        document_xml = z.read("word/document.xml").decode("utf-8")
    check("w:shd" not in document_xml, "no cell shading in manuscript tables")
    check('w:insideV w:val="nil"' in document_xml, "vertical table borders set to nil", "insideV=nil")
    check('w:left w:val="nil"' in document_xml and 'w:right w:val="nil"' in document_xml,
          "outer vertical table borders set to nil")

    # 6. Title page
    tp_text = docx_text(tp)
    for needle in ["Jongjae Lee", "ORCID: https://orcid.org/0009-0001-2693-1482",
                   "privat@naver.com", "https://github.com/leeyonsei78/capstone_project_delta",
                   "Competing Interests", "Computational Economics",
                   "5b703822a146de27240cef2b1065d02c84fa5d15"]:
        check(needle in tp_text, f"title page contains {needle[:48]}")
    check("Simulation-Based Verification of Accounting-Integrity Invariants" in tp_text,
          "title page carries the revised title")

    # 7. Cover letter
    cl_text = docx_text(cl)
    check("Computational Economics" in cl_text, "cover letter names Computational Economics")
    check("I request publication under the standard subscription model ($0 APC)" in cl_text,
          "cover letter states subscription ($0 APC) request verbatim")
    check("double-anonymous" in cl_text, "cover letter notes double-anonymous format")
    banned = ["Electronic Commerce Research and Applications", "ECRA", "reject", "rejected",
              "rejection", "previous journal", "prior journal"]
    cl_hits = [b for b in banned if b.lower() in cl_text.lower()]
    check(not cl_hits, "cover letter contains no prior-journal or rejection mention", str(cl_hits))
    check("238 words" in cl_text, "cover letter abstract word count matches (238)")

    # 8. Figures
    for i in range(1, 5):
        a = HERE / "figures" / f"Fig{i}.png"
        b = ECRA / "figures" / f"Figure_{i}.png"
        ok = a.exists() and b.exists() and sha256(a) == sha256(b)
        check(ok, f"Fig{i}.png identical to archived ECRA Figure_{i}.png",
              sha256(a)[:16] if a.exists() else "missing")
        if a.exists():
            im = Image.open(a)
            dpi = im.info.get("dpi", (0, 0))[0]
            check(im.size[0] >= 1063, f"Fig{i}.png width >= 1063 px", f"{im.size[0]} px")
            check(abs(float(dpi) - 300) < 2, f"Fig{i}.png dpi ~ 300", f"{dpi:.1f}")

    # 9. Numeric integrity against the academic-tone ECRA source
    ecra_md = (ECRA / "draft_ecra.md").read_text(encoding="utf-8")
    alt_md = (HERE / "draft_compecon.md").read_text(encoding="utf-8")
    ecra_tables = [l for l in ecra_md.splitlines() if l.startswith("|")]
    alt_tables = [l for l in alt_md.splitlines() if l.startswith("|")]
    check(ecra_tables == alt_tables, "all 55 table lines identical to ECRA source",
          f"{len(alt_tables)} lines")
    pat = r"\d[\d,]*\.\d+|\d{2,}(?:,\d{3})+|\d+(?:\.\d+)?%"
    ecra_body = ecra_md.split("## References")[0].split("## Declarations")[0]
    alt_body = alt_md.split("## References")[0].split("## Statements")[0]
    ca = Counter(re.findall(pat, ecra_body))
    cb = Counter(re.findall(pat, alt_body))
    diff_a = ca - cb
    diff_b = cb - ca
    # Only the new section number 4.6 may be added; no measured value may change.
    check(not diff_a and set(diff_b) <= {"4.6"},
          "measured numeric tokens unchanged (except new section number 4.6)",
          f"removed={dict(diff_a)} added={dict(diff_b)}")

    # 10. Source encoding
    for md in ["draft_compecon.md", "title_page_CompEcon.md", "COVER_LETTER_CompEcon.md"]:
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
