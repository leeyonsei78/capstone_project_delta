# Claude Code / Codex 실행 지시서 — 순환담보·지급능력 불변식 실험

> **범위(v1.1, 2026-12-03)**: 불변식 I1~I5 · 수리 P1~P4. 재보험(`ReinsurancePool`)은 수정·시험·검증 대상이 아니며, ceding 5%는 고정 유출로만 쓴다(01 §1.5).
>
> **사용법**: 이 파일 전체를 복사해 Claude Code(또는 Codex CLI)의 첫 프롬프트로 붙여넣는다. 작업 디렉터리는 `capstone_project_delta` 저장소 루트다(2026-12-03 `capstone_project_beta`에서 실험 대상만 옮긴 저장소이며, `blockchain-dental/`과 `paper/circular_collateral_exp/`가 루트 바로 아래에 있다). 먼저 `paper/circular_collateral_exp/01_experiment_plan.md`를 읽고, 그 문서의 §2(가설) · §5(불변식) · §6(객관성 장치)을 **수정하지 않고** 따른다.

---

## 0. 역할과 최종 목표

당신은 스마트컨트랙트 실험 실행자다. 목표는 **측정 → 자동 탐지 → 수리 → 비용 산정**의 네 단계를 재현 가능한 형태로 완수하고, 원시 산출물을 저장소에 남기는 것이다.

완료의 정의(모두 충족해야 함):
1. `results/spike0/`에 게이트 3종의 결과가 있다.
2. `results/forge_test_full.log`에 `forge test` **전체 원시 로그**가 절단 없이 있다.
3. `results/mc/`에 3,000회 실행의 **원시 CSV**가 있다.
4. `results/gas/`, `results/capital_efficiency.json`에 가스·자본효율 비교가 있다.
5. `git diff baseline-b0..HEAD`가 `results/git_diff.patch`로 저장되어 있다.
6. `results/REPORT.md`에 §7 형식의 요약이 있다.

---

## 1. 절대 규칙 (위반 시 작업 무효)

### R1. 사전 고정값은 수정할 수 없다 (p-hacking 방지)

아래는 **커밋된 사전 등록값**이다. 실행 중 바꾸지 않는다. 바꿔야만 하는 사유가 생기면 (a) 바꾸지 말고 먼저 `results/QUESTIONS.md`에 적고 멈춘 뒤 사용자에게 보고한다.

- 마스터 시드 `20261129`, 시드 파생 `SeedSequence([20261129, cell_id, run_index])`
- 청구빈도 λ ∈ {0.5, 2.0, 6.0} / 청구심도 s ∈ {5%, 18%, 40%} of coverageLimit
- 실행 수 3,000 (9셀 × 333 + 최고분산 셀 3), 코호트 50 증권, 36개월, 체크포인트 12/24/36
- 보험료 100 USDC/월, 보장한도 250,000 USDC, 초기 준비금 50,000 USDC, 만기환급율 70%(주)/100%(민감도 500회)
- 코호트 50 증권 = 유연납입 30%(15) + 보장한도 상한 근처 10%(5) + 기본 60%(30). 연체확률 p_delinq ∈ {5%, 20%}, 관리자 승인율 90%, 청구금액 변동 ±15%(균등)
- 부트스트랩 10,000회, α=0.05, Holm 보정
- 불변식 I1~I5의 **정의·수식** (01 문서 §5). 술어를 느슨하게/엄격하게 바꾸지 않는다.

**범위 제외(이번 실행에서 지킬 선)**: 재보험(`ReinsurancePool.sol`)은 **수정·테스트·검증 대상이 아니다**. 재보험 대사 불변식과 재보험 정합 수리는 01 문서에서 범위 밖으로 떼어졌으므로(01 §1.5), ceding 5%를 **고정 유출 파라미터**로만 쓰고 회수는 0으로 둔다. `ReinsurancePool`의 상태 변수·`drawForClaim`을 시험하거나 고치는 작업을 만들지 않는다.

**금지 예시**: 위반이 안 나와서 임계값을 바꾸기, 실패 실행을 제외하기, 코호트를 줄이기, 시드를 여러 번 돌려 유리한 결과 고르기, 시나리오를 추가해 유의성을 만들기.

