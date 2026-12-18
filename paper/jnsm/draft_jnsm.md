# Accounting-Integrity Invariants for On-Chain Insurance: Circular Premium Financing, Solvency Gates, and a 7+3 Business Case

Jongjae Lee

Independent Researcher, Seoul, Republic of Korea

ORCID: https://orcid.org/0009-0001-2693-1482

Email: privat@naver.com

## Abstract

On-chain insurance contracts can appear solvent while their accounting state records obligations or revenue that are not supported by token flows. We study this failure mode in a Solidity dental-insurance prototype using five executable invariants: cash conservation, revenue authenticity, non-circular collateral, solvency headroom, and fund separation. Experiment E1 replays 3,000 seeded Python simulations of 50 policies over 36 months, complemented by Foundry tests and a deterministic Hardhat Ethereum Virtual Machine probe. In the baseline, revenue authenticity fails in every run, non-circular collateral fails in 89.3% of runs, and solvency and fund separation each fail in 100% of runs; median first failures occur in months 3, 9, 1, and 2, respectively. A Korean-won (KRW) business case (E2) with 84 direct monthly payments of KRW 1,003,420 and 36 financed months shows that the baseline books KRW 120,410,400 although only KRW 84,287,280 arrived as premiums, inflating collateral-derived loan headroom by KRW 20,228,948. Targeted repairs separate cash from financed premiums, derive collateral from cash payments, and reject unbacked new issuance, while a normal cash-funded policy loan is accepted in all five repaired configurations. Deposit-backed admission boundaries and two independent contracts further test liveness and portability. Python and Solidity ledgers match at zero integer tolerance. The results support invariant-first accounting interfaces for on-chain insurance services.

**Keywords:** smart-contract insurance; invariant testing; premium financing; circular collateral; solvency; reproducibility

## 1. Introduction

Insurance contracts implemented as token ledgers combine three kinds of state that are usually separated in conventional accounting: cash movements, contractual entitlements, and underwriting measurements. This compression is convenient, but it creates a dangerous reference cycle when a financed premium is treated as collected revenue and the resulting cumulative premium is reused as collateral. A contract can therefore increase a policy's apparent paid premium without receiving tokens, then authorize a larger cash loan against the inflated figure. Prior work has catalogued smart-contract attack classes [1] and analyzed composability and lending risks in decentralized finance [2,3], yet the accounting interaction between premium financing and policy-loan collateral in on-chain insurance services remains a distinct systems-management problem.

The central question of this paper is not whether a policy-loan feature is commercially useful. It is whether its accounting representation preserves the distinction between (i) cash that arrived, (ii) a financed premium or receivable, and (iii) collateral that may support a real cash loan. We investigate this question through executable invariants rather than through a claim-level audit alone.

The paper makes five contributions:

1. It defines and executes five cross-function invariants for a token-denominated insurance prototype, with minimal counterexample sequences and seeded Monte Carlo evidence.
2. It evaluates targeted repairs: P1 separates cash and financed ledgers, P2 derives collateral from cash premiums and caps financed accumulation, P3 introduces underwriting and settlement gates, and P4 separates funded interest from faucet issuance.
3. It adds E2, a concrete 7+3 sales-plan scenario. E2 isolates the business arithmetic in Korean won, compares the B0 ledger with P1–P3, and tests that a normal cash-funded policy loan is not rejected merely because premium financing is treated conservatively.
4. It adds E3 as a boundary study of P3 safety versus liveness, with an explicitly labeled deposit-backed alternative and paired Foundry/Hardhat lifecycle controls.
5. It tests portability by applying contract-specific accounting adapters to two independent, unmodified insurance/risk-sharing contracts rather than treating DentalInsurance as the only validation target.

The contribution is deliberately narrower than a full actuarial or regulatory validation. The results show what the prototype records and what the invariants detect; they do not establish the profitability, legality, suitability, or consumer value of a particular insurance sales plan.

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

