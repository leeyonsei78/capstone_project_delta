# 온체인 불변식 하네스 결과 (Foundry) — 03 §5

engine: **foundry 1.10.1**, `runs=256, depth=100, fail_on_revert=false` (foundry.toml).
전체 원시 로그: `results/forge_test_full.log` (`forge test -vvvv`, 3,390줄, 절단 없음).

## 결과 요약

| 불변식 | 하네스 | 결과 | 의미 |
|---|---|---|---|
| **I1** 현금정합 | `InvariantI1Sound` | **PASS** (256 runs, 25,600 calls) | 회계 항등식이 온체인에서도 정확히 성립 → B0 정상(기대와 일치) |
| **I2** 대변정합 | `InvariantI2Detect` | **FAIL = 탐지** (shrunk 19 calls) | `totalPremiumsCollected 3,000,000 ≠ cash 2,000,000` — 대환이 무유입 매출 계상 |
| **I3** 순환담보 | `InvariantI3Detect` | **FAIL = 탐지** (shrunk **7 calls**) | `loan 1,680,000 > cashCap 1,120,000` — 대환이 담보로 새어 한도 초과 |
| **I4** 지급능력 | `InvariantI4Detect` / `Spike0.test_I4` | fuzz PASS / **결정적 테스트로 위반 입증** | 랜덤 fuzz는 2-청구 연쇄를 못 찾았으나, 결정적 테스트에서 준비금 소진 후 자동지급이 revert(지급능력 결손) |

> 탐지기(I2/I3/I4)는 **건강한 속성**을 단언하므로 B0에서 FAIL 하는 것이 RQ1 증거다(불변식이 결함을 포착).
> I1(건전성)만 PASS 해야 정상이며 실제로 PASS 했다.

## I3 최소 반례 (shrunk 7-call, forge가 자동 축소)
```
createPolicy(flexible) → payPremium → payPremium → advance(30d)
→ autoCoverArrearsWithLoan → repayPolicyLoan → requestPolicyLoan(getMaxLoan)
  ⇒ loanAmount 1.68 USDC > 현금기반 담보 1.12 USDC
```
이는 Python J-1 모델의 수동 최소 시퀀스(`minimal_sequences.md`, I3=6콜)와 **메커니즘·수치 모두 일치**.

## I2 최소 반례
```
createPolicy(flexible) → payPremium ×2 → autoCoverArrearsWithLoan
  ⇒ books 3 USDC ≠ cash 2 USDC
```

## 교차검증 (허용오차 0) — `../mc/crosscheck.json`
Python J-1 vs Foundry: G1(연속대환=1, 장부 300e6/현금 200e6, inflation 1.5, H0 기각),
G2(자동지급 50,000), I2(3 vs 2), I3(1.68 vs 1.12) — **10/10 일치**.

## I4 fuzz 한계 메모
`InvariantI4Detect`는 "준비금을 소진시킨 뒤 또 다른 자동지급 가능 청구가 잔액부족으로 실패"하는
2-청구 연쇄를 depth=100 랜덤 탐색에서 포착하지 못했다. 동일 실패를 `Spike0.test_I4_solvencyDeficit`가
결정적으로 입증하며(두 번째 50,000 자동지급 청구 revert), Python MC에서 I4 위반율은 100%다.
후속: handler에 "준비금 근처에서 자동지급 청구 선호" 가중을 주면 fuzz로도 재현 가능.
