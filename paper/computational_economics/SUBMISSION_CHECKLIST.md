# Computational Economics — Snapp submission checklist (2026-12-23)

Prepared on branch `paper/compecon-submission`. **Do not submit from this
task**; the checklist is for the final portal entry.

## 1. Portal and account

- [ ] Open https://link.springer.com/journal/10614 and click **Submit Your
      Manuscript** (Snapp, Springer Nature's Article Processing Platform).
- [ ] Log in with a Springer Nature account. Snapp replaced Editorial Manager
      and uses a different account: register a new Springer Nature account if
      this is the first Snapp submission
      (https://link.springer.com/journal/10614/updates/53800514).
- [ ] Article type: **Original Paper** (Springer lists it as OriginalPaper).
- [ ] Publishing option: **Subscription** (non-Open Access; $0 APC). Open
      Choice is optional after acceptance (APC £2490 / $3390 / €2790).

## 2. Files to upload

| Portal slot | File | SHA-256 |
|---|---|---|
| Manuscript (main document, anonymized) | `manuscript_CompEcon.docx` | `a2948bf14a2a2e39714ae06accacc75f6ee2eb73f798d6afa09bef8b0abfc55c` |
| Title page (separate, author details) | `title_page_CompEcon.docx` | `762f76fbdab013d489617635d15bb135a02ac06ec9f368e077ef688927e0db11` |
| Cover letter | `COVER_LETTER_CompEcon.docx` | `91abd9ae3f1df208cf5abb160c0a4174a0ee07af0a6aa84aa1554f43434ccb0a` |
| Figure 1 (separate file) | `figures/Fig1.png` | `fae8dc102b12820e22a44b09074bddf7f8207613cb61b1ee002576f03e604b19` |
| Figure 2 (separate file) | `figures/Fig2.png` | `1a992d81f0e5a4e6aed3f9a8f43c6ee838b679e506655ec0f41bc9b2af258dea` |
| Figure 3 (separate file) | `figures/Fig3.png` | `524299ac0207eade1ed61747307244abf41442e09b46455e38549d92906498bd` |
| Figure 4 (separate file) | `figures/Fig4.png` | `ff4c57c89c951bf672675265a6f7bcf987fa20778fc86f5679e19bb125fcc449` |

- [ ] Upload only the Computational Economics files. Do not upload any file
      from the archived source package or mention any prior journal/rejection.
- [ ] Figure files are optional when figures are embedded in the manuscript
      (they are embedded); supplying `Fig1.png`–`Fig4.png` separately matches
      the journal's "Supply all figures electronically" instruction.
- [ ] No highlights, supplementary information, or LaTeX files are required for
      this manuscript.

## 3. Portal metadata (copy/paste)

**Title**

Simulation-Based Verification of Accounting-Integrity Invariants for On-Chain
Insurance: Circular Premium Financing, Solvency Gates, and a 7+3 Business Case

**Author**

- Name: Jongjae Lee
- Affiliation: Independent Researcher, Seoul, Republic of Korea
- Email: privat@naver.com
- ORCID: https://orcid.org/0009-0001-2693-1482
- Corresponding author: yes
- Postal address: Independent Researcher, Seoul, Republic of Korea

**Abstract** (238 words; limit 150–250)

> On-chain insurance contracts can appear solvent while their accounting state records obligations or revenue that are not supported by token inflows. In computational-economics terms, the contract is an executable state machine whose ledger can satisfy balance conservation yet misstate the economic position. We study this failure mode in a Solidity dental-insurance prototype using five executable invariants: cash conservation, revenue authenticity, non-circular collateral, solvency headroom, and fund separation. Experiment E1 replays 3,000 seeded Python simulations of 50 policies over 36 months and is complemented by Foundry tests and a deterministic Hardhat Ethereum Virtual Machine probe. In the baseline, revenue authenticity fails in every run, non-circular collateral fails in 89.3% of runs, and solvency and fund separation each fail in 100% of runs; median first failures occur in months 3, 9, 1, and 2, respectively. A Korean-won (KRW) business case (E2) with 84 direct monthly payments of KRW 1,003,420 and 36 financed months shows that the baseline records KRW 120,410,400 as booked premiums although only KRW 84,287,280 arrived as premiums, inflating collateral-derived loan headroom by KRW 20,228,948. Targeted repairs separate cash from financed premiums, derive collateral from cash payments, and reject unbacked new issuance, while a normal cash-funded policy loan is accepted in all five repaired configurations. Deposit-backed admission boundaries and two independent contracts further test liveness and portability, and the Python and Solidity ledgers match at zero integer tolerance. The results support invariant-first accounting interfaces for on-chain insurance services.

**Keywords** (6; limit 4–6)

computational finance; smart-contract insurance; invariant testing; Monte Carlo
simulation; premium financing; circular collateral

**JEL classification**

C52, C63, G22, G32

**Manuscript facts**

7 tables; 4 figures (`Fig1.png`–`Fig4.png`, 300 dpi); 39 references; Appendix A
reproduction commands; Statements and Declarations after References; AI tool use
disclosed in Section 4.6.

## 4. Statements required in the submission interface

Springer notes that Author Contribution information and Competing Interest
information must be provided **via the submission interface**; only the
interface entry is used in the final published version.

- [ ] **Author contributions:** The author is the sole contributor and was
      responsible for the study conception and design, methodology, software,
      validation, formal analysis, investigation, data curation, writing—
      original draft preparation, writing—review and editing, and
      visualization. The author read and approved the final manuscript.
- [ ] **Competing interests:** The author has no relevant financial or
      non-financial interests to disclose.
- [ ] **Funding:** The author declares that no funds, grants, or other support
      were received during the preparation of this manuscript.
- [ ] **Data availability:** Public GitHub repository
      https://github.com/leeyonsei78/capstone_project_delta (`paper/`,
      `experiments/circular_collateral/`, `paper/computational_economics/`);
      experiment snapshot commit
      `5b703822a146de27240cef2b1065d02c84fa5d15` (on `main`).
- [ ] **Ethics / consent:** Not applicable (synthetic data; no human
      participants, human data, or animals).
- [ ] **AI use:** Disclosed in Section 4.6 and in the Statements and
      Declarations ("Use of AI-assisted technologies").
- [ ] **Suggested reviewers:** optional (not prepared).

## 5. Before clicking Submit

- [ ] Re-run `python3 verify_compecon_package.py` in
      `paper/computational_economics/` → expect `54/54 checks passed`.
- [ ] Confirm SHA-256 of the `.docx` files uploaded to Snapp matches the table
      above.
- [ ] Confirm the title, abstract, keywords, JEL codes, and author details in
      the portal match `manuscript_CompEcon.docx` / `title_page_CompEcon.docx`.
- [ ] Confirm the selected publishing option is subscription ($0 APC).

## 6. After submission

- [ ] Save the Snapp confirmation screen and manuscript number.
- [ ] Check email including the Junk folder for the Snapp acknowledgement.
- [ ] Record the submission number and date in the submission ledger; the paper
      moves from "re-submission package ready" to "submitted / technical check".
- [ ] Track status from the Snapp Profile page; the journal reports a median
      submission-to-first-decision of 2 days. If a technical-check query
      arrives, answer from the same package files.

## 7. Reference facts (for the receipt)

- Journal: *Computational Economics*, Springer; ISSN 0927-7099, e-ISSN
  1572-9974; Hybrid; subscription $0 APC.
- Metrics (2026-12-23): JIF 2.1 (2025), 5-year JIF 2.3; JCR Q2 Economics
  (229/626), Q2 Mathematics, Interdisciplinary Applications (51/137), Q3
  Management (272/426); CiteScore 4.6 (2025).
- Editor-in-Chief: Lilia Maliar.
- Submission system: Snapp; double-anonymous peer review.
- Aims & scope source: https://link.springer.com/journal/10614/aims-and-scope
- Guidelines source:
  https://link.springer.com/journal/10614/submission-guidelines
- Publishing options: https://link.springer.com/journal/10614/how-to-publish-with-us
