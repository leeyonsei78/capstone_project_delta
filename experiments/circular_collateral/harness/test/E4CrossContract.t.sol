// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";
import {MockUSDC} from "dental/MockUSDC.sol";
import {ParametricInsurance} from "dental/ParametricInsurance.sol";
import {ReinsurancePool} from "dental/ReinsurancePool.sol";

uint256 constant E4_DEC = 1e6;
uint256 constant E4_INITIAL_RESERVE = 50_000 * E4_DEC;
uint256 constant E4_PREMIUM = 100 * E4_DEC;
uint256 constant E4_PAYOUT = 10_000 * E4_DEC;
uint256 constant E4_THRESHOLD = 100;

contract ParametricE4Handler is Test {
    MockUSDC public token;
    ParametricInsurance public insurance;
    address[] public actors;
    uint256[] public coverageIds;

    uint256 public constant INITIAL_RESERVE = E4_INITIAL_RESERVE;
    uint256 public constant PREMIUM = E4_PREMIUM;
    uint256 public constant PAYOUT = E4_PAYOUT;
    uint256 public constant THRESHOLD = E4_THRESHOLD;

    uint256 public ownerDeposits;
    uint256 public premiums;
    uint256 public payouts;
    uint256 public triggered;
    uint256 public expired;
    uint256 public minSuccessfulTriggerBalance = type(uint256).max;

    constructor() {
        token = new MockUSDC();
        insurance = new ParametricInsurance(address(token));

        token.mint(address(this), INITIAL_RESERVE);
        token.approve(address(insurance), type(uint256).max);
        insurance.depositFunds(INITIAL_RESERVE);
        insurance.addProduct("E4", "metric", THRESHOLD, PAYOUT, PREMIUM, 30 days);
        insurance.setOracleAddress(address(this));

        for (uint256 i; i < 3; ++i) {
            address actor = address(uint160(0xE400 + i));
            actors.push(actor);
            token.mint(actor, 1_000_000 * E4_DEC);
            vm.prank(actor);
            token.approve(address(insurance), type(uint256).max);
        }
    }

    function purchase(uint256 actorSeed) external {
        address actor = actors[actorSeed % actors.length];
        vm.prank(actor);
        try insurance.purchaseCoverage(0) returns (uint256 coverageId) {
            coverageIds.push(coverageId);
            premiums += PREMIUM;
        } catch {}
    }

    function resolve(uint256 coverageSeed, uint256 observedSeed) external {
        if (coverageIds.length == 0) return;
        uint256 coverageId = coverageIds[coverageSeed % coverageIds.length];
        ParametricInsurance.Coverage memory coverage = insurance.getCoverage(coverageId);
        uint256 observedValue = bound(observedSeed, 0, 200);

        bool active = coverage.status == ParametricInsurance.CoverageStatus.Active;
        bool expiredNow = active && block.timestamp > coverage.expiryTime;
        bool trigger = active && !expiredNow && observedValue >= THRESHOLD;
        uint256 balanceBefore = token.balanceOf(address(insurance));

        try insurance.resolveCoverage(coverageId, observedValue) {
            if (trigger) {
                payouts += PAYOUT;
                triggered++;
                if (balanceBefore < minSuccessfulTriggerBalance) {
                    minSuccessfulTriggerBalance = balanceBefore;
                }
            } else if (expiredNow) {
                expired++;
            }
        } catch {}
    }

    function advance(uint256 daysSeed) external {
        vm.warp(block.timestamp + bound(daysSeed, 1, 60) * 1 days);
    }

    function ownerDeposit(uint256 amountSeed) external {
        uint256 amount = bound(amountSeed, 1, 10_000) * E4_DEC;
        token.mint(address(this), amount);
        insurance.depositFunds(amount);
        ownerDeposits += amount;
    }

    function expectedBalance() external view returns (uint256) {
        return INITIAL_RESERVE + ownerDeposits + premiums - payouts;
    }

    function currentBalance() external view returns (uint256) {
        return token.balanceOf(address(insurance));
    }

    function triggeredOnchain() external view returns (uint256 count) {
        for (uint256 i; i < coverageIds.length; ++i) {
            ParametricInsurance.Coverage memory coverage =
                insurance.getCoverage(coverageIds[i]);
            if (coverage.status == ParametricInsurance.CoverageStatus.Triggered) {
                count++;
            }
        }
    }

    function expiredOnchain() external view returns (uint256 count) {
        for (uint256 i; i < coverageIds.length; ++i) {
            ParametricInsurance.Coverage memory coverage =
                insurance.getCoverage(coverageIds[i]);
            if (coverage.status == ParametricInsurance.CoverageStatus.Expired) {
                count++;
            }
        }
    }

    function coverageCount() external view returns (uint256) {
        return coverageIds.length;
    }
}

