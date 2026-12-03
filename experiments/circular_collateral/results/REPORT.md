# 실행 결과 요약 — 순환담보·지급능력 불변식 실험

> 원자료에서 옮겨 적음. engine: **python-sim (J-1)**. 온체인(Foundry) 부분은 미수행(§7, DEVIATIONS D-2026-12-03-01).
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

## 4. RQ2 — 탐지 행렬 / 불변식 최소성 (`stats/mcnemar.json`, `figures/F2`)
단독 수리별 위반율(3,000 실행):

| | B0 | P1 | P2 | P3 | P4 | P_all |
|---|---|---|---|---|---|---|
| I2 | 1.00 | **0.00** | 1.00 | 1.00 | 1.00 | **0.00** |
| I3 | 0.89 | 0.89 | **0.00** | 0.96† | 0.89 | **0.00** |
| I4 | 1.00 | 1.00 | 1.00 | **0.00** | 1.00 | **0.00** |
| I5 | 1.00 | 1.00 | 1.00 | 1.00 | **0.00** | **0.00** |
| 지급실패율 | 0.90 | 0.90 | 0.90 | **0.00** | 0.90 | **0.00** |

- 각 수리는 **대상 불변식만** 닫는다(P1→I2, P2→I3, P3→I4, P4→I5) → **최소이며 충분**한 집합.
- McNemar 정확검정: 네 짝 모두 **b = 전건, c = 0, p < 1e-16, Holm 보정 후에도 기각**(유의).
- † P3 적용 시 I3 위반율이 0.89→0.96으로 소폭 상승: 게이트가 지급을 막아 증권이 더 오래 활성 유지 →
  약관대출 노출 기회 증가. P3는 I3를 대상하지 않으므로 P2와 함께(P_all) 닫힌다.

## 5. RQ3 — 수리 비용 (`capital_efficiency.json`, `gas/gas_report.json`)
| 버전 | I4 유지 최소 준비금(USDC) | 보장능력@50k(USDC, 중앙값) | autoCover 가스 | 위반 수(I2–I5) |
|---|---|---|---|---|
| B0 | ~12,378,158 | 85,029 | 186,491 (온체인) | 4 |
| P3 | **~1,076** | 85,062 | — | 3 |
| P_all | **~1,076** | 85,025 | — | **0** |

- **핵심**: 온체인 지급능력 게이트(P3)는 I4를 유지하는 최소 준비금을 **약 12.4M → ~1k USDC**로 낮춘다
  (게이트가 초과 지급을 선차단하므로 '지급 실패형 파산'이 상태로 전환됨). 운영 준비금 50,000에서
  보장능력(실지급 청구) 감소는 중앙값 기준 **무시 가능**(85,029 → 85,025) — 비용은 꼬리(최악 셀)의
  지급 실패율 90%→0%에 집중된다. H5(준비금 증가율 ≤20%)는 **증가가 아니라 감소**로 충족.
- **가스는 온체인 측정 완료**(`gas/gas_report.json`): autoCover 186,491, submitClaim(auto) 409,593,
  _compound 30d/365d/3650d = 125k/208k/1,032k(O(경과일), P4 폐형식 교체 근거). RQ3의 비용은 가스보다
  **준비금(자본효율)**에서 크게 나타난다. P1~P4 Solidity 패치본은 미작성이라 수리본 가스 Δ는 미측정.

## 6. 파일 목록과 해시
- `MANIFEST.sha256` 참조. 주요: `mc/raw/run_00001.csv`..`run_03000.csv`(3,000), `mc/all_runs.csv`(3,000행),
  `mc/checkpoints.csv`(9,000행=3,000×{12,24,36}), `mc/variants/{P1..P_all}/all_runs.csv`,
  `stats/*.json`, `spike0/*`, `invariant/minimal_sequences.md`, `figures/F1..F5.png`,
  `capital_efficiency.json`, `git_diff.patch`, `commits.txt`.

## 7. 하지 못한 것 / 확인되지 않은 것 (정직하게)
1. **온체인 수행 완료, 일부 축소**: Foundry 1.10.1로 ①Solidity Spike-0(4/4 PASS) ②불변식 fuzz(runs256/depth100:
   I1 PASS·I2·I3 반례) ③교차검증(허용오차 0, 10/10) ④가스 ⑤바이트코드 keccak **완료**.
   **남은 축소**: (a) §7.3 9셀×30실행 이벤트열 전수 재생은 미구현(결정적 경로·최소반례 상수로 대조);
   (b) I4는 랜덤 fuzz 미포착 → 결정적 테스트로 입증; (c) 수리 P1~P4의 **Solidity 패치본 미작성**
   (RQ3 자본효율·귀속·수리 후 가스 Δ는 Python 모델 기준). engine 표식은 전 산출물에 유지.
2. **행동 모형 가정**: 납입/대환/상환/약관대출 uptake(3%/월)/청구/만기 타임라인은 run_mc.py에 문서화한
   가정이다. 사전 고정 파라미터(λ, s, P, 한도, 준비금, 시드 등)는 바꾸지 않았으나, 행동 가정 자체는
   온체인 교차검증으로 확정되어야 한다.
3. **I5 모델 범위**: 펀드 분리는 faucet 의존·공유잔액의 구조적 위반으로 모델링했고 결정적이다. riskLinked
   풀 손실(drawForClaim) 전파·조기해지 페널티 상호작용은 단순화했다.
4. **만기 분산(12/24/36)**: 01이 정확한 만기일을 명시하지 않아 체크포인트에 맞춰 분산 배정한 선택(QUESTIONS.md).
5. **재보험**: 범위 밖(01 §1.5). ceding 5%는 고정 유출로만 계상(I1에 X로 반영), 회수·대사 지표는 만들지 않음.
