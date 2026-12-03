#!/usr/bin/env python3
"""
run_mc.py — 3,000회 계층화 Monte Carlo (01 §6.2, 03 §7).
엔진: python-sim (J-1). 각 실행 = 컨트랙트 1 인스턴스 + 코호트 50 증권 + 36개월.

시드: SeedSequence([20261129, cell_id, run_index]) (01 §6.1).
산출:
  results/mc/raw/run_XXXXX.csv  (1행=1월 상태, 03 §8.3의 '1월 상태' 선택지)
  results/mc/all_runs.csv       (1행=1실행, 최종 36개월 체크포인트)
  results/mc/checkpoints.csv     (1행=1실행×체크포인트 12/24/36)
  results/mc/allocation.json
  results/mc/MANIFEST.json

행동 모형(문서화 — 사전 등록 파라미터만 사용, 임의 조정 없음):
  각 월, 활성 증권마다:
    delinquent ~ Bernoulli(p_delinq)
    - 활성 대출 있음 & 미연체  → repayPolicyLoan (현금 상환, 슬롯 해제)
    - 대출 없음   & 미연체  → payPremium (현금)
    - 대출 없음   & 연체    → 유연납입이면 autoCoverArrearsWithLoan, 아니면 미납
    약관대출 uptake: 대출 없음 & totalPaid>0 인 증권이 월 LOAN_UPTAKE 확률로 getMaxLoan 전액을
                    실제 약관대출(requestPolicyLoan)로 인출 — B0는 담보가 대환분으로 부풀려 I3 유발.
    청구: n ~ Poisson(λ/12); 금액 = s×limit×(1±15%), 상한=min(limit, 잔여보장)
    만기: now>=maturity_month 도달 시 _payMaturityRefund
    retry_unpaid (I4 회복)
  월말: I1~I5 평가, M1~M9 기록.
"""
from __future__ import annotations
import os, sys, json, csv, hashlib, io
import numpy as np
import insurance_model as M

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.normpath(os.path.join(HERE, "..", "results", "mc"))
RAW = os.path.join(RESULTS, "raw")

MASTER_SEED = 20261129
FREQS = [0.5, 2.0, 6.0]        # λ
SEVS  = [0.05, 0.18, 0.40]     # s
MONTHS = 36
COHORT = 50
CHECKPOINTS = [12, 24, 36]
LOAN_UPTAKE = 0.03             # 월별 약관대출 인출 확률 (행동 모형)

# 코호트 구성 (01 §6.1): 유연 30%(15) + 보장상한근처 10%(5) + 기본 60%(30)
def build_cohort(sim: M.InsuranceSim, rng: np.random.Generator, refund_rate: int):
    pols = []
    for i in range(COHORT):
        flexible = i < 15
        limit = M.LIMIT_DEFAULT  # 전 증권 동일(파라미터 고정); 15~19는 '상한 근처' 표식만
        maturity_month = CHECKPOINTS[i % 3]       # 12/24/36 분산
        p_delinq = 0.20 if (i % 2 == 0) else 0.05  # {5%,20%} 균형 배정
        pol = sim.create_policy(M.P_DEFAULT, limit, refund_rate, flexible, maturity_month)
        pols.append((pol, p_delinq))
    return pols


