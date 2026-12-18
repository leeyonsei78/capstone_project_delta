18 December 2026

The Editor-in-Chief

Electronic Commerce Research and Applications

Dear Editor-in-Chief,

I am pleased to submit the original research article entitled "Accounting-Integrity Invariants for On-Chain Insurance: Circular Premium Financing, Solvency Gates, and a 7+3 Business Case" for consideration in Electronic Commerce Research and Applications (ECRA).

**What the paper reports.** On-chain insurance services record premiums, policy loans, claims, and fund balances in smart-contract state. When a financed premium is booked as collected revenue and the same cumulative figure is reused as the collateral basis for a policy loan, the contract can appear solvent while its accounting state is not supported by token flows. The manuscript defines five executable accounting-integrity invariants—cash conservation, revenue authenticity, non-circular collateral, solvency headroom, and fund separation—and evaluates them on a Solidity dental-insurance prototype. Across 3,000 seeded simulations of 50 policies over 36 months, the baseline violates revenue authenticity in every run, non-circular collateral in 89.3% of runs, and solvency and fund separation in 100% of runs. A Korean-won business case with 84 direct monthly payments and 36 financed months shows that the baseline books KRW 120,410,400 although only KRW 84,287,280 arrived as premiums, inflating collateral-derived loan headroom by KRW 20,228,948. Targeted repairs restore cash-only accounting and reject unbacked issuance while accepting a normal cash-funded policy loan in all five repaired configurations. Deposit-backed admission boundary tests, two independent contracts, and a Python–Solidity zero-tolerance cross-check with an independent Ubuntu reproduction support the reproducibility of the results.

**Why ECRA.** ECRA publishes research at the intersection of technological potential and business aims in electronic commerce, including electronic payment systems, security and trust, digital finance, and emerging technologies. On-chain insurance is an Internet-based financial service delivered through smart contracts: premiums, policy loans, claims, and fund balances are recorded and enforced in token-denominated contract state rather than in institution-held ledgers. The paper treats the failure studied here as an electronic-commerce contract and payment-integrity problem—whether the ledger that users and counterparties rely on is supported by actual token flows—and connects it to ECRA research on blockchain, trust, and transaction governance in digital commerce (Treiblmaier and Sillaber, 2021; Hawlitschek et al., 2018). The contribution is an invariant-first accounting-integrity control for smart-contract-based digital financial services, not a standalone cryptographic primitive.

**Review format and manuscript facts.** This submission is prepared for ECRA's double-anonymized review. The title page with author details is provided as a separate file (`title_page_ecra.docx`), and the anonymized manuscript (`manuscript_ecra.docx`) contains no author names, affiliations, acknowledgments, or repository identifiers. The highlights (`highlights.docx`) contain five bullet points of at most 85 characters each; the abstract is 210 words with 7 keywords; the manuscript contains 7 editable tables and 4 figures supplied as separate files (`Figure_1.png`–`Figure_4.png`) and also embedded in the text. The declaration of generative AI use appears in a new section before the reference list, as required by the Guide for Authors.

**Publication option.** I submit this manuscript under the subscription (non-Open Access) publication option of ECRA. I understand that no submission fee or article publishing charge (APC) applies under this option and that open access is optional after acceptance.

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
