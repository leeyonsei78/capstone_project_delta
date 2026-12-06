#!/usr/bin/env python3
"""E2: a 7+3 real-premium refinancing scenario.

This module is deliberately separate from ``run_mc.py``.  E1's registered
parameters, random seeds, and archived files are not reused as mutable output.

Scenario units are Korean won (integer won, not USDC):
  * 84 monthly premiums are paid directly;
  * 36 later premiums are represented as premium-financing receivables;
  * the monthly premium is KRW 1,003,420;
  * the quoted loan rate is 3.75% simple annual interest.

The E2 ledger adapter represents the 36 financed instalments as one aggregate
receivable so that the business arithmetic can be compared with an EVM
implementation.  This is not a change to the E1 one-active-loan Solidity
model.  E2's separate EVM adapter is intentionally small and exposes the
accounting transitions under the same P1--P3 definitions.
"""
from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
FIGURES = RESULTS / "figures"

MONTHLY_PREMIUM = 1_003_420
DIRECT_MONTHS = 84
FINANCED_MONTHS = 36
TOTAL_MONTHS = DIRECT_MONTHS + FINANCED_MONTHS
APR_BPS = 375
# The premium timeline uses 30-day monthly events, while the quoted annual
# simple rate is evaluated over a contractual three-year term (3 × 365 days).
TERM_DAYS = 3 * 365
REFUND_RATE = 70
MAX_LOAN_RATIO = 80
FINANCED_CAP_PCT = 50
P3_COVERAGE_K = 100
COVERAGE_LIMIT = 100 * MONTHLY_PREMIUM

DIRECT_TOTAL = MONTHLY_PREMIUM * DIRECT_MONTHS
FINANCED_TOTAL = MONTHLY_PREMIUM * FINANCED_MONTHS
PREMIUM_TOTAL = DIRECT_TOTAL + FINANCED_TOTAL
PREMIUM_INCREASE_PCT = FINANCED_TOTAL * 100 / DIRECT_TOTAL
AGGREGATE_INTEREST = (
    FINANCED_TOTAL * APR_BPS * TERM_DAYS // (365 * 10_000)
)
AGGREGATE_SETTLEMENT = FINANCED_TOTAL + AGGREGATE_INTEREST

MASKS = (
    (0, "B0"),
    (1, "P1"),
    (2, "P2"),
    (4, "P3"),
    (3, "P1+P2"),
    (7, "P1+P2+P3"),
)

SUMMARY_FIELDS = (
    "mask",
    "mask_name",
    "circular_issue_accepted",
    "circular_financed_months",
    "circular_financed",
    "circular_books",
    "circular_cash",
    "circular_total_paid",
    "circular_collateral_basis",
    "circular_max_loan",
    "circular_cash_only_max_loan",
    "circular_collateral_inflation",
    "circular_collateral_path_blocked",
    "circular_i2_ok",
    "circular_p2_cap_ok",
    "p3_gate_status",
    "normal_loan_accepted",
    "normal_loan_principal",
    "normal_loan_interest",
    "normal_loan_repaid",
    "normal_loan_balance_end",
)


def _max_loan(basis: int) -> int:
    """Solidity-style floor arithmetic for refund-rate × 80%."""
    surrender = basis * REFUND_RATE // 100
    return surrender * MAX_LOAN_RATIO // 100


