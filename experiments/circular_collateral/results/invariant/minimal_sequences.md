# 불변식 최소 위반 시퀀스 (T5) — engine: python-sim (J-1)

> 온체인 Foundry 반례 최소화의 J-1 대체. 모델(insurance_model.py)을 오라클로 수동 최소화.
> I1은 모든 실행에서 위반 0(회계 항등식 성립)이므로 최소 시퀀스 없음.

## I2 — 대변 정합  (최소 상태변경 호출 4)

```
createPolicy(flexible) → payPremium → payPremium → autoCoverArrearsWithLoan
```

- 위반 재현: **True**
- 상태: `{"books_premiums_P": 3, "cash_C_P": 2}`

## I3 — 담보 비순환  (최소 상태변경 호출 6)

```
createPolicy(flexible) → payPremium → payPremium → autoCoverArrearsWithLoan → repayPolicyLoan → requestPolicyLoan(getMaxLoan)
```

- 위반 재현: **True**
- 상태: `{"loan_P": 1.68, "cash_cap_P": 1.12, "maxloan_B0_P": 1.68}`

## I4 — 지급능력 여유  (최소 상태변경 호출 5)

```
depositFunds(50k) → createPolicy → payPremium → submitClaim(20%=50k)->autoPay → submitClaim(20%=50k)->revert(balance)
```

- 위반 재현: **True**
- 상태: `{"claim1": "paid", "claim2": "revert_balance", "balance_usdc": 95, "unpaid_usdc": 50000}`

## I5 — 펀드 분리  (최소 상태변경 호출 1)

```
invest(fixedAPR, lockup0) → <elapse 30d> → (no accrue) checkInvariant
```

- 위반 재현: **True**
- 상태: `{"projected_usdc": 10074, "backing_usdc": 10000}`