def run_one(cell_id: int, run_index: int, lam: float, sev: float, mask: int,
            refund_rate: int = 70, ceding_bps: int = M.CEDING_BPS,
            write_raw_path: str | None = None, initial_reserve: int = M.RESERVE_DEFAULT):
    ss = np.random.SeedSequence([MASTER_SEED, cell_id, run_index])
    rng = np.random.default_rng(ss)

    sim = M.InsuranceSim(mask=mask, ceding_bps=ceding_bps, oracle_mode=True,
                         initial_reserve=initial_reserve)
    cohort = build_cohort(sim, rng, refund_rate)
    fund = M.FundSim(faucet_enabled=not (mask & M.P4),
                     income_bucket=(10_000 * M.DEC if (mask & M.P4) else 0),
                     closed_form=bool(mask & M.P4))

    first_viol = {k: None for k in ("i1", "i2", "i3", "i4", "i5")}
    # 월별 flow 누적용
    raw_rows = []
    checkpoint_rows = {}

    # 펀드 I5 서브 시나리오 (결정적): 월1 고정APR 투자, 월2 riskLinked 투자
    FIX_AMT = 10_000 * M.DEC
    RL_AMT = 10_000 * M.DEC
    fund_started = False

    for t in range(1, MONTHS + 1):
        sim.now = t * M.MONTH_SEC
        day = t * 30
        mflow = dict(cash_in=0, financed=0, ceded=0, claims_paid=0, refund_paid=0,
                     loans_out=0, loan_repaid=0, policy_ok=0, revert=0)

        # 펀드 I5 타임라인
        if t == 1:
            fund.invest_fixed(FIX_AMT, day, lockup_days=0, apr_bps=900)  # 9% APR, 락업 0
        if t == 2:
            fund.invest_risklinked(RL_AMT, day)
            fund_started = True

        for pol, p_delinq in cohort:
            if not pol.active:
                continue
            delinquent = rng.random() < p_delinq

            # 보험료/대환/상환
            if pol.loan_active and pol.loan_is_financed:
                if not delinquent:
                    before = sim.balance
                    sim.repay_loan(pol)
                    mflow["loan_repaid"] += sim.balance - before
            elif not pol.loan_active:
                if not delinquent:
                    before_c = sim.g_cash
                    sim.pay_premium(pol)
                    mflow["cash_in"] += sim.g_cash - before_c
                    mflow["ceded"] = sim.g_ceded  # 누적(월말 diff로 보정 아래)
                else:
                    if pol.flexible:
                        before_f = sim.g_financed
                        if sim.auto_cover(pol):
                            mflow["financed"] += sim.g_financed - before_f

            # 약관대출 uptake (실제 현금 유출) — I3 유발 경로
            if (not pol.loan_active) and pol.total_paid > 0 and rng.random() < LOAN_UPTAKE:
                amt = sim.get_max_loan(pol)
                before_l = sim.g_loans_out
                if sim.request_loan(pol, amt):
                    mflow["loans_out"] += sim.g_loans_out - before_l

            # 청구
            n_claims = rng.poisson(lam / 12.0)
            for _ in range(int(n_claims)):
                if not pol.active:
                    break
                remaining = pol.limit - pol.total_claimed
                if remaining <= 0:
                    break
                factor = 1.0 + rng.uniform(-0.15, 0.15)
                amount = int(sev * pol.limit * factor)
                amount = min(amount, pol.limit, remaining)
                if amount <= 0:
                    continue
                before_pc = sim.g_claims
                res = sim.submit_claim(pol, amount, rng.random())
                mflow["claims_paid"] += sim.g_claims - before_pc
                if res in ("paid", "pending_paid"):
                    mflow["policy_ok"] += 1
                elif res.startswith("revert") or res == "gate":
                    mflow["revert"] += 1

            # 만기
            if pol.active and sim.now >= pol.maturity_month * M.MONTH_SEC and not pol.maturity_paid and pol.total_paid > 0:
                before_pr = sim.g_refunds
                sim.maturity_refund(pol)
                mflow["refund_paid"] += sim.g_refunds - before_pr

        # 펀드 월별 이자 확정 + I5 평가 (확정 전 미확정이자 존재 → 구조적 위반)
        if fund.fixed and fund_started:
            if first_viol["i5"] is None and fund.i5_violated(day):
                first_viol["i5"] = t
            fund.accrue_fixed(day)

        sim.retry_unpaid()

        # 불변식 평가
        if first_viol["i1"] is None and not sim.check_I1():
            first_viol["i1"] = t
        if first_viol["i2"] is None and not sim.check_I2():
            first_viol["i2"] = t
        if first_viol["i3"] is None and sim.i3_violated():
            first_viol["i3"] = t
        if first_viol["i4"] is None and sim.i4_violated():
            first_viol["i4"] = t

        inv = dict(i1=0 if sim.check_I1() else 1,
                   i2=0 if sim.check_I2() else 1,
                   i3=1 if sim.i3_violated() else 0,
                   i4=1 if sim.i4_violated() else 0,
                   i5=1 if (fund.fixed and fund_started and (first_viol["i5"] is not None)) else 0)

        raw_rows.append([
            run_index, t, "MONTH_SUMMARY", sum(1 for p, _ in cohort if p.active), cell_id,
            mflow["policy_ok"], 0, mflow["cash_in"], mflow["financed"], 0,
            mflow["claims_paid"], mflow["refund_paid"], mflow["loans_out"], mflow["loan_repaid"],
            sim.balance, inv["i1"], inv["i2"], inv["i3"], inv["i4"], inv["i5"], mflow["revert"],
        ])

        if t in CHECKPOINTS:
            checkpoint_rows[t] = snapshot(sim, cohort, first_viol, cell_id, run_index, lam, sev, t)

    # raw CSV 기록
    if write_raw_path:
        with open(write_raw_path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["run_id","month","event","policies","cells","policy_ok","amount_usdc",
                        "cash_in_usdc","financed_usdc","ceded_usdc","claims_paid_usdc","refund_paid_usdc",
                        "loans_out_usdc","loan_repaid_usdc","balance_usdc",
                        "inv_i1","inv_i2","inv_i3","inv_i4","inv_i5","revert_reason"])
            w.writerows(raw_rows)

    final = checkpoint_rows[MONTHS]
    return final, [checkpoint_rows[c] for c in CHECKPOINTS]


