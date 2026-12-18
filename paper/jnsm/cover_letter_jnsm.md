18 December 2026

The Editor-in-Chief

Journal of Network and Systems Management

Dear Editor-in-Chief,

I am pleased to submit the original research article entitled "Accounting-Integrity Invariants for On-Chain Insurance: Circular Premium Financing, Solvency Gates, and a 7+3 Business Case" for consideration in the Journal of Network and Systems Management (JNSM).

**What the paper reports.** On-chain insurance services record premiums, policy loans, claims, and fund balances in smart-contract state. When a financed premium is booked as collected revenue and the same cumulative figure is reused as the collateral basis for a policy loan, the contract can appear solvent while its accounting state is not supported by token flows. The manuscript defines five executable accounting-integrity invariants—cash conservation, revenue authenticity, non-circular collateral, solvency headroom, and fund separation—and evaluates them on a Solidity dental-insurance prototype. Across 3,000 seeded simulations of 50 policies over 36 months, the baseline violates revenue authenticity in every run, non-circular collateral in 89.3% of runs, and solvency and fund separation in 100% of runs. A Korean-won business case with 84 direct monthly payments and 36 financed months shows that the baseline books KRW 120,410,400 although only KRW 84,287,280 arrived as premiums, inflating collateral-derived loan headroom by KRW 20,228,948. Targeted repairs restore cash-only accounting and reject unbacked issuance while accepting a normal cash-funded policy loan in all five repaired configurations. Deposit-backed admission boundary tests, two independent contracts, and a Python–Solidity zero-tolerance cross-check with an independent Ubuntu reproduction support the reproducibility of the results.

**Why JNSM.** JNSM publishes original research on management issues and solutions for networks and services, including security and emerging service-management technologies. I frame on-chain insurance as a managed distributed service whose lifecycle—underwriting, premium collection, policy-loan administration, claims settlement, and fund accounting—spans multiple contracts and requires operational controls that the managed ledger state reflects the managed assets. The paper contributes invariant-first accounting controls that can be executed during development and embedded as admission or settlement gates, and it positions this contribution using the JNSM taxonomy for the network and service management research field (van der Hooft et al., JNSM 26, 790–808, 2018). The work therefore addresses the systems-management aspects of smart-contract service integrity rather than a standalone cryptographic primitive.

**Publication model and manuscript length.** I submit this manuscript under the subscription (non-Open Access) publication option of JNSM. I understand that the journal charges no submission or publication fee under this option and that Open Access is optional after acceptance. The manuscript contains 7 tables and 4 figures.

**Declarations.**

* The manuscript is original, has not been published previously, and is not under consideration elsewhere.
* I am the sole author and approve the submitted version.
* The study used synthetic data and local EVM/VM execution only; it involved no human participants, human data, or animals.
* The work received no specific funding, and I declare no competing financial or non-financial interests.
* AI tools were used for code generation, experiment orchestration, and language editing as disclosed in the manuscript; I reviewed all output and take full responsibility for the content.
* The simulator and harness source code, preregistered parameters, 3,000 raw simulation runs, result files, Foundry/Hardhat logs, and SHA-256 manifest are openly available at https://github.com/leeyonsei78/capstone_project_delta.

Thank you for considering this manuscript. I look forward to hearing from you.

Sincerely,

Jongjae Lee

Independent Researcher, Seoul, Republic of Korea

ORCID: https://orcid.org/0009-0001-2693-1482

Email: privat@naver.com
