// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";
import {DentalInsurance} from "dental/DentalInsurance.sol";
import {AltInvestmentFund} from "dental/AltInvestmentFund.sol";
import {MockUSDC} from "dental/MockUSDC.sol";
import {PatchedAltInvestmentFund} from "patched/PatchedAltInvestmentFund.sol";
import {P_atomic} from "patched/P_atomic.sol";

contract RepairGasTest is Test {
    MockUSDC token;
    uint256 constant P = 100e6;
    uint256 constant LIMIT = 250_000e6;

    function setUp() public {
        token = new MockUSDC();
        token.mint(address(this), 1_000_000e6);
    }

    function insuranceGas(string memory version, bool baseline, uint8 mask) internal returns (string memory) {
        address instance = baseline
            ? deployCode("DentalInsurance.sol:DentalInsurance", abi.encode(address(token)))
            : deployCode("P_atomic.sol:P_atomic", abi.encode(address(token), mask));
        DentalInsurance ins = DentalInsurance(instance);
        token.approve(instance, type(uint256).max);
        ins.depositFunds(50_000e6);
        ins.setReinsurancePool(address(0xCED));
        ins.setCedingBps(500);
        uint256 id = ins.createPolicy(address(this), "A", P, LIMIT, block.timestamp + 365 days, 70, true);
        ins.payPremium(id);
        ins.payPremium(id);
        vm.warp(ins.getPolicy(id).nextDueTime);
        uint256 start = gasleft();
        ins.autoCoverArrearsWithLoan(id);
        vm.serializeUint(version, "autoCover", start - gasleft());
        ins.repayPolicyLoan(id);
        start = gasleft();
        ins.submitClaim(id, 10e6, "D", "");
        vm.serializeUint(version, "submitClaim_auto", start - gasleft());
        start = gasleft();
        ins.adminPayMaturityRefund(id);
        return vm.serializeUint(version, "adminPayMaturityRefund", start - gasleft());
    }

    function fundGas(bool repaired, uint256 elapsed) internal returns (uint256 used) {
        address instance = repaired
            ? deployCode("PatchedAltInvestmentFund.sol:PatchedAltInvestmentFund", abi.encode(address(token)))
            : deployCode("AltInvestmentFund.sol:AltInvestmentFund", abi.encode(address(token)));
        AltInvestmentFund fund = AltInvestmentFund(instance);
        token.approve(instance, type(uint256).max);
        uint256 fid = fund.addFund("F", "RE", 900, 0, 0);
        fund.invest(fid, 10_000e6);
        if (repaired) PatchedAltInvestmentFund(instance).depositIncome(address(this), fid, 20_000e6);
        vm.warp(block.timestamp + elapsed * 1 days);
        uint256 start = gasleft();
        fund.invest(fid, 1e6);
        used = start - gasleft();
    }

    function test_repairGas() public {
        uint256 snapshot = vm.snapshotState();
        string memory b0 = insuranceGas("b0", true, 0);
        vm.revertToState(snapshot);
        string memory p1 = insuranceGas("p1", false, 1);
        vm.revertToState(snapshot);
        string memory p2 = insuranceGas("p2", false, 2);
        vm.revertToState(snapshot);
        string memory both = insuranceGas("both", false, 3);
        uint256[3] memory daysList = [uint256(30), 365, 3650];
        string memory baseFund;
        string memory fixedFund;
        for (uint256 i; i < daysList.length; ++i) {
            vm.revertToState(snapshot);
            baseFund = vm.serializeUint("baseFund", vm.toString(daysList[i]), fundGas(false, daysList[i]));
            vm.revertToState(snapshot);
            fixedFund = vm.serializeUint("fixedFund", vm.toString(daysList[i]), fundGas(true, daysList[i]));
        }
        vm.writeJson(string.concat('{"engine":"foundry","unit":"gas","n_per_path":1,',
            '"insurance":{"B0":', b0, ',"P1":', p1, ',"P2":', p2, ',"P1_P2":', both, '},',
            '"additional_investment_by_elapsed_days":{"B0":', baseFund, ',"P4":', fixedFund, '}}'),
            "../results/gas/repair_gas.json");
    }
}
