# Computational Economics (Springer Nature) submission package

Branch `paper/compecon-submission` (cut from `alt/computational-economics`
`5edb45e`; prepared 2026-12-20, re-verified and finalized 2026-12-23). Target
journal: Springer's *Computational Economics* (ISSN 0927-7099, e-ISSN
1572-9974; Hybrid publishing model, SCIE/SSCI; subscription option incurs no
APC). Nothing has been submitted to any portal; `main` and the archived
submission package under `paper/` are untouched.

## Files

- `draft_compecon.md` — Markdown source of the anonymized Computational
  Economics manuscript (single author: Jongjae Lee, Independent Researcher,
  Seoul, Republic of Korea; ORCID 0009-0001-2693-1482; privat@naver.com —
  author details are kept off this file for double-anonymous review and appear
  on `title_page_CompEcon.md`).
- `manuscript_CompEcon.docx` — anonymized manuscript (7 tables, 4 figures,
  Statements and Declarations, JEL classification, 39 alphabetized APA-style
  references, Appendix A reproduction commands). Metadata author is empty; no
  author name, affiliation, ORCID, email, GitHub handle, or repository name
  appears in text or XML parts.
- `title_page_CompEcon.md` / `title_page_CompEcon.docx` — separate title page:
  article title, author, affiliation, ORCID, corresponding author email and
  postal address, acknowledgments, funding, competing interests, author
  contributions, data availability (full repository URL, directories and
  experiment snapshot commit), and article facts.
- `COVER_LETTER_CompEcon.md` / `COVER_LETTER_CompEcon.docx` — cover letter
  describing the computational-economics contribution, scope fit, the
  Editor-in-Chief's stated standards, double-anonymous submission format, and
  the standard subscription ($0 APC) request.
- `figures/Fig1.png`–`Fig4.png` — the four figures at 300 dpi, byte-identical to
  the archived figures in the repository's archived source package.
- `build_docx.py` — reproducible builder (python-docx 1.2.0) for the three
  `.docx` files; tables use horizontal rules only (no vertical rules, no cell
  shading); italic markup is rendered for journal/book titles and volumes.
- `verify_compecon_package.py` — validates structure, anonymization (including
  former affiliation names), JEL codes, author–year citations, APA reference
  order/DOIs/italics, figure resolution, cover letter, and numeric identity
  with the archived source draft (54 checks).
- `references_compecon.csv` — all 39 references with DOI, authors, title,
  venue, year, volume, issue, pages/article number; 27 carried over from the
  archived reference list (Crossref-checked 2026-12-18), 7 Computational
  Economics / simulation-methodology references checked on 2026-12-20, and 5
  recent Computational Economics articles checked against Crossref on
  2026-12-23.
- `SUBMISSION_CHECKLIST.md` — remaining manual steps for the Snapp submission
  portal, copy/paste metadata, file list with SHA-256, and post-submission
  checks.

## Scope adaptation

All measured values, experiment results, and tables are unchanged (all 55 table
lines are byte-identical to the archived source draft in the repository; a
numeric-token comparison shows no change other than the new Section 4.6
number).

- **Title** — foregrounds the computational method: *Simulation-Based
  Verification of Accounting-Integrity Invariants for On-Chain Insurance:
  Circular Premium Financing, Solvency Gates, and a 7+3 Business Case*.
- **Abstract / Keywords / JEL** — reframed around executable computational
  systems and simulation-based verification; 238 words (limit 150–250); 6
  keywords (limit 4–6); JEL classification `C52, C63, G22, G32` (Model
  Evaluation, Validation, and Selection; Computational Techniques; Simulation
  Modeling; Insurance; Financing Policy and Financial Risk Management).
  Springer's submission guidelines do not require JEL codes, but published
  *Computational Economics* articles conventionally list them (e.g.
  10.1007/s10614-025-10976-3).
- **Introduction** — opens on computational economics treating financial
  contracts as executable systems that can be simulated and verified; the five
  contributions and scope statement emphasize the reproducible multi-engine
  simulation protocol (seeded Monte Carlo, counterexamples, Foundry invariant
  tests, deterministic EVM replay) and accuracy across engines.
- **Section 3.3** — adds recent *Computational Economics* work on blockchain
  and DeFi computation (Mansurov et al., 2024; Mussoi Almeida et al., 2025;
  Luo et al., 2025; Son et al., 2025) and distinguishes this study's
  contract-level accounting focus from market-level returns, risk forecasts,
  and transaction fees.
