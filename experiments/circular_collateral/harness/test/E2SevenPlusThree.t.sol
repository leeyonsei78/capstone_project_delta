// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";
import {E2SevenPlusThree} from "../src/E2SevenPlusThree.sol";

contract E2SevenPlusThreeTest is Test {
    function test_E2ArithmeticAndP2CollateralIsolation() public {
        E2SevenPlusThree b0 = new E2SevenPlusThree(0, false);
        assertTrue(b0.tryIssue());
        for (uint256 i = 0; i < 84; ++i) b0.directPremium();
        for (uint256 i = 0; i < 36; ++i) assertTrue(b0.financePremium());
        assertEq(b0.cashPremiums(), 84 * 1_003_420);
        assertEq(b0.financedPremiums(), 36 * 1_003_420);
        assertEq(b0.booksPremiums(), 120 * 1_003_420);
        assertGt(b0.maxLoan(), b0.cashOnlyMaxLoan());

        E2SevenPlusThree p2 = new E2SevenPlusThree(2, false);
        assertTrue(p2.tryIssue());
        for (uint256 i = 0; i < 84; ++i) p2.directPremium();
        for (uint256 i = 0; i < 36; ++i) assertTrue(p2.financePremium());
        assertEq(p2.maxLoan(), p2.cashOnlyMaxLoan());
    }

    function test_P3BlocksUnbackedIssuanceAndNormalLoanIsAllowed() public {
        E2SevenPlusThree p3 = new E2SevenPlusThree(7, false);
        assertFalse(p3.tryIssue());
        assertTrue(p3.issueRejected());

        // A pre-issued, cash-funded policy is the post-underwriting control.
        E2SevenPlusThree normal = new E2SevenPlusThree(7, true);
        for (uint256 i = 0; i < 84; ++i) normal.directPremium();
        assertTrue(normal.takeCashLoan(normal.FINANCED_TOTAL()));
        assertTrue(normal.repayCashLoan(normal.TERM_DAYS()));
        assertEq(normal.loanInterest(), 4_063_851);
        assertEq(normal.loanRepaid(), 40_186_971);
    }
}