### R2. `main` 브랜치 원본은 보존한다

- **Baseline B0 = 태그 `baseline-b0`가 가리키는 커밋**이다. 이 저장소(`capstone_project_delta`)의 `main` 첫 커밋으로, `capstone_project_beta`에서 `blockchain-dental/`과 `paper/circular_collateral_exp/`를 그대로 옮긴 상태다(2026-12-03 이관). 전체 해시는 `git rev-parse baseline-b0`로 확인하고, 그 값을 `results/BASE_COMMIT.txt`에 그대로 적는다. 기준은 **브랜치 tip이 아니라 태그**다(`main`이 나중에 전진해도 B0는 불변).
- 모든 수정은 브랜치 `exp/circular-collateral-fix` **에서만** 한다.
- `main`에 직접 커밋·푸시 금지, `git reset --hard`·`git rebase` 금지, 원본 컨트랙트 파일 **덮어쓰기 금지**.
- 테스트용 뷰가 필요하면 **상속 컨트랙트**(`DentalInsuranceHarness is DentalInsurance`)로 추가한다. 원본 `.sol` 파일 변경은 `git diff`에 반드시 드러나야 한다.
- 시작 시 `git rev-parse baseline-b0 > results/BASE_COMMIT.txt`(동결 베이스라인)와 `git rev-parse HEAD > results/HEAD_AT_START.txt`(현재 HEAD)를 **둘 다** 남긴다. 이관 직후라면 둘은 같은 값이고, 이후 커밋이 쌓이면 HEAD만 앞선다.

### R3. 요약만 남기지 않는다

- `forge test`는 `-vvvv` 전체 로그를 **파일로** 저장한다. 파이프로 `tail`/`grep`만 통과시키지 않는다.
- Monte Carlo는 **실행 단위 원시 CSV**(1행 = 1이벤트 또는 1월 상태)를 남긴다. 평균만 저장 금지.
- 가스·자본효율은 JSON으로 남긴다(`gas_report.json`, `capital_efficiency.json`).
- 실패·revert·중단된 실행도 **삭제하지 않는다**. `deviations` 열로 표시한다.

---

## 2. 입력 (저장소에서 직접 확인할 것)

| 파일 | 확인할 내용 |
|---|---|
| `blockchain-dental/contracts/DentalInsurance.sol` | `autoCoverArrearsWithLoan`(L794), `getMaxLoanAmount`(L653), `_payMaturityRefund`(L1146), `submitClaim`(L1019), `_autoPayClaim`(L1001), `submitApplication`(L449), `_underwrite`(L527), `_cedeToPool`(L858 — ceding 5% 고정 유출만 확인) |
| `blockchain-dental/contracts/AltInvestmentFund.sol` | `invest`(L187), `_investRiskLinked`(L224), `withdraw`(L248), `_compound`(L110), `_fundInterest`(L97) |
| `blockchain-dental/contracts/ReserveFund.sol` | `_compound`(L77), `_accrue`(L87), `_fundInterest`(L64) |
| `blockchain-dental/scripts/deploy.js` | 준비금 50,000, ceding 5%, 환급율 70%, 펀드 APR |
| `blockchain-dental/test/*.test.js` | 기존 테스트 기대값(회귀 방지용) |
| `paper/circular_collateral_exp/01_experiment_plan.md` | RQ·가설·불변식 명세 |

**먼저 할 일**: 위 파일을 읽고 §8의 "코드 좌표"와 실제가 일치하는지 확인한다. 불일치하면 `results/QUESTIONS.md`에 적고 멈춘다.

---

## 3. 0단계 — 환경 준비