- **Section 3.4** — adds a sentence on computational deposit-insurance pricing
  (Yang et al., 2026) to contrast pricing/solvency models that take the
  accounting state as given with this study's question of whether the on-chain
  implementation records it faithfully.
- **Section 3.5** — "Positioning in computational economics", citing
  simulation validation/alignment and reproducibility methodology (Tesfatsion,
  2006; LeBaron & Tesfatsion, 2008; Glasserman, 2003; Axtell et al., 1996;
  Fagiolo et al., 2007; Brenner & Werker, 2007; Peng, 2011).
- **Section 4.3** — links the Python/EVM cross-engine comparison to model
  alignment (Axtell et al., 1996).
- **Section 4.6** — "Use of AI-assisted tools" subsection in the Methods
  section, as required by Springer Nature's LLM policy.
- **Discussion / Conclusion** — final framing in computational-economics terms.
- **References** — name–year citations with an alphabetized APA 7 reference
  list, italic journal and book titles, and full DOI links (39 entries).
- **Statements and Declarations** — after References per Springer guidelines:
  Funding, Competing Interests, Author Contributions, Data Availability, Code
  Availability, Ethics Approval, Consent to Participate, Consent for
  Publication, Use of AI-assisted technologies.

## Fit-gate re-verification (2026-12-23)

Sources accessed 2026-12-23:

- Aims & scope — https://link.springer.com/journal/10614/aims-and-scope
- Submission guidelines — https://link.springer.com/journal/10614/submission-guidelines
- Journal home and metrics — https://link.springer.com/journal/10614
- Publishing options and APC — https://link.springer.com/journal/10614/how-to-publish-with-us
- Editor-in-Chief message — https://link.springer.com/journal/10614/updates/53815512
- Snapp submission-system notice — https://link.springer.com/journal/10614/updates/53800514

**Journal facts.** Hybrid publishing model; subscription route has no APC
(Open Choice APC: £2490 / $3390 / €2790). Journal Impact Factor 2.1 (2025),
5-year JIF 2.3; JCR Q2 in Economics (SSCI, 229/626) and Q2 in Mathematics,
Interdisciplinary Applications (SCIE, 51/137), Q3 in Management (SSCI,
272/426); CiteScore 4.6 (Scopus, 2025). Editor-in-Chief: Lilia Maliar (CUNY).
Median submission to first decision: 2 days (publisher). Median submission to
acceptance over accepted articles 2024-12-05 to 2026-12-05: 313 days (125
articles, JournalCompass extraction of Crossref dates). Peer review:
double-anonymous.

**No official exclusion.** Neither the aims & scope nor the submission
guidelines contain a rule excluding blockchain, smart-contract, or insurance
verification work. The scope explicitly lists "monte carlo simulation",
"agent based methods", "computational aspects of dynamic systems", and
"hardware and software developments, modeling languages, interfaces".

**Recent related articles in the journal (Crossref metadata checked
2026-12-23).**

| Article | DOI | What it does | Difference from this manuscript |
|---|---|---|---|
| Son, Park, Lee & Jang (2025), *Comput. Econ.* 66(5), 4137–4159 | 10.1007/s10614-024-10839-3 | Models Ethereum base-fee dynamics with a CIR process and derives optimal transaction-submission timing | Fee-market optimization for transactions; this study verifies accounting-state invariants of an insurance contract |
| Luo, Jin & Ma (2025), *Comput. Econ.* 66(5), 3607–3635 | 10.1007/s10614-024-10823-x | Back-tests concentrated-liquidity, unbounded-liquidity, and grid trading strategies on Ethereum data | Trading-strategy ROI back-test; this study is a simulation-based invariant verification of contract accounting |
| Mussoi Almeida, Müller & Perlin (2025), *Comput. Econ.* 65(1), 395–428 | 10.1007/s10614-024-10585-6 | Compares GARCH and DeepAR forecasts of VaR and ES for Uniswap-V2 constant-product liquidity pools | Market risk forecasting; this study detects and repairs accounting failures at the contract level |
| Mansurov, Semenov, Grigoriev, Radionov & Ibragimov (2024), *Comput. Econ.* 64(5), 2585–2603 | 10.1007/s10614-023-10495-z | Agent-based cryptocurrency-exchange simulation with a deep-reinforcement-learning agent | Market simulation with learning agents; this study couples seeded Monte Carlo with Foundry invariant tests and an EVM replay |
| Yang, Han, Ni & Li (2026), *Comput. Econ.* 67(2), 1109–1131 | 10.1007/s10614-025-10876-6 | Extends the Merton deposit-insurance pricing model with insurance limits and multiple factors | Pricing model that takes the accounting state as given; this study asks whether the on-chain ledger records that state faithfully |

