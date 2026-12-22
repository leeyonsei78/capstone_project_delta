# Simulation-Based Verification of Accounting-Integrity Invariants for On-Chain Insurance: Circular Premium Financing, Solvency Gates, and a 7+3 Business Case

## Abstract

On-chain insurance contracts can appear solvent while their accounting state records obligations or revenue that are not supported by token inflows. In computational-economics terms, the contract is an executable state machine whose ledger can satisfy balance conservation yet misstate the economic position. We study this failure mode in a Solidity dental-insurance prototype using five executable invariants: cash conservation, revenue authenticity, non-circular collateral, solvency headroom, and fund separation. Experiment E1 replays 3,000 seeded Python simulations of 50 policies over 36 months and is complemented by Foundry tests and a deterministic Hardhat Ethereum Virtual Machine probe. In the baseline, revenue authenticity fails in every run, non-circular collateral fails in 89.3% of runs, and solvency and fund separation each fail in 100% of runs; median first failures occur in months 3, 9, 1, and 2, respectively. A Korean-won (KRW) business case (E2) with 84 direct monthly payments of KRW 1,003,420 and 36 financed months shows that the baseline records KRW 120,410,400 as booked premiums although only KRW 84,287,280 arrived as premiums, inflating collateral-derived loan headroom by KRW 20,228,948. Targeted repairs separate cash from financed premiums, derive collateral from cash payments, and reject unbacked new issuance, while a normal cash-funded policy loan is accepted in all five repaired configurations. Deposit-backed admission boundaries and two independent contracts further test liveness and portability, and the Python and Solidity ledgers match at zero integer tolerance. The results support invariant-first accounting interfaces for on-chain insurance services.

**Keywords:** computational finance; smart-contract insurance; invariant testing; Monte Carlo simulation; premium financing; circular collateral

**JEL Classification:** C52, C63, G22, G32

## 1. Introduction

Computational economics increasingly treats financial contracts and markets as explicit computational systems that can be simulated, stress-tested, and verified before deployment. Smart-contract-based insurance is a clear instance: an insurance policy implemented as a token ledger combines three kinds of state that conventional accounting usually separates—cash movements, contractual entitlements, and underwriting measurements—inside one executable state machine. This compression of accounting into contract state is convenient, but it creates a dangerous reference cycle when a financed premium is treated as collected revenue and the resulting cumulative premium is reused as collateral. A contract can therefore increase a policy's apparent paid premium without receiving tokens, then authorize a larger cash loan against the inflated figure. Monte Carlo and agent-based simulation methods are established tools for analyzing such financial dynamics (Glasserman, 2003; Tesfatsion, 2006; LeBaron & Tesfatsion, 2008), and prior work has catalogued smart-contract attack classes (Atzei et al., 2017) and analyzed composability and lending risks in decentralized finance (Werner et al., 2022; Qin et al., 2021). Yet the accounting interaction between premium financing and policy-loan collateral in on-chain insurance remains a distinct mechanism-level problem that calls for executable rather than purely descriptive analysis.

This paper does not ask whether a policy-loan feature is commercially useful. It asks whether its accounting representation preserves the distinction between (i) cash that arrived, (ii) a financed premium or receivable, and (iii) collateral that may support a real cash loan. We investigate this question through executable invariants and a reproducible multi-engine simulation protocol rather than through a claim-level audit alone.

The paper makes five contributions:

1. It defines and executes five cross-function invariants for a token-denominated insurance prototype and evaluates them with a reproducible computational protocol that combines seeded Monte Carlo simulation, minimal counterexample sequences, Foundry invariant testing, and deterministic EVM replay.
2. It evaluates four targeted repairs: P1 separates cash and financed ledgers, P2 derives collateral from cash premiums and caps financed accumulation, P3 introduces underwriting and settlement gates, and P4 separates funded interest from faucet issuance.
3. It presents E2, a concrete 7+3 sales-plan scenario that isolates the business arithmetic in Korean won, compares the B0 ledger with P1–P3, and tests that a normal cash-funded policy loan is not rejected merely because premium financing is treated conservatively.
4. It reports E3, a boundary study of P3 safety versus liveness with an explicitly labeled deposit-backed alternative and paired Foundry/Hardhat lifecycle controls.
5. It tests portability by applying contract-specific accounting adapters to two independent, unmodified insurance/risk-sharing contracts rather than treating DentalInsurance as the only validation target.

The scope of this contribution is narrower than a full actuarial or regulatory validation. The results show what the prototype records, what the invariants detect, and how consistently the computational implementation reproduces them across engines; they do not establish the profitability, legality, suitability, or consumer value of a particular insurance sales plan.

## 2. Background and threat model

### 2.1 Prototype state and the threat

The baseline contract has a policy-level `totalPaid`, a contract-level `totalPremiumsCollected`, a policy-loan record, token balance, claims, maturity refunds, and an optional investment fund. Direct premium payment transfers tokens and increases `totalPaid`. The baseline `autoCoverArrearsWithLoan` path increases `totalPaid` and `totalPremiumsCollected` without a token transfer. The same inflated `totalPaid` is then used by `getMaxLoanAmount`.

This is the threat model:

* the contract is honest code but contains a state-transition defect;
* an owner or scheduler can invoke automatic arrears coverage;
* a policy holder can later request a normal policy loan;
* claims and refunds may be valid but compete for the same balance;
* a fund may promise fixed APR interest while sharing a token balance with a risk-linked pool;
* no external price oracle or mainnet condition is assumed.

The attacker need not forge a signature. The failure is reachable through permitted calls. E1's smallest I2 counterexample uses 4 state-changing calls; the smallest I3, I4, and I5 counterexamples use 6, 5, and 1 state-changing calls, respectively.

### 2.2 Invariants

Let `B` be the token balance, `D` administrator deposits, `C` cash premiums, `F` financed premiums, `R` loan repayments, `Pc` paid claims, `Pr` paid refunds, `L` cash loans out, and `X` fixed ceding outflows. The invariants are:

* **I1, cash conservation:** `B = D + C + R - Pc - Pr - L - X`.
* **I2, revenue authenticity:** baseline `totalPremiumsCollected = C`; after P1, cash and financed ledgers must equal `C` and `F` separately.
* **I3, non-circular collateral:** every active loan must be no greater than cash premiums multiplied by refund rate and the 80% loan ratio. Financed premiums must not enlarge this basis.
* **I4, solvency headroom:** balance must cover approved unpaid claims and maturity obligations.
* **I5, fund separation:** fixed-APR liabilities must be supported by the assets attributable to that fund, not by tokens locked for a risk-linked fund or by unbacked issuance.

I1 is a conservation check and is expected to hold even in B0. P1–P4 target I2–I5; the E1 preregistration explicitly leaves reinsurance reconciliation outside scope.

## 3. Related work

### 3.1 Smart-contract security, invariants, and dynamic analysis

Smart contracts concentrate asset custody and state transitions in immutable code. Surveys document recurring defect classes such as re-entrancy, access-control errors, and arithmetic flaws (Atzei et al., 2017), and broader taxonomies organize vulnerabilities, attacks, and defenses across the Ethereum ecosystem (Chen et al., 2021). Static analyzers such as Securify (Tsankov et al., 2018) extract semantic facts from smart-contract code and check compliance and violation patterns. Property-based and invariant fuzzing tools such as Echidna (Grieco et al., 2020) and its multi-core variant echidna-parade (Groce & Grieco, 2021), along with coverage-guided greybox fuzzers such as Harvey (Wüstholz & Christakis, 2020), search for violations of contract properties; FinanceFuzz (Gan et al., 2025) targets financial properties of smart contracts and CrossFuzz (Yang et al., 2024) extends fuzzing to cross-contract interactions. Halder (2024) generates state-based invariant properties of Solidity smart contracts using abstract interpretation. These tools provide the execution infrastructure; the question left open for insurance is which invariant set captures accounting failures that preserve token-balance arithmetic. Our work contributes an insurance-specific invariant suite (cash conservation, revenue authenticity, non-circular collateral, solvency headroom, and fund separation), minimal counterexample sequences, and paired repair measurements rather than a new fuzzing engine.

### 3.2 Formal specification and verification

Formal methods offer stronger guarantees when properties can be stated over a formal model. Tolmach et al. (2022) survey formal specification and verification techniques for smart contracts. KEVM provides a complete formal semantics of the Ethereum Virtual Machine (Hildenbrandt et al., 2018), VeriSolid derives correct-by-design contracts from verified state-transition models (Mavridou et al., 2019), and Yoon and Choi (2025) specify and formally verify a smart-contract-based loan management system in TLA+. These works verify functional correctness of contract logic against explicit specifications, typically for an individual contract or application. Our focus is complementary: an accounting-integrity invariant suite over token flows that can be executed as tests or embedded as admission and settlement gates, together with minimal counterexamples and a paired repair evaluation.

### 3.3 Decentralized finance, collateral, and accounting risk

Decentralized finance (DeFi) research has examined the mechanics and risks of over-collateralized lending, liquidation, and composability (Werner et al., 2022). Zhou et al. (2023) systematize DeFi attacks and their enabling factors, and Capponi et al. (2023) analyze DeFi protocols, risks, and governance. Flash-loan studies show how atomic borrowing and repayment can be used to manipulate on-chain state (Qin et al., 2021), and Darlin et al. (2022) analyze stability risks associated with debt-financed collateral in the DeFi ecosystem. At the portfolio level, Melnikov et al. (2025) conduct a DeFi risk assessment of a MakerDAO loan portfolio. Computational studies in this journal have also modelled cryptocurrency exchange dynamics with agent-based learning agents (Mansurov et al., 2024), compared risk forecasts for constant-product market makers (Mussoi Almeida et al., 2025), back-tested concentrated-liquidity provision on Ethereum (Luo et al., 2025), and derived optimal Ethereum transaction-timing strategies under fee-market rules (Son et al., 2025). These studies evaluate market-level returns, risk forecasts, or transaction fees; our threat model differs from them: the object is a premium-financing receivable in an insurance contract, where a contractual obligation is booked as cumulative premium paid and then reused as the collateral basis for a policy loan. We study this self-reference through invariant violations and repair gates rather than market-level liquidation dynamics.

### 3.4 On-chain insurance and solvency

A growing literature examines blockchain-based insurance mechanisms. Dutta et al. (2023) propose a smart-contract-based parametric solution for transport and logistics insurance, Wang et al. (2023) design blockchain-enhanced smart contracts for insurance claims processing, and Feng (2023) discusses DeFi insurance models. Goffard and Loisel (2025) introduce a blockchain-based insurance scheme that combines parametric and collaborative elements with a pool of surplus providers, while Medved (2025) examines dynamic pricing and solvency in peer-to-peer insurance and Nadler et al. (2023) propose a decentralized insurance protocol for DeFi risk transfer. Singh et al. (2024) propose BakUP, an automated, capital-efficient insurance protocol for decentralized finance, and Bekemeier et al. (2026) analyze how smart-contract-based insurance transfers DeFi risk. These works focus on risk-transfer design, pricing, and solvency at the product or protocol level. We focus on an implementation-level accounting property: whether the ledger's recorded revenue and loan headroom are supported by token inflows. The two perspectives are complementary; solvency models assume accounting states that an on-chain implementation may misstate. Outside blockchain settings, computational insurance research has likewise extended the Merton deposit-insurance pricing framework to incorporate insurance limits and multiple factors (Yang et al., 2026). Pricing and solvency models of this kind treat the accounting state as an input, whereas the present study asks whether an on-chain implementation records that state faithfully.

### 3.5 Positioning in computational economics

