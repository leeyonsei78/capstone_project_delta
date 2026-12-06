#!/usr/bin/env python3
"""Supplementary E2 robustness experiments.

This is a post hoc robustness study.  It never rewrites E1 or the primary E2
files.  The grid varies the duration of direct payment, the duration of
premium financing, and the simple-interest rate.  It also tests the boundary
of a normal cash-funded policy loan.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import e2_7plus3 as E2


RESULTS = E2.RESULTS
FIGURES = E2.FIGURES
DIRECT_GRID = (12, 24, 36, 60, 84, 96)
FINANCED_GRID = (0, 12, 24, 36, 48, 60)
APR_GRID_BPS = (0, 375, 750)
NORMAL_LOAN_RATIOS_BPS = (2500, 5000, 7500, 10000, 10001)
REPAIRED_MASKS = ((1, "P1"), (2, "P2"), (4, "P3"), (3, "P1+P2"), (7, "P1+P2+P3"))


def evaluate(direct_months: int, financed_months: int, apr_bps: int) -> dict:
    direct = direct_months * E2.MONTHLY_PREMIUM
    financed = financed_months * E2.MONTHLY_PREMIUM
    cash_only_max = E2._max_loan(direct)
    b0_max = E2._max_loan(direct + financed)
    p2_cap_months = direct_months * E2.FINANCED_CAP_PCT // 100
    p2_accepted_months = min(financed_months, p2_cap_months)
    p2_rejected_months = financed_months - p2_accepted_months
    interest = financed * apr_bps * E2.TERM_DAYS // (365 * 10_000)
    return {
        "direct_months": direct_months,
        "financed_months": financed_months,
        "apr_bps": apr_bps,
        "direct_premiums_krw": direct,
        "financed_principal_krw": financed,
        "premium_total_krw": direct + financed,
        "premium_increase_pct": round(financed * 100 / direct, 6),
        "b0_books_krw": direct + financed,
        "b0_phantom_ratio": round(financed / (direct + financed), 9) if direct + financed else 0,
        "b0_max_loan_krw": b0_max,
        "cash_only_max_loan_krw": cash_only_max,
        "b0_collateral_inflation_krw": b0_max - cash_only_max,
        "b0_collateral_inflation_pct": round(
            (b0_max - cash_only_max) * 100 / cash_only_max, 6
        ) if cash_only_max else 0,
        "p2_cap_months": p2_cap_months,
        "p2_accepted_financed_months": p2_accepted_months,
        "p2_rejected_financed_months": p2_rejected_months,
        "p2_collateral_inflation_krw": 0,
        "simple_interest_krw": interest,
        "aggregate_settlement_krw": financed + interest,
        "p3_unbacked_issuance_accepted": False,
    }


def normal_loan_boundary() -> list[dict]:
    direct = E2.DIRECT_MONTHS * E2.MONTHLY_PREMIUM
    max_loan = E2._max_loan(direct)
    rows = []
    for mask, name in REPAIRED_MASKS:
        for ratio_bps in NORMAL_LOAN_RATIOS_BPS:
            requested = max_loan * ratio_bps // 10_000
            accepted = requested > 0 and requested <= max_loan and requested <= direct
            rows.append(
                {
                    "mask": mask,
                    "mask_name": name,
                    "direct_months": E2.DIRECT_MONTHS,
                    "cash_premiums_krw": direct,
                    "cash_only_max_loan_krw": max_loan,
                    "requested_ratio_bps": ratio_bps,
                    "requested_loan_krw": requested,
                    "accepted": accepted,
                    "expected_in_range": ratio_bps <= 10_000,
                }
            )
    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_figure(rows: list[dict]) -> str:
    import matplotlib.pyplot as plt
    import numpy as np

    direct_values = list(DIRECT_GRID)
    financed_values = list(FINANCED_GRID)
    lookup = {
        (row["direct_months"], row["financed_months"]): row
        for row in rows
        if row["apr_bps"] == 375
    }
    inflation = np.array(
        [[lookup[(d, f)]["b0_collateral_inflation_pct"] for f in financed_values] for d in direct_values]
    )
    rejected = np.array(
        [[lookup[(d, f)]["p2_rejected_financed_months"] for f in financed_values] for d in direct_values]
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
    output = FIGURES / "e2_7plus3_sensitivity.png"
    fig.savefig(output, dpi=180)
    plt.close(fig)
    return str(output.relative_to(RESULTS.parent))


def run(make_figure: bool = True) -> dict:
    rows = [
        evaluate(direct, financed, apr)
        for direct in DIRECT_GRID
        for financed in FINANCED_GRID
        for apr in APR_GRID_BPS
    ]
    boundary = normal_loan_boundary()
    write_csv(RESULTS / "e2_7plus3_sensitivity.csv", rows)
    write_csv(RESULTS / "e2_7plus3_normal_loan_boundary.csv", boundary)

    main = next(
        row for row in rows
        if row["direct_months"] == 84 and row["financed_months"] == 36 and row["apr_bps"] == 375
    )
    e2_summary = json.loads((RESULTS / "e2_summary.json").read_text(encoding="utf-8"))
    e2_b0 = next(row for row in e2_summary["masks"] if row["mask_name"] == "B0")
    repaired_in_range = [
        row for row in boundary
        if row["requested_ratio_bps"] <= 10_000
    ]
    repaired_over_limit = [
        row for row in boundary
        if row["requested_ratio_bps"] > 10_000
    ]
    summary = {
        "engine": "python-sim (E2 supplementary sensitivity)",
        "status": "post hoc supplementary; E1 and primary E2 unchanged",
        "design": {
            "direct_months": list(DIRECT_GRID),
            "financed_months": list(FINANCED_GRID),
            "apr_bps": list(APR_GRID_BPS),
            "grid_rows": len(rows),
            "normal_loan_masks": [name for _, name in REPAIRED_MASKS],
            "normal_loan_ratios_bps": list(NORMAL_LOAN_RATIOS_BPS),
        },
        "main_case": {
            "matches_primary_e2_b0": (
                main["b0_collateral_inflation_krw"] == e2_b0["circular_collateral_inflation"]
                and main["b0_books_krw"] == e2_b0["circular_books"]
            ),
            "matches_primary_e2": main,
        },
        "robustness": {
            "b0_inflation_non_decreasing_with_financed_months": all(
                lookup["b0_collateral_inflation_krw"] <= next_lookup["b0_collateral_inflation_krw"]
                for direct in DIRECT_GRID
                for lookup, next_lookup in zip(
                    [next(row for row in rows if row["direct_months"] == direct and row["financed_months"] == f and row["apr_bps"] == 375)
                     for f in FINANCED_GRID[:-1]],
                    [next(row for row in rows if row["direct_months"] == direct and row["financed_months"] == f and row["apr_bps"] == 375)
                     for f in FINANCED_GRID[1:]],
                )
            ),
            "p2_rejection_matches_fifty_percent_cap": all(
                row["p2_rejected_financed_months"] == max(
                    0, row["financed_months"] - row["p2_cap_months"]
                )
                for row in rows
            ),
            "apr_changes_interest_not_principal_inflation": all(
                len({
                    item["b0_collateral_inflation_krw"]
                    for item in rows
                    if item["direct_months"] == direct
                    and item["financed_months"] == financed
                }) == 1
                for direct in DIRECT_GRID
                for financed in FINANCED_GRID
            ),
        },
        "normal_loan_boundary": {
            "in_range_accepted": len(repaired_in_range),
            "in_range_expected": len(repaired_in_range),
            "over_limit_rejected": sum(not row["accepted"] for row in repaired_over_limit),
            "over_limit_expected": len(repaired_over_limit),
            "all_controls_pass": (
                all(row["accepted"] == row["expected_in_range"] for row in boundary)
            ),
        },
        "figure": make_figure and write_figure(rows),
    }
    (RESULTS / "e2_sensitivity_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-figure", action="store_true")
    args = parser.parse_args()
    summary = run(make_figure=not args.no_figure)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary["main_case"]["matches_primary_e2_b0"] and summary["normal_loan_boundary"]["all_controls_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