@dataclass
class Ledger:
    mask: int
    issued: bool = False
    issue_rejected: bool = False
    balance: int = 0
    cash_premiums: int = 0
    financed_premiums: int = 0
    books_premiums: int = 0
    total_paid: int = 0
    loans_out: int = 0
    loan_repaid: int = 0
    loan_interest: int = 0
    loan_active: bool = False
    loan_amount: int = 0

    def try_issue(self, cash_at_issue: int = 0) -> bool:
        """Apply the registered P3 gate to a new, zero-cash offer."""
        if self.mask & 4 and COVERAGE_LIMIT > P3_COVERAGE_K * cash_at_issue:
            self.issue_rejected = True
            return False
        self.issued = True
        return True

    def direct_premium(self) -> None:
        if not self.issued:
            raise RuntimeError("direct premium before issuance")
        self.balance += MONTHLY_PREMIUM
        self.cash_premiums += MONTHLY_PREMIUM
        self.books_premiums += MONTHLY_PREMIUM
        self.total_paid += MONTHLY_PREMIUM

    def finance_premium(self) -> bool:
        """Book one financed premium; no token enters the ledger."""
        if not self.issued:
            return False
        if self.mask & 2:
            cap = self.cash_premiums * FINANCED_CAP_PCT // 100
            if self.financed_premiums + MONTHLY_PREMIUM > cap:
                return False
        self.financed_premiums += MONTHLY_PREMIUM
        self.total_paid += MONTHLY_PREMIUM
        if not (self.mask & 1):
            # B0/D8: the receivable is incorrectly included in revenue.
            self.books_premiums += MONTHLY_PREMIUM
        return True

    def collateral_basis(self) -> int:
        return self.cash_premiums if (self.mask & 2) else self.total_paid

    def cash_only_max_loan(self) -> int:
        return _max_loan(self.cash_premiums)

    def max_loan(self) -> int:
        return _max_loan(self.collateral_basis())

    def take_cash_loan(self, amount: int) -> bool:
        """A normal policy loan funded by actual ledger cash."""
        if (
            not self.issued
            or self.loan_active
            or amount <= 0
            or amount > self.max_loan()
            or amount > self.balance
        ):
            return False
        self.loan_active = True
        self.loan_amount = amount
        self.loans_out += amount
        self.balance -= amount
        return True

    def repay_cash_loan(self, elapsed_days: int = TERM_DAYS) -> bool:
        if not self.loan_active:
            return False
        interest = (
            self.loan_amount * APR_BPS * elapsed_days // (365 * 10_000)
        )
        total = self.loan_amount + interest
        self.balance += total
        self.loan_repaid += total
        self.loan_interest += interest
        self.loan_active = False
        self.loan_amount = 0
        return True


def _monthly_row(mask: int, name: str, month: int, event: str, ledger: Ledger) -> dict[str, Any]:
    collateral_basis = ledger.collateral_basis()
    return {
        "mask": mask,
        "mask_name": name,
        "month": month,
        "event": event,
        "issued": ledger.issued,
        "cash_premiums": ledger.cash_premiums,
        "financed_premiums": ledger.financed_premiums,
        "books_premiums": ledger.books_premiums,
        "total_paid": ledger.total_paid,
        "balance": ledger.balance,
        "collateral_basis": collateral_basis,
        "max_loan": _max_loan(collateral_basis),
        "cash_only_max_loan": ledger.cash_only_max_loan(),
        "collateral_inflation": _max_loan(collateral_basis) - ledger.cash_only_max_loan(),
    }