```bash
git status --porcelain          # 깨끗해야 함. 아니면 먼저 보고
git rev-parse --verify baseline-b0 >/dev/null || { echo "BASELINE_TAG_MISSING"; }
git merge-base --is-ancestor baseline-b0 HEAD && echo BASE_OK || echo BASE_MISMATCH
git checkout -b exp/circular-collateral-fix

mkdir -p experiments/circular_collateral/{pre-registration,harness,patched,simulator,results/{spike0,invariant,gas,mc/raw,stats,figures}}
echo "$(git rev-parse baseline-b0)" > experiments/circular_collateral/results/BASE_COMMIT.txt
git rev-parse HEAD > experiments/circular_collateral/results/HEAD_AT_START.txt

python3 -m pip install --quiet scipy pandas statsmodels
command -v forge || { echo "FOUNDRY_MISSING"; }

# Foundry 설치 (없을 때만)
curl -L https://foundry.paradigm.xyz | bash && foundryup
forge --version
```

`results/env.json`에 반드시 기록: `solc_version`, `forge_version`, `python_version`, `numpy`, `scipy`, `pandas`, `os`, `BASE_COMMIT`(= `git rev-parse baseline-b0` 값), `HEAD_AT_START`, 컨트랙트 바이트코드 `keccak256`.

**Foundry를 설치할 수 없으면**: J-1 대안(§9)으로 진행하고 `results/DEVIATIONS.md`에 기록한다. 임의로 끝내지 말고 사용자에게 알린다.

---

## 4. 1단계 — Spike-0 (게이트, 결과에 따라 이후가 갈린다)

`experiments/circular_collateral/harness/test/Spike0.t.sol`을 작성한다. MockUSDC(6 decimals)로 로컬 배포한다.

### G1 — H0 검정: "대환만으로 12개월 → 장부 12배"가 성립하는가

```solidity
// 의사 코드 (실제 구현은 프로젝트 스타일에 맞춘다)
policy = createPolicy(alice, P=100e6, limit=250_000e6, maturity=365d, r=70, flexible=true);
payPremium(policy); payPremium(policy);                 // 현금 2P, totalPaid=2P
autoCoverArrearsWithLoan(policy);                        // 성공 기대
assertEq(policies(policy).totalPaid, 3 * P);
vm.warp(now + 30 days);
vm.expectRevert(bytes("Existing loan not repaid"));      // ★ 두 번째 대환은 실패해야 함
autoCoverArrearsWithLoan(policy);
// 12회 연속 대환 시도 → 성공 횟수 기록 (기대: 1)
```

**기록**: `spike0/G1.json` = `{first_autocover_ok, second_autocover_reverted, consecutive_successes, total_paid_after, cash_paid_after, inflation_factor}`.
**판정 규칙**: `consecutive_successes == 1`이고 `inflation_factor == 1.5` → **H0 기각(예상대로)**. 다른 결과가 나오면 **멈추고 보고**한다(내부 계산이 틀렸을 수 있으므로 이후 단계 진행 금지).

### G2 — 자동지급 1건의 준비금 소진

```solidity
depositFunds(50_000e6);                       // 준비금
policy = submitApplication("A", 30, 100e6, 250_000e6, 365, 70, 2, false); // coverageCount=2 → 자동승인
payPremium(policy);
submitClaim(policy, 50_000e6, "D0120", "");   // 20% 임계값 → 즉시 지급
// 기록: 지급 성공 여부, 지급 후 잔액, reserve_ratio = balance / initial_reserve
```

**기록**: `spike0/G2.json`. 기대: 지급 성공, 잔액 0, `reserve_ratio == 0`. 실패하면 `oracleModeEnabled` 값을 확인해 기록.

### G3 — 펀드 공유 잔액에 의한 인출 실패

```solidity
// 고정APR 펀드 1개 + riskLinked 펀드 1개 등록
// (a) 투자자 A: 고정APR 펀드에 투자 (락업 0일로 등록해 즉시 인출 가능하게)
// (b) 투자자 B: riskLinked 펀드에 투자 → 자금이 ReinsurancePool로 이동
// (c) 풀에서 자금이 빠져나간 상태에서 A의 인출 시도
```

**기록**: `spike0/G3.json` = `{fixed_apr_withdraw_reverted, revert_reason, balance_before, required, available}`.

**게이트 판정 후 `results/spike0/VERDICT.md`** 작성: H0 채택/기각, G2·G3 결과, 이후 RQ1의 중심을 어디에 둘지 1문단. (Spike-0은 **게이트 3종**으로 끝난다 — 재보험 관련 확인은 범위 밖이다.)

