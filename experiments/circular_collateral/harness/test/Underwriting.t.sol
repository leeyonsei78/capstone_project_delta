// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";
import {MockUSDC} from "dental/MockUSDC.sol";
import {DentalInsurance} from "dental/DentalInsurance.sol";
import {P_atomic} from "patched/P_atomic.sol";

contract UnderwritingTest is Test {
    function measure(string memory key, uint8 mask) internal returns (string memory counts) {
        MockUSDC token = new MockUSDC();
        address instance = mask == 0
            ? deployCode("DentalInsurance.sol:DentalInsurance", abi.encode(address(token)))
            : deployCode("P_atomic.sol:P_atomic", abi.encode(address(token), mask));
        DentalInsurance ins = DentalInsurance(instance);
        token.mint(address(this), 50_000e6);
        token.approve(instance, 50_000e6);
        ins.depositFunds(50_000e6);
        ins.setReinsurancePool(address(0xCED));
        ins.setCedingBps(500);

        uint256 rejected;
        for (uint256 i; i < 50; ++i) {
            vm.prank(address(uint160(0x1000 + i)));
            uint256 id = ins.submitApplication("A", 30, 100e6, 250_000e6, 360 * (1 + i % 3), 70, 2, i < 15);
            DentalInsurance.Application memory app = ins.getApplication(id);
            if (mask == 0) {
                assertEq(uint256(app.status), uint256(DentalInsurance.ApplicationStatus.Approved));
            } else {
                assertEq(uint256(app.status), uint256(DentalInsurance.ApplicationStatus.Rejected));
                assertEq(app.rejectReason, "Cash premium underwriting limit");
                assertEq(app.policyId, 0);
                ++rejected;
            }
        }
        uint256 applications = ins.getAllApplicationIds().length;
        uint256 issued = ins.totalPoliciesCreated();
        assertEq(applications, 50);
        assertEq(rejected + issued, applications);
        assertEq(token.balanceOf(instance), 50_000e6);
        assertEq(ins.totalPremiumsCollected(), 0);
        if (mask != 0) {
            vm.expectRevert(bytes("Cash premium underwriting limit"));
            ins.createPolicy(address(this), "A", 100e6, 250_000e6, block.timestamp + 360 days, 70, true);
            assertEq(ins.totalPoliciesCreated(), 0);
            vm.serializeString(key, "post_issue_payment_cost", unicode"비교 불가");
        }
        vm.serializeUint(key, "applications", applications);
        vm.serializeUint(key, "rejected", rejected);
        return vm.serializeUint(key, "issued", issued);
    }

    function test_preregisteredUnderwriting() public {
        string memory b0 = measure("baseline", 0);
        string memory p3 = measure("p3", 4);
        string memory all = measure("all", 15);
        vm.writeJson(string.concat('{"engine":"foundry","B0":', b0, ',"P3":', p3, ',"P_all":', all, '}'),
                     "../results/underwriting_foundry.json");
    }
}