**Editor-in-Chief's stated standards (journal update).** "Computational
Economics aims to publish work that makes a clear methodological contribution
and shows its value added through accuracy checks, comparison with existing
methods, and economic insight. ... Reproducibility is central to these
standards: authors should provide the code, data, and instructions needed to
replicate their results." The manuscript's framing matches these criteria:
methodological contribution (invariant-first multi-engine simulation protocol),
accuracy checks (Python–Solidity cross-engine agreement at zero integer
tolerance, independent Ubuntu reproduction), comparison (baseline against four
repair variants, paired controls), economic insight (booked receivables
inflating collateral capacity), and reproducibility (public repository with
preregistration, raw runs, result files, and commands).

**Fit verdict: PASS.** No exclusion rule; five recent related journal articles
show that blockchain/DeFi computation and insurance modelling are within scope;
the Editor-in-Chief's criteria align explicitly with the manuscript's framing.
Desk risk: **low–moderate**. The main remaining risk is that an
economics-focused editor or reviewer reads contract-level invariant testing as
software engineering rather than computational economics; the title, abstract,
Section 1, Section 3.5, and Section 4.3 therefore keep the computational
method, accuracy checks, comparison, economic insight, and reproducibility in
front. A second risk is that the paper offers no new analytic economic model or
calibrated empirical estimate; the supplement status of E3/E4 and the
limitations section state this openly.

## Guideline compliance re-verified on 2026-12-23

- **Double-anonymous review** — title page (with author details) and anonymized
  manuscript are separate files; the manuscript contains no author identifiers,
  former affiliation names, or repository identifiers; docx core properties
  leave the author empty.
- **Title page** — title, author name, affiliation, ORCID, corresponding author
  email and postal address, acknowledgments, funding, competing interests,
  author contributions, data availability, article facts (238 words, 6
  keywords, JEL codes, 7 tables, 4 figures, 39 references).
- **Abstract** — 238 words (Springer: 150–250), unstructured, no references.
- **Keywords** — 6 (Springer: 4–6).
- **JEL classification** — C52, C63, G22, G32 after the keywords (not required
  by the guidelines; conventional in the journal).
- **References** — name–year citations in text; reference list alphabetized by
  first-author surname; APA 7 style; journal and book titles italicized; DOIs
  as full https://doi.org/ links; every entry checked against Crossref (5 new
  Computational Economics articles re-checked 2026-12-23).
- **Statements and Declarations** — placed after References; includes Funding,
  Competing Interests, Author Contributions, Data Availability, Code
  Availability, Ethics Approval, Consent, and AI-use statement; AI tool use is
  also documented in Methods (Section 4.6).
- **Formatting** — editable `.docx`, single-column A4, Times New Roman 10 pt
  body, decimal headings (two levels), page numbers, 7 editable tables with
  captions and horizontal rules only, 4 embedded figures with captions and
  separate `Fig1.png`–`Fig4.png` files at 300 dpi.
- **Data availability** — repository URL, directories (`paper/`,
  `experiments/circular_collateral/`, `paper/computational_economics/`), and
  experiment snapshot commit `5b703822a146de27240cef2b1065d02c84fa5d15`
  (ancestor of `main`).
- **Submission portal** — Snapp, Springer Nature's Article Processing Platform,
  replaced Editorial Manager; first-time submitters register a new Springer
  Nature account.
- **Publication option** — cover letter states verbatim: "I request publication
  under the standard subscription model ($0 APC)"; no prior journal or
  rejection is mentioned.

## Rebuild and verify

```bash
cd paper/computational_economics
python3 build_docx.py
python3 verify_compecon_package.py
```

The verifier must print `54/54 checks passed`. Remaining portal steps are in
`SUBMISSION_CHECKLIST.md`.