### 3.1 Smart-contract security and invariant testing

Smart contracts concentrate asset custody and state transitions in immutable code, and surveys document recurring defect classes such as re-entrancy, access-control errors, and arithmetic flaws [1]. Property-based and invariant fuzzing tools such as Echidna [4] and its multi-core variant echidna-parade [5] search for violated user-defined properties, while FinanceFuzz [6] targets financial properties of smart contracts and CrossFuzz [7] extends fuzzing to cross-contract interactions. These tools provide the execution infrastructure; the question left open for insurance is which invariant set captures accounting failures that preserve token-balance arithmetic. Our work contributes an insurance-specific invariant suite (cash conservation, revenue authenticity, non-circular collateral, solvency headroom, and fund separation), minimal counterexample sequences, and paired repair measurements rather than a new fuzzing engine.

### 3.2 Decentralized finance, collateral, and lending risk

Decentralized finance (DeFi) research has examined the mechanics and risks of over-collateralized lending, liquidation, and composability [2]. Flash-loan studies show how atomic borrowing and repayment can be used to manipulate on-chain state [3], and Darlin et al. analyze stability risks associated with debt-financed collateral in the DeFi ecosystem [8]. Our threat model differs from these protocol-level lending analyses: the object is a premium-financing receivable in an insurance contract, where a contractual obligation is booked as cumulative premium paid and then reused as the collateral basis for a policy loan. We study this self-reference through invariant violations and repair gates rather than market-level liquidation dynamics.

### 3.3 On-chain insurance and solvency

A growing literature examines blockchain-based insurance mechanisms. Dutta et al. propose a smart-contract-based parametric solution for transport and logistics insurance [9], Wang et al. design blockchain-enhanced smart contracts for insurance claims processing [10], and Feng discusses DeFi insurance models [11]. Goffard and Loisel introduce a blockchain-based insurance scheme that combines parametric and collaborative elements with a pool of surplus providers [12], while Medved examines dynamic pricing and solvency in peer-to-peer insurance [13] and Nadler et al. propose a decentralized insurance protocol for DeFi risk transfer [14]. BakUP [15] proposes an automated, capital-efficient insurance protocol for decentralized finance. These works focus on risk-transfer design, pricing, and solvency at the product or protocol level. We focus on an implementation-level accounting property: whether the ledger's recorded revenue and loan headroom are supported by token inflows. The two perspectives are complementary; solvency models assume accounting states that an on-chain implementation may misstate.

### 3.4 Positioning in network and service management

Network and service management research has developed taxonomies for management functionality and emerging service environments [16]. An on-chain insurance service is a managed distributed system whose lifecycle—underwriting, premium collection, policy-loan administration, claims settlement, and fund accounting—spans multiple contracts and requires operational assurances that the managed state reflects the managed assets. Our invariants are runtime management controls for such services: they can be executed against contract state transitions before deployment and embedded as admission or settlement gates, and they are accompanied by reproducible measurement artifacts. This places the contribution in the systems-management domain as an accounting-integrity control for managed smart-contract services, rather than as a standalone cryptographic primitive.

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

The E2 Python and Solidity adapter execute the same deterministic transitions. The comparison covers the six configurations B0, P1, P2, P3, P1+P2, and P1+P2+P3. The stored cross-check compares 20 fields at integer tolerance 0 and reports `all_match=true` for all six configurations. The EVM engine is Hardhat with solc 0.8.20. Foundry separately runs the E2 regression tests.

### 4.4 E3

E3 is a post hoc supplement and does not alter E1 or E2. A0 is the current strict P3 underwriting gate with zero initial recognized cash. A1/P3-D is a test-only alternative that requires an actual USDC deposit of `ceil(coverage/100)` at admission; for the frozen 250,000-USDC limit this is 2,500 USDC. The E1 allocation is applied to 3,000 runs and 50 applications per run for the Python boundary table. Solidity controls cover zero, below-boundary, exact-boundary, and above-boundary deposits, a normal cash-backed loan, and reserve-gated claims/refunds. No claim is made that this is a full on-chain replay of the 3,000 stochastic trajectories.