---

## 5. 2단계 — 불변식 하네스 (I1~I5)

### 5.1 구조

```
harness/
├── foundry.toml               # solc 고정, optimizer 200, fs_permissions
├── remappings.txt             # @openzeppelin/=lib/openzeppelin-contracts/
├── src/DentalInsuranceHarness.sol   # 테스트 전용 뷰 상속 (원본 수정 금지)
├── src/Ghost.sol                    # 누적 카운터
├── handler/Handler.sol              # 상태 변경 함수 20개 이하로 노출
└── test/Invariants.t.sol
```

### 5.2 Handler 원칙

- 외부 공개 함수만 호출한다(내부 함수 직접 호출 금지 — 실제 공격면을 반영해야 함).
- 각 호출 전 `vm.prank(actor)`로 **행위자 구분**(보험계약자 / 관리자 / LP / 오라클 / 제3자).
- 모든 호출의 성공/실패를 `ghost.calls[fn][ok]`로 집계한다(성공률이 결과표에 들어감).
- `fail_on_revert = false`로 설정하고 revert 사유를 분류해 기록한다.
- 시간 진행: `vm.warp`는 handler의 별도 액션(`advance(days)`)으로만.

### 5.3 불변식 (01 문서 §5의 정의를 그대로)

```solidity
function invariant_cashConservation() public;      // I1
function invariant_revenueAuthenticity() public;   // I2
function invariant_nonCircularCollateral() public; // I3
function invariant_solvencyHeadroom() public;      // I4
function invariant_fundIsolation() public;         // I5
```

- `runs = 256`, `depth = 100`, `fail_on_revert = false`.
- 반례가 나오면 `results/invariant/<invariant_name>_<run>.json`에 **호출 시퀀스 전체**와 상태 스냅샷을 저장한다.
- 반례를 **수동으로 최소화**해 `results/invariant/minimal_sequences.md`에 남긴다(불변식별 최소 호출 수 → T5에 사용).

### 5.4 B0에서 기대하는 결과

| 불변식 | 기대 | 아니면 |
|---|---|---|
| I1 | 위반 0 (회계 항등식이 맞아야 정상) | 하네스 버그로 간주, ghost 집계 재검토 |
| I2 | 위반 발생 (`totalPremiumsCollected > cashIn`) | auto-cover 호출이 handler에 있는지 확인 |
| I3 | 위반 발생 (대환 1건으로 담보 초과) | `cashPremiumsOf` 재구성식 확인 |
| I4 | 위반 발생 (준비금 고갈 후) | G2 재현 여부 확인 |
| I5 | 위반 발생 (공유 잔액) | 락업 0일 설정 확인 |

**I1이 위반되면 멈추고** 원인을 분석한다(그 자체가 새로운 발견일 수 있으므로 `QUESTIONS.md`에 적고 보고).

---

## 6. 3단계 — 수리 P1~P4

`experiments/circular_collateral/patched/`에 **누적 적용**으로 작성한다. 각 버전은 이전 버전을 상속/복사해 만들고, 단독 적용 측정을 위해 **플래그 컨트랙트**(`P_atomic(uint8 mask)`)를 하나 둔다(mask 비트 = P1..P4).

| 버전 | 필수 변경 | 자체 테스트(반드시 작성) |
|---|---|---|
| P1 | `cashPremiums`, `financedPremiums`, `accruedLiabilities` 상태·이벤트·뷰. `totalPremiumsCollected`는 현금만 | auto-cover 후 I2 통과 |
| P2 | `getMaxLoanAmount`가 `cashPremiumsOf(policy)` 기준. 대환분은 receivable, 담보·환급 대상 제외. 대환 누적 상한 = 현금납입의 50% | 대환 후 I3 통과, 기존 대출 기능 회귀 테스트 |
| P3 | `settle` 계열 진입부 여력 검사 + `ReserveGateTripped` + 인수 시 `coverageLimit ≤ 100 × cashPremiums`(계수는 상수로 노출) | 준비금 부족 시 지급 거부, I4 통과 |
| P4 | 이자를 보험료·운용수익 버킷에서 지급(파우셋 제거), `_compound` 폐형식(이진거듭제곱, WAD) | I5 통과, d=30/365/3650 가스 측정, 값 일치(±1e-9) |

