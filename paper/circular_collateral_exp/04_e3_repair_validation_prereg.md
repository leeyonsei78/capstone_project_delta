# E3 사전등록 — P3 안전성·사용가능성 경계와 현금담보 대안

> 상태: **실행 전 계획 고정본**. 이 문서의 커밋 이후에만 E3 구현·실행을 시작한다.
> E1 사전등록과 E2 `7+3` 결과는 변경하지 않는다.

## 1. 연구 질문과 동기

현재 Python P3와 Solidity 수리본 `P_atomic`은 신규 발행 시

```text
coverageLimit ≤ 100 × recognized cash premiums
```

를 요구한다. E1의 초기 현금은 0이므로 이 조건은 첫 발행을 모두 거절한다. 기존 E2의 `preIssued` 정상대출은 별도 aggregate adapter의 통제이며 production `P_atomic`의 발행 가능성을 검증하지 않는다.

E3는 이 문제를 숨기지 않고 다음을 분리 측정한다.

1. **현재 P3의 안전성**: 무현금 신규 발행을 막는가?
2. **현재 P3의 liveness**: 초기 현금이 0일 때 발행이 전부 봉쇄되는가?
3. **P3-D 대안의 trade-off**: 실제 토큰 예치가 있는 경우에만 발행을 허용하면 안전성과 사용가능성을 동시에 얻는가?
4. **지급능력 gate의 충실성**: 발행 이후 청구·만기환급이 승인된 미지급 부채를 고려해 gate되는가?

P3-D는 E1의 사전등록 P3를 소급 변경하는 수리가 아니라, E3에서 새로 비교하는 **명시적 대안 설계**다.

## 2. 비교군

### A0 — 현재 strict P3

- 기존 `P_atomic`의 발행 조건을 그대로 사용한다.
- 초기 cash premium은 0이다.
- reserve-only, faucet, 미수금, 토큰 발행을 발행 담보로 인정하지 않는다.
- 예상: E1의 50개 청약 모두 거절.

### A1 — P3-D deposit-backed admission

테스트 전용 수리본에서만 다음 조건을 추가한다.

- 발행 시 환자 또는 지정 납입자가 실제 USDC `D`를 `transferFrom`으로 예치한다.
- 최소 예치액은 `D_req = ceil(coverageLimit / 100)`이다.
- 발행 조건은 `coverageLimit ≤ 100 × D`이며, `D`는 현금 ledger와 실제 contract balance에 동시에 반영한다.
- 대환 receivable·관리자 준비금·faucet 발행은 `D`를 대신할 수 없다.
- P1/P2의 현금·미수 분리와 P3의 지급능력 gate는 그대로 적용한다.

E1의 `coverageLimit=250,000 USDC`에서는 `D_req=2,500 USDC`이며, 이는 월 보험료 100 USDC의 25개월분이다. 이 비용은 숨기지 않고 안전성–사용가능성 trade-off로 보고한다.

## 3. 동결 입력

| 항목 | 동결값 |
|---|---|
| E1 기준 커밋 | `7098fed642c5a9db6fc02419c7d14ea76659dfce` |
| 마스터 시드 | `20261129` |
| 시드 파생 | `SeedSequence([20261129, cell_id, run_index])` |
| 셀 | E1의 9개 `(lambda, severity)` 셀 |
| 청약 코호트 | 50 증권/실행 |
| E1 기간 | 36개월, 체크포인트 12/24/36 |
| 초기 준비금 | 50,000 USDC |
| E1 보험료/보장한도 | 100 USDC/월, 250,000 USDC |
| E3 발행 경계 | `D ∈ {0, D_req−1, D_req, D_req+1}` |
| 컴파일 | solc 0.8.20, `via_ir=true`, optimizer runs=1, EVM Paris |
| 온체인 도구 | Foundry 1.10.1 및 Hardhat EVM |
| 재보험 | ceding 5% 고정 유출, 회수·대사 지표 없음 |

E1의 파라미터·시드·불변식 정의를 변경하지 않는다. E3는 새 대안의 사후 비교이며 E1 결과를 재산출해 덮어쓰지 않는다.

## 4. 실행 설계

### 4.1 발행 liveness 전체 표본