Computational economics treats simulation as a constructive method for analyzing economic mechanisms whose analytic solutions are unavailable or whose implementation details matter (Tesfatsion, 2006; LeBaron & Tesfatsion, 2008). Monte Carlo methods provide the standard computational framework for evaluating financial contracts and risk positions under uncertainty (Glasserman, 2003). At the same time, the credibility of simulation evidence depends on validation and alignment: simulation models must be checked against independent implementations, boundary conditions, and explicit inference criteria (Axtell et al., 1996; Fagiolo et al., 2007; Brenner & Werker, 2007), and reproducible research requires that code, data, and computational environment be available for replication (Peng, 2011). This paper sits at that methodological intersection. The object—an on-chain insurance contract with premium financing and policy-loan collateral—is a financial mechanism whose accounting state is executable code; the method is an invariant-first simulation protocol that couples seeded Monte Carlo paths, contract-level invariant testing, deterministic cross-engine replay, and an archived reproduction environment. The contribution is therefore both a mechanism-level result (what happens when booked premiums are reused as collateral) and a computational method (how to detect and repair accounting failures reproducibly before deployment).

## 4. Experimental design

### 4.1 E1

E1 uses the frozen master seed `20261129`, 9 frequency/severity cells, 3,000 executions, 50 policies per execution, and a 36-month horizon. The Python simulator uses exact integer arithmetic for the Solidity accounting paths. A seeded execution samples delinquency, claim counts, claim severity, and administrative approval. Foundry supplies the invariant and regression harness; the deterministic EVM probe replays selected event streams in a local Hardhat EVM.

For paired repair comparisons, the primary study preserves the archived B0 and variant artifacts. P3/P_all underwriting results are reported separately because the preregistered cash-premium gate rejects the applications before post-issuance settlement can be compared.

### 4.2 E2

E2 is not a replacement for E1. It uses the business-case inputs summarized in Table 1.

**Table 1** E2 business-case inputs and aggregate outcomes

| Parameter | Value |
|---|---:|
| Monthly premium | KRW 1,003,420 |
| Direct phase | 84 months |
| Financed phase | 36 months |
| Direct premium total | KRW 84,287,280 |
| Financed principal | KRW 36,123,120 |
| Premium-principal increase | 42.857143% |
| Simple rate | 3.75% per year |
| Aggregate term | 1,095 days |
| Aggregate simple interest | KRW 4,063,851 |
| Aggregate loan settlement | KRW 40,186,971 |

The 42.857143% headline is principal-only: it is `36,123,120 / 84,287,280`. Interest is reported separately. For the aggregate three-year term, using 1,095 days and Solidity-style floor division, simple interest is KRW 4,063,851 and settlement is KRW 40,186,971.

The original E1 contract stores one active policy loan per policy. It cannot represent 36 concurrent monthly premium-financing tranches without adding behavior outside the frozen experiment. E2 therefore uses a separate, explicitly named Solidity ledger adapter. It preserves the P1–P3 accounting definitions but aggregates the 36 financed instalments into one receivable. This design choice is recorded in the repository's `results/DEVIATIONS.md`.

E2 has two complementary paths:

1. **Circular-premium path:** start with zero cash at underwriting, pay 84 direct premiums, and record 36 financed premiums without token inflow. B0 and P1/P2 can represent the path; P3 and P1+P2+P3 reject the unbacked issuance.
2. **Normal-loan control:** use an already issued policy with 84 cash-funded premiums, then request and repay a KRW 36,123,120 policy loan. This tests post-underwriting false positives; it does not claim that P3 should be re-run after every loan request.

### 4.3 Cross-engine comparison

Following the model-alignment logic of Axtell et al. (1996), the E2 Python and Solidity adapter execute the same deterministic transitions. The comparison covers the six configurations B0, P1, P2, P3, P1+P2, and P1+P2+P3. The stored cross-check compares 20 fields at integer tolerance 0 and reports `all_match=true` for all six configurations. The EVM engine is Hardhat with solc 0.8.20. Foundry separately runs the E2 regression tests.

### 4.4 E3

E3 is a post hoc supplement and does not alter E1 or E2. A0 is the current strict P3 underwriting gate with zero initial recognized cash. A1/P3-D is a test-only alternative that requires an actual USDC deposit of `ceil(coverage/100)` at admission; for the frozen 250,000-USDC limit this is 2,500 USDC. The E1 allocation is applied to 3,000 runs and 50 applications per run for the Python boundary table. Solidity controls cover zero, below-boundary, exact-boundary, and above-boundary deposits, a normal cash-backed loan, and reserve-gated claims/refunds. No claim is made that this is a full on-chain replay of the 3,000 stochastic trajectories.

### 4.5 E4

E4 is a post hoc generalization supplement. It targets the unmodified `ParametricInsurance.sol` and `ReinsurancePool.sol` contracts with separate Handler ghost ledgers. ParametricInsurance is tested for cash conservation, fixed-payout conservation, terminal state transitions, and payout solvency. ReinsurancePool is tested for asset conservation, share conservation, withdrawal limits, and loss propagation after claim draws. Both use Foundry invariant runs=256 and depth=100, plus deterministic boundary tests. The result is portability evidence, not a universal smart-contract safety proof.

### 4.6 Use of AI-assisted tools

During the preparation of this work the author used AI-based tools for code generation, experiment orchestration, and language editing. After using these tools, the author reviewed and edited the content as needed and takes full responsibility for the content of the publication.

## 5. E1 results

### 5.1 Baseline failure rates

In B0, I1 has a violation rate of 0.0, confirming the conservation equation. I2 fails in all 3,000 executions, with a median first failure at month 3. I3 fails in 0.893 of executions, with a median first failure at month 9 and a bootstrap 95% interval of 0.8816666666666667–0.9036666666666666. I4 and I5 each fail in every execution; their median first failures are month 1 and month 2 (Table 2; Fig. 1).

**Table 2** E1 baseline (B0) invariant violation summary over 3,000 executions

| Invariant | Check | Violation rate | Median first failure (month) | Minimal state-changing calls |
|---|---|---:|---:|---:|
| I1 cash conservation | Balance equals deposits plus inflows minus outflows | 0.0 | — | — |
| I2 revenue authenticity | Booked premiums equal cash premiums | 1.0 | 3 | 4 |
| I3 non-circular collateral | Loan does not exceed cash-premium basis | 0.893 | 9 | 6 |
| I4 solvency headroom | Balance covers approved unpaid obligations | 1.0 | 1 | 5 |
| I5 fund separation | Fixed-APR liabilities are backed by own assets | 1.0 | 2 | 1 |