**요구**: 수리 후에도 기존 `test/*.test.js`의 의도된 동작(대출 실행·상환·만기환급)이 유지되어야 한다. 회귀 테스트를 Foundry로 옮겨 `PatchedRegression.t.sol`을 만든다.

---

## 7. 4단계 — Monte Carlo (3,000회)

### 7.1 실행

```bash
python3 experiments/circular_collateral/simulator/run_mc.py \
  --seed 20261129 --runs 3000 --months 36 --cohort 50 \
  --freight-cells "0.5,2.0,6.0" --severity-cells "0.05,0.18,0.40" \
  --out experiments/circular_collateral/results/mc
```

### 7.2 반드시 지킬 것

- 실행 1회 = 컨트랙트 1 인스턴스 + 증권 50 + 36개월. 12·24개월은 체크포인트로 기록.
- 9셀 배분: 각 333, 최고분산 셀(λ=6.0, s=0.40)에 3 추가 → 총 3,000. 배분표를 `mc/allocation.json`에 저장.
- 각 실행의 이벤트를 **원시 CSV**로 남긴다(스키마 §8.3).
- 모델은 01 문서 §1.3의 회계 항등식을 그대로 구현한다. **추정·근사 금지**(수수료·이자 계산은 정수 연산으로).
- revert(지급 실패)는 예외로 던지지 말고 **이벤트로 기록**한다.

### 7.3 온체인 교차검증

3,000 중 30 실행(9셀 × 3 + 3)을 선택해, Python이 만든 **이벤트열을 Foundry에서 재생**하고 상태 변수를 비교한다. 허용오차 **0**(정수 완전일치). 불일치가 1건이라도 있으면 모델을 고치고 **전체 재실행**(부분 재사용 금지). 결과는 `results/mc/crosscheck.json`에 실행별 일치/불일치와 불일치 필드 목록.

---

## 8. 5단계 — 통계·산출물 스키마

### 8.1 통계

```bash
python3 experiments/circular_collateral/simulator/stats.py \
  --in experiments/circular_collateral/results/mc \
  --out experiments/circular_collateral/results/stats --seed 20261129
```

- 부트스트랩 10,000회 percentile CI(실행 단위 재표본).
- B0 vs Pk 짝 비교: McNemar 정확검정. `b+c == 0`이면 `p=1.0`, `note:"no discordant pairs"`.
- Holm 보정 후 p를 **함께** 저장(보정 전 p도 보존).
- 효과크기: 비율은 %p 차이, 연속은 중앙값 차이 + Cliff's δ.

출력 파일: `stats/bootstrap_ci.json`, `stats/mcnemar.json`, `stats/descriptives.json`, `stats/holm.json`.

### 8.2 가스·자본효율

`results/gas/gas_report.json`
```json
{"B0": {"autoCover": {"median":0,"iqr":[0,0],"n":0}, "submitClaim_auto": {}, "payMaturityRefund": {}, "compound": {"30":{},"365":{},"3650":{}}},
 "P_all": { "...": {} }, "unit": "gas"}
```

`results/capital_efficiency.json`
```json
{"versions": ["B0","P1","P2","P3","P4","P_all"],
 "required_reserve_usdc": {"B0":0,"P_all":0},
 "coverage_capacity_usdc": {"B0":0,"P_all":0},
 "capital_increase_pct": 0.0,
 "coverage_decrease_pct": 0.0,
 "method": "binary search on initial reserve to keep I4 with 95% confidence",
 "n_scenarios": 0}
```

### 8.3 Monte Carlo CSV 스키마