contract ReinsuranceE4Handler is Test {
    MockUSDC public token;
    ReinsurancePool public pool;
    address[] public actors;

    uint256 public deposited;
    uint256 public withdrawn;
    uint256 public drawn;

    constructor() {
        token = new MockUSDC();
        pool = new ReinsurancePool(address(token));
        for (uint256 i; i < 3; ++i) {
            address actor = address(uint160(0xE500 + i));
            actors.push(actor);
            token.mint(actor, 1_000_000 * E4_DEC);
            vm.prank(actor);
            token.approve(address(pool), type(uint256).max);
        }
    }

    function deposit(uint256 actorSeed, uint256 amountSeed) external {
        address actor = actors[actorSeed % actors.length];
        uint256 amount = bound(amountSeed, 1, 10_000) * E4_DEC;
        vm.prank(actor);
        try pool.deposit(amount) {
            deposited += amount;
        } catch {}
    }

    function withdraw(uint256 actorSeed, uint256 shareSeed) external {
        address actor = actors[actorSeed % actors.length];
        uint256 shares = pool.shares(actor);
        if (shares == 0 || pool.totalShares() == 0) return;

        uint256 shareAmount = bound(shareSeed, 1, shares);
        uint256 assetsBefore = pool.totalAssets();
        uint256 sharesBefore = pool.totalShares();
        uint256 expectedAmount = (shareAmount * assetsBefore) / sharesBefore;

        vm.prank(actor);
        try pool.withdraw(shareAmount) {
            withdrawn += expectedAmount;
        } catch {}
    }

    function draw(uint256 amountSeed) external {
        uint256 assets = pool.totalAssets();
        if (assets == 0) return;
        uint256 amount = bound(amountSeed, 1, assets);
        try pool.drawForClaim(amount) {
            drawn += amount;
        } catch {}
    }

    function expectedAssets() external view returns (uint256) {
        return deposited - withdrawn - drawn;
    }

    function currentAssets() external view returns (uint256) {
        return pool.totalAssets();
    }

    function summedShares() external view returns (uint256 total) {
        for (uint256 i; i < actors.length; ++i) {
            total += pool.shares(actors[i]);
        }
    }

    function actorCount() external view returns (uint256) {
        return actors.length;
    }
}

contract E4ParametricInvariantTest is Test {
    ParametricE4Handler internal handler;

    function setUp() public {
        handler = new ParametricE4Handler();
        targetContract(address(handler));
    }

    function invariant_PI1_cashConservation() public view {
        assertEq(
            handler.currentBalance(),
            handler.expectedBalance(),
            "PI-1: parametric cash conservation"
        );
    }

    function invariant_PI2_payoutConservation() public view {
        ParametricInsurance insurance = handler.insurance();
        assertEq(
            insurance.totalPayoutsPaid(),
            handler.payouts(),
            "PI-2: payout ghost mismatch"
        );
        assertEq(
            insurance.totalPayoutsPaid(),
            handler.triggered() * handler.PAYOUT(),
            "PI-2: fixed payout conservation"
        );
    }

    function invariant_PI3_stateAndSolvency() public view {
        assertEq(
            handler.triggeredOnchain(),
            handler.triggered(),
            "PI-3: triggered state count"
        );
        assertEq(
            handler.expiredOnchain(),
            handler.expired(),
            "PI-3: expired state count"
        );
        if (handler.triggered() > 0) {
            assertGe(
                handler.minSuccessfulTriggerBalance(),
                handler.PAYOUT(),
                "PI-4: successful payout lacked pre-balance"
            );
        }
    }
}

