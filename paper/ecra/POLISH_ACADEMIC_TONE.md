# Academic-tone polish — ECRA manuscript (2026-12-20)

- **Branch:** `polish/academic-tone` (base: `main` @ `9149709`, the submitted state)
- **Scope of this pass:** Abstract, Introduction (question statement, five contributions, scope statement), Conclusion.
- **Files changed:** `paper/ecra/draft_ecra.md` and the regenerated `paper/ecra/manuscript_ecra.docx` via `paper/ecra/build_docx.py`. `title_page`/`cover_letter`/`highlights` docx and figures are unchanged.

## Representative edits

| Location | Before | After |
|---|---|---|
| Abstract | "Experiment E1 replays 3,000 seeded Python simulations of 50 policies over 36 months, complemented by Foundry tests ..." | "Experiment E1 replays 3,000 seeded Python simulations of 50 policies over 36 months and is complemented by Foundry tests ..." |
| Abstract | "... shows that the baseline books KRW 120,410,400 although only ..." / "Deposit-backed admission boundaries and two independent contracts further test liveness and portability. Python and Solidity ledgers match at zero integer tolerance." | "... shows that the baseline records KRW 120,410,400 as booked premiums although only ..." / one joined sentence for the last two statements |
| Introduction | "The central question of this paper is not whether a policy-loan feature is commercially useful. It is whether its accounting representation preserves ..." | "This paper does not ask whether a policy-loan feature is commercially useful. It asks whether its accounting representation preserves ..." |
| Introduction, contributions | "2. It evaluates targeted repairs: ..." / "3. It adds E2, a concrete 7+3 sales-plan scenario. E2 isolates ..." / "4. It adds E3 as a boundary study of P3 safety versus liveness, ..." | "2. It evaluates four targeted repairs: ..." / "3. It presents E2, a concrete 7+3 sales-plan scenario that isolates ..." / "4. It reports E3, a boundary study of P3 safety versus liveness with ..." (repetitive "It adds" removed) |
| Introduction | "The contribution is deliberately narrower than a full actuarial or regulatory validation." | "The scope of this contribution is narrower than a full actuarial or regulatory validation." |
| Conclusion | "E1 shows that a cash-conserving token balance can coexist with revenue, collateral, solvency, and fund-separation failures." / "... can make B0 record KRW 120,410,400 of premiums ..." / "P1+P2 restores the semantic separation" | "E1 shows that a cash-conserving token balance can coexist with failures of revenue authenticity, collateral, solvency, and fund separation." / "... can lead the baseline B0 ledger to record KRW 120,410,400 of premiums ..." / "P1+P2 restores the separation between cash and financed premiums" |

## Integrity checks

- `python3 build_docx.py` rebuilt `manuscript_ecra.docx` (7 tables, 4 figures); abstract 217 words (limit 250).
- `python3 verify_ecra_package.py`: 41/42 checks pass; the only failure is the expected SHA-256 identity against the already-uploaded copy in `documents/ecra-upload-20261218/` (the manuscript text was edited).
- Numeric values, citations and tables are unchanged (numeric-token comparison shows only punctuation joins).