The accounting distortion is visible even before a catastrophic payout. The mean phantom ratio is 0.034448834 and the mean inflation factor is 1.0357485366666666. The booked loss ratio is 1.0055588726666669, while the cash loss ratio is 1.0413860586666666 (Table 3; Fig. 2). Thus, a booked-premium denominator makes the observed loss ratio lower than the cash-premium denominator in this model. The payment-failure rate is 0.899945.

**Table 3** E1 baseline (B0) accounting-distortion and payment outcomes

| Metric | Value |
|---|---:|
| Mean phantom ratio | 0.034448834 |
| Mean inflation factor | 1.0357485366666666 |
| Booked loss ratio | 1.0055588726666669 |
| Cash loss ratio | 1.0413860586666666 |
| Payment-failure rate | 0.899945 |

![Fig. 1](figures/Fig1.png)

**Fig. 1** B0 invariant-violation survival curves over the 36-month horizon for 3,000 Python simulations; each curve is the cumulative fraction of runs in which the invariant has been violated by the given month

![Fig. 2](figures/Fig2.png)

**Fig. 2** B0 booked loss ratio versus cash loss ratio for the 3,000 E1 executions; points below the y = x line indicate that the booked-premium denominator understates the loss ratio

The minimal sequences explain why these are not purely statistical artifacts. A single auto-cover call is enough to expose I5 after the fixed-APR position is projected. The I4 sequence requires 5 state-changing calls: it pays one 20%-of-limit claim (50,000 USDC), leaves a balance of 95 USDC, and then cannot pay a second 50,000-USDC claim. The I3 sequence requires 6 state-changing calls and raises a loan of 1.68 premium units against a cash-based cap of 1.12 premium units.

### 5.2 Repairs and on-chain evidence

P1 removes the I2 violation in the paired E1 model by separating cash and financed premium balances. P2 removes the I3 violation in the corresponding paired model. P3 removes settlement-stage I4 failures in the historical settlement-only analysis, but its preregistered underwriting gate rejects all 50 tested Foundry applications and issues zero policies; P_all similarly rejected all 50 applications. Consequently, a post-issuance payment-cost comparison for P3/P_all is not identified by this experiment and is not imputed.

The cost is measurable. The P1+P2 auto-cover path uses 253,402 gas in the archived repair-gas measurement. The B0 3,650-day compound path uses 1,032,092 gas, while P4 uses 144,613 gas after replacing the day-loop implementation (Table 4). These are local measurements, not a mainnet deployment claim.

**Table 4** E1 repair outcomes, gas measurements, and cross-engine probe summary

| Measurement | Value |
|---|---:|
| P3 Foundry underwriting applications | 50 |
| P3 Foundry underwriting issued | 0 |
| P_all Foundry underwriting rejected | 50 |
| P1+P2 auto-cover gas | 253,402 |
| B0 compound path, 3,650 days (gas) | 1,032,092 |
| P4 compound path, 3,650 days (gas) | 144,613 |
| Deterministic EVM probe runs | 30 |
| Deterministic EVM field tolerance | 0 |

The selected deterministic cross-engine probe contains 30 runs and records zero integer tolerance in the Hardhat artifact. It is a probe of selected state transitions, not a replay of all 3,000 stochastic trajectories.

### 5.3 E3: strict-P3 vacuity and P3-D boundary

Under A0, all 150,000 Python applications are rejected because recognized cash is zero. This is a valid safety result but a vacuous liveness result: no post-issuance payout behavior can be inferred. Under A1/P3-D, 150,000 zero-deposit and 150,000 below-boundary applications are rejected, while all 150,000 exact-boundary and 150,000 above-boundary applications are accepted (Table 5). The exact Solidity boundary agrees: the contract balance and cash ledger both equal 2,500 USDC.

**Table 5** E3 admission boundary results over 150,000 Python applications per arm

| Arm and deposit condition | Applications | Accepted | Rejected |
|---|---:|---:|---:|
| A0 strict P3, zero deposit | 150,000 | 0 | 150,000 |
| A1 P3-D, zero deposit | 150,000 | 0 | 150,000 |
| A1 P3-D, below boundary (2,499.999999 USDC) | 150,000 | 0 | 150,000 |
| A1 P3-D, exact boundary (2,500 USDC) | 150,000 | 150,000 | 0 |
| A1 P3-D, above boundary (2,500.000001 USDC) | 150,000 | 150,000 | 0 |

The Solidity lifecycle controls distinguish admission from settlement. A normal cash-backed loan is accepted, but an under-reserved automatic claim, an Oracle-approved claim, and a maturity refund that would compete with an approved unpaid claim are rejected by the solvency gate. Foundry passes 6/6 E3 tests and Hardhat passes 7/7 registered assertions. The P3-D admission call consumes 589,739 gas, and the deployed P3-D runtime is 28,531 bytes, above the 24,576-byte EVM limit. This makes P3-D an empirical safety–liveness alternative, not a deployment-ready contract.

### 5.4 E4: cross-contract portability

E4 applied the same invariant-first method to two independent original contracts. ParametricInsurance passed PI-1–PI-3 and ReinsurancePool passed RP-1–RP-3 under 25,600 Handler calls per contract (Table 6). Five deterministic boundaries also passed: exact parametric trigger, below-trigger persistence, expiry without payout, atomic insufficient-balance rejection, and share/asset boundary behavior. ParametricInsurance purchase and trigger calls used 270,778 and 152,797 gas, respectively. Its runtime bytecode was 6,747 bytes; ReinsurancePool was 3,363 bytes.

**Table 6** E4 cross-contract portability results

| Contract | Invariants verified | Handler calls | Invariant result | Deterministic boundaries | Runtime bytecode |
|---|---|---:|---|---:|---:|
| ParametricInsurance | PI-1–PI-3 | 25,600 | 3/3 passed | 5/5 shared | 6,747 bytes |
| ReinsurancePool | RP-1–RP-3 | 25,600 | 3/3 passed | 5/5 shared | 3,363 bytes |

