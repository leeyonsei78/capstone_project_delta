# Spike-0 판정 (VERDICT) — engine: python-sim (J-1)

> 온체인 Foundry 게이트의 J-1 대체(Python 시뮬레이터). DEVIATIONS D-2026-12-03-01 참조.

## G1 — H0 검정 (대환 팽창)
- first_autocover_ok = True, second_autocover_reverted = True
- consecutive_successes = **1** (기대 1), inflation_factor = **1.5** (기대 1.5)
- **판정: H0 기각** — 증권당 대출 1건 제한으로 "대환만으로 12배"는 성립하지 않는다.
  논지는 §1.3의 세 축(무유입 계상·자기참조 담보 / 지급능력 게이트 / 펀드 분리)으로 고정한다.

## G2 — 자동지급 준비금 소진
- 자동지급 1건 = 50,000 USDC (보장한도 20%), 결과 = paid
- 준비금 50,000 → 잔액 95, **reserve_ratio = 0.0019**
- 증권 1건·청구 1건으로 준비금 전액 소진 → I4 위협 실측 확인.

## G3 — 펀드 공유 잔액 인출
- B0(faucet): 인출 revert = False, I5 위반 = True
- 실토큰(no faucet): 인출 revert = True, I5 위반 = True
- faucet가 실패를 가리지만 I5 불변식은 위반을 포착. 실토큰에서 고정APR 인출이 revert(발행 의존 회계, D9).

## 이후 RQ1의 중심
H0 기각이 확정되었으므로, RQ1은 "팽창"이 아니라 **무유입 계상(I2)·순환담보(I3)·지급능력 소진(I4)·펀드 분리(I5)**의
위반 시점·재현율·최소 시퀀스에 둔다. Spike-0은 게이트 3종으로 종료(재보험은 범위 밖, 01 §1.5).