`results/mc/raw/run_00001.csv` (1행 = 1 이벤트)
```
run_id,month,event,policies,cells,policy_ok,amount_usdc,cash_in_usdc,financed_usdc,ceded_usdc,
claims_paid_usdc,refund_paid_usdc,loans_out_usdc,loan_repaid_usdc,balance_usdc,
inv_i1,inv_i2,inv_i3,inv_i4,inv_i5,revert_reason
```
`ceded_usdc`는 재보험으로 나가는 고정 유출(5%)이다. 회수(recovery) 열은 두지 않는다.

`results/mc/all_runs.csv` (1행 = 1 실행)
```
run_id,cell_id,lambda,severity,checkpoint_month,n_policies,cash_in,
financed,total_paid,ceded,loans_out,loan_repaid,claims_paid,refund_paid,
final_balance,phantom_ratio,inflation_factor,loss_ratio_booked,loss_ratio_cash,
first_i1_month,first_i2_month,first_i3_month,first_i4_month,first_i5_month,
payment_failures,payment_attempts,deviations
```

재보험 대사·회수권 관련 열·지표는 만들지 않는다(01 §1.5 범위 외).

---

## 9. 6단계 — 마감

```bash
git diff baseline-b0..HEAD > experiments/circular_collateral/results/git_diff.patch
git log --oneline baseline-b0..HEAD > experiments/circular_collateral/results/commits.txt
python3 experiments/circular_collateral/simulator/figures.py \
  --in experiments/circular_collateral/results --out experiments/circular_collateral/results/figures
find experiments/circular_collateral/results -type f -exec sha256sum {} + \
  | sort -k2 > experiments/circular_collateral/results/MANIFEST.sha256
```

### J-1 대안 (Foundry 불가 시)

Python 시뮬레이터만으로 RQ1·RQ3을 수행한다. 이때 `results/DEVIATIONS.md`에 "온체인 대조 생략"을 명시하고, 논문 Limitations에 그대로 쓴다. **온체인 결과를 시뮬레이션으로 대체해 표기하지 않는다.**

---

## 10. 최종 보고 형식 (`results/REPORT.md`)

```markdown
# 실행 결과 요약 (자동 생성 금지 — 원자료에서 옮겨 적을 것)

## 1. 환경
- BASE_COMMIT / PREREG_COMMIT / HEAD
- solc, forge, python, numpy, scipy 버전
- Foundry 사용 여부, 미사용 시 사유

## 2. Spike-0 판정
- G1: H0 기각/채택 (근거 수치: 연속 대환 성공 횟수, inflation_factor)
- G2: 자동지급 후 reserve_ratio
- G3: 펀드 인출 revert 여부

## 3. RQ1 (B0)
| 불변식 | 첫 위반 월(중앙값, 95% CI) | 최소 호출 수 | 재현율 |
(원자료: all_runs.csv 열 이름 병기)

## 4. RQ2 (탐지 행렬)
(불변식 제거 실험 결과)

## 5. RQ3 (비용)
| 버전 | 필요 준비금 | 보장능력 | autoCover 가스 | settle 가스 | 위반 수 |

## 6. 파일 목록과 해시
(MANIFEST 참조)

## 7. 하지 못한 것 / 확인되지 않은 것
(정직하게)
```

---

## 11. 스스로 검증할 체크리스트 (제출 전)

- [ ] `main` 브랜치가 `baseline-b0` 그대로다(`git rev-parse main` = `git rev-parse baseline-b0`).
- [ ] 사전 등록 파라미터·시드·불변식 정의가 커밋 시점과 동일하다(`git diff`로 확인).
- [ ] `results/forge_test_full.log`에 절단 표시(`...`, `truncated`)가 없다.
- [ ] `results/mc/raw/`에 3,000개 파일이 있다.
- [ ] `all_runs.csv` 행 수 = 3,000.
- [ ] 모든 표의 숫자가 CSV에서 재계산된다(수동 확인 3건 이상).
- [ ] I5(펀드 분리)가 `all_runs.csv`의 `first_i5_month`와 `inv_i5`에 기록되어 있다.
- [ ] 재보험 대사·회수권 지표가 결과물에 없다(범위 외 — 01 §1.5).
- [ ] 실패 실행이 삭제되지 않았다(`deviations` 열 존재).
- [ ] 개인정보·개인키·토큰·이메일이 결과물에 없다(`grep -rn` 점검).
- [ ] `MANIFEST.sha256` 검증 통과.