contract E4ReinsuranceInvariantTest is Test {
    ReinsuranceE4Handler internal handler;

    function setUp() public {
        handler = new ReinsuranceE4Handler();
        targetContract(address(handler));
    }

    function invariant_RP1_assetConservation() public view {
        assertEq(
            handler.currentAssets(),
            handler.expectedAssets(),
            "RP-1: pool asset conservation"
        );
        ReinsurancePool pool = handler.pool();
        assertEq(pool.totalDeposited(), handler.deposited(), "RP-1: deposits");
        assertEq(pool.totalWithdrawn(), handler.withdrawn(), "RP-1: withdrawals");
        assertEq(pool.totalDrawnForClaims(), handler.drawn(), "RP-1: claim draws");
    }

    function invariant_RP2_shareConservation() public view {
        ReinsurancePool pool = handler.pool();
        assertEq(
            pool.totalShares(),
            handler.summedShares(),
            "RP-2: total shares"
        );
    }

    function invariant_RP3_assetsNeverNegative() public view {
        ReinsurancePool pool = handler.pool();
        if (pool.totalShares() > 0) {
            assertEq(
                pool.totalAssets(),
                handler.currentAssets(),
                "RP-3: asset view mismatch"
            );
        }
        assertLe(handler.withdrawn() + handler.drawn(), handler.deposited());
    }
}