각 E1 실행 ID와 50개 청약을 그대로 사용해 A0와 A1을 paired evaluation한다. Python에서는 3,000회 × 50청약 = 150,000건을 기록한다. A0는 기존 underwriting 결과와 독립적으로 재확인하고, A1은 네 가지 `D` 경계값에 대해 발행·거절·실제 예치액을 기록한다.

주 결과:

- 발행률과 거절률
- 예치액 및 월 보험료 대비 예치개월
- cash ledger, contract balance, I1/I2/I3 상태
- A0 대비 A1의 추가 자본·가스

### 4.2 온체인 경계·lifecycle 프로브

각 `D` 경계값, A0/A1, P1/P2 결합을 포함한 고정 시나리오를 Foundry와 Hardhat에서 재생한다. 모든 이벤트열과 JSON 상태를 보존하며 허용오차는 정수 0이다.

발행 후 다음 시나리오를 추가한다.

1. 현금 예치 후 정상 policy loan: 현금담보 한도 이내 요청은 허용
2. 한도 초과 policy loan: 거절
3. 준비금이 충분한 자동 청구: 지급
4. 준비금 부족 + 기존 승인 미지급 부채: P3 gate 발동, 상태와 부채 보존
5. 만기환급이 다른 승인 부채를 침해하는 경우: P3 gate 발동

기존 E1 30-run 프로브와 겹치는 필드는 동일하게 유지하고, `cashDeposit`, `depositAccepted`, `reserveGateTripped`, `failureClass`를 추가한다.

### 4.3 비용과 재현성

- `createPolicy`/deposit, claim gate, maturity gate, normal loan의 gas를 같은 compiler 설정에서 측정한다.
- B0/A0/A1 bytecode hash와 환경 버전을 기록한다.
- Windows와 독립 Ubuntu에서 동일한 고정 시나리오를 재실행한다.

## 5. 사전등록 가설과 판정 기준

### H-E3-1 — Strict P3의 vacuous safety

A0는 초기 cash premium 0에서 E1의 50개 청약을 50/50 거절한다. 이 결과는 “P3가 모든 위험을 해결했다”가 아니라 “발행을 허용하지 않아 사후 위험을 관측할 수 없다”로 해석한다.

### H-E3-2 — P3-D 경계 정확성

A1은 `D < D_req`를 100% 거절하고 `D ≥ D_req`를 100% 허용한다. 경계에서 반올림 오차나 토큰 잔액과 ledger의 불일치가 없어야 한다.

### H-E3-3 — P3-D 회계 무결성

A1의 허용 발행에서 실제 예치된 현금만 I1의 유입·I2의 cash ledger·I3의 collateral basis에 반영된다. 예치 없는 receivable이나 faucet 발행으로 한도를 만들 수 없어야 한다.

### H-E3-4 — 지급 gate의 특이성

P3 gate는 준비금이 충분한 정상 청구·현금대출을 막지 않고, 기존 승인 미지급 부채를 침해하는 청구·환급만 차단한다.

### H-E3-5 — 비용 trade-off

P3-D의 추가 예치액과 gas overhead를 보고한다. H5의 2배 기준을 초과해도 결과를 폐기하지 않고, 안전성 향상과 자본·가스 비용의 trade-off로 해석한다.

## 6. 보존·중단 규칙

- 이 계획 커밋 이후에만 E3 구현·실행 커밋을 만든다.
- 원본 `blockchain-dental/` Solidity는 수정하지 않는다. A1은 `experiments/circular_collateral/patched/` 또는 테스트 전용 하네스에만 둔다.
- 결과는 `experiments/circular_collateral/results/e3_p3_liveness/`에 별도 저장하고 기존 E1/E2와 독립적으로 해시한다.
- A0/A1의 이벤트·CSV·JSON·Foundry/Hardhat 로그를 절단하거나 실패 실행을 삭제하지 않는다.
- P3-D가 E1 P3와 다른 프로토콜임을 모든 표·그림·논문에서 명시한다.
- I1이 A0/B0에서 위반되면 원인 분석 후 중단한다.
- Python과 Solidity가 하나라도 허용오차 0으로 불일치하면 성공으로 표시하지 않고 first mismatch를 보존한다.
- reserve-only admission, reinsurance recovery, 소비자 incidence 추정은 E3 범위에 추가하지 않는다.
