#!/usr/bin/env python3
"""
stats.py — 통계 처리 (01 §3.3, 03 §8.1). 엔진: python-sim (J-1).
 - 부트스트랩 10,000회 percentile CI (실행 단위 재표본, seed 20261129)
 - B0 vs Pk McNemar 정확검정 (불변식 위반 유/무, 짝=동일 run_id)
 - Holm 보정 (보정 전/후 p 모두 보존)
 - descriptives
출력: stats/{bootstrap_ci,mcnemar,holm,descriptives}.json
"""
import os, json
import numpy as np
import pandas as pd
from scipy import stats as sps
from statsmodels.stats.multitest import multipletests

HERE = os.path.dirname(os.path.abspath(__file__))
MC = os.path.normpath(os.path.join(HERE, "..", "results", "mc"))
OUT = os.path.normpath(os.path.join(HERE, "..", "results", "stats"))
os.makedirs(OUT, exist_ok=True)
SEED = 20261129
INVS = ["i1", "i2", "i3", "i4", "i5"]
PATCHES = ["P1", "P2", "P3", "P4", "P_all"]


def load(path):
    df = pd.read_csv(path)
    for inv in INVS:
        col = f"first_{inv}_month"
        df[f"{inv}_viol"] = df[col].notna().astype(int)
    return df


def boot_ci(x, func=np.median, n=10000, seed=SEED):
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    if len(x) == 0:
        return dict(point=None, lo=None, hi=None, n=0)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(n, len(x)))
    stat = func(x[idx], axis=1)
    return dict(point=float(func(x)), lo=float(np.percentile(stat, 2.5)),
                hi=float(np.percentile(stat, 97.5)), n=int(len(x)))


def mcnemar_exact(b0, pk):
    """b0, pk: 0/1 배열(짝). b = B0위반&Pk미위반, c = B0미위반&Pk위반."""
    b = int(np.sum((b0 == 1) & (pk == 0)))
    c = int(np.sum((b0 == 0) & (pk == 1)))
    if b + c == 0:
        return dict(b=b, c=c, p=1.0, note="no discordant pairs")
    # 정확검정: 이항검정 (b ~ Binom(b+c, 0.5)) 양측
    p = float(sps.binomtest(min(b, c), b + c, 0.5, alternative="two-sided").pvalue)
    return dict(b=b, c=c, p=p, note="")


def main():
    b0 = load(os.path.join(MC, "all_runs.csv"))
    variants = {p: load(os.path.join(MC, "variants", p, "all_runs.csv")) for p in PATCHES}

    # ── descriptives ──
    desc = {"engine": "python-sim (J-1)", "n_runs": int(len(b0)), "versions": {}}
    def version_desc(df):
        d = {}
        for inv in INVS:
            viol = df[f"{inv}_viol"].mean()
            months = df.loc[df[f"{inv}_viol"] == 1, f"first_{inv}_month"]
            d[inv] = dict(violation_rate=round(float(viol), 6),
                          first_month_median=(float(months.median()) if len(months) else None),
                          first_month_ci=boot_ci(months.values))
        d["phantom_ratio"] = boot_ci(df["phantom_ratio"].values, np.mean)
        d["inflation_factor"] = boot_ci(df["inflation_factor"].values, np.mean)
        d["loss_ratio_booked"] = boot_ci(df["loss_ratio_booked"].values, np.mean)
        d["loss_ratio_cash"] = boot_ci(df["loss_ratio_cash"].values, np.mean)
        pf = df["payment_failures"].sum(); pa = df["payment_attempts"].sum()
        d["payment_failure_rate"] = round(float(pf / pa), 6) if pa else None
        d["final_balance_median_usdc"] = float(df["final_balance"].median()) / 1e6
        return d
    desc["versions"]["B0"] = version_desc(b0)
    for p in PATCHES:
        desc["versions"][p] = version_desc(variants[p])
    # 셀별 B0 위반율
    desc["B0_by_cell"] = {}
    for cid, g in b0.groupby("cell_id"):
        desc["B0_by_cell"][int(cid)] = dict(
            lambda_=float(g["lambda"].iloc[0]), severity=float(g["severity"].iloc[0]),
            n=int(len(g)),
            **{f"{inv}_rate": round(float(g[f"{inv}_viol"].mean()), 4) for inv in INVS})
    json.dump(desc, open(os.path.join(OUT, "descriptives.json"), "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)

    # ── bootstrap_ci (주요 지표 집약) ──
    bci = {"engine": "python-sim (J-1)", "seed": SEED, "n_bootstrap": 10000, "B0": {}}
    for inv in INVS:
        months = b0.loc[b0[f"{inv}_viol"] == 1, f"first_{inv}_month"]
        bci["B0"][f"first_{inv}_month"] = boot_ci(months.values)
        bci["B0"][f"{inv}_violation_rate"] = boot_ci(b0[f"{inv}_viol"].values, np.mean)
    bci["B0"]["phantom_ratio_mean"] = boot_ci(b0["phantom_ratio"].values, np.mean)
    bci["B0"]["inflation_factor_mean"] = boot_ci(b0["inflation_factor"].values, np.mean)
    json.dump(bci, open(os.path.join(OUT, "bootstrap_ci.json"), "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)

    # ── McNemar + Holm (5 불변식 × 4 단독수리 = 20 비교) ──
    singles = ["P1", "P2", "P3", "P4"]
    comparisons = []
    pvals = []
    for inv in INVS:
        for p in singles:
            m = b0.merge(variants[p][["run_id", f"{inv}_viol"]], on="run_id", suffixes=("_B0", f"_{p}"))
            res = mcnemar_exact(m[f"{inv}_viol_B0"].values, m[f"{inv}_viol_{p}"].values)
            comparisons.append(dict(invariant=inv, patch=p, **res))
            pvals.append(res["p"])
    rej, p_holm, _, _ = multipletests(pvals, alpha=0.05, method="holm")
    for comp, ph, r in zip(comparisons, p_holm, rej):
        comp["p_holm"] = float(ph)
        comp["reject_at_0.05_holm"] = bool(r)
    mc = {"engine": "python-sim (J-1)", "method": "McNemar exact (binomial), Holm correction",
          "n_comparisons": len(comparisons), "comparisons": comparisons}
    json.dump(mc, open(os.path.join(OUT, "mcnemar.json"), "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)
    # Holm 요약 별도
    json.dump({"alpha": 0.05, "method": "holm", "raw_p": pvals,
               "holm_p": [c["p_holm"] for c in comparisons],
               "labels": [f"{c['invariant']}~{c['patch']}" for c in comparisons]},
              open(os.path.join(OUT, "holm.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    print("stats written. B0 violation rates:",
          {inv: round(float(b0[f"{inv}_viol"].mean()), 3) for inv in INVS})
    print("payment_failure_rate B0:", desc["versions"]["B0"]["payment_failure_rate"],
          " P3:", desc["versions"]["P3"]["payment_failure_rate"],
          " P_all:", desc["versions"]["P_all"]["payment_failure_rate"])


if __name__ == "__main__":
    main()