def snapshot(sim, cohort, first_viol, cell_id, run_index, lam, sev, checkpoint):
    tot_cash = sum(p.cash_paid for p, _ in cohort)
    tot_paid = sum(p.total_paid for p, _ in cohort)
    tot_fin = sum(p.financed for p, _ in cohort)
    phantom = (tot_paid - tot_cash) / tot_paid if tot_paid else 0.0
    inflation = tot_paid / tot_cash if tot_cash else 0.0
    loss_booked = sim.g_claims / sim.books_premiums if sim.books_premiums else 0.0
    loss_cash = sim.g_claims / sim.g_cash if sim.g_cash else 0.0
    return dict(
        run_id=run_index, cell_id=cell_id, lambda_=lam, severity=sev, checkpoint_month=checkpoint,
        n_policies=sum(1 for p, _ in cohort if p.active),
        cash_in=sim.g_cash, financed=tot_fin, total_paid=tot_paid, ceded=sim.g_ceded,
        loans_out=sim.g_loans_out, loan_repaid=sim.g_repaid, claims_paid=sim.g_claims,
        refund_paid=sim.g_refunds, final_balance=sim.balance,
        phantom_ratio=round(phantom, 6), inflation_factor=round(inflation, 6),
        loss_ratio_booked=round(loss_booked, 6), loss_ratio_cash=round(loss_cash, 6),
        first_i1_month=first_viol["i1"], first_i2_month=first_viol["i2"],
        first_i3_month=first_viol["i3"], first_i4_month=first_viol["i4"],
        first_i5_month=first_viol["i5"],
        payment_failures=sim.payment_failures, payment_attempts=sim.payment_attempts,
        deviations="",
    )


ALL_COLS = ["run_id","cell_id","lambda","severity","checkpoint_month","n_policies","cash_in",
            "financed","total_paid","ceded","loans_out","loan_repaid","claims_paid","refund_paid",
            "final_balance","phantom_ratio","inflation_factor","loss_ratio_booked","loss_ratio_cash",
            "first_i1_month","first_i2_month","first_i3_month","first_i4_month","first_i5_month",
            "payment_failures","payment_attempts","deviations"]


def row_to_list(d):
    return [d["run_id"], d["cell_id"], d["lambda_"], d["severity"], d["checkpoint_month"],
            d["n_policies"], d["cash_in"], d["financed"], d["total_paid"], d["ceded"],
            d["loans_out"], d["loan_repaid"], d["claims_paid"], d["refund_paid"], d["final_balance"],
            d["phantom_ratio"], d["inflation_factor"], d["loss_ratio_booked"], d["loss_ratio_cash"],
            d["first_i1_month"], d["first_i2_month"], d["first_i3_month"], d["first_i4_month"],
            d["first_i5_month"], d["payment_failures"], d["payment_attempts"], d["deviations"]]


def allocate():
    """9셀 × 333 + 최고분산 셀(λ=6.0,s=0.40) 3 = 3000."""
    alloc = []
    for fi, lam in enumerate(FREQS):
        for si, sev in enumerate(SEVS):
            cell_id = 3 * fi + si
            n = 333
            if lam == 6.0 and sev == 0.40:
                n = 336
            alloc.append((cell_id, lam, sev, n))
    return alloc


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3000)
    ap.add_argument("--mask", type=int, default=0)     # 0=B0
    ap.add_argument("--refund-rate", type=int, default=70)
    ap.add_argument("--out", default=RESULTS)
    ap.add_argument("--no-raw", action="store_true")
    args = ap.parse_args()

    out = args.out
    raw_dir = os.path.join(out, "raw")
    os.makedirs(raw_dir, exist_ok=True)

    alloc = allocate()
    total = sum(n for *_ , n in alloc)
    json.dump({"cells": [{"cell_id": c, "lambda": l, "severity": s, "n": n} for c, l, s, n in alloc],
               "total": total, "master_seed": MASTER_SEED},
              open(os.path.join(out, "allocation.json"), "w"), indent=2)
    assert total == 3000, f"allocation != 3000: {total}"

    all_rows = []
    cp_rows = []
    run_index = 0
    for cell_id, lam, sev, n in alloc:
        for _ in range(n):
            run_index += 1
            raw_path = None if args.no_raw else os.path.join(raw_dir, f"run_{run_index:05d}.csv")
            final, cps = run_one(cell_id, run_index, lam, sev, args.mask,
                                 refund_rate=args.refund_rate, write_raw_path=raw_path)
            all_rows.append(row_to_list(final))
            for cp in cps:
                cp_rows.append(row_to_list(cp))
            if run_index % 300 == 0:
                print(f"  ... {run_index}/{total}", flush=True)

    with open(os.path.join(out, "all_runs.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(ALL_COLS); w.writerows(all_rows)
    with open(os.path.join(out, "checkpoints.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(ALL_COLS); w.writerows(cp_rows)

    # MANIFEST
    man = {"engine": "python-sim (J-1)", "mask": args.mask, "runs": run_index,
           "master_seed": MASTER_SEED, "months": MONTHS, "cohort": COHORT,
           "refund_rate": args.refund_rate, "all_runs_rows": len(all_rows),
           "checkpoint_rows": len(cp_rows)}
    json.dump(man, open(os.path.join(out, "MANIFEST.json"), "w"), indent=2)
    print(f"DONE: {run_index} runs, all_runs.csv rows={len(all_rows)}")


if __name__ == "__main__":
    main()
