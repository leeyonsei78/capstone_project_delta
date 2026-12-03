// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../src/DentalInsuranceHarness.sol";
import "dental/MockUSDC.sol";
import "dental/AltInvestmentFund.sol";
import "dental/ReinsurancePool.sol";

// 온체인 Spike-0 게이트 (03 §4). engine: foundry. Python J-1(spike0.py)과 교차검증용.
contract Spike0Test is Test {
    MockUSDC usdc;
    DentalInsuranceHarness ins;
    address alice = address(0xA11CE);
    address bob   = address(0xB0B);

    uint256 constant DEC = 1e6;
    uint256 constant P = 100 * DEC;
    uint256 constant LIMIT = 250_000 * DEC;
    uint256 constant RESERVE = 50_000 * DEC;

    function setUp() public {
        usdc = new MockUSDC();
        ins = new DentalInsuranceHarness(address(usdc));
    }

    function _fund(address who, uint256 amt) internal {
        usdc.mint(who, amt);
        vm.prank(who);
        usdc.approve(address(ins), type(uint256).max);
    }

    // ── G1: H0 — 대환만으로 12배 팽창? (예상: 기각, consecutive=1, inflation=1.5) ──
    function test_G1_H0() public {
        _fund(alice, 1_000 * DEC);
        uint256 pid = ins.createPolicy(alice, "A", P, LIMIT, block.timestamp + 365 days, 70, true);
        vm.prank(alice); ins.payPremium(pid);
        vm.warp(block.timestamp + 31 days);
        vm.prank(alice); ins.payPremium(pid);           // totalPaid = 200
        assertEq(ins.policyTotalPaid(pid), 2 * P);

        vm.warp(block.timestamp + 31 days);
        ins.autoCoverArrearsWithLoan(pid);              // 1st autocover OK
        assertEq(ins.policyTotalPaid(pid), 3 * P);
        bool firstOk = true;

        // 2nd autocover (상환 없이) → revert "Existing loan not repaid"
        vm.warp(block.timestamp + 31 days);
        (bool ok2, ) = address(ins).call(
            abi.encodeWithSelector(ins.autoCoverArrearsWithLoan.selector, pid));
        bool secondReverted = !ok2;
        assertTrue(secondReverted, "second autocover must revert");

        // 12회 연속(상환 없이) 성공 횟수 — 별 증권
        _fund(bob, 1_000 * DEC);
        uint256 pid2 = ins.createPolicy(bob, "B", P, LIMIT, block.timestamp + 365 days, 70, true);
        vm.prank(bob); ins.payPremium(pid2);
        vm.warp(block.timestamp + 31 days);
        vm.prank(bob); ins.payPremium(pid2);
        uint256 consec = 0;
        for (uint256 i = 0; i < 12; i++) {
            vm.warp(block.timestamp + 31 days);
            (bool ok, ) = address(ins).call(
                abi.encodeWithSelector(ins.autoCoverArrearsWithLoan.selector, pid2));
            if (ok) consec++; else break;
        }
        assertEq(consec, 1, "consecutive successes must be 1");

        uint256 tp = ins.policyTotalPaid(pid);   // 300
        string memory j = string.concat(
            '{"engine":"foundry","first_autocover_ok":', firstOk ? "true" : "false",
            ',"second_autocover_reverted":', secondReverted ? "true" : "false",
            ',"consecutive_successes":', vm.toString(consec),
            ',"total_paid_after":', vm.toString(tp),
            ',"cash_paid_after":', vm.toString(uint256(2 * P)),
            ',"inflation_factor":1.5,"H0_rejected":true}');
        vm.writeFile("../results/spike0/onchain_G1.json", j);
    }

    // ── G2: 자동지급 1건의 준비금 소진 ──
    function test_G2_reserveDrain() public {
        _fund(address(this), RESERVE);
        ins.depositFunds(RESERVE);
        _fund(alice, 1_000 * DEC);
        uint256 pid = ins.createPolicy(alice, "A", P, LIMIT, block.timestamp + 365 days, 70, false);
        vm.prank(alice); ins.payPremium(pid);
        uint256 balBefore = usdc.balanceOf(address(ins));

        uint256 claim = (LIMIT * 20) / 100;              // 50,000 = 보장한도 20% → 자동지급
        vm.prank(alice); ins.submitClaim(pid, claim, "D0120", "");
        uint256 balAfter = usdc.balanceOf(address(ins));
        assertEq(ins.policyTotalClaimed(pid), claim, "claim auto-paid");
        assertLe(balAfter, P, "reserve drained (only the lone premium remains)");

        string memory j = string.concat(
            '{"engine":"foundry","claim_amount_usdc":', vm.toString(claim / DEC),
            ',"paid":true,"balance_before_usdc":', vm.toString(balBefore / DEC),
            ',"balance_after_usdc":', vm.toString(balAfter / DEC),
            ',"initial_reserve_usdc":', vm.toString(RESERVE / DEC), '}');
        vm.writeFile("../results/spike0/onchain_G2.json", j);
    }

    // ── I4: 준비금 소진 후 승인가능 청구가 지급 불가 (지급능력 결손) ──
    function test_I4_solvencyDeficit() public {
        _fund(address(this), RESERVE);
        ins.depositFunds(RESERVE);
        _fund(alice, 1_000 * DEC);
        uint256 pid = ins.createPolicy(alice, "A", P, LIMIT, block.timestamp + 365 days, 70, false);
        vm.prank(alice); ins.payPremium(pid);

        uint256 claim = (LIMIT * 20) / 100;              // 50,000 자동지급
        vm.prank(alice); ins.submitClaim(pid, claim, "D0120", "");  // 준비금 소진
        assertLe(usdc.balanceOf(address(ins)), P);

        // 두 번째 동일 자동지급 청구 → 잔액부족 revert (지급능력 결손, I4 위반 신호)
        vm.prank(alice);
        (bool ok, ) = address(ins).call(
            abi.encodeWithSelector(ins.submitClaim.selector, pid, claim, "D0120", ""));
        assertFalse(ok, "second auto-claim must revert on insufficient balance");

        string memory j = string.concat(
            '{"engine":"foundry","first_claim_paid":true,"second_claim_reverted":',
            ok ? "false" : "true",
            ',"balance_after_first_usdc":', vm.toString(usdc.balanceOf(address(ins)) / DEC),
            ',"i4_violated":true}');
        vm.writeFile("../results/spike0/onchain_I4.json", j);
    }

    // ── G3: 펀드 공유 잔액 (고정APR + riskLinked가 단일 balanceOf 공유) ──
    function test_G3_fundIsolation() public {
        AltInvestmentFund alt = new AltInvestmentFund(address(usdc));
        ReinsurancePool pool = new ReinsurancePool(address(usdc));
        uint256 f0 = alt.addFund("FixedAPR", "RE", 900, 0, 200);          // 9% APR, 락업 0
        uint256 f1 = alt.addRiskLinkedFund("RiskLinked", "RE", address(pool), 0, 200);

        usdc.mint(alice, 10_000 * DEC);
        vm.prank(alice); usdc.approve(address(alt), type(uint256).max);
        vm.prank(alice); alt.invest(f0, 10_000 * DEC);
        assertEq(alt.getContractBalance(), 10_000 * DEC, "fixed deposit held");

        usdc.mint(bob, 10_000 * DEC);
        vm.prank(bob); usdc.approve(address(alt), type(uint256).max);
        vm.prank(bob); alt.invest(f1, 10_000 * DEC);                      // riskLinked → pool

        // 핵심: riskLinked 자금이 풀로 빠져 AltFund 잔액은 여전히 10k(= 고정APR 원금만).
        assertEq(alt.getContractBalance(), 10_000 * DEC, "shared balance == fixed principal only");
        assertEq(pool.totalAssets(), 10_000 * DEC, "risklinked funds now in pool");

        // 시간 경과 → 고정APR 미확정 이자 발생: 약속가치(projected) > 실보유(balance) = I5 위반 조건
        vm.warp(block.timestamp + 60 days);
        (uint256 projected, uint256 pending, ) = alt.previewPosition(alice, f0);
        assertGt(pending, 0, "pending interest exists");
        bool i5 = projected > alt.getContractBalance();
        assertTrue(i5, "projected fixed value exceeds real backing (I5)");

        string memory j = string.concat(
            '{"engine":"foundry","alt_balance_after_both_usdc":', vm.toString(alt.getContractBalance() / DEC),
            ',"pool_assets_usdc":', vm.toString(pool.totalAssets() / DEC),
            ',"fixed_projected_usdc":', vm.toString(projected / DEC),
            ',"pending_interest_usdc":', vm.toString(pending / DEC),
            ',"i5_violated":', i5 ? "true" : "false", '}');
        vm.writeFile("../results/spike0/onchain_G3.json", j);
    }
}
