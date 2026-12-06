# 실행 결과 요약 — 순환담보·지급능력 불변식 실험

> 사전등록 인수 조건에서 P3와 P_all은 각각 모든 청약을 거절했다. 발급된 증권이 0건이므로 후속 지급 비용과 H5의 지급 비용 기준은 **비교 불가**다.
> 수치 출처는 각 절에 병기. 재현: `experiments/circular_collateral/run_all.sh`.

## 1. 환경
- BASE_COMMIT = `2cef312b2d2f28d60b7bedda7b197c7712159d34` (= 태그 `baseline-b0`, = `main`)
- PREREG_COMMIT = `e460e05f372abca1be5264a45a79a805fe854590`
- HEAD(실행 브랜치 `exp/circular-collateral-fix`) = 커밋 `commits.txt` 참조
- Python 3.11.9 / numpy 2.4.6 / scipy 1.17.1 / pandas 3.1.2 / statsmodels 0.15.0
- solc 0.8.20(via_ir, optimizer runs=1), **Foundry 1.10.1 사용**(온체인 수행, §1b). OZ 5.6.1 / forge-std.
- 마스터 시드 20261129. 자세히는 `env.json`.

## 1b. 온체인(Foundry) 수행 — J-1 해소 (`harness/`, `forge_test_full.log`, `crosscheck.json`)
Foundry 1.10.1 설치 후 온체인 재수행(원본 .sol 미수정, 상속 하네스만 추가; via_ir로 컴파일).
- **Spike-0 Solidity 게이트**(§4): G1·G2·I4·G3 **4/4 PASS**(`harness/test/Spike0.t.sol`).
- **Foundry 불변식 하네스**(§5, `runs=256, depth=100`): **I1 PASS**(건전성), **I2·I3 반례 탐지**,
  I4는 결정적 테스트로 입증. I3 반례는 forge가 **7콜로 자동 축소**(createPolicy→pay→pay→advance→
  autoCover→repay→requestLoan ⇒ loan 1.68 > cap 1.12). `invariant/onchain_invariants.md`.
- **교차검증**(§7.3): Python J-1 vs Foundry **10/10 허용오차-0 일치**(`mc/crosscheck.json`).
- **§7.3 보강 교차검증**: 등록 배분에서 선택한 30개 실행 ID(9셀 × 3 + 셀 0·4·8의 추가 1회)를 동일한 8개 이벤트열로 재생했다. Python J-1과 Solidity 0.8.20을 Hardhat 로컬 EVM에서 실행한 결과, 잔액·장부 보험료·지급 청구·누적납입·누적청구·증권 활성상태·대출 상태·대출금의 **30/30 실행, 8/8 필드 허용오차-0 일치**(`mc/crosscheck30_python.json`, `mc/crosscheck30_hardhat.json`). Foundry용 동일 테스트 소스는 `harness/test/Crosscheck30.t.sol`에 보존했으나 이 Windows 세션에서는 SVM 홈 탐색 오류로 재컴파일하지 못했다.
- **독립 Ubuntu 재현**: clean clone 커밋 `7098fed642c5a9db6fc02419c7d14ea76659dfce`에서 같은 30-run 프로브를 Foundry로 재실행했다. `policyLoans` getter 반환값을 잘못 읽던 테스트 하네스 destructuring을 수정한 뒤 Python–Foundry가 **30/30, 8/8 허용오차-0 일치**했다. 원본 `blockchain-dental` Solidity는 수정하지 않았다. 전체 기록은 `reproduction_ubuntu/`에 있다.
- **가스**(§8.2, `gas/gas_report.json`): autoCover 186,491 · submitClaim(auto) 409,593 ·
  requestPolicyLoan 184,271 · adminPayMaturityRefund 89,304 · **_compound 30d/365d/3650d =
  125k/208k/1,032k gas**(O(경과일) 루프 = D9, P4의 폐형식 교체 근거).
- 바이트코드 keccak256 5종 → `env.json`.

## 2. Spike-0 판정 (`spike0/`)
- **G1 (H0)**: first_autocover_ok=참, second_autocover_reverted=참, **consecutive_successes = 1**,
  **inflation_factor = 1.5** → **H0 기각**(대환만으로 12배 팽창은 성립 불가; 증권당 대출 1건 제한 L798).