---

## 12. 부록 — 코드 좌표와 파라미터

### 12.1 핵심 함수 좌표 (Baseline `baseline-b0` 기준)

| 함수 | 파일:라인 | 시그니처 요약 |
|---|---|---|
| `submitApplication` | `DentalInsurance.sol:449` | `(string,uint256,uint256,uint256,uint256,uint256,uint256,bool)` |
| `_underwrite` | `:527` | `coverageCount == autoApproveCoverageCount(2)` → 자동승인 |
| `createPolicy` | `:383` | `(address,string,uint256×2,uint256,uint256,bool)` |
| `payPremium` | `:958` | `(uint256 policyId)` — 기한 검사 없음, `transferFrom` |
| `collectPremium` | `:1192` | 기한 도달 시에만, allowance 필요 |
| `submitClaim` | `:1019` | `(uint256,uint256,string,string)` |
| `_autoPayClaim` | `:1001` | `amount ≤ coverageLimit×20%` → 즉시 지급 |
| `autoCoverArrearsWithLoan` | `:794` | `onlyOwner`, 대출 1건 제한, **토큰 이체 없음** |
| `getMaxLoanAmount` | `:653` | `totalPaid×refundRate%×80%` |
| `requestPolicyLoan` | `:686` | `amount ≤ maxLoan`, 실제 transfer |
| `repayPolicyLoan` | `:713` | 원금+이자 전액 |
| `_payMaturityRefund` | `:1146` | `totalPaid×refundRate% − (대출+이자)` |
| `_cedeToPool` | `:858` | `transfer(pool, amount×cedingBps/10000)` — 카운터 없음. **고정 유출로만 취급(정산·회수권은 범위 외)** |
| `_requireBalance` | `:991` | 잔액 부족 → revert |
| `_compound` | `ReserveFund.sol:77` / `AltInvestmentFund.sol:110` | 일 단위 for 루프 |

### 12.2 파라미터

| 이름 | 값 |
|---|---|
| `AUTO_CLAIM_APPROVAL_PERCENT` | 20 |
| `maxLoanRatio` | 80 |
| `loanInterestRate` | 500 bps |
| `minMonthlyPremium` | 1 USDC |
| `maxActivePoliciesPerPerson` | 3 |
| `autoApproveCoverageCount` | 2 |
| `maxCoverageCount` | 7 |
| ceding | 500 bps |
| 준비금 | 50,000 USDC |
| `PREMIUM_INTERVAL_TEST` | 5분(피보험자가 선택 가능) |

### 12.3 알려진 함정

1. `deploy.js`는 `PREMIUM_INTERVAL_TEST`(5분)를 쓴다. 테스트에서 30일 주기를 원하면 `setPremiumInterval`을 직접 호출한다.
2. `getMaxLoanAmount`는 `totalPaid == 0`이면 0을 반환한다 → 첫 납입 전 대환은 불가.
3. `autoCoverArrearsWithLoan`은 `onlyOwner`다 → 하네스에서 행위자는 owner 지갑이어야 한다(이것이 중앙화 위협의 일부).
4. `_payMaturityRefund`는 `_activePolicy`를 요구한다(비활성 증권은 환급 불가).
5. `AltInvestmentFund`의 riskLinked 인출 인자는 **금액이 아니라 지분 수량**이다.
6. OpenZeppelin 5.x의 `Ownable(msg.sender)` 생성자 시그니처 차이.
7. `submitClaim`은 `totalPaid > 0`만 요구한다 — 실효(비활성) 규칙이 없다는 점을 테스트로 확인할 것.

### 12.4 멈추고 보고해야 하는 상황

- G1에서 `consecutive_successes > 1` (내부 계산과 불일치 → 논지 재검토 필요).
- I1이 B0에서 위반.
- 사전 등록 값을 바꾸고 싶어질 때.
- `forge`/`python` 환경이 끝내 준비되지 않을 때.
- 개인키·개인정보로 보이는 문자열을 발견했을 때(기록 후 즉시 보고, 커밋 금지).
