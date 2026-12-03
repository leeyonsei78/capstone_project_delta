#!/usr/bin/env python3
"""
capital_efficiency.py — RQ3 자본효율/보장능력 (03 §8.2). 엔진: python-sim (J-1).
 - required_reserve: I4를 95% 신뢰로 유지하는 최소 초기 준비금(이분탐색).
 - coverage_capacity: 준비금 50,000 고정에서 실제 지급된 청구 총액(중앙값).
가스(gas_report.json)는 EVM 미가용으로 N/A (DEVIATIONS D-2026-12-03-01) — 날조 금지.
"""
import os, json
import numpy as np
import run_mc as R
import insurance_model as M

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.normpath(os.path.join(HERE, "..", "results"))

# 샘플 시나리오: 9셀 × 30 run = 270 (결정적 시드)
SAMPLE = [(cid, lam, sev, ri) for cid, lam, sev, n in R.allocate() for ri in range(1, 31)]


def i4_violation_rate(mask, reserve):
    viol = 0
    for cid, lam, sev, ri in SAMPLE:
        f, _ = R.run_one(cid, ri, lam, sev, mask, write_raw_path=None, initial_reserve=reserve,
                         settlement_only=True)
        if f["first_i4_month"] is not None:
            viol += 1
    return viol / len(SAMPLE)


def required_reserve(mask, lo=1_000 * M.DEC, hi=20_000_000 * M.DEC, target=0.05):
    """이분탐색: I4 위반율 <= target 인 최소 reserve."""
    # 상한에서도 target 초과면 상한 반환
    if i4_violation_rate(mask, hi) > target:
        return hi, i4_violation_rate(mask, hi), False
    for _ in range(22):
        mid = (lo + hi) // 2
        if i4_violation_rate(mask, mid) <= target:
            hi = mid
        else:
            lo = mid
        if hi - lo < 100 * M.DEC:
            break
    return hi, i4_violation_rate(mask, hi), True


def coverage_capacity(mask, reserve=M.RESERVE_DEFAULT):
    paid = []
    for cid, lam, sev, ri in SAMPLE:
        f, _ = R.run_one(cid, ri, lam, sev, mask, write_raw_path=None, initial_reserve=reserve,
                         settlement_only=True)
        paid.append(f["claims_paid"])
    return float(np.median(paid))


def main():
    versions = {"B0": 0, "P1": M.P1, "P2": M.P2, "P3": M.P3, "P4": M.P4, "P_all": M.P_ALL}
    req = {}; reqrate = {}; feasible = {}
    cov = {}
    for name, mask in versions.items():
        r, rate, feas = required_reserve(mask)
        req[name] = r // M.DEC; reqrate[name] = round(rate, 4); feasible[name] = feas
        cov[name] = coverage_capacity(mask) / M.DEC
        print(f"{name:6s} required_reserve≈{req[name]:,} USDC (I4 rate {reqrate[name]}, feasible={feas}), "
              f"coverage_capacity@50k={cov[name]:,.0f} USDC")

    cap_increase = None
    if req["B0"]:
        cap_increase = round((req["P_all"] - req["B0"]) / req["B0"] * 100, 2)
    cov_decrease = None
    if cov["B0"]:
        cov_decrease = round((cov["B0"] - cov["P_all"]) / cov["B0"] * 100, 2)

    rec = {
        "engine": "python-sim (J-1)",
        "scope": "Historical settlement-only model. See mc/underwriting for preregistered P3 and P_all.",
        "versions": list(versions.keys()),
        "required_reserve_usdc": req,
        "required_reserve_i4_rate": reqrate,
        "required_reserve_feasible": feasible,
        "coverage_capacity_usdc": cov,
        "capital_increase_pct_Pall_vs_B0": cap_increase,
        "coverage_decrease_pct_Pall_vs_B0": cov_decrease,
        "method": "binary search on initial reserve to keep I4 with 95% confidence (270-scenario sample)",
        "n_scenarios": len(SAMPLE),
        "note": ("B0는 온체인 지급능력 게이트가 없어 I4를 유지하려면 최악 청구 유출을 모두 선지급할 "
                 "준비금이 필요(매우 큼). P_all(P3 게이트)은 50,000에서도 I4를 유지하되 게이트가 "
                 "초과 지급을 막아 보장능력(실지급 청구)이 감소 — 자본효율↔보장능력 트레이드오프."),
    }
    json.dump(rec, open(os.path.join(RESULTS, "capital_efficiency.json"), "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)

    # gas_report.json — J-1에서는 측정 불가
    gas = {
        "engine": "python-sim (J-1)",
        "status": "N/A",
        "reason": "Foundry/EVM 미가용 — 가스는 측정하지 않는다(DEVIATIONS D-2026-12-03-01). 날조 금지.",
        "functions_pending_onchain": ["autoCover", "submitClaim_auto", "payMaturityRefund",
                                      "compound(30|365|3650)", "requestPolicyLoan", "settle"],
        "unit": "gas",
    }
    os.makedirs(os.path.join(RESULTS, "gas"), exist_ok=True)
    json.dump(gas, open(os.path.join(RESULTS, "gas", "gas_report.json"), "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)
    print("capital_efficiency.json + gas_report.json(N/A) written.")


if __name__ == "__main__":
    main()