The result supports a narrow generalization: the method can be reused when the researcher explicitly defines contract-specific token-flow and state adapters. It does not establish that either contract is safe under production oracle behavior, real insurance data, or arbitrary ERC-20 implementations.

## 6. E2 results: the 7+3 case

### 6.1 Accumulation in B0

The E2 direct phase produces KRW 84,287,280 of cash premiums. The 36 financed instalments add KRW 36,123,120 of principal, so the premium-only total is KRW 120,410,400 and the increase over direct payment is 42.857143% (Table 1). In B0, `circular_books` and `circular_total_paid` both become KRW 120,410,400 even though `circular_cash` remains KRW 84,287,280 (Table 7; Fig. 3). This is the long-horizon manifestation of the same defect: the accounting numerator grows for 36 months without a corresponding cash inflow.

Because B0 derives loan capacity from `totalPaid`, its E2 maximum loan is KRW 67,429,824. The cash-only comparator is KRW 47,200,876, so the collateral-derived headroom is inflated by KRW 20,228,948. P1 corrects the revenue ledger but does not, by itself, change the collateral basis: P1's circular collateral inflation remains the B0 value. This is an important separation of repair responsibilities.

### 6.2 P1–P3 behavior and false-positive control

P2 uses the cash-premium basis and the 50% financed-premium cap. The 36-month financed principal is below the E2 cap of KRW 42,143,640, so P2 accepts the premium-financing receivable but does not allow it to enlarge collateral. In the result file, P2's collateral inflation is zero and its cash-only maximum loan is KRW 47,200,876. P1+P2 also reports cash-only books and zero collateral inflation (Table 7).

P3 rejects the circular path at new issuance because the test offer has zero cash at the gate. Both P3 and P1+P2+P3 have `circular_issue_accepted=false`. This result should be interpreted as a gate result, not as evidence that every policy loan is prohibited.

**Table 7** E2 ledger outcomes across the six repair configurations

| Configuration | Booked premiums (KRW) | Collateral inflation (KRW) | Maximum loan (KRW) | Circular issue accepted | Normal loan accepted |
|---|---:|---:|---:|---|---|
| B0 | 120,410,400 | 20,228,948 | 67,429,824 | Yes | Yes |
| P1 | 84,287,280 | 20,228,948 | 67,429,824 | Yes | Yes |
| P2 | 120,410,400 | 0 | 47,200,876 | Yes | Yes |
| P3 | 0 | 0 | 0 | No | Yes |
| P1+P2 | 84,287,280 | 0 | 47,200,876 | Yes | Yes |
| P1+P2+P3 | 0 | 0 | 0 | No | Yes |

The normal-loan control makes that distinction explicit. After 84 direct cash payments, the repaired configurations P1, P2, P3, P1+P2, and P1+P2+P3 all accept a KRW 36,123,120 cash-funded policy loan: 5/5, or 100%. The aggregate three-year simple interest is KRW 4,063,851. The control therefore supports a narrower claim: P1–P3 can block unbacked issuance or collateral inflation without producing a false positive for this cash-backed post-underwriting loan.

![Fig. 3](figures/Fig3.png)

**Fig. 3** E2 circular-premium ledger and collateral inflation by repair configuration; left, cash premiums versus booked premiums in KRW; right, collateral inflation relative to the cash-only basis; P3 and P1+P2+P3 reject the circular path at issuance and normal cash-loan acceptance is 100% across the repaired configurations

### 6.3 Python/EVM reproducibility

The E2 result contains a monthly CSV, an acceptance CSV, Python JSON, an EVM JSON, a zero-tolerance cross-check JSON, and a ledger figure. All six configurations and all 20 compared fields match exactly. The result is deterministic and does not use E1's Monte Carlo seed.

As an independent environment check, we repeated the core workflow in a clean Ubuntu VM clone at commit `7098fed642c5a9db6fc02419c7d14ea76659dfce`, without overwriting the Windows results. The 3,000-run E1 summary reproduced the B0 rates and payment-failure rate; the E2 six-configuration cross-check and the selected 30-run probe matched at zero tolerance in Hardhat, and the 30-run probe also matched in Foundry. Direct Hardhat regression tests reported 185 passing tests under Node 22.14.0. This is an environment-reproduction check, not a new preregistered experiment; the complete transcript and SHA-256 list are stored in the repository under `results/reproduction_ubuntu/`.

### 6.4 Structural sensitivity and boundary controls

To test whether the 7+3 result is a single-point arithmetic artifact, we ran a separate post hoc grid with 6 direct-payment durations, 6 financed durations, and 3 simple-interest rates, for 108 deterministic cells (Fig. 4). The main 84+36-month, 375-bps cell reproduces the primary E2 B0 books and collateral-inflation values exactly. Across the grid, B0 collateral inflation is non-decreasing as financed duration increases, P2 rejection equals the amount above its 50%-of-cash cap, and changing the interest rate changes settlement interest but not principal-based collateral inflation.

![Fig. 4](figures/Fig4.png)

**Fig. 4** E2 sensitivity grid over direct-payment months, financed months, and simple-interest rates; left, B0 collateral inflation as a percentage over the cash-only maximum loan; right, number of financed months rejected under the P2 50%-of-cash cap

The E2 case lies below the P2 boundary: with 84 direct months, the cap is 42 financed months, so the 36-month case accepts all 36 financed instalments. A deliberately stronger 84+60-month cell accepts 42 financed months and rejects 18, exposing the boundary rather than selecting only a favorable point. The separate Python normal-loan boundary table labels five repaired configurations and evaluates 20 in-range requests; all 20 are accepted. Five requests just above the cash-only maximum are all rejected. This is a falsification-style control against the claim that the repair simply disables all policy loans.

## 7. Discussion

The combined evidence suggests five implementation rules.

First, cash and contractual financing must be separate types, not merely separate comments. P1 makes the revenue denominator auditable, but E2 shows that this alone does not repair collateral if `getMaxLoanAmount` still reads `totalPaid`.

Second, collateral should reference an economically present basis. P2's E2 result is useful precisely because it does not reject every financed premium. It permits a receivable within the registered cap while preventing that receivable from increasing cash-backed loan headroom.