- **G2**: 자동지급 1건(보장한도 20% = 50,000 USDC) 즉시 지급 → 잔액 50,095 → 95 USDC,
  **reserve_ratio ≈ 0.0019** (증권 1건·청구 1건으로 준비금 소진).
- **G3**: faucet(B0)에서는 인출 성공하나 **I5 불변식 위반**(미확정 이자 미발행분이 실예치로 뒷받침 안 됨);
  실토큰(파우셋 제거)에서는 고정 APR 인출 **revert**(발행 의존 회계, D9). P4가 닫음.

## 3. RQ1 — Baseline B0 불변식 위반 (`mc/all_runs.csv`, `stats/`)
N = 3,000 실행(9셀 × 333 + 최고분산 셀 3), 코호트 50, 36개월.

| 불변식 | 위반율 | 첫 위반 월(중앙값, 95% CI) | 최소 호출 수 | 원자료 열 |
|---|---|---|---|---|
| I1 현금정합 | **0.0%** (위반 0 — 정상) | — | — | `first_i1_month`, `inv_i1` |
| I2 대변정합 | **100%** | 3 (CI 3–3) | 4 | `first_i2_month`, `inv_i2` |
| I3 순환담보 | **89.3%** | 9 (CI 9–10) | 6 | `first_i3_month`, `inv_i3` |
| I4 지급능력 | **100%** | 1 (CI 1–1) | 5 | `first_i4_month`, `inv_i4` |
| I5 펀드분리 | **100%** | 2 (CI 2–2) | 1 | `first_i5_month`, `inv_i5` |

- 유입 없는 계상 비중(M1, phantom_ratio) 평균 **3.4%**, 담보 팽창계수(M2) 평균 **1.036** (코호트 집계).
  단일 증권 상한은 §1.3(4)대로 33.3%(현금 2P·대환 1건)이며, 코호트 평균은 연체율이 낮아 그보다 작다.
- 손해율 왜곡(M5): 장부 손해율 평균 **1.006** vs 현금 손해율 **1.041** → 장부가 손해율을 **약 3.5%p 과소표시**.
- 지급 실패율(M4) **90.0%** — 자동지급·만기환급이 준비금 소진 후 대거 실패.
- 최소 위반 시퀀스: `invariant/minimal_sequences.md` (I2=4콜, I3=6콜, I4=5콜, I5=1콜).
- **I1은 전 3,000 실행에서 위반 0** — 회계 항등식 `B = D+C+R−Pc−Pr−L−X`가 정수로 정확히 성립(모델 건전성 확인).

## 4. RQ2 — 지급 단계만 모델링한 기존 분석

아래 표와 `stats/mcnemar.json`, 그림 F2·F3의 P3 및 P_all은 인수 상한을 생략한 과거 분석이다. 사전등록 조건의 결과는 §5에 보고한다.

| | B0 | P1 | P2 | P3 | P4 | P_all |
|---|---|---|---|---|---|---|
| I2 | 1.00 | **0.00** | 1.00 | 1.00 | 1.00 | **0.00** |
| I3 | 0.89 | 0.89 | **0.00** | 0.96† | 0.89 | **0.00** |
| I4 | 1.00 | 1.00 | 1.00 | **0.00** | 1.00 | **0.00** |
| I5 | 1.00 | 1.00 | 1.00 | 1.00 | **0.00** | **0.00** |
| 지급실패율 | 0.90 | 0.90 | 0.90 | **0.00** | 0.90 | **0.00** |

- 이 모델의 단독 적용에서 각 수리는 대응하는 불변식의 관측 위반율을 0으로 낮췄다. P3는 지급 단계만 모델링했고 P4에는 10,000 USDC의 수익 버킷을 배정했다.
- McNemar 정확검정: 네 짝 모두 **b = 전건, c = 0, p < 1e-16, Holm 보정 후에도 기각**(유의).
- † P3 적용 시 I3 위반율이 0.89→0.96으로 소폭 상승: 게이트가 지급을 막아 증권이 더 오래 활성 유지 →
  약관대출 노출 기회 증가. P3는 I3를 대상하지 않으므로 P2와 함께(P_all) 닫힌다.

## 5. RQ3 — 사전등록 조건의 인수 결과와 후속 지급 비용

