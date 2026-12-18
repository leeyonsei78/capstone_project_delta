# JNSM submission package (prepared 2026-12-18)

Target journal: Springer *Journal of Network and Systems Management* (JNSM), hybrid journal; subscription option incurs no APC. Single-blind (single-anonymous) peer review, so author information is included in the manuscript; no separate anonymised manuscript or title page is required.

## Files
- `draft_jnsm.md` — Markdown source of the JNSM manuscript (single author: Jongjae Lee, Independent Researcher, Seoul, Republic of Korea; ORCID 0009-0001-2693-1482; privat@naver.com).
- `manuscript_jnsm.docx` — JNSM manuscript (7 tables, 4 figures, Statements and Declarations, 16 Crossref-verified references, Appendix A reproduction commands).
- `cover_letter_jnsm.md` / `cover_letter_jnsm.docx` — cover letter describing the contribution, JNSM scope fit, subscription publication option, and declarations.
- `build_docx.py` — reproducible builder (python-docx 1.2.0) from the two Markdown sources.
- `figures/` — the four figures cited in the manuscript (copied from `experiments/circular_collateral/results/figures/`).

## JNSM guideline compliance checked on 2026-12-18
Source: https://link.springer.com/journal/10922/submission-guidelines (accessed 2026-12-18).
- Single-blind peer review — author names/affiliation/ORCID/email are in the manuscript.
- Abstract 150–250 words — actual 210 words.
- Keywords 4–6 — 6 keywords supplied.
- Statements and Declarations section before references: Funding, Competing Interests, Ethics Approval, Consent to Participate, Author Contributions, Data Availability, Use of AI Tools.
- Word manuscript prepared in .docx, 10-pt Times New Roman body text, automatic page numbers, decimal headings up to two levels, tables created with the Word table function.
- References numbered in square brackets in citation order, numbered reference list, DOIs as full https://doi.org/ links.

## What changed relative to `paper/draft_en.md`
- Removed the working-draft status paragraph and all working-process wording.
- Replaced every internal `[Nxx--Nyy]` marker with the actual measured value and/or table/figure reference. Existing values in `paper/numbers.csv` were not modified.
- Abstract condensed from 360 to 210 words, retaining the measured figures exactly.
- Added 7 tables and 4 figures (F1, F4, E2 ledger, E2 sensitivity) with citations in order.
- Added a Related Work section built from 16 references verified through the Crossref REST API on 2026-12-18 (DOI, title, authors, venue, volume/pages checked; no unverified citation included).
- Added the Statements and Declarations, Appendix A (reproduction commands), and corrected the Discussion count ("five implementation rules").

## Rebuild
```bash
cd paper/jnsm
python3 build_docx.py
```