contract E4DeterministicBoundaryTest is Test {
    function test_E4DeterministicBoundariesAndGas() public {
        MockUSDC parametricToken = new MockUSDC();
        ParametricInsurance parametric = new ParametricInsurance(address(parametricToken));
        parametricToken.mint(address(this), 20_000 * E4_DEC);
        parametricToken.approve(address(parametric), type(uint256).max);
        parametric.depositFunds(10_000 * E4_DEC);
        parametric.addProduct("E4", "metric", E4_THRESHOLD, E4_PAYOUT, E4_PREMIUM, 1 days);
        parametric.setOracleAddress(address(this));

        uint256 start = gasleft();
        uint256 triggeredId = parametric.purchaseCoverage(0);
        uint256 purchaseGas = start - gasleft();
        start = gasleft();
        parametric.resolveCoverage(triggeredId, E4_THRESHOLD);
        uint256 triggerGas = start - gasleft();
        ParametricInsurance.Coverage memory triggered = parametric.getCoverage(triggeredId);
        assertEq(
            uint256(triggered.status),
            uint256(ParametricInsurance.CoverageStatus.Triggered)
        );

        uint256 activeId = parametric.purchaseCoverage(0);
        parametric.resolveCoverage(activeId, E4_THRESHOLD - 1);
        ParametricInsurance.Coverage memory stillActive = parametric.getCoverage(activeId);
        assertEq(
            uint256(stillActive.status),
            uint256(ParametricInsurance.CoverageStatus.Active)
        );
        vm.warp(block.timestamp + 2 days);
        parametric.resolveCoverage(activeId, E4_THRESHOLD);
        ParametricInsurance.Coverage memory expired = parametric.getCoverage(activeId);
        assertEq(
            uint256(expired.status),
            uint256(ParametricInsurance.CoverageStatus.Expired)
        );

        MockUSDC insufficientToken = new MockUSDC();
        ParametricInsurance insufficient = new ParametricInsurance(address(insufficientToken));
        insufficientToken.mint(address(this), E4_PREMIUM);
        insufficientToken.approve(address(insufficient), type(uint256).max);
        insufficient.addProduct("E4", "metric", E4_THRESHOLD, E4_PAYOUT, E4_PREMIUM, 1 days);
        insufficient.setOracleAddress(address(this));
        uint256 insufficientId = insufficient.purchaseCoverage(0);
        vm.expectRevert(bytes("Insufficient contract balance"));
        insufficient.resolveCoverage(insufficientId, E4_THRESHOLD);
        ParametricInsurance.Coverage memory unchanged =
            insufficient.getCoverage(insufficientId);
        assertEq(
            uint256(unchanged.status),
            uint256(ParametricInsurance.CoverageStatus.Active)
        );

        MockUSDC poolToken = new MockUSDC();
        ReinsurancePool pool = new ReinsurancePool(address(poolToken));
        address investor1 = address(0xE501);
        address investor2 = address(0xE502);
        poolToken.mint(investor1, 1_000 * E4_DEC);
        poolToken.mint(investor2, 1_000 * E4_DEC);
        vm.prank(investor1);
        poolToken.approve(address(pool), type(uint256).max);
        vm.prank(investor2);
        poolToken.approve(address(pool), type(uint256).max);

        vm.prank(investor1);
        pool.deposit(1_000 * E4_DEC);
        vm.prank(investor1);
        pool.withdraw(400 * E4_DEC);
        vm.prank(investor2);
        pool.deposit(1_000 * E4_DEC);
        (, uint256 shareValueBeforeDraw) = pool.previewShareValue(investor1);
        pool.drawForClaim(800 * E4_DEC);
        (, uint256 shareValueAfterDraw) = pool.previewShareValue(investor1);
        assertLt(shareValueAfterDraw, shareValueBeforeDraw);
        uint256 investor1Shares = pool.shares(investor1);
        vm.prank(investor1);
        vm.expectRevert(bytes("Invalid share amount"));
        pool.withdraw(investor1Shares + 1);
        vm.prank(investor1);
        pool.withdraw(investor1Shares);
        uint256 investor2Shares = pool.shares(investor2);
        vm.prank(investor2);
        pool.withdraw(investor2Shares);
        assertEq(pool.totalAssets(), 0);
        assertEq(pool.totalShares(), 0);

        vm.prank(investor1);
        vm.expectRevert(bytes("Invalid share amount"));
        pool.withdraw(1);

        MockUSDC fullDrawToken = new MockUSDC();
        ReinsurancePool fullDrawPool = new ReinsurancePool(address(fullDrawToken));
        fullDrawToken.mint(investor1, 1_000 * E4_DEC);
        vm.prank(investor1);
        fullDrawToken.approve(address(fullDrawPool), type(uint256).max);
        vm.prank(investor1);
        fullDrawPool.deposit(1_000 * E4_DEC);
        uint256 fullDrawShares = fullDrawPool.shares(investor1);
        fullDrawPool.drawForClaim(fullDrawPool.totalAssets());
        vm.prank(investor1);
        vm.expectRevert(bytes("Insufficient pool liquidity"));
        fullDrawPool.withdraw(fullDrawShares);
        assertEq(fullDrawPool.totalShares(), fullDrawShares);

        bytes memory parametricRuntime = address(parametric).code;
        bytes memory poolRuntime = address(pool).code;
        vm.writeJson(
            string.concat(
                '{"engine":"foundry","scenario":"E4 cross-contract generalization",',
                '"gas":{"ParametricInsurance.purchaseCoverage":',
                vm.toString(purchaseGas),
                ',"ParametricInsurance.resolveCoverage":',
                vm.toString(triggerGas), '},',
                '"runtime_bytecode_bytes":{"ParametricInsurance":',
                vm.toString(parametricRuntime.length),
                ',"ReinsurancePool":',
                vm.toString(poolRuntime.length), '},',
                '"runtime_bytecode_keccak256":{"ParametricInsurance":"',
                vm.toString(keccak256(parametricRuntime)),
                '","ReinsurancePool":"',
                vm.toString(keccak256(poolRuntime)), '"},',
                '"assertions":{"parametric_trigger_exact":true,',
                '"parametric_below_trigger_stays_active":true,',
                '"parametric_expiry_no_payout":true,',
                '"parametric_insufficient_balance_atomic":true,',
                '"reinsurance_share_and_asset_boundaries":true}}'
            ),
            "../results/e4_cross_contract/deterministic.json"
        );
    }
}