| 버전 | Foundry 청약 / 거절 / 발급 | Python 청약 / 거절 / 발급 (각 3,000회) | 후속 보험금·만기환급 비용 |
|---|---:|---:|---|
| B0 (Foundry 대조군) | 50 / 0 / 50 | — | §5.1 |
| P3 | 50 / 50 / 0 | 150,000 / 150,000 / 0 | **비교 불가** |
| P_all | 50 / 50 / 0 | 150,000 / 150,000 / 0 | **비교 불가** |

청약 1건의 월 보험료는 100 USDC, 보장한도는 250,000 USDC였다. 인수 시점의 인정 현금 보험료는 0 USDC였고, 보장한도에 필요한 납입액은 2,500 USDC였다. 관리자 준비금 50,000 USDC는 별도로 보유했다. Foundry에서 동일 청약을 제출해 저장된 거절 사유와 발급 건수를 확인했다. Python에서는 동결된 9셀에서 실행마다 50건을 심사했다. 두 버전 모두 후속 지급 시도가 0건이어서 지급 가스·실패율·H5의 비용 비율을 산출할 수 없다. 원자료는 `underwriting_foundry.json`, `underwriting_foundry.log`, `mc/underwriting/mask_{4,15}/underwriting_runs.csv`에 있다.

- 270개 시나리오에서 지급 단계의 게이트만 반영한 Python 모형은 I4 기준을 통과하는 준비금을 B0 12,378,158, P3 1,076 USDC로 추정했다. 모델은 게이트 보류를 지급 실패 분자에서 제외한다. 이 수치로 P3 인수 후 판매 가능한 보장한도나 실제 미지급률을 판단할 수 없다.
- 기존 B0 가스 하네스에서 대환은 186,491 gas, 소액 자동지급은 409,593 gas였다. 수리 전후 비교에는 §5.1의 동일 조건 측정값을 사용한다.

### 5.1 수리본 회귀와 짝지은 가스 측정

Foundry 1.10.1, solc 0.8.20, via IR, optimizer runs=1. 새 계측에서는 B0도 같은 테스트에서 다시 측정했다. 아래 값은 인수 규칙 반영 후 경로당 1회 성공 호출의 gasleft 차이다. 원자료는 `gas/repair_gas.json`, 전체 로그는 `repair_gas_after_underwriting.log`다.

| 호출 | B0 | P1 | P2 | P1+P2 |
|---|---:|---:|---:|---:|
| 연체 보험료 대환 | 188,758 | 252,377 | 234,587 | 253,402 |
| 소액 청구 자동지급 | 408,723 | 409,028 | 409,079 | 409,132 |
| 관리자 만기환급 | 89,142 | 89,491 | 91,911 | 91,921 |

보험 회귀 3건, 펀드 회귀 5건, 신규 인수 1건, 가스 측정 1건이 통과했다. P1+P2에서 현금 납입 200 USDC와 대환 100 USDC를 구분했고, 대출 상환 후 실제 만기환급은 140 USDC였다. 로컬 실험의 보험 런타임 바이트코드는 B0 24,892바이트, P_atomic 26,835바이트로 둘 다 24,576바이트를 넘는다. 이 측정은 일반 배포 가능성을 확인하지 않는다.

| 10,000 USDC·연 9% 포지션 경과일 | B0 추가 투자 가스 | P4 추가 투자 가스 | P4와 B0의 잔액 차이(μUSDC) |
|---:|---:|---:|---:|
| 30 | 124,980 | 142,799 | +15 |
| 365 | 208,060 | 144,057 | +180 |
| 3,650 | 1,032,092 | 144,613 | +2,898 |

P4의 WAD 이진거듭제곱은 세 시점 모두 독립적인 고정밀 폐형식의 μUSDC 내림값과 일치했다. B0는 매일 내림한다. B0 잔액 기준 상대오차는 각각 1.49×10⁻⁹, 1.65×10⁻⁸, 1.18×10⁻⁷로 모두 10⁻⁹를 초과한다. 펀드별·수익자별 수익을 입금해 이자를 지급했고 토큰 총발행량은 일정했다. 같은 실험에서 해당 펀드에 수익을 배정하지 않으면 원금은 인출할 수 있지만, 약정이자를 포함한 부채가 자산을 초과한다. P4의 I5 결과에는 수익 재원 조건이 붙는다.

### 5.2 만기환급률 100% 민감도