Third, underwriting and settlement are different gates. Strict P3 rejects the zero-cash new-issuance path, while P3-D shows that an explicit cash admission rule can restore liveness at a capital cost. A post-underwriting cash loan is a different transition and should be tested separately rather than counted as an underwriting failure.

Fourth, a solvency invariant must be enforced at the time an obligation is created, not discovered only after the balance is exhausted. The E1 I4 counterexample demonstrates the operational consequence: a valid first claim can consume almost all reserve while leaving the next approved obligation unpaid.

Fifth, portability requires explicit adapters. E4 shows that the invariant-first workflow transfers to parametric payout and share-based risk-pool contracts only after their state transitions and token-flow semantics are separately declared.

These rules generalize as accounting-interface requirements for computational models of tokenized financial contracts, not as a claim that one particular insurance product is universally unsafe. Any digital-finance application that derives credit capacity from cumulative contractual payments should separately identify cash received, receivables, collateral eligibility, and unpaid liabilities. From a computational-economics perspective, the results also mark a limit of purely balance-based verification: a token balance can satisfy cash conservation while the ledger's economic state is misstated. Simulation-based analysis is therefore only as reliable as the state representation it enforces, which makes executable accounting invariants a practical complement to Monte Carlo and agent-based evaluation of smart-contract financial mechanisms (Fagiolo et al., 2007; Peng, 2011).

## 8. Limitations and deviations

The first limitation is external validity. E1 uses one prototype and synthetic behavior; E2 is one Korean-won sales arithmetic scenario. Neither is a portfolio study, a consumer-outcome study, or a regulatory opinion.

The second limitation is model scope. Reinsurance settlement and recovery receivables are excluded. Ceding is represented as a fixed outflow with zero recovery, and no reinsurance reconciliation metrics are created. I5/P4 is evaluated with the archived fund model and its funded-income condition; risk-linked loss propagation and all early-termination interactions are simplified. These limits are documented in the repository's `results/DEVIATIONS.md`.

The third limitation is E2 representation. The original E1 contract has one active policy-loan record, whereas the commercial 7+3 story describes 36 financed instalments. E2 therefore uses a separate aggregate ledger adapter. Its exact Python/EVM agreement validates the adapter, not an unmodified production deployment of 36 concurrent loans.

The fourth limitation is supplementary-experiment status. The 108-cell sensitivity and boundary control were added after the E1 preregistration and are explicitly labeled post hoc. They test structural robustness and repair specificity, not an independent estimate of consumer incidence.

The fifth limitation is EVM coverage. The E2 cross-check uses Hardhat EVM with solc 0.8.20 because the archived cross-check policy records Hardhat as the replacement engine for this Windows session. Foundry runs the E2 regression tests separately, but the E2 JSON cross-check is not a 3,000-trajectory on-chain replay. The E1 selected probe has the same limitation.

The sixth limitation is E3 scope. P3-D is a separately labeled test-only deposit-backed design, not the preregistered P3 and not a production deployment claim. Its boundary and fixed lifecycle controls were run on-chain, but the 3,000 stochastic trajectories were not replayed in Solidity; its runtime bytecode also exceeds the EVM contract-size limit.

The seventh limitation is E4 generalization scope. The two independent contracts use the same MockUSDC and synthetic Foundry Handlers. No external oracle implementation, real insurance claims dataset, or alternative ERC-20 behavior was evaluated.

The independent VM reproduction improves evidence about environment dependence but does not remove two operational caveats: the archived `run_all.sh` required execution-time CRLF normalization, and the clean commit needed a VM-only dependency manifest because the harness package manifest was not versioned. Neither workaround changed the source contract or preregistered parameters.

Finally, the simple-interest calculation treats the financed principal as one aggregate three-year term of 1,095 days. The monthly event timeline remains a 30-day schedule. Different contractual interest accrual conventions would change interest, but not the premium-principal ratio of 42.857143%.

## 9. Conclusion

E1 shows that a cash-conserving token balance can coexist with failures of revenue authenticity, collateral, solvency, and fund separation. E2 translates the same mechanism into a concrete 7+3 premium plan: KRW 36,123,120 of financed principal can lead the baseline B0 ledger to record KRW 120,410,400 of premiums while only KRW 84,287,280 arrived as premium cash, and can inflate collateral-derived loan headroom by KRW 20,228,948. P1+P2 restores the separation between cash and financed premiums; P3 blocks the unbacked issuance path; and the separate control accepts the normal cash-funded loan in all tested repaired configurations. For computational economics, the practical contribution is an executable, reproducible method for auditing and repairing token-denominated financial mechanisms: a five-invariant suite, a seeded Monte Carlo and cross-engine simulation protocol, and a demonstrated separation between a financed receivable and cash-backed collateral in on-chain insurance services.

## Statements and Declarations

**Funding:** The author declares that no funds, grants, or other support were received during the preparation of this manuscript.

**Competing Interests:** The author has no relevant financial or non-financial interests to disclose.

**Author Contributions:** The author is the sole contributor and was responsible for the study conception and design, methodology, software, validation, formal analysis, investigation, data curation, writing—original draft preparation, writing—review and editing, and visualization. The author read and approved the final manuscript.

**Data Availability:** The simulator and harness source code, frozen preregistration parameters, all 3,000 raw Monte Carlo runs, aggregated statistics, Python and Solidity/EVM result files, Foundry and Hardhat logs, and the SHA-256 manifest are available in a public repository. The repository URL and the experiment snapshot identifier are withheld from this anonymized manuscript for double-anonymous review and are provided on the separate title page.

**Code Availability:** The simulator, harness, analysis scripts, and reproduction commands are available in the same public repository described in the Data Availability statement. The repository URL and snapshot identifier are provided on the separate title page.

**Ethics Approval:** Not applicable. This study did not involve human participants, human data, or animals.

**Consent to Participate:** Not applicable.

**Consent for Publication:** Not applicable.

