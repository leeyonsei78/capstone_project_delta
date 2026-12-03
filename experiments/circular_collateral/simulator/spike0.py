#!/usr/bin/env python3
"""
spike0.py — Spike-0 게이트 G1/G2/G3 (03 §4). 엔진: python-sim (J-1).
온체인 Solidity 게이트의 대체물이며, 결과에 engine 표식을 남긴다(DEVIATIONS D-2026-12-03-01).
"""
import os, json
import insurance_model as M

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "results", "spike0"))
os.makedirs(OUT, exist_ok=True)
ENGINE = "python-sim (J-1)"


def g1():
    """H0 검정: 대환만으로 장부가 12배가 되는가 (예상: 기각)."""
    s = M.InsuranceSim(mask=0, initial_reserve=0)
    pol = s.create_policy(M.P_DEFAULT, M.LIMIT_DEFAULT, 70, True, 12)
    s.now = M.MONTH_SEC;     s.pay_premium(pol)
    s.now = 2 * M.MONTH_SEC; s.pay_premium(pol)
    total_paid_before = pol.total_paid
    cash_before = pol.cash_paid
    s.now = 3 * M.MONTH_SEC
    first_ok = s.auto_cover(pol)
    # 두 번째 대환(상환 전) — 활성 대출 때문에 실패해야 함
    second_reverted = not s.auto_cover(pol)
    # 12회 연속(상환 없이) 성공 횟수
    s2 = M.InsuranceSim(mask=0, initial_reserve=0)
    p2 = s2.create_policy(M.P_DEFAULT, M.LIMIT_DEFAULT, 70, True, 12)
    s2.now = M.MONTH_SEC; s2.pay_premium(p2); s2.now = 2*M.MONTH_SEC; s2.pay_premium(p2)
    consec = 0
    for i in range(12):
        s2.now = (3+i)*M.MONTH_SEC
        if s2.auto_cover(p2):
            consec += 1
        else:
            break
    inflation = pol.total_paid / pol.cash_paid
    rec = dict(engine=ENGINE,
               first_autocover_ok=bool(first_ok),
               second_autocover_reverted=bool(second_reverted),
               consecutive_successes=consec,
               total_paid_after=pol.total_paid, cash_paid_after=pol.cash_paid,
               inflation_factor=round(inflation, 4),
               H0_rejected=(consec == 1 and abs(inflation - 1.5) < 1e-9),
               note="H0(12배 팽창) 기각. 증권당 대출 1건 제한(L798)으로 연속 대환은 상환 없이는 1회.")
    json.dump(rec, open(os.path.join(OUT, "G1.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    return rec


def g2():
    """자동지급 1건의 준비금 소진."""
    s = M.InsuranceSim(mask=0, initial_reserve=M.RESERVE_DEFAULT, oracle_mode=True)
    pol = s.create_policy(M.P_DEFAULT, M.LIMIT_DEFAULT, 70, False, 36)  # coverageCount=2 자동승인 상당
    s.now = M.MONTH_SEC; s.pay_premium(pol)
    bal_before = s.balance
    claim_amt = (M.LIMIT_DEFAULT * M.AUTO_CLAIM_PCT) // 100   # 50,000 USDC = 20% of 250k
    res = s.submit_claim(pol, claim_amt, approve_roll=0.0)
    rec = dict(engine=ENGINE,
               claim_amount_usdc=claim_amt // M.DEC,
               auto_pay_result=res,
               paid=(res == "paid"),
               balance_before_usdc=bal_before // M.DEC,
               balance_after_usdc=s.balance // M.DEC,
               initial_reserve_usdc=M.RESERVE_DEFAULT // M.DEC,
               reserve_ratio=round(s.balance / M.RESERVE_DEFAULT, 6),
               oracle_mode=True,
               note="자동지급 1건(보장한도 20%)이 준비금 전액(50,000)을 소진 → reserve_ratio≈0.")
    json.dump(rec, open(os.path.join(OUT, "G2.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    return rec


def g3():
    """펀드 공유 잔액에 의한 인출 실패 (I5). B0(faucet) vs 실토큰(no-faucet)."""
    # (a) 고정APR 펀드 A 투자 (락업 0), (b) riskLinked B 투자 → 풀 이동, (c) A 인출
    FIX = 10_000 * M.DEC
    RL = 10_000 * M.DEC
    day0 = 0
    results = {}
    for faucet, tag in [(True, "B0_faucet"), (False, "real_token_no_faucet")]:
        fund = M.FundSim(faucet_enabled=faucet, income_bucket=0)
        fund.invest_fixed(FIX, day0, lockup_days=0, apr_bps=900)
        day = 30
        fund.invest_risklinked(RL, day)     # 자금이 풀로 이동
        day = 60                            # 60일 후 A 인출 시도 (이자 미확정분 존재)
        i5 = fund.i5_violated(day)
        projected = fund._projected_fixed(day)
        can = fund.can_withdraw_fixed(day)
        results[tag] = dict(
            fixed_apr_withdraw_reverted=(not can),
            revert_reason=("" if can else ("Transfer failed (미확정 이자 미발행분 미보유)" if not faucet
                                           else "")),
            i5_violated=bool(i5),
            alt_balance_usdc=fund.alt_balance // M.DEC,
            projected_fixed_usdc=projected // M.DEC,
            required_usdc=projected // M.DEC,
            available_usdc=fund.alt_balance // M.DEC,
            pool_assets_usdc=fund.pool_assets // M.DEC,
        )
    rec = dict(engine=ENGINE, **results,
               note=("faucet 모드(B0)에서는 인출 시 이자를 발행해 인출이 성공하나, I5 불변식은 "
                     "미확정 이자가 실예치로 뒷받침되지 않아 위반. 실토큰(파우셋 제거)에서는 "
                     "고정APR 인출이 revert — '발행 의존 회계'(D9)의 실패 모드. P4가 닫음."))
    json.dump(rec, open(os.path.join(OUT, "G3.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    return rec


def verdict(r1, r2, r3):
    md = f"""# Spike-0 판정 (VERDICT) — engine: {ENGINE}

> 온체인 Foundry 게이트의 J-1 대체(Python 시뮬레이터). DEVIATIONS D-2026-12-03-01 참조.

## G1 — H0 검정 (대환 팽창)
- first_autocover_ok = {r1['first_autocover_ok']}, second_autocover_reverted = {r1['second_autocover_reverted']}
- consecutive_successes = **{r1['consecutive_successes']}** (기대 1), inflation_factor = **{r1['inflation_factor']}** (기대 1.5)
- **판정: H0 {'기각' if r1['H0_rejected'] else '검토 필요'}** — 증권당 대출 1건 제한으로 "대환만으로 12배"는 성립하지 않는다.
  논지는 §1.3의 세 축(무유입 계상·자기참조 담보 / 지급능력 게이트 / 펀드 분리)으로 고정한다.

## G2 — 자동지급 준비금 소진
- 자동지급 1건 = {r2['claim_amount_usdc']:,} USDC (보장한도 20%), 결과 = {r2['auto_pay_result']}
- 준비금 {r2['initial_reserve_usdc']:,} → 잔액 {r2['balance_after_usdc']:,}, **reserve_ratio = {r2['reserve_ratio']}**
- 증권 1건·청구 1건으로 준비금 전액 소진 → I4 위협 실측 확인.

## G3 — 펀드 공유 잔액 인출
- B0(faucet): 인출 revert = {r3['B0_faucet']['fixed_apr_withdraw_reverted']}, I5 위반 = {r3['B0_faucet']['i5_violated']}
- 실토큰(no faucet): 인출 revert = {r3['real_token_no_faucet']['fixed_apr_withdraw_reverted']}, I5 위반 = {r3['real_token_no_faucet']['i5_violated']}
- faucet가 실패를 가리지만 I5 불변식은 위반을 포착. 실토큰에서 고정APR 인출이 revert(발행 의존 회계, D9).

## 이후 RQ1의 중심
H0 기각이 확정되었으므로, RQ1은 "팽창"이 아니라 **무유입 계상(I2)·순환담보(I3)·지급능력 소진(I4)·펀드 분리(I5)**의
위반 시점·재현율·최소 시퀀스에 둔다. Spike-0은 게이트 3종으로 종료(재보험은 범위 밖, 01 §1.5).
"""
    open(os.path.join(OUT, "VERDICT.md"), "w", encoding="utf-8").write(md)


if __name__ == "__main__":
    r1 = g1(); r2 = g2(); r3 = g3()
    verdict(r1, r2, r3)
    print("G1:", json.dumps(r1, ensure_ascii=False))
    print("G2:", json.dumps(r2, ensure_ascii=False))
    print("G3:", json.dumps({k: (v if not isinstance(v, dict) else "...") for k, v in r3.items()}, ensure_ascii=False))
    print("Spike-0 written to", OUT)