Python J-1로 B0 주 분석의 매 여섯 번째 실행 ID(6~3,000)를 선택했다. 9셀에 각 55~56회, 총 500회다. 70% 비교군은 같은 ID·시드이며 기존 36개월 요약 500행과 재계산값이 모든 열에서 일치했다. 원자료는 `mc/refund_100/`에 있다(월별 18,000행, 체크포인트 1,500행).

| 500쌍, 36개월 기준 | 환급률 70% | 환급률 100% |
|---|---:|---:|
| I1 / I2 / I3 / I4 / I5 위반 실행 수 | 0 / 500 / 445 / 500 / 500 | 0 / 500 / 411 / 500 / 500 |
| 실행당 누적 환급액 중앙값(USDC) | 32,491.48 | 44,410.01 |
| 전체 지급 실패 건수 / 전체 지급 시도 건수 | 90.06% | 91.55% |

같은 실행끼리 뺀 환급액 차이의 중앙값은 +10,994.98 USDC였다.

### 5.3 E2 — 별도 `7+3` 영업 사례

E2는 E1의 사전등록 파라미터·시드·원자료를 변경하지 않는 별도 사후 시나리오다. 원화 정수 단위에서 월 보험료 1,003,420원, 직접 납입 84개월, 대환 36개월, 연 3.75% 단리로 계산했다. 원본 컨트랙트가 증권당 활성 약관대출 1건만 표현하므로 36개월 대환분은 별도 aggregate ledger adapter로 모델링했으며, E1 온체인 결과를 대체하지 않는다.

| 항목 | 결과 |
|---|---:|
| 직접 납입 합계 | 84,287,280원 |
| 대환 원금 | 36,123,120원 |
| 보험료 원금 증가율 | 42.857143% |
| B0 장부 보험료 | 120,410,400원 |
| B0 담보 팽창 | 20,228,948원 |
| P2 현금담보 기준 최대 대출 | 47,200,876원 |
| P3/P_all 무현금 신규 발행 | 거절 |
| 정상 현금대출 통제 | 수리 마스크 5/5 허용 |

Python과 Solidity adapter는 Hardhat EVM(solc 0.8.20)에서 6 masks × 20 fields를 정수 허용오차 0으로 일치시켰다(`e2_7plus3_crosscheck.json`). Foundry E2 회귀 2건도 독립 Ubuntu에서 통과했다. P3 결과는 발행 시점 인수 게이트이며, 모든 약관대출 금지를 의미하지 않는다.

### 5.4 E2 구조적 민감도·경계 통제

직접 납입 6개 × 대환 기간 6개 × 단리율 3개, 총 108개 결정 셀을 Python에서 별도 실행했다. B0 담보 팽창의 대환기간 단조성, P2 현금납입 50% 경계, 금리와 원금 기준 담보 팽창의 분리를 모두 확인했다. 주 E2의 84+36개월·375 bps 셀은 기존 B0 장부·담보 팽창 값과 일치한다.

84개월 직접납입에서 P2 경계는 42개월이다. 60개월 대환 셀은 42개월을 허용하고 18개월을 거절했다. 별도 Python 정상 현금대출 경계 표는 수리 마스크 5개를 라벨링한 20개 한도 이내 요청을 모두 허용하고, 5개 한도 초과 요청을 모두 거절했다. 이 보강은 사후 분석이며 모든 민감도 셀을 EVM에서 재생한 결과가 아니다. 원자료는 `e2_7plus3_sensitivity.csv`, `e2_7plus3_normal_loan_boundary.csv`, `e2_sensitivity_summary.json`이다.

### 5.5 독립 재현 결과

독립 Ubuntu VM에서 3,000회 E1 요약은 B0 I2=1.0, I3=0.893, I4=1.0, I5=1.0, 지급 실패율=0.899945로 기존 결과와 일치했다. Node 22.14.0으로 프로젝트 디렉터리에서 직접 실행한 Hardhat 회귀는 185 passing이었다. Foundry 통과군은 Spike-0 4건, Crosscheck30 1건, E2 2건, P1/P2 회귀 3건, 이자 5건, underwriting 1건, gas 1건이다. I1 통과와 I2/I3/I4 의도적 탐지 실패는 일반 회귀 실패가 아니라 결함 탐지 증거로 별도 보존했다.

### 5.6 E3 — P3 안전성·사용가능성 경계와 현금담보 대안