**Use of AI-assisted technologies:** During the preparation of this work the author used AI-based tools for code generation, experiment orchestration, and language editing as described in Section 4.6. After using these tools, the author reviewed and edited the content as needed and takes full responsibility for the content of the publication.

## References

Atzei, N., Bartoletti, M., & Cimoli, T. (2017). A survey of attacks on Ethereum smart contracts (SoK). In *Principles of security and trust* (pp. 164–186). Springer. https://doi.org/10.1007/978-3-662-54455-6_8

Axtell, R., Axelrod, R., Epstein, J. M., & Cohen, M. D. (1996). Aligning simulation models: A case study and results. *Computational and Mathematical Organization Theory*, *1*(2), 123–141. https://doi.org/10.1007/BF01299065

Bekemeier, F., Schär, F., & Schmeiser, H. (2026). Decentralized finance risk transfer and smart contract-based insurance. *Journal of Banking & Finance*, *183*, 107606. https://doi.org/10.1016/j.jbankfin.2025.107606

Brenner, T., & Werker, C. (2007). A taxonomy of inference in simulation models. *Computational Economics*, *30*(3), 227–244. https://doi.org/10.1007/s10614-007-9102-6

Capponi, A., Iyengar, G., & Sethuraman, J. (2023). Decentralized finance: Protocols, risks, and governance. *Foundations and Trends® in Privacy and Security*, *5*(3), 144–188. https://doi.org/10.1561/3300000036

Chen, H., Pendleton, M., Njilla, L., & Xu, S. (2021). A survey on Ethereum systems security: Vulnerabilities, attacks, and defenses. *ACM Computing Surveys*, *53*(3), 1–43. https://doi.org/10.1145/3391195

Darlin, M., Palaiokrassas, G., & Tassiulas, L. (2022). Debt-financed collateral and stability risks in the DeFi ecosystem. In *2022 4th Conference on Blockchain Research & Applications for Innovative Networks and Services (BRAINS)* (pp. 5–12). IEEE. https://doi.org/10.1109/BRAINS55737.2022.9909090

Dutta, H., Nagesh, S., Talluri, J., & Bhaumik, P. (2023). A solution to blockchain smart contract based parametric transport and logistics insurance. *IEEE Transactions on Services Computing*, *16*(5), 3155–3167. https://doi.org/10.1109/TSC.2023.3281516

Fagiolo, G., Moneta, A., & Windrum, P. (2007). A critical guide to empirical validation of agent-based models in economics: Methodologies, procedures, and open problems. *Computational Economics*, *30*(3), 195–226. https://doi.org/10.1007/s10614-007-9104-4

Feng, R. (2023). DeFi insurance. In *Decentralized insurance* (pp. 217–256). Springer. https://doi.org/10.1007/978-3-031-29559-1_9

Gan, J., Su, J., Lin, K., & Zheng, Z. (2025). FinanceFuzz: Fuzzing smart contracts with financial properties. *Blockchain: Research and Applications*, *6*(4), 100301. https://doi.org/10.1016/j.bcra.2025.100301

Glasserman, P. (2003). *Monte Carlo methods in financial engineering*. Springer. https://doi.org/10.1007/978-0-387-21617-1

Goffard, P.-O., & Loisel, S. (2025). Collaborative and parametric insurance on the Ethereum blockchain. *ASTIN Bulletin*, 1–27. https://doi.org/10.1017/asb.2025.10078

Grieco, G., Song, W., Cygan, A., Feist, J., & Groce, A. (2020). Echidna: Effective, usable, and fast fuzzing for smart contracts. In *Proceedings of the 29th ACM SIGSOFT International Symposium on Software Testing and Analysis* (pp. 557–560). ACM. https://doi.org/10.1145/3395363.3404366

Groce, A., & Grieco, G. (2021). echidna-parade: A tool for diverse multicore smart contract fuzzing. In *Proceedings of the 30th ACM SIGSOFT International Symposium on Software Testing and Analysis* (pp. 658–661). ACM. https://doi.org/10.1145/3460319.3469076

Halder, R. (2024). State-based invariant property generation of Solidity smart contracts using abstract interpretation. In *2024 IEEE International Conference on Blockchain (Blockchain)* (pp. 235–242). IEEE. https://doi.org/10.1109/Blockchain62396.2024.00038

Hildenbrandt, E., Saxena, M., Rodrigues, N., Zhu, X., Daian, P., Guth, D., Moore, B., Park, D., Zhang, Y., Stefanescu, A., & Rosu, G. (2018). KEVM: A complete formal semantics of the Ethereum Virtual Machine. In *2018 IEEE 31st Computer Security Foundations Symposium (CSF)* (pp. 204–217). IEEE. https://doi.org/10.1109/CSF.2018.00022

LeBaron, B., & Tesfatsion, L. (2008). Modeling macroeconomies as open-ended dynamic systems of interacting agents. *American Economic Review*, *98*(2), 246–250. https://doi.org/10.1257/aer.98.2.246

Luo, K., Jin, N., & Ma, J. (2025). Concentrated liquidity in Ethereum blockchain’s digital asset trading: Insights from innovative back-testing algorithms. *Computational Economics*, *66*(5), 3607–3635. https://doi.org/10.1007/s10614-024-10823-x

Mansurov, K., Semenov, A., Grigoriev, D., Radionov, A., & Ibragimov, R. (2024). Cryptocurrency exchange simulation. *Computational Economics*, *64*(5), 2585–2603. https://doi.org/10.1007/s10614-023-10495-z

Mavridou, A., Laszka, A., Stachtiari, E., & Dubey, A. (2019). VeriSolid: Correct-by-design smart contracts for Ethereum. In *Financial cryptography and data security* (pp. 446–465). Springer. https://doi.org/10.1007/978-3-030-32101-7_27

Medved, D. (2025). Dynamic pricing and solvency of peer-to-peer insurance: A framework for transparency, risk sharing, and financial sustainability. *Risk Management*, *27*(3), 11. https://doi.org/10.1057/s41283-025-00164-w

Melnikov, I., Lebedeva, I., Petrov, A., & Yanovich, Y. (2025). DeFi risk assessment: MakerDAO loan portfolio case. *Blockchain: Research and Applications*, *6*(2), 100259. https://doi.org/10.1016/j.bcra.2024.100259

