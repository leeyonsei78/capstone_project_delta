#!/usr/bin/env python3
"""Render the four ECRA manuscript figures at 300 dpi.

The plot definitions mirror the archived generators
(`experiments/circular_collateral/simulator/figures.py`,
`e2_7plus3.py::write_figure`, and `e2_7plus3_sensitivity.py::write_figure`)
but read the archived result files unchanged and write only to
`paper/ecra/figures/Figure_1.png` ... `Figure_4.png`. No measurement is
recomputed; only the rendering resolution differs (300 dpi vs. 130/180 dpi),
so the ECRA artwork guidance (min. 1063 px wide at 300 dpi) is met.

Usage:
    python3 paper/ecra/render_figures.py
"""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RESULTS = REPO / "experiments" / "circular_collateral" / "results"
MC = RESULTS / "mc"
OUT = HERE / "figures"
OUT.mkdir(parents=True, exist_ok=True)
INVS = ["i1", "i2", "i3", "i4", "i5"]
MONTHS = 36
DPI = 300


def fig1_survival(b0: pd.DataFrame) -> None:
    plt.figure(figsize=(7, 4.5))
    for inv, lab in [("i2", "I2 revenue-authenticity"), ("i3", "I3 non-circular-collateral"),
                     ("i4", "I4 solvency"), ("i5", "I5 fund-isolation")]:
        months = b0[f"first_{inv}_month"].dropna().values
        cum = [(months <= t).mean() for t in range(1, MONTHS + 1)]
        plt.plot(range(1, MONTHS + 1), cum, marker="", label=lab)
    plt.xlabel("month")
    plt.ylabel("cumulative fraction of runs violated")
    plt.title("F1. B0 invariant-violation survival curves (python-sim J-1)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUT / "Figure_1.png", dpi=DPI)
    plt.close()


def fig2_loss_ratio(b0: pd.DataFrame) -> None:
    plt.figure(figsize=(6.5, 4))
    plt.scatter(b0["loss_ratio_cash"], b0["loss_ratio_booked"], s=6, alpha=0.3)
    lim = [0, max(b0["loss_ratio_cash"].max(), b0["loss_ratio_booked"].max()) * 1.05]
    plt.plot(lim, lim, "k--", lw=1, label="y=x")
    plt.xlabel("cash loss ratio (claims/cash premiums)")
    plt.ylabel("booked loss ratio (claims/booked premiums)")
    plt.title("F4. Loss-ratio distortion M5 (B0): booked understates")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUT / "Figure_2.png", dpi=DPI)
    plt.close()


def fig3_e2_ledger() -> None:
    acc = pd.read_csv(RESULTS / "e2_7plus3_acceptance.csv")
    names = list(acc["mask_name"])
    cash = list(acc["circular_cash"])
    books = list(acc["circular_books"])
    collateral = list(acc["circular_collateral_inflation"])
    accepted = [100 if bool(v) else 0 for v in acc["normal_loan_accepted"]]

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), constrained_layout=True)
    x = list(range(len(names)))
    width = 0.36
    axes[0].bar([i - width / 2 for i in x], cash, width, label="Cash premiums")
    axes[0].bar([i + width / 2 for i in x], books, width, label="Booked premiums")
    axes[0].set_title("E2 circular-premium ledger")
    axes[0].set_ylabel("KRW")
    axes[0].set_xticks(x, names)
    axes[0].ticklabel_format(axis="y", style="plain")
    axes[0].legend(frameon=False)

    axes[1].bar(x, collateral, color="#c44e52", label="Collateral inflation")
    axes[1].axhline(0, color="black", linewidth=0.8)
    axes[1].set_title("Collateral inflation vs cash-only basis")
    axes[1].set_ylabel("KRW")
    axes[1].set_xticks(x, names)
    axes[1].ticklabel_format(axis="y", style="plain")
    axes[1].text(
        0.98,
        0.03,
        f"Normal cash-loan acceptance: {sum(accepted) // len(accepted)}%",
        transform=axes[1].transAxes,
        ha="right",
        va="bottom",
        fontsize=9,
    )
    axes[1].legend(frameon=False)
    fig.savefig(OUT / "Figure_3.png", dpi=DPI)
    plt.close(fig)


def fig4_e2_sensitivity() -> None:
    df = pd.read_csv(RESULTS / "e2_7plus3_sensitivity.csv")
    sub = df[df["apr_bps"] == 375]
    direct_values = sorted(sub["direct_months"].unique().tolist())
    financed_values = sorted(sub["financed_months"].unique().tolist())
    lookup = {(int(r.direct_months), int(r.financed_months)): r for r in sub.itertuples()}
    inflation = np.array(
        [[lookup[(d, f)].b0_collateral_inflation_pct for f in financed_values] for d in direct_values]
    )
    rejected = np.array(
        [[lookup[(d, f)].p2_rejected_financed_months for f in financed_values] for d in direct_values]
    )
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), constrained_layout=True)
    for ax, data, title, label in (
        (axes[0], inflation, "B0 collateral inflation", "% over cash-only max loan"),
        (axes[1], rejected, "P2 boundary", "financed months rejected"),
    ):
        image = ax.imshow(data, cmap="viridis", aspect="auto")
        ax.set_xticks(range(len(financed_values)), financed_values)
        ax.set_yticks(range(len(direct_values)), direct_values)
        ax.set_xlabel("Financed months")
        ax.set_ylabel("Direct-payment months")
        ax.set_title(title)
        for i in range(data.shape[0]):
            for j in range(data.shape[1]):
                ax.text(j, i, f"{data[i, j]:g}", ha="center", va="center", color="white", fontsize=8)
        fig.colorbar(image, ax=ax, shrink=0.82, label=label)
    fig.savefig(OUT / "Figure_4.png", dpi=DPI)
    plt.close(fig)


def main() -> None:
    b0 = pd.read_csv(MC / "all_runs.csv")
    for inv in INVS:
        b0[f"{inv}_viol"] = b0[f"first_{inv}_month"].notna().astype(int)
    assert len(b0) == 3000, len(b0)
    fig1_survival(b0)
    fig2_loss_ratio(b0)
    fig3_e2_ledger()
    fig4_e2_sensitivity()
    # sanity: the archived E2 JSON values used by the figure are unchanged
    summary = json.loads((RESULTS / "e2_summary.json").read_text(encoding="utf-8"))
    assert summary["scenario"]["direct_total_krw"] == 84287280
    print("wrote:", sorted(p.name for p in OUT.glob("Figure_*.png")))


if __name__ == "__main__":
    main()