E3는 E1/P3의 사전등록 결과를 변경하지 않는 사후 보강 실험이다. 현재 strict P3(A0)는
초기 인정 현금 보험료가 0일 때 발행을 거절하므로, 안전성만으로는 liveness를 주장할 수
없다. 이에 실제 USDC 예치가 있는 테스트 전용 대안 P3-D(A1)를 별도 구현했다. 보장한도
250,000 USDC의 최소 예치액은 `ceil(coverage/100) = 2,500 USDC`다.

| 통제 | 표본/실행 | 결과 |
|---|---:|---|
| A0 strict P3, 무현금 발행 | 150,000건 | 150,000 거절, 0 발급 |
| A1 P3-D, 0 또는 최소액 미만 | 각 150,000건 | 0 및 2499.999999 USDC 모두 100% 거절 |
| A1 P3-D, 정확한 최소액 | 150,000건 | 100% 허용 |
| A1 P3-D, 최소액 초과 | 150,000건 | 100% 허용 |

Python 경계 표본 전체는 `e3_p3_liveness/summary.json` 및 원자료
`e3_p3_liveness/applications.csv`에 있다(`engine: python-sim`). 실제 Solidity에서는
Foundry 6개 통제와 Hardhat EVM 7개 통제가 모두 통과했다. 정확한 경계에서 contract
balance와 `cashPremiums`가 2,500 USDC로 일치했고, 정상 현금담보 약관대출(최대
1,400 USDC, 1,000 USDC 인출)은 허용됐다. 반면 준비금이 부족한 자동청구, Oracle 승인
지급, 승인된 미지급 청구를 침해하는 만기환급은 `Reserve gate`로 차단됐다. Hardhat
원자료는 `e3_p3_liveness/hardhat_boundary.json`, Foundry 원자료는
`e3_p3_liveness/gas_and_bytecode.json`이다.

E3 호출 gas는 strict P3 무현금 거절 32,408, P3-D 발행+예치 589,739, 정상 현금대출
179,448, 자동청구 gate revert 319,742, 만기환급 gate revert 58,503이었다.
배포된 runtime bytecode는 P_atomic 26,839바이트, P3-D 28,531바이트로 측정되어
24,576바이트 한도를 넘는다. 따라서 P3-D는 안전성·사용가능성 경계를 보여주는 실험
대안이지, 즉시 배포 가능한 production 계약이라는 주장이 아니다.

### 5.7 E4 — 독립 계약 일반화 검증

E4는 원본 계약을 수정하지 않고 `ParametricInsurance.sol`과
`ReinsurancePool.sol`에 계약별 ghost ledger를 적용했다. 두 계약 모두
Foundry invariant runs=256, depth=100에서 각각 25,600회의 Handler 호출을
재생했으며, 현금·지급·상태/지분 보존 불변식이 모두 통과했다. Handler 호출
revert는 0건이었다.

| 계약 | 검증한 불변식 | 결과 |
|---|---|---|
| ParametricInsurance | PI-1 현금, PI-2 지급, PI-3 상태·지급능력 | 3/3 통과 |
| ReinsurancePool | RP-1 자산, RP-2 지분, RP-3 인출·자산 한도 | 3/3 통과 |
| 결정적 경계 | trigger, expiry, 부족 잔액 원자성, partial/full withdrawal, draw | 5/5 통과 |

ParametricInsurance는 trigger 직전, 정확한 trigger, 만료 후, 지급재원 부족을
검증했고, 재원 부족 revert 후 coverage가 Active로 보존됨을 확인했다.
ReinsurancePool은 부분 인출·추가 예치·청구 draw·전량 인출 후 자산과 지분이
0이 되는 경계를 확인했다. `deterministic.json`의 gas는 구매 270,778,
trigger 지급 152,797이며 runtime bytecode는 ParametricInsurance 6,747바이트,
ReinsurancePool 3,363바이트였다.

이는 두 계약이 안전하다는 보편적 증명이 아니다. 다만 DentalInsurance의 특정
필드에 종속되지 않고, 토큰 흐름과 상태 의미를 계약별 adapter로 명시하면
동일한 불변식 검증 절차를 독립 상태기계에 이식할 수 있음을 보여준다.

