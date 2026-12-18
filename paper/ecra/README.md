# ECRA submission package (prepared 2026-12-18)

Target journal: Elsevier *Electronic Commerce Research and Applications* (ECRA), ISSN 1567-4223. Double-anonymized peer review; subscription (non-Open Access) publication option incurs no APC.

## Files
- `draft_ecra.md` — Markdown source of the anonymized ECRA manuscript (single author: Jongjae Lee, Independent Researcher, Seoul, Republic of Korea; ORCID 0009-0001-2693-1482; privat@naver.com — author details are kept off this file for double-anonymized review and appear on `title_page_ecra.md`).
- `manuscript_ecra.docx` — anonymized ECRA manuscript (7 tables, 4 figures, Declarations, Declaration of generative AI..., 29 Crossref-verified references, Appendix A reproduction commands). Metadata author is empty; no author name, affiliation, ORCID, email, GitHub handle, or repository name appears in text or XML parts.
- `title_page_ecra.md` / `title_page_ecra.docx` — separate title page: article title, author, affiliation, ORCID, corresponding author email and postal address, acknowledgments, declaration of competing interests, funding, CRediT statement, data availability (full repository URL and experiment snapshot commit), and article facts.
- `cover_letter_ecra.md` / `cover_letter_ecra.docx` — cover letter describing the contribution, ECRA scope fit, double-anonymized submission format, and the subscription (no APC) option.
- `highlights.md` / `highlights.docx` — separate editable highlights file: 5 bullet points, each ≤ 85 characters including spaces (73, 72, 67, 72, 60).
- `figures/Figure_1.png`–`Figure_4.png` — the four figures at 300 dpi (widths 2100, 1950, 3600, 3600 px), also embedded in the manuscript.
- `build_docx.py` — reproducible builder (python-docx 1.2.0) for the four `.docx` files; tables use horizontal rules only (no vertical rules, no cell shading).
- `render_figures.py` — re-renders the four figures from the archived result files at 300 dpi into `figures/`; no measurement is recomputed.
- `verify_ecra_package.py` — validates structure, anonymization, references, highlights, figure resolution, and SHA-256 identity with `documents/ecra-upload-20261218/`.
- `references_verified.csv` — all 29 references with DOI, authors, title, venue, year, volume, issue, pages/article number and the Crossref endpoint checked on 2026-12-18.

## ECRA guideline compliance checked on 2026-12-18
Source: https://www.sciencedirect.com/journal/electronic-commerce-research-and-applications/publish/guide-for-authors (accessed 2026-12-18; the Elsevier mirror timed out on the same date, the ScienceDirect Guide for Authors page was read in the browser).

- **Double-anonymized review** — the title page (with author details) and the anonymized manuscript are separate files. The manuscript contains no author names, affiliations, acknowledgments, ORCID, email, GitHub handle (`leeyonsei78`), repository name, or experiment commit hash; the repository URL and snapshot are on the title page. `docx` core properties leave the author empty.
- **Title page** — article title; author name; affiliation; ORCID; corresponding author with email and postal address; Acknowledgments; Declaration of competing interests; Funding; CRediT authorship contribution statement; Data availability.
- **Abstract** — 210 words (limit 250), standalone, no references.
- **Keywords** — 7 English keywords (limit 1–7); no keyword uses "and" or "of".
- **Highlights** — separate editable file named `highlights.docx`; 5 bullets (limit 3–5), each ≤ 85 characters including spaces.
- **File format** — editable `.docx`, single-column A4, Times New Roman 10 pt body, page numbers.
- **Tables** — 7 editable Word tables with captions; vertical rules and cell shading removed (top/bottom/inside horizontal rules only).
- **Figures** — 4 separate files with logical names (`Figure_1.png`–`Figure_4.png`), 300 dpi and ≥ 1063 px wide, cited in order and also embedded in the text with captions.
- **References** — numbered in square brackets in order of first appearance; 29 entries in a consistent Elsevier-style numbered format with full https://doi.org/ links. Every entry was verified against the Crossref REST API on 2026-12-18 (DOI, authors, title, venue, year, volume/issue, pages or article number); 14 references were added relative to the JNSM package and the JNSM-only taxonomy reference was removed.
- **Declaration of generative AI and AI-assisted technologies in the manuscript preparation process** — new section immediately before the reference list, using the Guide's example wording.
- **Funding** — uses the Guide's exact no-funding sentence. Competing interests declared on the title page and in the manuscript. Data availability states the repository and snapshot on the title page and explains the withholding in the anonymized manuscript.
- **Research data (Option C)** — data/code availability is stated; the public repository URL is provided on the title page.

## What changed relative to `paper/jnsm/`
- **ECRA framing** — the first paragraph of §1 now frames on-chain insurance as a smart-contract-based electronic-commerce/digital-finance service and cites ECRA literature on blockchain and trust; §3.5 is rewritten from JNSM's network-and-service-management positioning to ECRA's electronic-commerce, payment-integrity, security-and-trust positioning; the closing paragraphs of §7 Discussion and §9 Conclusion are adapted accordingly.
- **Related work** — §3 is reorganized into 3.1 smart-contract security/invariants, 3.2 formal specification and verification, 3.3 DeFi/collateral/accounting risk, 3.4 on-chain insurance and solvency, 3.5 positioning in electronic commerce. 14 new references are woven in: Chen et al. 2021, Tsankov et al. 2018 (Securify), Wüstholz & Christakis 2020 (Harvey), Halder 2024, Tolmach et al. 2022, Hildenbrandt et al. 2018 (KEVM), Mavridou et al. 2019 (VeriSolid), Yoon & Choi 2025 (TLA+ loan management), Zhou et al. 2023, Capponi et al. 2023, Melnikov et al. 2025, Bekemeier et al. 2026, Treiblmaier & Sillaber 2021 (ECRA), Hawlitschek et al. 2018 (ECRA). Removed: van der Hooft et al. 2018 (JNSM taxonomy). Total: 29 references, renumbered in order of first appearance.
- **Keywords** — added `decentralized finance` (now 7 keywords).
- **Anonymized package** — separate title page; author block and repository identifiers removed from the manuscript; declarations restructured (Funding sentence, competing interests, ethics, consent, CRediT, data availability, generative-AI section per ECRA).
- **Formatting** — tables without vertical rules/shading; figures re-rendered at 300 dpi as `Figure_1.png`–`Figure_4.png`.
- **Unchanged** — all measured values and E1–E4 descriptions; `paper/numbers.csv` and the experiment results are untouched.

## Rebuild
```bash
cd paper/ecra
python3 render_figures.py     # optional: re-render figures at 300 dpi from archived results
python3 build_docx.py
python3 verify_ecra_package.py
```
