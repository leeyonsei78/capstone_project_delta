// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../src/DentalInsuranceHarness.sol";
import "dental/MockUSDC.sol";
import "dental/AltInvestmentFund.sol";

// 가스 측정 (03 §8.2, M7). engine: foundry. gasleft() 델타.
contract GasTest is Test {
    MockUSDC usdc;
    DentalInsuranceHarness ins;
    AltInvestmentFund alt;
    address alice = address(0xA11CE);
    uint256 constant DEC = 1e6;
    uint256 constant P = 100 * DEC;
    uint256 constant LIMIT = 250_000 * DEC;

    function setUp() public {
        usdc = new MockUSDC();
        ins = new DentalInsuranceHarness(address(usdc));
        alt = new AltInvestmentFund(address(usdc));
        usdc.mint(address(this), 1_000_000 * DEC);
        usdc.approve(address(ins), type(uint256).max);
        usdc.approve(address(alt), type(uint256).max);
        ins.depositFunds(200_000 * DEC);
        usdc.mint(alice, 1_000_000 * DEC);
        vm.prank(alice); usdc.approve(address(ins), type(uint256).max);
    }

    function _compoundGas(uint256 daysElapsed) internal returns (uint256) {
        uint256 fid = alt.addFund("F", "RE", 900, 0, 0);
        alt.invest(fid, 10_000 * DEC);                 // 최초 포지션
        vm.warp(block.timestamp + daysElapsed * 1 days);
        uint256 g = gasleft();
        alt.invest(fid, 1 * DEC);                      // _accrue → _compound(daysElapsed) 트리거
        return g - gasleft();
    }

    function test_gas_report() public {
        // autoCover
        uint256 pid = ins.createPolicy(alice, "A", P, LIMIT, block.timestamp + 365 days, 70, true);
        vm.prank(alice); ins.payPremium(pid);
        vm.warp(block.timestamp + 31 days);
        vm.prank(alice); ins.payPremium(pid);
        vm.warp(block.timestamp + 31 days);
        uint256 g = gasleft();
        ins.autoCoverArrearsWithLoan(pid);
        uint256 gasAuto = g - gasleft();

        // submitClaim (auto)
        uint256 pid2 = ins.createPolicy(alice, "B", P, LIMIT, block.timestamp + 365 days, 70, false);
        vm.prank(alice); ins.payPremium(pid2);
        uint256 claim = (LIMIT * 20) / 100;
        g = gasleft();
        vm.prank(alice); ins.submitClaim(pid2, claim, "D", "");
        uint256 gasClaim = g - gasleft();

        // requestPolicyLoan + repay
        uint256 pid3 = ins.createPolicy(alice, "C", P, LIMIT, block.timestamp + 365 days, 70, false);
        vm.prank(alice); ins.payPremium(pid3);
        uint256 maxl = ins.getMaxLoanAmount(pid3);
        g = gasleft();
        vm.prank(alice); ins.requestPolicyLoan(pid3, maxl);
        uint256 gasLoan = g - gasleft();
        g = gasleft();
        vm.prank(alice); ins.repayPolicyLoan(pid3);
        uint256 gasRepay = g - gasleft();

        // adminPayMaturityRefund
        uint256 pid4 = ins.createPolicy(alice, "D", P, LIMIT, block.timestamp + 365 days, 70, false);
        vm.prank(alice); ins.payPremium(pid4);
        g = gasleft();
        ins.adminPayMaturityRefund(pid4);
        uint256 gasRefund = g - gasleft();

        // _compound d=30/365/3650 (O(days) 루프 — D9)
        uint256 c30 = _compoundGas(30);
        uint256 c365 = _compoundGas(365);
        uint256 c3650 = _compoundGas(3650);

        string memory j = string.concat(
            '{"engine":"foundry","unit":"gas",',
            '"autoCover":', vm.toString(gasAuto),
            ',"submitClaim_auto":', vm.toString(gasClaim),
            ',"requestPolicyLoan":', vm.toString(gasLoan),
            ',"repayPolicyLoan":', vm.toString(gasRepay),
            ',"adminPayMaturityRefund":', vm.toString(gasRefund),
            ',"compound_30d":', vm.toString(c30),
            ',"compound_365d":', vm.toString(c365),
            ',"compound_3650d":', vm.toString(c3650),
            ',"note":"_compound is O(daysElapsed) day-loop (D9); gas grows ~linearly with elapsed days."}');
        vm.writeFile("../results/gas/gas_report.json", j);
        emit log_string(j);
    }
}
