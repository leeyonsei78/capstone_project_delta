// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";
import {DentalInsuranceHarness} from "../src/DentalInsuranceHarness.sol";
import {MockUSDC} from "dental/MockUSDC.sol";

/// Replays the stream documented in simulator/crosscheck30.py.
contract Crosscheck30Test is Test {
    uint256 constant DEC = 1e6;
    uint256 constant RESERVE = 50_000 * DEC;
    uint256 constant PREMIUM = 100 * DEC;
    uint256 constant LIMIT = 250_000 * DEC;
    address constant PATIENT = address(0xA11CE);

    uint256[30] internal cells = [
        0, 0, 0, 0, 1, 1, 1, 2, 2, 2,
        3, 3, 3, 4, 4, 4, 4, 5, 5, 5,
        6, 6, 6, 7, 7, 7, 8, 8, 8, 8
    ];
    uint256[30] internal runIds = [
        1, 2, 3, 4, 334, 335, 336, 667, 668, 669,
        1000, 1001, 1002, 1333, 1334, 1335, 1336,
        1666, 1667, 1668, 1999, 2000, 2001, 2332,
        2333, 2334, 2665, 2666, 2667, 2668
    ];

    function test_30RunsZeroTolerance() public {
        string memory out = '{"engine":"foundry","tolerance":0,"runs":[';
        for (uint256 i = 0; i < 30; i++) {
            string memory row = _run(cells[i], runIds[i]);
            if (i > 0) out = string.concat(out, ",");
            out = string.concat(out, row);
        }
        out = string.concat(out, "]}");
        vm.writeFile("../results/mc/crosscheck30_foundry.json", out);
    }

    function _run(uint256 cell, uint256 runId) internal returns (string memory) {
        MockUSDC token = new MockUSDC();
        DentalInsuranceHarness ins = new DentalInsuranceHarness(address(token));
        token.mint(address(this), 1_000_000_000 * DEC);
        token.mint(PATIENT, 1_000_000_000 * DEC);
        token.approve(address(ins), type(uint256).max);
        vm.prank(PATIENT);
        token.approve(address(ins), type(uint256).max);
        ins.depositFunds(RESERVE);
        uint256 pid = ins.createPolicy(PATIENT, "P", PREMIUM, LIMIT,
            block.timestamp + 365 days, 70, true);
        uint256 key = cell + runId;

        vm.warp(block.timestamp + 30 days);
        vm.prank(PATIENT); ins.payPremium(pid);
        vm.warp(block.timestamp + 30 days);
        vm.prank(PATIENT); ins.payPremium(pid);
        vm.warp(block.timestamp + 30 days);
        if (key % 2 == 0) ins.autoCoverArrearsWithLoan(pid);
        else { vm.prank(PATIENT); ins.payPremium(pid); }
        vm.warp(block.timestamp + 30 days);
        if (ins.loanActiveOf(pid)) { vm.prank(PATIENT); ins.repayPolicyLoan(pid); }
        vm.warp(block.timestamp + 30 days);
        if (key % 3 == 0) {
            uint256 maxLoan = ins.getMaxLoanAmount(pid);
            vm.prank(PATIENT); ins.requestPolicyLoan(pid, maxLoan);
        }
        vm.warp(block.timestamp + 30 days);
        if (ins.loanActiveOf(pid)) { vm.prank(PATIENT); ins.repayPolicyLoan(pid); }
        vm.warp(block.timestamp + 30 days);
        uint256 claim = (cell + 1) * DEC;
        vm.prank(PATIENT); ins.submitClaim(pid, claim, "D", "");

        (uint256 loanAmount, , , , bool loanActive) = ins.policyLoans(pid);
        string memory row = string.concat(
            '{"cell_id":', vm.toString(cell),
            ',"run_id":', vm.toString(runId),
            ',"balance":', vm.toString(ins.getContractBalance()),
            ',"premiums":', vm.toString(ins.totalPremiumsCollected()),
            ',"claims":', vm.toString(ins.totalClaimsPaid()),
            ',"total_paid":', vm.toString(ins.policyTotalPaid(pid)),
            ',"total_claimed":', vm.toString(ins.policyTotalClaimed(pid)),
            ',"policy_active":true',
            ',"loan_active":', loanActive ? "true" : "false",
            ',"loan_amount":', vm.toString(loanAmount), '}');
        return row;
    }
}
