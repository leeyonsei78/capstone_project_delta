# Computational Economics (Springer Nature) alternative submission package

Prepared 2026-12-20 on branch `alt/computational-economics`, based on
`polish/academic-tone` (`f5de997`). This is an alternative package for
Springer's *Computational Economics* (ISSN 0927-7099; Hybrid publishing model,
SCIE/SSCI Q2; subscription option incurs no APC). Nothing has been submitted
to any portal; the existing ECRA submission (`paper/ecra/`) and `main` are
untouched.

## Files

- `draft_compecon.md` — Markdown source of the anonymized Computational
  Economics manuscript (single author: Jongjae Lee, Independent Researcher,
  Seoul, Republic of Korea; ORCID 0009-0001-2693-1482; privat@naver.com —
  author details are kept off this file for double-anonymous review and appear
  on `title_page_CompEcon.md`).
- `manuscript_CompEcon.docx` — anonymized manuscript (7 tables, 4 figures,
  Statements and Declarations, 34 alphabetized APA-style references, Appendix A
  reproduction commands). Metadata author is empty; no author name,
  affiliation, ORCID, email, GitHub handle, or repository name appears in text
  or XML parts.
- `title_page_CompEcon.md` / `title_page_CompEcon.docx` — separate title page:
  article title, author, affiliation, ORCID, corresponding author email and
  postal address, acknowledgments, funding, competing interests, author
  contributions, data availability (full repository URL and experiment snapshot
  commit), and article facts.
- `COVER_LETTER_CompEcon.md` / `COVER_LETTER_CompEcon.docx` — cover letter
  describing the computational-economics contribution, scope fit, double-anonymous
  submission format, and the standard subscription ($0 APC) request.
- `figures/Fig1.png`–`Fig4.png` — the four figures at 300 dpi, byte-identical to
  the archived ECRA figures (`paper/ecra/figures/Figure_1.png`–`Figure_4.png`).
- `build_docx.py` — reproducible builder (python-docx 1.2.0) for the three
  `.docx` files; tables use horizontal rules only (no vertical rules, no cell
  shading); italic markup is rendered for journal/book titles and volumes.
- `verify_compecon_package.py` — validates structure, anonymization,
  author–year citations, APA reference order/DOIs/italics, figure resolution,
  and numeric identity with the academic-tone ECRA source (47 checks).
- `references_compecon.csv` — all 34 references with DOI, authors, title,
  venue, year, volume, issue, pages/article number; 27 carried over from
  `paper/ecra/references_verified.csv` (Crossref-checked 2026-12-18) and 7 new
  Computational Economics / simulation-methodology references checked against
  Crossref on 2026-12-20.

## Scope adaptation relative to the ECRA package

All measured values, experiment results, and tables are unchanged (all 55 table
lines are byte-identical to `paper/ecra/draft_ecra.md`; a numeric-token
comparison shows no change other than the new Section 4.6 number).

- **Title** — foregrounds the computational method: *Simulation-Based
  Verification of Accounting-Integrity Invariants for On-Chain Insurance:
  Circular Premium Financing, Solvency Gates, and a 7+3 Business Case*.
- **Abstract / Keywords** — reframed around executable computational systems and
  simulation-based verification; 238 words (limit 150–250); 6 keywords (limit
  4–6; `electronic commerce` framing removed).
- **Introduction** — opens on computational economics treating financial
  contracts as executable systems that can be simulated and verified; the five
  contributions and scope statement now emphasize the reproducible multi-engine
  simulation protocol (seeded Monte Carlo, counterexamples, Foundry invariant
  tests, deterministic EVM replay) and accuracy across engines.
- **Section 3.5** — rewritten from "Positioning in electronic commerce and
  smart-contract services" to "Positioning in computational economics", citing
  simulation validation/alignment and reproducibility methodology
  (Tesfatsion, 2006; LeBaron & Tesfatsion, 2008; Glasserman, 2003; Axtell et
  al., 1996; Fagiolo et al., 2007; Brenner & Werker, 2007; Peng, 2011).
- **Section 4.3** — links the Python/EVM cross-engine comparison to model
  alignment (Axtell et al., 1996).
- **Section 4.6** — new "Use of AI-assisted tools" subsection in the Methods
  section, as required by Springer Nature's LLM policy.
- **Discussion / Conclusion** — final framing changed from electronic commerce
  to computational economics and tokenized financial mechanisms.
- **References** — converted from Elsevier numbered citation style to Springer
  name–year citations with an alphabetized APA 7 reference list, italic journal
  and book titles, and full DOI links (34 entries). Removed the two
  ECRA-only e-commerce references (Treiblmaier & Sillaber, 2021; Hawlitschek et
  al., 2018); added 7 Crossref-verified references.
- **Statements and Declarations** — moved after References per Springer
  guidelines: Funding, Competing Interests, Author Contributions, Data
  Availability, Code Availability, Ethics Approval, Consent to Participate,
  Consent for Publication, Use of AI-assisted technologies.

## Computational Economics guideline compliance checked on 2026-12-20

Source: https://link.springer.com/journal/10614/submission-guidelines (accessed
2026-12-20) and https://link.springer.com/journal/10614/how-to-publish-with-us.

- **Double-anonymous review** — title page (with author details) and anonymized
  manuscript are separate files; the manuscript contains no author identifiers
  or repository identifiers; docx core properties leave the author empty.
- **Title page** — title, author name, affiliation, ORCID, corresponding author
  email and postal address, acknowledgments, funding, competing interests,
  author contributions, data availability.
- **Abstract** — 238 words (Springer: 150–250), unstructured, no references.
- **Keywords** — 6 (Springer: 4–6).
- **References** — name–year citations in text; reference list alphabetized by
  first-author surname; APA 7 style; journal and book titles italicized; DOIs
  as full https://doi.org/ links; every entry checked against Crossref.
- **Statements and Declarations** — placed after References; includes Funding,
  Competing Interests, Author Contributions, Data Availability, Code
  Availability, Ethics Approval, Consent, and AI-use statement; AI tool use is
  also documented in Methods (Section 4.6).
- **Formatting** — editable `.docx`, single-column A4, Times New Roman 10 pt
  body, decimal headings (two levels), page numbers, 7 editable tables with
  captions and horizontal rules only, 4 embedded figures with captions and
  separate `Fig1.png`–`Fig4.png` files at 300 dpi.
- **Publication option** — cover letter states verbatim: "I request publication
  under the standard subscription model ($0 APC)"; no prior journal or
  rejection is mentioned.

## Rebuild

```bash
cd paper/alt_computational_economics
python3 build_docx.py
python3 verify_compecon_package.py
```