## 6. 파일 목록과 해시
- `MANIFEST.sha256` 참조. 주요: `mc/raw/run_00001.csv`..`run_03000.csv`(3,000), `mc/all_runs.csv`(3,000행),
  `mc/checkpoints.csv`(9,000행=3,000×{12,24,36}), `mc/variants/{P1..P_all}/all_runs.csv`,
  `stats/*.json`, `spike0/*`, `invariant/minimal_sequences.md`, `figures/F1..F5.png`,
  `capital_efficiency.json`, `mc/crosscheck30_*.json`, `e2_7plus3_*.csv/json`,
  `e3_p3_liveness/{applications.csv,summary.json,python_e3.log,foundry_e3.log,foundry_e3_gas.log,hardhat_e3.log,hardhat_boundary.json,gas_and_bytecode.json}`,
  `e4_cross_contract/{environment.json,foundry_e4.log,deterministic.json}`,
  `e2_sensitivity_summary.json`, `git_diff.patch`, `commits.txt`.
- 독립 재현 원문·스냅샷·해시: `reproduction_ubuntu/ubuntu_reproduction.log`,
  `reproduction_ubuntu/evidence/`, `reproduction_ubuntu/SHA256SUMS.txt`.

## 7. 하지 못한 것 / 확인되지 않은 것 (정직하게)
1. **온체인 수행 범위**: Foundry 1.10.1로 ①Solidity Spike-0(4/4 PASS) ②불변식 fuzz(runs256/depth100: I1 PASS·I2/I3 반례) ③기존 결정적 교차검증(10/10) ④가스 ⑤바이트코드 keccak을 완료했다. §7.3 보강분은 Windows에서 Hardhat으로 30/30, 8/8 필드 일치를 확인했고, 독립 Ubuntu에서 Foundry도 같은 프로브를 30/30, 8/8 허용오차-0으로 재검증했다. 이 보강분은 원래 3,000회 확률적 이벤트열을 온체인에서 그대로 재생한 결과가 아니라, 동일 상태전이를 검증하는 결정적 프로브다. I4의 랜덤 fuzz 가중치는 사용자 결정으로 범위에서 제외했다. P3와 P_all의 온체인 검증 범위는 신규 인수까지이며, 발급을 전제로 하는 지급 게이트의 실행 및 비용은 비교 불가다.
2. **행동 모형 가정**: 납입/대환/상환/약관대출 uptake(3%/월)/청구/만기 타임라인은 run_mc.py에 문서화한
   가정이다. 사전 고정 파라미터(λ, s, P, 한도, 준비금, 시드 등)는 바꾸지 않았으나, 행동 가정 자체는
   온체인 교차검증으로 확정되어야 한다.
 3. **E3 온체인 범위**: A0/A1 경계와 고정 lifecycle 통제는 Foundry·Hardhat에서 실행했지만,
    E1 3,000개 확률적 이벤트열 전체를 Solidity로 재생한 것은 아니다. A1은 E1 P3를
    소급 변경하지 않는 테스트 전용 deposit-backed 대안이며, P3-D의 production 배포
    적합성은 검증하지 않았다.
 4. **E4 일반화 범위**: 독립 두 계약에서 불변식 portability를 검증했지만, 두 계약 모두
    동일 MockUSDC와 합성 Handler를 사용했다. 실제 외부 oracle·보험 데이터·다른
    token implementation까지 일반화한 결과는 아니다.
 5. **I5 모델 범위**: 펀드 분리는 faucet 의존·공유잔액의 구조적 위반으로 모델링했고 결정적이다. riskLinked
    풀 손실(drawForClaim) 전파·조기해지 페널티 상호작용은 단순화했다.
 6. **만기 분산(12/24/36)**: 01이 정확한 만기일을 명시하지 않아 체크포인트에 맞춰 분산 배정한 선택(QUESTIONS.md).
 7. **재보험**: 범위 밖(01 §1.5). ceding 5%는 고정 유출로만 계상(I1에 X로 반영), 회수·대사 지표는 만들지 않음.
 8. **독립 실행환경 편차**: clean clone의 `run_all.sh`는 CRLF 때문에 직접 실행되지 않아 원본을 변경하지 않고 실행 시 `tr -d '\r'`로 정규화했다. 또한 harness package manifest가 커밋에 없어 OpenZeppelin 설치용 manifest를 VM에만 생성했다. 독립 재현은 환경 의존성 검증이며, 새 사전등록 실험이나 3,000 trajectory 온체인 재생을 의미하지 않는다.
