// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";
import {MockUSDC} from "dental/MockUSDC.sol";
import {P_atomic} from "patched/P_atomic.sol";
import {P3DepositBacked} from "patched/P3DepositBacked.sol";

contract E3P3LivenessTest is Test {
    uint256 internal constant DEC = 1e6;
    uint256 internal constant PREMIUM = 100 * DEC;
    uint256 internal constant COVERAGE = 250_000 * DEC;
    uint256 internal constant REQUIRED_DEPOSIT = 2_500 * DEC;
    address internal constant PATIENT = address(0xA11CE);

    MockUSDC internal token;

    function setUp() public {
        token = new MockUSDC();
        token.mint(PATIENT, 200_000 * DEC);
    }

    function approve(address target) internal {
        vm.prank(PATIENT);
        token.approve(target, type(uint256).max);
    }

    function createDepositPolicy(
        P3DepositBacked ins,
        uint256 deposit,
        uint256 maturityDays
    ) internal returns (uint256 id) {
        approve(address(ins));
        id = ins.createPolicyWithDeposit(
            PATIENT,
            "E3",
            PREMIUM,
            COVERAGE,
            block.timestamp + maturityDays * 1 days,
            70,
            true,
            deposit
        );
    }

    function test_A0StrictP3RejectsAllZeroCashOffers() public {
        P_atomic strict = new P_atomic(address(token), 7);

        for (uint256 i = 0; i < 50; ++i) {
            vm.expectRevert(bytes("Cash premium underwriting limit"));
            strict.createPolicy(
                PATIENT,
                "A0",
                PREMIUM,
                COVERAGE,
                block.timestamp + 365 days,
                70,
                true
            );
        }

        assertEq(strict.totalPoliciesCreated(), 0);
        assertEq(strict.nextPolicyId(), 1);
    }

    function test_P3DBoundaryIsExact() public {
        P3DepositBacked ins = new P3DepositBacked(address(token), 7);
        approve(address(ins));

        vm.expectRevert(bytes("Insufficient admission cash"));
        ins.createPolicyWithDeposit(
            PATIENT,
            "below",
            PREMIUM,
            COVERAGE,
            block.timestamp + 365 days,
            70,
            true,
            REQUIRED_DEPOSIT - 1
        );
        assertEq(token.balanceOf(address(ins)), 0);

        uint256 id = ins.createPolicyWithDeposit(
            PATIENT,
            "exact",
            PREMIUM,
            COVERAGE,
            block.timestamp + 365 days,
            70,
            true,
            REQUIRED_DEPOSIT
        );
        assertEq(ins.admissionDepositOf(id), REQUIRED_DEPOSIT);
        assertEq(ins.cashPremiums(), REQUIRED_DEPOSIT);
        assertEq(ins.totalPremiumsCollected(), REQUIRED_DEPOSIT);
        assertEq(token.balanceOf(address(ins)), REQUIRED_DEPOSIT);

        uint256 id2 = ins.createPolicyWithDeposit(
            PATIENT,
            "above",
            PREMIUM,
            COVERAGE,
            block.timestamp + 365 days,
            70,
            true,
            REQUIRED_DEPOSIT + 1
        );
        assertEq(ins.admissionDepositOf(id2), REQUIRED_DEPOSIT + 1);
    }

    function test_P3DDisablesUnbackedInheritedAdmission() public {
        P3DepositBacked ins = new P3DepositBacked(address(token), 7);

        vm.expectRevert(bytes("Admission deposit required"));
        ins.createPolicy(
            PATIENT,
            "unbacked",
            PREMIUM,
            COVERAGE,
            block.timestamp + 365 days,
            70,
            true
        );

        createDepositPolicy(ins, REQUIRED_DEPOSIT, 365);
        vm.expectRevert(bytes("Admission deposit required"));
        ins.createPolicy(
            PATIENT,
            "unbacked-after-deposit",
            PREMIUM,
            COVERAGE,
            block.timestamp + 365 days,
            70,
            true
        );
    }

    function test_P3DNormalCashLoanIsAllowed() public {
        P3DepositBacked ins = new P3DepositBacked(address(token), 7);
        uint256 id = createDepositPolicy(ins, REQUIRED_DEPOSIT, 365);

        uint256 maxLoan = ins.getMaxLoanAmount(id);
        assertEq(maxLoan, 1_400 * DEC);

        vm.prank(PATIENT);
        ins.requestPolicyLoan(id, 1_000 * DEC);
        assertEq(ins.getPolicyLoan(id).loanAmount, 1_000 * DEC);
        assertEq(token.balanceOf(address(ins)), 1_500 * DEC);

        vm.prank(PATIENT);
        vm.expectRevert(bytes("Reserve gate"));
        ins.submitClaim(id, 50_000 * DEC, "D", "");
    }

    function test_P3DGatesMaturityAgainstApprovedDebt() public {
        P3DepositBacked ins = new P3DepositBacked(address(token), 7);
        uint256 id = createDepositPolicy(ins, 50_000 * DEC, 1);

        ins.setOracleMode(false);
        vm.prank(PATIENT);
        uint256 claimId = ins.submitClaim(id, 50_000 * DEC, "D", "");
        ins.approveClaim(claimId);
        assertEq(ins.approvedUnpaid(), 50_000 * DEC);

        vm.warp(block.timestamp + 2 days);
        vm.expectRevert(bytes("Reserve gate"));
        ins.processMaturityRefund(id);
        assertEq(ins.approvedUnpaid(), 50_000 * DEC);
    }

    function test_P3DGatesOracleApprovedClaim() public {
        P3DepositBacked ins = new P3DepositBacked(address(token), 7);
        uint256 id = createDepositPolicy(ins, REQUIRED_DEPOSIT, 365);
        address oracle = address(0xBEEF);
        ins.setOracleAddress(oracle);
        ins.setOracleMode(false);

        vm.prank(PATIENT);
        uint256 claimId = ins.submitClaim(id, 50_000 * DEC, "D", "");
        ins.setOracleMode(true);

        vm.prank(oracle);
        vm.expectRevert(bytes("Reserve gate"));
        ins.oracleVerifyAndProcess(claimId, true, bytes32(0), "E3", "VERIFIED");
    }
}