### 4.5 E4

E4 is a post hoc generalization supplement. It targets the unmodified `ParametricInsurance.sol` and `ReinsurancePool.sol` contracts with separate Handler ghost ledgers. ParametricInsurance is tested for cash conservation, fixed-payout conservation, terminal state transitions, and payout solvency. ReinsurancePool is tested for asset conservation, share conservation, withdrawal limits, and loss propagation after claim draws. Both use Foundry invariant runs=256 and depth=100, plus deterministic boundary tests. The result is portability evidence, not a universal smart-contract safety proof.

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

![F1](figures/F1_survival_curves.png)

**Fig. 1** B0 invariant-violation survival curves over the 36-month horizon for 3,000 Python simulations; each curve is the cumulative fraction of runs in which the invariant has been violated by the given month

![F4](figures/F4_loss_ratio_distortion.png)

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

![E2 ledger](figures/e2_7plus3_ledger.png)

**Fig. 3** E2 circular-premium ledger and collateral inflation by repair configuration; left, cash premiums versus booked premiums in KRW; right, collateral inflation relative to the cash-only basis; P3 and P1+P2+P3 reject the circular path at issuance and normal cash-loan acceptance is 100% across the repaired configurations

### 6.3 Python/EVM reproducibility

The E2 result contains a monthly CSV, an acceptance CSV, Python JSON, an EVM JSON, a zero-tolerance cross-check JSON, and a ledger figure. All six configurations and all 20 compared fields match exactly. The result is deterministic and does not use E1's Monte Carlo seed.

As an independent environment check, we repeated the core workflow in a clean Ubuntu VM clone at commit `7098fed642c5a9db6fc02419c7d14ea76659dfce`, without overwriting the Windows results. The 3,000-run E1 summary reproduced the B0 rates and payment-failure rate; the E2 six-configuration cross-check and the selected 30-run probe matched at zero tolerance in Hardhat, and the 30-run probe also matched in Foundry. Direct Hardhat regression tests reported 185 passing tests under Node 22.14.0. This is an environment-reproduction check, not a new preregistered experiment; the complete transcript and SHA-256 list are stored in the repository under `results/reproduction_ubuntu/`.

### 6.4 Structural sensitivity and boundary controls

To test whether the 7+3 result is a single-point arithmetic artifact, we ran a separate post hoc grid with 6 direct-payment durations, 6 financed durations, and 3 simple-interest rates, for 108 deterministic cells (Fig. 4). The main 84+36-month, 375-bps cell reproduces the primary E2 B0 books and collateral-inflation values exactly. Across the grid, B0 collateral inflation is non-decreasing as financed duration increases, P2 rejection equals the amount above its 50%-of-cash cap, and changing the interest rate changes settlement interest but not principal-based collateral inflation.

![E2 sensitivity](figures/e2_7plus3_sensitivity.png)

**Fig. 4** E2 sensitivity grid over direct-payment months, financed months, and simple-interest rates; left, B0 collateral inflation as a percentage over the cash-only maximum loan; right, number of financed months rejected under the P2 50%-of-cash cap

The E2 case lies below the P2 boundary: with 84 direct months, the cap is 42 financed months, so the 36-month case accepts all 36 financed instalments. A deliberately stronger 84+60-month cell accepts 42 financed months and rejects 18, exposing the boundary rather than selecting only a favorable point. The separate Python normal-loan boundary table labels five repaired configurations and evaluates 20 in-range requests; all 20 are accepted. Five requests just above the cash-only maximum are all rejected. This is a falsification-style control against the claim that the repair simply disables all policy loans.

## 7. Discussion

The combined evidence suggests five implementation rules.

