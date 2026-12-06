# E4 사전등록 — 독립 Solidity 계약에 대한 불변식 프레임워크 일반화

> 상태: **실행 전 계획 고정본**. 이 문서의 커밋 이후에만 E4 구현·실행을 시작한다.
> E1 사전등록, E2 `7+3`, E3 P3 liveness 결과는 변경하지 않는다.

## 1. 연구 질문

E1–E3의 핵심 불변식이 DentalInsurance의 특정 구현 세부에만 맞는지, 아니면
서로 다른 보험·위험공유 상태기계에도 적용 가능한지 검증한다.

E4는 원본 `blockchain-dental/contracts/`의 다음 두 계약을 **수정 없이** 대상으로 한다.

1. `ParametricInsurance.sol`: 일회성 보험료, 관측값 oracle, 조건부 고정 지급
2. `ReinsurancePool.sol`: 지분 발행·소각, 자산 감소를 수반하는 위험공유 풀

이는 “DentalInsurance의 결함이 다른 계약에도 존재한다”는 주장이 아니다. 목표는
현금정합·지급한도·부채/지분 보존이라는 불변식 표현이 서로 다른 상태기계에서
실행 가능한지 확인하는 **portability/generalization study**다.

## 2. 불변식 매핑

### 2.1 ParametricInsurance

- **PI-1 현금정합**  
  `contractBalance = initialDeposits + ownerDeposits + premiumsCollected − payoutsPaid`
- **PI-2 지급 보존**  
  `totalPayoutsPaid = triggeredCoverages × fixedPayout`
- **PI-3 상태 단조성**  
  Coverage는 `Active → Triggered` 또는 `Active → Expired`로만 이동하며,
  `Triggered/Expired` 상태에서 재지급되지 않는다.
- **PI-4 지급능력**  
  트리거 지급이 성공한 경우 지급 전 잔액이 고정 지급액 이상이다.
  잔액 부족 트랜잭션은 상태를 변경하지 않고 revert한다.

### 2.2 ReinsurancePool

- **RP-1 자산정합**  
  `totalAssets = totalDeposited − totalWithdrawn − totalDrawnForClaims`
- **RP-2 지분 보존**  
  `totalShares = Σ shares[investor]`
- **RP-3 인출 한도**  
  투자자의 인출 지분은 보유 지분 이하이며, 지급액은 인출 직전
  `shareAmount × totalAssets / totalShares`와 일치한다.
- **RP-4 손실 전파**  
  `drawForClaim` 후 총자산과 지분가치는 함께 감소하며, 출금액이
  실제 풀 잔액을 초과하지 않는다.

## 3. 동결 실행 조건

| 항목 | 동결값 |
|---|---|
| 기준 시드 | `20261129` |
| Solidity | 0.8.20 |
| compiler | `via_ir=true`, optimizer runs=1, EVM Paris |
| Foundry | 1.10.1 |
| invariant runs/depth | 256 / 100 |
| Parametric 초기 준비금 | 50,000 USDC |
| Parametric 상품 | threshold 100, payout 10,000 USDC, premium 100 USDC, duration 30일 |
| Parametric actor token balance | actor당 1,000,000 USDC |
| Reinsurance actor 수 | 3 |
| Reinsurance 예치 범위 | 1–10,000 USDC/호출 |
| Reinsurance 인출 | 보유 지분의 1–100% 범위 |
| Reinsurance draw | 현재 풀 자산의 1–100% 범위 |
| 재보험 회수·E1 지표 | 범위 밖 |

Foundry Handler는 성공한 토큰 이동만 ghost ledger에 반영한다. 실패한 호출과
잔액 부족 지급은 삭제하지 않고 실행 로그와 counterexample에 남긴다.

## 4. 실행 설계

### 4.1 Foundry property tests

- 각 계약에 대해 독립 Handler와 invariant test를 둔다.
- `fail_on_revert=false`를 사용하되, 불변식 위반 assertion은 실패로 집계한다.
- Parametric oracle/구매/시간경과와 Reinsurance 예치/인출/draw를 동일 계약의
  실제 외부 호출로 fuzz한다.
- 최소한 다음 결정적 경계를 별도 회귀 테스트한다.
  - Parametric: trigger 직전·정확히 trigger·만료 후, 잔액 충분·부족
  - Reinsurance: 최초 예치, 전량 지분 인출, 부분 인출, 전량 draw 후 인출 실패

### 4.2 독립 재현 산출물

`experiments/circular_collateral/results/e4_cross_contract/`에 다음을 보존한다.

- `foundry_e4.log`, invariant counterexample/log
- deterministic boundary JSON
- gas 및 runtime bytecode 지문
- 실행 환경과 seed
- 각 계약별 ghost ledger 요약

원본 `blockchain-dental/` 계약은 수정하지 않는다. E1–E3 결과 파일과
`results/e3_p3_liveness/`는 덮어쓰지 않는다.

## 5. 가설 및 판정기준

### H-E4-1 — 현금정합 이식성

ParametricInsurance의 PI-1과 ReinsurancePool의 RP-1이 각각 256 runs/depth 100에서
위반 0으로 유지된다.

### H-E4-2 — 상태·지분 보존

PI-2/PI-3 및 RP-2/RP-3가 결정적 경계 테스트와 invariant fuzz에서 모두 통과한다.

### H-E4-3 — 실패의 원자성

잔액 부족 지급, 초과 인출, 이미 종료된 coverage의 재처리는 상태와 ghost ledger를
변경하지 않고 revert한다.

### H-E4-4 — 일반화의 한계

두 계약에서 불변식이 통과하더라도 이를 모든 보험계약의 안전성 증명으로 해석하지
않는다. E4의 성공은 “계약별 상태·토큰 흐름 어댑터를 만들면 동일한 검증 방법을
재사용할 수 있다”는 제한된 일반화만 지지한다.

## 6. 중단 및 편차 규칙

1. 원본 계약 수정이 필요하면 즉시 중단하고 `QUESTIONS.md`에 기록한다.
2. ParametricInsurance 또는 ReinsurancePool의 의도하지 않은 반례가 발견되면
   실행을 멈추지 말고 원본 calldata sequence·seed·state를 보존한 뒤 결과를
   “결함 탐지”로 분류한다.
3. E1 master seed·파라미터·불변식 정의를 변경하지 않는다.
4. 실제 보험 데이터가 아닌 합성 token-flow fuzz 결과임을 보고서와 논문에 명시한다.
5. E4는 E1의 I2/I3/I4 위반율이나 E3 P3-D의 배포 가능성을 재평가하는 실험이 아니다.
