#!/usr/bin/env python3
"""figures.py — 01 §6/§7 표·그림 (03 §9). 엔진: python-sim (J-1)."""
import os, json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
MC = os.path.normpath(os.path.join(HERE, "..", "results", "mc"))
FIG = os.path.normpath(os.path.join(HERE, "..", "results", "figures"))
os.makedirs(FIG, exist_ok=True)
INVS = ["i1", "i2", "i3", "i4", "i5"]
PATCHES = ["B0", "P1", "P2", "P3", "P4", "P_all"]
MONTHS = 36


def load(path):
    df = pd.read_csv(path)
    for inv in INVS:
        df[f"{inv}_viol"] = df[f"first_{inv}_month"].notna().astype(int)
    return df


def main():
    b0 = load(os.path.join(MC, "all_runs.csv"))
    variants = {"B0": b0}
    for p in ["P1", "P2", "P3", "P4", "P_all"]:
        variants[p] = load(os.path.join(MC, "variants", p, "all_runs.csv"))

    # F1 — 생존곡선 (월별 누적 위반율, B0)
    plt.figure(figsize=(7, 4.5))
    for inv, lab in [("i2", "I2 revenue-authenticity"), ("i3", "I3 non-circular-collateral"), ("i4", "I4 solvency"), ("i5", "I5 fund-isolation")]:
        months = b0[f"first_{inv}_month"].dropna().values
        cum = [(months <= t).mean() for t in range(1, MONTHS + 1)]
        plt.plot(range(1, MONTHS + 1), cum, marker="", label=lab)
    plt.xlabel("month"); plt.ylabel("cumulative fraction of runs violated")
    plt.title("F1. B0 invariant-violation survival curves (python-sim J-1)")
    plt.legend(); plt.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(os.path.join(FIG, "F1_survival_curves.png"), dpi=130); plt.close()

    # F2 — 탐지 행렬 (불변식 × 버전 위반율)
    mat = np.array([[variants[v][f"{inv}_viol"].mean() for v in PATCHES] for inv in INVS])
    fig, ax = plt.subplots(figsize=(7, 4))
    im = ax.imshow(mat, cmap="Reds", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(PATCHES))); ax.set_xticklabels(PATCHES)
    ax.set_yticks(range(len(INVS))); ax.set_yticklabels([i.upper() for i in INVS])
    for i in range(len(INVS)):
        for j in range(len(PATCHES)):
            ax.text(j, i, f"{mat[i,j]:.2f}", ha="center", va="center",
                    color="white" if mat[i, j] > 0.5 else "black", fontsize=9)
    ax.set_title("F2. Detection matrix - invariant violation rate by version")
    fig.colorbar(im, label="violation rate"); plt.tight_layout()
    plt.savefig(os.path.join(FIG, "F2_detection_matrix.png"), dpi=130); plt.close()

    # F3 — 자본효율/보장능력
    ce = json.load(open(os.path.join(HERE, "..", "results", "capital_efficiency.json"), encoding="utf-8"))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4))
    vs = ce["versions"]
    req = [ce["required_reserve_usdc"][v] for v in vs]
    a1.bar(vs, req, color="#c0504d"); a1.set_yscale("log")
    a1.set_ylabel("required reserve USDC (log)"); a1.set_title("F3a. min reserve to keep I4")
    for i, v in enumerate(req):
        a1.text(i, v, f"{v:,.0f}", ha="center", va="bottom", fontsize=7, rotation=0)
    pf = []
    for v in vs:
        df = variants[v]; pf.append(df["payment_failures"].sum() / max(df["payment_attempts"].sum(), 1))
    a2.bar(vs, pf, color="#4f81bd"); a2.set_ylabel("payment failure rate"); a2.set_title("F3b. payment failure rate (M4)")
    plt.tight_layout(); plt.savefig(os.path.join(FIG, "F3_capital_coverage.png"), dpi=130); plt.close()

    # F4 — 손해율 왜곡 (M5): booked vs cash (B0)
    plt.figure(figsize=(6.5, 4))
    plt.scatter(b0["loss_ratio_cash"], b0["loss_ratio_booked"], s=6, alpha=0.3)
    lim = [0, max(b0["loss_ratio_cash"].max(), b0["loss_ratio_booked"].max()) * 1.05]
    plt.plot(lim, lim, "k--", lw=1, label="y=x")
    plt.xlabel("cash loss ratio (claims/cash premiums)")
    plt.ylabel("booked loss ratio (claims/booked premiums)")
    plt.title("F4. Loss-ratio distortion M5 (B0): booked understates")
    plt.legend(); plt.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(os.path.join(FIG, "F4_loss_ratio_distortion.png"), dpi=130); plt.close()

    # F5 — 셀별 I3/I4 위반율
    cells = b0.groupby("cell_id").agg(lam=("lambda", "first"), sev=("severity", "first"),
                                      i3=("i3_viol", "mean"), i4=("i4_viol", "mean")).reset_index()
    labels = [f"λ{r.lam}/s{r.sev}" for r in cells.itertuples()]
    x = np.arange(len(cells))
    plt.figure(figsize=(9, 4))
    plt.bar(x - 0.2, cells["i3"], 0.4, label="I3", color="#9bbb59")
    plt.bar(x + 0.2, cells["i4"], 0.4, label="I4", color="#c0504d")
    plt.xticks(x, labels, rotation=45, ha="right", fontsize=8)
    plt.ylabel("violation rate"); plt.title("F5. per-cell I3/I4 violation rate (B0)")
    plt.legend(); plt.tight_layout()
    plt.savefig(os.path.join(FIG, "F5_cell_violation.png"), dpi=130); plt.close()

    print("figures written:", sorted(os.listdir(FIG)))


if __name__ == "__main__":
    main()
