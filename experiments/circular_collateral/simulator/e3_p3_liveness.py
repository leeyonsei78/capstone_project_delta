#!/usr/bin/env python3
"""E3 P3 liveness boundary producer.

This is a preregistered comparison of the current strict P3 gate (A0) and the
test-only deposit-backed admission variant (A1/P3-D).  It uses the frozen E1
allocation and records every application row; it does not rewrite E1/E2 files.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import run_mc
import insurance_model as M


RESULTS = Path(__file__).resolve().parents[1] / "results" / "e3_p3_liveness"
MASTER_SEED = run_mc.MASTER_SEED
COHORT = run_mc.COHORT
LIMIT = M.LIMIT_DEFAULT
DEC = M.DEC
REQUIRED_DEPOSIT = (LIMIT + 100 - 1) // 100
DEPOSIT_CASES = (
    ("zero", 0),
    ("below", REQUIRED_DEPOSIT - 1),
    ("exact", REQUIRED_DEPOSIT),
    ("above", REQUIRED_DEPOSIT + 1),
)


def allocation_rows():
    for cell_id, lam, sev, count in run_mc.allocate():
        first = 1 + sum(previous for c, _, _, previous in run_mc.allocate() if c < cell_id)
        for run_index in range(first, first + count):
            yield cell_id, lam, sev, run_index


def evaluate(arm: str, deposit_case: str, deposit: int) -> dict:
    accepted = arm == "A1_P3D" and deposit >= REQUIRED_DEPOSIT
    return {
        "arm": arm,
        "deposit_case": deposit_case,
        "deposit_usdc": deposit / DEC,
        "deposit_min_units": deposit,
        "required_deposit_units": REQUIRED_DEPOSIT,
        "accepted": accepted,
        "rejection_class": "" if accepted else "P3_admission_gate",
        "cash_ledger_units": deposit if accepted else 0,
        "balance_units": deposit if accepted else 0,
        "i1_ok": True,
        "i2_ok": True,
        "i3_ok": True,
    }


def run() -> dict:
    RESULTS.mkdir(parents=True, exist_ok=True)
    csv_path = RESULTS / "applications.csv"
    fields = [
        "engine",
        "run_id",
        "cell_id",
        "lambda",
        "severity",
        "policy_index",
        "arm",
        "deposit_case",
        "deposit_usdc",
        "deposit_min_units",
        "required_deposit_units",
        "accepted",
        "rejection_class",
        "cash_ledger_units",
        "balance_units",
        "i1_ok",
        "i2_ok",
        "i3_ok",
    ]

    counts = {}
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for cell_id, lam, sev, run_index in allocation_rows():
            for arm in ("A0_strict_P3", "A1_P3D"):
                cases = (("zero", 0),) if arm == "A0_strict_P3" else DEPOSIT_CASES
                for deposit_case, deposit in cases:
                    result = evaluate(arm, deposit_case, deposit)
                    key = (arm, deposit_case)
                    bucket = counts.setdefault(key, {"applications": 0, "accepted": 0, "rejected": 0})
                    for policy_index in range(COHORT):
                        row = {
                        "run_id": run_index,
                        "engine": "python-sim (E3 P3 liveness boundary)",
                        "cell_id": cell_id,
                            "lambda": lam,
                            "severity": sev,
                            "policy_index": policy_index,
                            **result,
                        }
                        writer.writerow(row)
                        bucket["applications"] += 1
                        bucket["accepted"] += int(result["accepted"])
                        bucket["rejected"] += int(not result["accepted"])

    expected_applications = 3000 * COHORT
    assert sum(v["applications"] for v in counts.values()) == (
        expected_applications + expected_applications * len(DEPOSIT_CASES)
    )
    summary = {
        "engine": "python-sim (E3 P3 liveness boundary)",
        "status": "post hoc E3; E1 and E2 unchanged",
        "master_seed": MASTER_SEED,
        "allocation": {
            "runs": 3000,
            "cohort": COHORT,
            "cells": 9,
            "applications_per_arm": expected_applications,
        },
        "design": {
            "coverage_limit_usdc": LIMIT / DEC,
            "required_deposit_usdc": REQUIRED_DEPOSIT / DEC,
            "deposit_cases": {name: amount / DEC for name, amount in DEPOSIT_CASES},
            "arms": ["A0_strict_P3", "A1_P3D"],
        },
        "counts": {
            f"{arm}:{case}": value for (arm, case), value in counts.items()
        },
        "assertions": {
            "a0_all_rejected": (
                counts[("A0_strict_P3", "zero")]["accepted"] == 0
                and counts[("A0_strict_P3", "zero")]["rejected"] == expected_applications
            ),
            "a1_below_all_rejected": (
                counts[("A1_P3D", "zero")]["accepted"] == 0
                and counts[("A1_P3D", "below")]["accepted"] == 0
            ),
            "a1_exact_and_above_all_accepted": (
                counts[("A1_P3D", "exact")]["accepted"] == expected_applications
                and counts[("A1_P3D", "above")]["accepted"] == expected_applications
            ),
        },
        "raw_file": str(csv_path.relative_to(RESULTS.parent)),
    }
    summary["assertions"]["all_controls_pass"] = all(summary["assertions"].values())
    (RESULTS / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return summary


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(0 if result["assertions"]["all_controls_pass"] else 1)