Mussoi Almeida, L., Müller, F. M., & Perlin, M. S. (2025). Risk forecasting comparisons in decentralized finance: An approach in constant product market makers. *Computational Economics*, *65*(1), 395–428. https://doi.org/10.1007/s10614-024-10585-6

Nadler, M., Bekemeier, F., & Schär, F. (2023). DeFi risk transfer: Towards a fully decentralized insurance protocol. In *2023 IEEE International Conference on Blockchain and Cryptocurrency (ICBC)* (pp. 1–9). IEEE. https://doi.org/10.1109/ICBC56567.2023.10174937

Peng, R. D. (2011). Reproducible research in computational science. *Science*, *334*(6060), 1226–1227. https://doi.org/10.1126/science.1213847

Qin, K., Zhou, L., Livshits, B., & Gervais, A. (2021). Attacking the DeFi ecosystem with flash loans for fun and profit. In *Financial cryptography and data security* (pp. 3–32). Springer. https://doi.org/10.1007/978-3-662-64322-8_1

Singh, S. F., Michalopoulos, P., & Veneris, A. (2024). BakUP: Automated, flexible, and capital-efficient insurance protocol for decentralized finance. In *2024 IEEE International Conference on Blockchain and Cryptocurrency (ICBC)* (pp. 235–239). IEEE. https://doi.org/10.1109/ICBC59979.2024.10634418

Son, B., Park, S., Lee, J., & Jang, H. (2025). Optimal strategy in blockchain transaction issuances with CIR process. *Computational Economics*, *66*(5), 4137–4159. https://doi.org/10.1007/s10614-024-10839-3

Tesfatsion, L. (2006). Agent-based computational economics: A constructive approach to economic theory. In *Handbook of computational economics* (Vol. 2, pp. 831–880). Elsevier. https://doi.org/10.1016/S1574-0021(05)02016-2

Tolmach, P., Li, Y., Lin, S.-W., Liu, Y., & Li, Z. (2022). A survey of smart contract formal specification and verification. *ACM Computing Surveys*, *54*(7), 1–38. https://doi.org/10.1145/3464421

Tsankov, P., Dan, A., Drachsler-Cohen, D., Gervais, A., Bünzli, F., & Vechev, M. (2018). Securify: Practical security analysis of smart contracts. In *Proceedings of the 2018 ACM SIGSAC Conference on Computer and Communications Security* (pp. 67–82). ACM. https://doi.org/10.1145/3243734.3243780

Wang, Q., Lau, R. Y. K., Si, Y.-W., Xie, H., & Tao, X. (2023). Blockchain-enhanced smart contract for cost-effective insurance claims processing. *Journal of Global Information Management*, *31*(7), 1–21. https://doi.org/10.4018/JGIM.329927

Werner, S., Perez, D., Gudgeon, L., Klages-Mundt, A., Harz, D., & Knottenbelt, W. (2022). SoK: Decentralized finance (DeFi). In *Proceedings of the 4th ACM Conference on Advances in Financial Technologies* (pp. 30–46). ACM. https://doi.org/10.1145/3558535.3559780

Wüstholz, V., & Christakis, M. (2020). Harvey: A greybox fuzzer for smart contracts. In *Proceedings of the 28th ACM Joint Meeting on European Software Engineering Conference and Symposium on the Foundations of Software Engineering* (pp. 1398–1409). ACM. https://doi.org/10.1145/3368089.3417064

Yang, H., Gu, X., Chen, X., Zheng, L., & Cui, Z. (2024). CrossFuzz: Cross-contract fuzzing for smart contract vulnerability detection. *Science of Computer Programming*, *234*, 103076. https://doi.org/10.1016/j.scico.2023.103076

Yang, X., Han, Q., Ni, J., & Li, L. (2026). Research on the expansion of deposit insurance pricing model based on the Merton option pricing framework. *Computational Economics*, *67*(2), 1109–1131. https://doi.org/10.1007/s10614-025-10876-6

Yoon, S., & Choi, J.-Y. (2025). Formal specification and verification of smart contract-based loan management system using TLA+. *IEEE Access*, *13*, 62060–62070. https://doi.org/10.1109/ACCESS.2025.3558081

Zhou, L., Xiong, X., Ernstberger, J., Chaliasos, S., Wang, Z., Wang, Y., Qin, K., Wattenhofer, R., Song, D., & Gervais, A. (2023). SoK: Decentralized finance (DeFi) attacks. In *2023 IEEE Symposium on Security and Privacy (SP)* (pp. 2444–2461). IEEE. https://doi.org/10.1109/SP46215.2023.10179435

## Appendix A. Reproduction commands

Run the E2 Python producer:

```text
python experiments/circular_collateral/simulator/e2_7plus3.py
```

Run the Hardhat EVM producer from `experiments/circular_collateral/harness` with the repository's cross-check configuration, then compare:

```text
$env:HARDHAT_CONFIG=(Resolve-Path .\hardhat.crosscheck.config.cjs).Path
node e2_7plus3_hardhat.cjs
python experiments/circular_collateral/simulator/e2_7plus3.py --compare
```

`paper/numbers.csv` maps manuscript claims to exact JSON/CSV fields and reproduction commands.

Run the E3 boundary producers:

```text
python experiments/circular_collateral/simulator/e3_p3_liveness.py
cd experiments/circular_collateral/harness
forge test --match-contract E3P3LivenessTest
forge test --match-contract E3GasTest
$env:HARDHAT_CONFIG=(Resolve-Path .\hardhat.crosscheck.config.cjs).Path
node e3_p3_liveness_hardhat.cjs
```

Run the E4 cross-contract validation:

```text
cd experiments/circular_collateral/harness
forge test --match-contract '^(E4ParametricInvariantTest|E4ReinsuranceInvariantTest|E4DeterministicBoundaryTest)$'
```

The independent Ubuntu transcript, result snapshots, and final SHA-256 list are in `experiments/circular_collateral/results/reproduction_ubuntu/`.
