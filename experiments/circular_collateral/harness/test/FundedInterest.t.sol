// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";
import {MockUSDC} from "dental/MockUSDC.sol";
import {PatchedAltInvestmentFund} from "patched/PatchedAltInvestmentFund.sol";
import {PatchedReserveFund} from "patched/PatchedReserveFund.sol";

contract FundedInterestTest is Test {
    MockUSDC token;
    PatchedAltInvestmentFund alt;
    PatchedReserveFund reserve;
    uint256 constant DEPOSIT = 10_000e6;
    uint256 fid;

    function setUp() public {
        token = new MockUSDC();
        alt = new PatchedAltInvestmentFund(address(token));
        reserve = new PatchedReserveFund(address(token));
        token.mint(address(this), 10 * DEPOSIT);
        token.approve(address(alt), type(uint256).max);
        token.approve(address(reserve), type(uint256).max);
        fid = alt.addFund("Fixed", "RE", 900, 0, 0);
        alt.invest(fid, DEPOSIT);
    }

    function checkCompound(uint256 daysElapsed, uint256 expected) internal {
        alt.depositIncome(address(this), fid, 2 * DEPOSIT);
        vm.warp(block.timestamp + daysElapsed * 1 days);
        (uint256 projected,,) = alt.previewPosition(address(this), fid);
        assertEq(projected, expected); // independent decimal formula, floored to micro-USDC
        assertLe(alt.previewPositionTotals(fid), alt.fundAssets(fid));
        uint256 supply = token.totalSupply();
        uint256 gasBefore = gasleft();
        alt.invest(fid, 1e6);
        emit log_named_uint("additional investment gas", gasBefore - gasleft());
        alt.withdraw(fid, expected + 1e6);
        assertEq(token.totalSupply(), supply);
        assertEq(alt.previewPositionTotals(fid), 0);
        assertEq(alt.fixedAprAssets(), token.balanceOf(address(alt)));
    }

    function test_compound30() public { checkCompound(30, 10_074_237_689); }
    function test_compound365() public { checkCompound(365, 10_941_621_449); }
    function test_compound3650() public { checkCompound(3650, 24_593_302_562); }

    function test_principalRemainsAvailableWhenOtherFundOwnsIncome() public {
        uint256 other = alt.addFund("Other", "RE", 900, 0, 0);
        alt.depositIncome(address(this), other, DEPOSIT);
        vm.warp(block.timestamp + 365 days);
        assertGt(alt.previewPositionTotals(fid), alt.fundAssets(fid));
        vm.expectRevert(bytes("Interest not funded"));
        alt.withdraw(fid, DEPOSIT + 1);
        alt.withdraw(fid, DEPOSIT);
        assertEq(alt.fundAssets(other), DEPOSIT);
        alt.depositIncome(address(this), fid, 941_621_449);
        alt.withdraw(fid, 941_621_449);
        assertEq(token.balanceOf(address(alt)), DEPOSIT);
    }

    function test_reserveInterestSettledFromAssignedIncome() public {
        reserve.depositReserve(DEPOSIT);
        reserve.depositIncome(address(this), 1_000e6);
        vm.warp(block.timestamp + 365 days);
        (uint256 projected,) = reserve.previewBalance(address(this));
        assertEq(projected, 10_512_674_964);
        uint256 supply = token.totalSupply();
        reserve.withdrawReserve(projected);
        assertEq(token.totalSupply(), supply);
        assertEq(token.balanceOf(address(reserve)), 1_000e6 - (projected - DEPOSIT));
    }
}
