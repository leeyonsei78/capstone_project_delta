23 December 2026

The Editor-in-Chief

Computational Economics

Springer Nature

Dear Editor-in-Chief,

I am pleased to submit the original research article entitled "Simulation-Based Verification of Accounting-Integrity Invariants for On-Chain Insurance: Circular Premium Financing, Solvency Gates, and a 7+3 Business Case" for consideration in Computational Economics.

**What the paper reports.** On-chain insurance contracts record premiums, policy loans, claims, and fund balances in smart-contract state. When a financed premium is booked as collected revenue and the same cumulative figure is reused as the collateral basis for a policy loan, the contract can appear solvent while its accounting state is not supported by token flows. The manuscript defines five executable accounting-integrity invariants—cash conservation, revenue authenticity, non-circular collateral, solvency headroom, and fund separation—and evaluates them with a reproducible computational protocol: 3,000 seeded Monte Carlo simulations of 50 policies over 36 months, contract-level invariant tests, a deterministic Ethereum Virtual Machine probe, and a Python–Solidity cross-engine comparison at zero integer tolerance. In the baseline, revenue authenticity fails in every run, non-circular collateral fails in 89.3% of runs, and solvency and fund separation each fail in 100% of runs. A Korean-won business case with 84 direct monthly payments and 36 financed months shows that the baseline books KRW 120,410,400 although only KRW 84,287,280 arrived as premiums, inflating collateral-derived loan headroom by KRW 20,228,948. Targeted repairs restore cash-only accounting and block unbacked issuance while accepting a normal cash-funded policy loan in all five repaired configurations. Deposit-backed admission boundary tests, two independent contracts, a 108-cell sensitivity grid, and an independent Ubuntu reproduction provide accuracy, alignment, and robustness checks.

**Why Computational Economics.** The journal's scope spans computational methods in economics, including Monte Carlo simulation, agent-based and simulation modeling, and the computational analysis of financial and credit mechanisms. The submission also responds to the standards set out by Editor-in-Chief Lilia Maliar: the manuscript makes a clear methodological contribution—an invariant-first, multi-engine simulation protocol for verifying that a token-denominated financial contract's accounting state is supported by actual flows—and shows its value added through cross-engine accuracy checks at zero integer tolerance, paired comparisons of a baseline against four repair variants, and economic insight into how booked receivables can inflate collateral capacity. It also responds directly to the journal's reproducibility standard: the simulator, harness, preregistered parameters, raw simulation runs, result files, and reproduction commands are archived for replication. The contribution is a computational-economics method for mechanism-level verification of smart-contract financial systems, not a standalone cryptographic primitive.

**Review format and manuscript facts.** This submission is prepared for Computational Economics' double-anonymous peer review. The title page with author details is provided as a separate file (`title_page_CompEcon.docx`), and the anonymized manuscript (`manuscript_CompEcon.docx`) contains no author names, affiliations, acknowledgments, or repository identifiers. The abstract is 238 words (limit 150–250) with 6 keywords (limit 4–6) and JEL classification codes C52, C63, G22, and G32; the manuscript contains 7 editable tables and 4 figures supplied as separate files (`Fig1.png`–`Fig4.png`) and also embedded in the text. Statements and Declarations, including funding, competing interests, author contributions, data availability, and code availability, appear after the references as required by the submission guidelines. The use of AI-assisted tools is documented in the Methods section (Section 4.6).

**Publication option.** I request publication under the standard subscription model ($0 APC) of Computational Economics. I understand that no article publishing charge applies under the subscription publishing model and that open access is optional after acceptance.

**Declarations.**

* The manuscript is original, has not been published previously, and is not under consideration elsewhere.
* I am the sole author and approve the submitted version.
* The study used synthetic data and local EVM/VM execution only; it involved no human participants, human data, or animals.
* The work received no specific funding. I have nothing to declare with respect to competing financial or non-financial interests.
* AI tools were used for code generation, experiment orchestration, and language editing as disclosed in the manuscript; I reviewed all output and take full responsibility for the content.
* The simulator and harness source code, preregistered parameters, 3,000 raw simulation runs, result files, Foundry/Hardhat logs, and SHA-256 manifest are openly available at https://github.com/leeyonsei78/capstone_project_delta; the repository identifier is withheld from the anonymized manuscript for review and provided on the title page.

Thank you for considering this manuscript. I look forward to hearing from you.

Sincerely,

Jongjae Lee

Independent Researcher, Seoul, Republic of Korea

ORCID: https://orcid.org/0009-0001-2693-1482

Email: privat@naver.com