First, cash and contractual financing must be separate types, not merely separate comments. P1 makes the revenue denominator auditable, but E2 shows that this alone does not repair collateral if `getMaxLoanAmount` still reads `totalPaid`.

Second, collateral should reference an economically present basis. P2's E2 result is useful precisely because it does not reject every financed premium. It permits a receivable within the registered cap while preventing that receivable from increasing cash-backed loan headroom.

Third, underwriting and settlement are different gates. Strict P3 rejects the zero-cash new-issuance path, while P3-D shows that an explicit cash admission rule can restore liveness at a capital cost. A post-underwriting cash loan is a different transition and should be tested separately rather than counted as an underwriting failure.

Fourth, a solvency invariant must be enforced at the time an obligation is created, not discovered only after the balance is exhausted. The E1 I4 counterexample demonstrates the operational consequence: a valid first claim can consume almost all reserve while leaving the next approved obligation unpaid.

Fifth, portability requires explicit adapters. E4 shows that the invariant-first workflow transfers to parametric payout and share-based risk-pool contracts only after their state transitions and token-flow semantics are separately declared.

These rules generalize as accounting-interface requirements, not as a claim that one particular insurance product is universally unsafe. Any application that derives credit capacity from cumulative contractual payments should separately identify cash received, receivables, collateral eligibility, and unpaid liabilities.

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

E1 shows that a cash-conserving token balance can coexist with revenue, collateral, solvency, and fund-separation failures. E2 translates the same mechanism into a concrete 7+3 premium plan: KRW 36,123,120 of financed principal can make B0 record KRW 120,410,400 of premiums while only KRW 84,287,280 arrived as premium cash, and it can inflate collateral-derived loan headroom by KRW 20,228,948. P1+P2 restores the semantic separation; P3 blocks the unbacked issuance path; and the separate control accepts the normal cash-funded loan in all tested repaired configurations. The practical contribution is an auditable invariant suite and a reproducible separation between a financed receivable and cash-backed collateral.

## Statements and Declarations

**Funding:** No funding was received for conducting this study.

**Competing Interests:** The author has no relevant financial or non-financial interests to disclose.

**Ethics Approval:** This study did not involve human participants, human data, or animals. Ethics approval was not required.

**Consent to Participate:** Not applicable.

**Author Contributions:** Jongjae Lee is the sole author. He conceived the study, designed and executed the experiments, analyzed the results, and wrote the manuscript.

**Data Availability:** The datasets and analysis artifacts generated and analyzed during the current study are available in the public GitHub repository at https://github.com/leeyonsei78/capstone_project_delta (directories `paper/`, `experiments/circular_collateral/`, and `paper/jnsm/`). The repository includes the simulator and harness source code, frozen preregistration parameters, all 3,000 raw Monte Carlo runs, aggregated statistics, Python and Solidity/EVM result files, Foundry and Hardhat logs, and the SHA-256 manifest. The experiment snapshot analyzed in this manuscript corresponds to commit `5b703822a146de27240cef2b1065d02c84fa5d15` of the repository's `main` branch.

**Use of AI Tools:** During the preparation of this work, the author used AI-based tools for code generation, experiment orchestration, and language editing. The author reviewed and edited all output and takes full responsibility for the content of the publication.

## References

