// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";
import {MockUSDC} from "dental/MockUSDC.sol";
import {P_atomic} from "patched/P_atomic.sol";
import {P3DepositBacked} from "patched/P3DepositBacked.sol";

contract E3GasTest is Test {
    uint256 internal constant DEC = 1e6;
    uint256 internal constant PREMIUM = 100 * DEC;
    uint256 internal constant COVERAGE = 250_000 * DEC;
    uint256 internal constant REQUIRED_DEPOSIT = 2_500 * DEC;

    MockUSDC internal token;

    function setUp() public {
        token = new MockUSDC();
        token.mint(address(this), 200_000 * DEC);
        token.approve(address(token), type(uint256).max);
    }

    function deployP3() internal returns (P3DepositBacked ins) {
        ins = new P3DepositBacked(address(token), 7);
        token.approve(address(ins), type(uint256).max);
    }

    function createDeposit(
        P3DepositBacked ins,
        uint256 deposit,
        uint256 maturityDays
    ) internal returns (uint256 id) {
        id = ins.createPolicyWithDeposit(
            address(this),
            "E3",
            PREMIUM,
            COVERAGE,
            block.timestamp + maturityDays * 1 days,
            70,
            true,
            deposit
        );
    }

    function test_e3_gas_and_bytecode() public {
        P_atomic strict = new P_atomic(address(token), 7);
        uint256 start = gasleft();
        vm.expectRevert(bytes("Cash premium underwriting limit"));
        strict.createPolicy(
            address(this),
            "A0",
            PREMIUM,
            COVERAGE,
            block.timestamp + 365 days,
            70,
            true
        );
        uint256 strictRejectGas = start - gasleft();

        P3DepositBacked admission = deployP3();
        start = gasleft();
        uint256 admissionId = createDeposit(admission, REQUIRED_DEPOSIT, 365);
        uint256 admissionGas = start - gasleft();

        start = gasleft();
        admission.requestPolicyLoan(admissionId, 1_000 * DEC);
        uint256 loanGas = start - gasleft();

        P3DepositBacked autoGate = deployP3();
        uint256 autoId = createDeposit(autoGate, REQUIRED_DEPOSIT, 365);
        start = gasleft();
        vm.expectRevert(bytes("Reserve gate"));
        autoGate.submitClaim(autoId, 50_000 * DEC, "D", "");
        uint256 autoGateGas = start - gasleft();

        P3DepositBacked maturityGate = deployP3();
        uint256 maturityId = createDeposit(maturityGate, 50_000 * DEC, 1);
        maturityGate.setOracleMode(false);
        uint256 claimId = maturityGate.submitClaim(maturityId, 50_000 * DEC, "D", "");
        maturityGate.approveClaim(claimId);
        vm.warp(block.timestamp + 2 days);
        start = gasleft();
        vm.expectRevert(bytes("Reserve gate"));
        maturityGate.processMaturityRefund(maturityId);
        uint256 maturityGateGas = start - gasleft();

        bytes memory strictRuntime = address(strict).code;
        bytes memory admissionRuntime = address(admission).code;
        vm.writeJson(
            string.concat(
                '{"engine":"foundry","unit":"gas","scenario":"E3 P3 liveness boundary",',
                '"gas":{"A0_strict_rejection":', vm.toString(strictRejectGas),
                ',"A1_create_with_deposit":', vm.toString(admissionGas),
                ',"A1_normal_cash_loan":', vm.toString(loanGas),
                ',"A1_auto_claim_gate_revert":', vm.toString(autoGateGas),
                ',"A1_maturity_gate_revert":', vm.toString(maturityGateGas), '},',
                '"runtime_bytecode_bytes":{"P_atomic":',
                vm.toString(strictRuntime.length),
                ',"P3DepositBacked":',
                vm.toString(admissionRuntime.length), '},',
                '"runtime_bytecode_keccak256":{"P_atomic":"',
                vm.toString(keccak256(strictRuntime)),
                '","P3DepositBacked":"',
                vm.toString(keccak256(admissionRuntime)), '"}}'
            ),
            "../results/e3_p3_liveness/gas_and_bytecode.json"
        );
    }
}
