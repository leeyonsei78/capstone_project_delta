#!/usr/bin/env python3
"""30-run deterministic event-stream cross-check against Foundry.

The stream is intentionally small and uses only public contract entry points.
It is shared with test/Crosscheck30.t.sol.  The selected run IDs follow the
registered 9-cell allocation: cells 0, 4, and 8 contribute four runs, the
other cells contribute three runs.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import insurance_model as M

RESULTS = Path(__file__).resolve().parents[1] / "results"
EXPECTED = RESULTS / "mc" / "crosscheck30_python.json"
FOUNDRY = RESULTS / "mc" / "crosscheck30_foundry.json"
HARDHAT = RESULTS / "mc" / "crosscheck30_hardhat.json"
MASTER_SEED = 20261129

CELLS = (
    (0, 1), (0, 2), (0, 3), (0, 4),
    (1, 334), (1, 335), (1, 336),
    (2, 667), (2, 668), (2, 669),
    (3, 1000), (3, 1001), (3, 1002),
    (4, 1333), (4, 1334), (4, 1335), (4, 1336),
    (5, 1666), (5, 1667), (5, 1668),
    (6, 1999), (6, 2000), (6, 2001),
    (7, 2332), (7, 2333), (7, 2334),
    (8, 2665), (8, 2666), (8, 2667), (8, 2668),
)


def probe(cell: int, run_id: int) -> dict[str, int | bool]:
    """Replay the shared seven-step event stream in the Python ledger."""
    sim = M.InsuranceSim(mask=0, ceding_bps=0, initial_reserve=M.RESERVE_DEFAULT)
    policy = sim.create_policy(M.P_DEFAULT, M.LIMIT_DEFAULT, 70, True, 99)
    assert policy is not None
    key = cell + run_id

    sim.now = 30 * M.DAY
    sim.pay_premium(policy)
    sim.now = 60 * M.DAY
    sim.pay_premium(policy)
    sim.now = 90 * M.DAY
    if key % 2 == 0:
        assert sim.auto_cover(policy)
    else:
        sim.pay_premium(policy)
    sim.now = 120 * M.DAY
    if policy.loan_active:
        sim.repay_loan(policy)
    sim.now = 150 * M.DAY
    if key % 3 == 0:
        assert sim.request_loan(policy, sim.get_max_loan(policy))
    sim.now = 180 * M.DAY
    if policy.loan_active:
        sim.repay_loan(policy)
    sim.now = 210 * M.DAY
    claim = (cell + 1) * M.DEC
    assert sim.submit_claim(policy, claim, 0.0) == "paid"

    return {
        "cell_id": cell,
        "run_id": run_id,
        "balance": sim.balance,
        "premiums": sim.books_premiums,
        "claims": sim.g_claims,
        "total_paid": policy.total_paid,
        "total_claimed": policy.total_claimed,
        "policy_active": policy.active,
        "loan_active": policy.loan_active,
        "loan_amount": policy.loan_amount,
    }


def expected() -> dict:
    return {
        "engine": "python-sim (J-1)",
        "tolerance": 0,
        "master_seed": MASTER_SEED,
        "stream": "create, pay, pay, autoCover-or-pay, repay, requestLoan-optional, repay-optional, submitClaim",
        "selected_runs": len(CELLS),
        "runs": [probe(cell, run_id) for cell, run_id in CELLS],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write-expected", action="store_true")
    parser.add_argument("--compare", action="store_true")
    parser.add_argument("--evm-json", type=Path, default=HARDHAT)
    args = parser.parse_args()
    if args.write_expected or not args.compare:
        EXPECTED.parent.mkdir(parents=True, exist_ok=True)
        EXPECTED.write_text(json.dumps(expected(), indent=2), encoding="utf-8")
    if args.compare:
        py = json.loads(EXPECTED.read_text(encoding="utf-8"))
        foundry = json.loads(args.evm_json.read_text(encoding="utf-8"))
        if py["runs"] != foundry["runs"]:
            for p, f in zip(py["runs"], foundry["runs"]):
                if p != f:
                    print(json.dumps({"python": p, "foundry": f}, indent=2))
            return 1
        print(json.dumps({"engine": "python-sim vs hardhat-evm", "tolerance": 0,
                          "selected_runs": len(py["runs"]), "all_match": True}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