1. Atzei, N., Bartoletti, M., Cimoli, T.: A survey of attacks on Ethereum smart contracts (SoK). In: Principles of Security and Trust, pp. 164–186. Springer, Berlin (2017). https://doi.org/10.1007/978-3-662-54455-6_8
2. Werner, S., Perez, D., Gudgeon, L., Klages-Mundt, A., Harz, D., Knottenbelt, W.: SoK: decentralized finance (DeFi). In: Proceedings of the 4th ACM Conference on Advances in Financial Technologies, pp. 30–46. ACM (2022). https://doi.org/10.1145/3558535.3559780
3. Qin, K., Zhou, L., Livshits, B., Gervais, A.: Attacking the DeFi ecosystem with flash loans for fun and profit. In: Financial Cryptography and Data Security, pp. 3–32. Springer, Berlin (2021). https://doi.org/10.1007/978-3-662-64322-8_1
4. Grieco, G., Song, W., Cygan, A., Feist, J., Groce, A.: Echidna: effective, usable, and fast fuzzing for smart contracts. In: Proceedings of the 29th ACM SIGSOFT International Symposium on Software Testing and Analysis, pp. 557–560. ACM (2020). https://doi.org/10.1145/3395363.3404366
5. Groce, A., Grieco, G.: echidna-parade: a tool for diverse multicore smart contract fuzzing. In: Proceedings of the 30th ACM SIGSOFT International Symposium on Software Testing and Analysis, pp. 658–661. ACM (2021). https://doi.org/10.1145/3460319.3469076
6. Gan, J., Su, J., Lin, K., Zheng, Z.: FinanceFuzz: fuzzing smart contracts with financial properties. Blockchain: Research and Applications 6(4), 100301 (2025). https://doi.org/10.1016/j.bcra.2025.100301
7. Yang, H., Gu, X., Chen, X., Zheng, L., Cui, Z.: CrossFuzz: cross-contract fuzzing for smart contract vulnerability detection. Science of Computer Programming 234, 103076 (2024). https://doi.org/10.1016/j.scico.2023.103076
8. Darlin, M., Palaiokrassas, G., Tassiulas, L.: Debt-financed collateral and stability risks in the DeFi ecosystem. In: 2022 4th Conference on Blockchain Research & Applications for Innovative Networks and Services (BRAINS), pp. 5–12. IEEE (2022). https://doi.org/10.1109/brains55737.2022.9909090
9. Dutta, H., Nagesh, S., Talluri, J., Bhaumik, P.: A solution to blockchain smart contract based parametric transport and logistics insurance. IEEE Transactions on Services Computing 16(5), 3155–3167 (2023). https://doi.org/10.1109/tsc.2023.3281516
10. Wang, Q., Lau, R.Y.K., Si, Y.-W., Xie, H., Tao, X.: Blockchain-enhanced smart contract for cost-effective insurance claims processing. Journal of Global Information Management 31(7), 1–21 (2023). https://doi.org/10.4018/jgim.329927
11. Feng, R.: DeFi insurance. In: Decentralized Insurance, Springer Actuarial, pp. 217–256. Springer, Cham (2023). https://doi.org/10.1007/978-3-031-29559-1_9
12. Goffard, P.-O., Loisel, S.: Collaborative and parametric insurance on the Ethereum blockchain. ASTIN Bulletin 1–27 (2025). https://doi.org/10.1017/asb.2025.10078
13. Medved, D.: Dynamic pricing and solvency of peer-to-peer insurance: a framework for transparency, risk sharing, and financial sustainability. Risk Management 27(3), 11 (2025). https://doi.org/10.1057/s41283-025-00164-w
14. Nadler, M., Bekemeier, F., Schär, F.: DeFi risk transfer: towards a fully decentralized insurance protocol. In: 2023 IEEE International Conference on Blockchain and Cryptocurrency (ICBC), pp. 1–9. IEEE (2023). https://doi.org/10.1109/icbc56567.2023.10174937
15. Singh, S.F., Michalopoulos, P., Veneris, A.: BakUP: automated, flexible, and capital-efficient insurance protocol for decentralized finance. In: 2024 IEEE International Conference on Blockchain and Cryptocurrency (ICBC), pp. 235–239. IEEE (2024). https://doi.org/10.1109/icbc59979.2024.10634418
16. van der Hooft, J., Claeys, M., Bouten, N., et al.: Updated taxonomy for the network and service management research field. Journal of Network and Systems Management 26(3), 790–808 (2018). https://doi.org/10.1007/s10922-017-9443-y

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