def run_circular(mask: int, name: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    ledger = Ledger(mask)
    rows = [_monthly_row(mask, name, 0, "issue_attempt", ledger)]
    accepted = ledger.try_issue(cash_at_issue=0)
    rows[0] = _monthly_row(
        mask, name, 0, "issued" if accepted else "issuance_rejected", ledger
    )

    for month in range(1, TOTAL_MONTHS + 1):
        if accepted and month <= DIRECT_MONTHS:
            ledger.direct_premium()
            event = "direct_premium"
        elif accepted and month > DIRECT_MONTHS:
            before = ledger.financed_premiums
            if not ledger.finance_premium():
                raise AssertionError(f"P2 cap unexpectedly rejected month {month}")
            event = "financed_premium" if ledger.financed_premiums > before else "finance_rejected"
        else:
            event = "not_issued"
        rows.append(_monthly_row(mask, name, month, event, ledger))

    collateral_basis = ledger.collateral_basis()
    max_loan = ledger.max_loan()
    cash_only_max = ledger.cash_only_max_loan()
    result = {
        "mask": mask,
        "mask_name": name,
        "circular_issue_accepted": accepted,
        "circular_financed_months": (
            ledger.financed_premiums // MONTHLY_PREMIUM
        ),
        "circular_financed": ledger.financed_premiums,
        "circular_books": ledger.books_premiums,
        "circular_cash": ledger.cash_premiums,
        "circular_total_paid": ledger.total_paid,
        "circular_collateral_basis": collateral_basis,
        "circular_max_loan": max_loan,
        "circular_cash_only_max_loan": cash_only_max,
        "circular_collateral_inflation": max_loan - cash_only_max,
        "circular_collateral_path_blocked": max_loan == cash_only_max,
        "circular_i2_ok": (
            ledger.books_premiums == ledger.cash_premiums
            if mask & 1
            else ledger.books_premiums == ledger.cash_premiums
        ),
        "circular_p2_cap_ok": (
            ledger.financed_premiums
            <= ledger.cash_premiums * FINANCED_CAP_PCT // 100
            if mask & 2
            else None
        ),
        "p3_gate_status": (
            "rejected_at_issue" if (mask & 4 and not accepted) else "not_applicable"
        ),
    }
    return rows, result


def run_normal_loan(mask: int, name: str) -> dict[str, Any]:
    """Run a pre-issued, cash-funded policy-loan control.

    P3 is an underwriting gate, not a post-issuance loan prohibition.  The
    fixture therefore represents a policy that already passed underwriting,
    then funds 84 instalments in cash before requesting a 36-instalment loan.
    """
    ledger = Ledger(mask, issued=True)
    for _ in range(DIRECT_MONTHS):
        ledger.direct_premium()
    accepted = ledger.take_cash_loan(FINANCED_TOTAL)
    if accepted:
        ledger.repay_cash_loan(TERM_DAYS)
    return {
        "normal_loan_accepted": accepted,
        "normal_loan_principal": FINANCED_TOTAL,
        "normal_loan_interest": ledger.loan_interest,
        "normal_loan_repaid": ledger.loan_repaid,
        "normal_loan_balance_end": ledger.balance,
    }


def combined_result(mask: int, name: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows, result = run_circular(mask, name)
    result.update(run_normal_loan(mask, name))
    return rows, result


def scenario_metadata() -> dict[str, Any]:
    return {
        "scenario_id": "E2-7plus3",
        "description": "84 months direct premium + 36 months premium financing",
        "currency": "KRW",
        "unit": "integer won",
        "monthly_premium_krw": MONTHLY_PREMIUM,
        "direct_months": DIRECT_MONTHS,
        "financed_months": FINANCED_MONTHS,
        "total_months": TOTAL_MONTHS,
        "annual_simple_interest_bps": APR_BPS,
        "annual_simple_interest_percent": APR_BPS / 100,
        "monthly_event_days": 30,
        "direct_total_krw": DIRECT_TOTAL,
        "financed_principal_krw": FINANCED_TOTAL,
        "premium_only_total_krw": PREMIUM_TOTAL,
        "premium_increase_pct": round(PREMIUM_INCREASE_PCT, 6),
        "aggregate_term_days": TERM_DAYS,
        "aggregate_simple_interest_krw": AGGREGATE_INTEREST,
        "aggregate_loan_settlement_krw": AGGREGATE_SETTLEMENT,
        "refund_rate_percent": REFUND_RATE,
        "max_loan_ratio_percent": MAX_LOAN_RATIO,
        "financed_cap_percent_of_cash": FINANCED_CAP_PCT,
        "coverage_limit_fixture_krw": COVERAGE_LIMIT,
        "p2_financed_cap_krw": DIRECT_TOTAL * FINANCED_CAP_PCT // 100,
        "p3_coverage_multiplier": P3_COVERAGE_K,
        "interest_note": (
            "The +42.857143% headline is premium principal only. "
            "Simple interest is reported separately for a 36-month aggregate term."
        ),
        "engine": "python-sim (E2 scenario adapter)",
        "e1_preservation": "E1 files and preregistered parameters are not overwritten",
    }


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_figure(results: list[dict[str, Any]]) -> str:
    import matplotlib.pyplot as plt

    names = [item["mask_name"] for item in results]
    cash = [item["circular_cash"] for item in results]
    books = [item["circular_books"] for item in results]
    collateral = [item["circular_collateral_inflation"] for item in results]
    accepted = [100 if item["normal_loan_accepted"] else 0 for item in results]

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
        f"Normal cash-loan acceptance: {sum(accepted)//len(accepted)}%",
        transform=axes[1].transAxes,
        ha="right",
        va="bottom",
        fontsize=9,
    )
    axes[1].legend(frameon=False)

    FIGURES.mkdir(parents=True, exist_ok=True)
    output = FIGURES / "e2_7plus3_ledger.png"
    fig.savefig(output, dpi=180)
    plt.close(fig)
    return str(output.relative_to(RESULTS.parent))


def run(write_figure_file: bool = True) -> dict[str, Any]:
    monthly_rows: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []
    for mask, name in MASKS:
        rows, result = combined_result(mask, name)
        monthly_rows.extend(rows)
        results.append(result)

    monthly_fields = [
        "mask",
        "mask_name",
        "month",
        "event",
        "issued",
        "cash_premiums",
        "financed_premiums",
        "books_premiums",
        "total_paid",
        "balance",
        "collateral_basis",
        "max_loan",
        "cash_only_max_loan",
        "collateral_inflation",
    ]
    acceptance_fields = list(SUMMARY_FIELDS)
    write_csv(RESULTS / "e2_7plus3_monthly.csv", monthly_rows, monthly_fields)
    write_csv(RESULTS / "e2_7plus3_acceptance.csv", results, acceptance_fields)

    python_payload = {
        "engine": "python-sim (E2 scenario adapter)",
        "tolerance": 0,
        "scenario": scenario_metadata(),
        "masks": results,
        "source_files": [
            "experiments/circular_collateral/simulator/e2_7plus3.py",
            "experiments/circular_collateral/results/e2_7plus3_monthly.csv",
            "experiments/circular_collateral/results/e2_7plus3_acceptance.csv",
        ],
    }
    (RESULTS / "e2_7plus3_python.json").write_text(
        json.dumps(python_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    summary = {
        "engine": "python-sim (E2 scenario adapter)",
        "scenario": scenario_metadata(),
        "masks": results,
        "crosscheck": {"status": "pending", "tolerance": 0},
        "figure": (
            write_figure_file and write_figure(results)
        ),
    }
    (RESULTS / "e2_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return summary


def compare() -> int:
    py_path = RESULTS / "e2_7plus3_python.json"
    evm_path = RESULTS / "e2_7plus3_evm.json"
    if not py_path.exists() or not evm_path.exists():
        raise FileNotFoundError("Run the Python and Hardhat E2 producers first")
    py = json.loads(py_path.read_text(encoding="utf-8"))
    evm = json.loads(evm_path.read_text(encoding="utf-8"))
    fields = [
        "mask",
        "circular_issue_accepted",
        "circular_financed_months",
        "circular_financed",
        "circular_books",
        "circular_cash",
        "circular_total_paid",
        "circular_collateral_basis",
        "circular_max_loan",
        "circular_cash_only_max_loan",
        "circular_collateral_inflation",
        "circular_collateral_path_blocked",
        "circular_i2_ok",
        "circular_p2_cap_ok",
        "p3_gate_status",
        "normal_loan_accepted",
        "normal_loan_principal",
        "normal_loan_interest",
        "normal_loan_repaid",
        "normal_loan_balance_end",
    ]
    mismatches = []
    py_by_mask = {row["mask"]: row for row in py["masks"]}
    evm_by_mask = {row["mask"]: row for row in evm["masks"]}
    for mask in sorted(set(py_by_mask) | set(evm_by_mask)):
        for field in fields:
            if py_by_mask.get(mask, {}).get(field) != evm_by_mask.get(mask, {}).get(field):
                mismatches.append(
                    {
                        "mask": mask,
                        "field": field,
                        "python": py_by_mask.get(mask, {}).get(field),
                        "evm": evm_by_mask.get(mask, {}).get(field),
                    }
                )
    verdict = {
        "engine": "python-sim (E2 scenario adapter) vs hardhat-evm (solc 0.8.20)",
        "tolerance": 0,
        "masks": len(py["masks"]),
        "fields_compared": len(fields),
        "all_match": not mismatches,
        "mismatches": mismatches,
    }
    (RESULTS / "e2_7plus3_crosscheck.json").write_text(
        json.dumps(verdict, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    summary_path = RESULTS / "e2_summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary["crosscheck"] = verdict
    summary_path.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(json.dumps(verdict, indent=2, ensure_ascii=False))
    return 0 if not mismatches else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-figure", action="store_true")
    parser.add_argument("--compare", action="store_true")
    args = parser.parse_args()
    if args.compare:
        return compare()
    run(write_figure_file=not args.no_figure)
    print(f"DONE: E2 files written under {RESULTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
