// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";
import {MockUSDC} from "dental/MockUSDC.sol";
import {P_atomic} from "patched/P_atomic.sol";

contract PatchedRegressionTest is Test {
    MockUSDC token;
    address constant PATIENT = address(0xA11CE);
    uint256 constant PREMIUM = 100e6;

    function setUp() public {
        token = new MockUSDC();
        token.mint(PATIENT, 5_000e6);
    }

    function policyWithPayments(uint8 mask) internal returns (P_atomic ins, uint256 id) {
        ins = P_atomic(deployCode("P_atomic.sol:P_atomic", abi.encode(address(token), mask)));
        id = ins.createPolicy(PATIENT, "A", PREMIUM, 250_000e6, block.timestamp + 365 days, 70, true);
        ins.setReinsurancePool(address(0xCED));
        ins.setCedingBps(500);
        vm.startPrank(PATIENT);
        token.approve(address(ins), type(uint256).max);
        ins.payPremium(id);
        vm.stopPrank();
        vm.warp(ins.getPolicy(id).nextDueTime);
        ins.collectPremium(id);
        vm.warp(ins.getPolicy(id).nextDueTime);
        ins.autoCoverArrearsWithLoan(id);
    }

    function test_P1_cashAndFinancedLedgers() public {
        (P_atomic ins, uint256 id) = policyWithPayments(1);
        assertEq(ins.totalPremiumsCollected(), 200e6);
        assertEq(ins.cashPremiums(), 200e6);
        assertEq(ins.cashPremiumsOf(id), 200e6);
        assertEq(ins.financedPremiums(), 100e6);
        assertEq(ins.financedPremiumsOf(id), 100e6);
        assertEq(token.balanceOf(address(ins)), 190e6);
        assertEq(token.balanceOf(address(0xCED)), 10e6);
        assertEq(ins.getPolicy(id).totalPaid, 300e6);
    }

    function test_P2_receivablePartialRepaymentAndCashLoan() public {
        (P_atomic ins, uint256 id) = policyWithPayments(2);
        assertEq(ins.getMaxLoanAmount(id), 112e6);
        assertEq(ins.receivableOf(id), 100e6);
        vm.startPrank(PATIENT);
        ins.repayPolicyLoanPartial(id, 50e6);
        assertEq(ins.receivableOf(id), 50e6);
        ins.repayPolicyLoan(id);
        ins.requestPolicyLoan(id, 112e6);
        assertEq(ins.receivableOf(id), 0);
        ins.repayPolicyLoan(id);
        vm.stopPrank();
        vm.warp(ins.getPolicy(id).nextDueTime);
        vm.expectRevert(bytes("Financed premium cap"));
        ins.autoCoverArrearsWithLoan(id);
        assertEq(ins.financedPremiumsOf(id), 100e6);
    }

    function test_P1P2_approvalAndMaturityLiabilities() public {
        (P_atomic ins, uint256 id) = policyWithPayments(3);
        ins.setOracleMode(false);
        vm.prank(PATIENT);
        uint256 claim = ins.submitClaim(id, 10e6, "D", "");
        ins.approveClaim(claim);
        assertEq(ins.accruedLiabilities(), 10e6);
        ins.payClaim(claim);
        assertEq(ins.accruedLiabilities(), 0);
        vm.prank(PATIENT);
        ins.repayPolicyLoan(id);
        vm.warp(ins.getPolicy(id).maturityDate);
        assertEq(ins.accruedLiabilities(), 140e6);
        uint256 beforeBalance = token.balanceOf(PATIENT);
        ins.processMaturityRefund(id);
        assertEq(token.balanceOf(PATIENT) - beforeBalance, 140e6);
        assertEq(ins.accruedLiabilities(), 0);
        assertEq(ins.totalPremiumsCollected(), 200e6);
    }
}
