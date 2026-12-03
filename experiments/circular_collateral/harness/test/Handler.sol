// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../src/DentalInsuranceHarness.sol";
import "dental/MockUSDC.sol";

// Handler — 외부 공개 함수만 호출(실제 공격면), 행위자 구분(vm.prank), ghost 누적.
// ceding=0(기본)으로 둔다(재보험 범위 외, 01 §1.5) → I1에 X항 불필요.
contract Handler is Test {
    DentalInsuranceHarness public ins;
    MockUSDC public usdc;

    address[] public actors;
    uint256[] public policyIds;
    mapping(uint256 => address) public ownerOf;
    mapping(uint256 => uint256) public financedOf;   // ghost: 대환 계상 누적(증권별)

    // I1 ghosts
    uint256 public gDeposits;
    uint256 public gCashPremiums;
    uint256 public gLoanRepaid;
    uint256 public gClaimsPaid;
    uint256 public gRefundsPaid;
    uint256 public gLoansOut;
    uint256 public gFinanced;        // 총 대환 계상

    // I4 용 부채 추적
    uint256 public approvedUnpaid;   // 승인됐으나 미지급(잔액부족)
    uint256 public maturedUnpaid;

    // 호출 집계
    mapping(bytes32 => uint256) public calls;

    uint256 constant DEC = 1e6;

    constructor() {
        usdc = new MockUSDC();                 // handler = owner (mint 가능)
        ins = new DentalInsuranceHarness(address(usdc));  // handler = owner (onlyOwner 호출 가능)
        for (uint256 i = 0; i < 3; i++) {
            address a = address(uint160(0x1000 + i));
            actors.push(a);
            usdc.mint(a, 100_000_000 * DEC);
            vm.prank(a);
            usdc.approve(address(ins), type(uint256).max);
        }
        // 초기 준비금
        usdc.mint(address(this), 50_000 * DEC);
        usdc.approve(address(ins), type(uint256).max);
        ins.depositFunds(50_000 * DEC);
        gDeposits += 50_000 * DEC;
    }

    function _actor(uint256 s) internal view returns (address) {
        return actors[s % actors.length];
    }

    // ── 행동 ─────────────────────────────────────────────────────
    function createPolicy(uint256 actorSeed, uint256 premSeed, bool flexible) external {
        calls["createPolicy"]++;
        address a = _actor(actorSeed);
        uint256 prem = bound(premSeed, 1, 500) * DEC;            // 1~500 USDC
        uint256 limit = 250_000 * DEC;
        try ins.createPolicy(a, "P", prem, limit, block.timestamp + 365 days, 70, flexible)
            returns (uint256 pid) {
            policyIds.push(pid); ownerOf[pid] = a;
        } catch {}
    }

    function payPremium(uint256 polSeed) external {
        calls["payPremium"]++;
        if (policyIds.length == 0) return;
        uint256 pid = policyIds[polSeed % policyIds.length];
        address a = ownerOf[pid];
        uint256 prem = ins.policyMonthlyPremium(pid);
        vm.prank(a);
        try ins.payPremium(pid) { gCashPremiums += prem; } catch {}
    }

    function autoCover(uint256 polSeed) external {
        calls["autoCover"]++;
        if (policyIds.length == 0) return;
        uint256 pid = policyIds[polSeed % policyIds.length];
        uint256 prem = ins.policyMonthlyPremium(pid);
        try ins.autoCoverArrearsWithLoan(pid) {
            financedOf[pid] += prem; gFinanced += prem;
        } catch {}
    }

    function requestLoan(uint256 polSeed) external {
        calls["requestLoan"]++;
        if (policyIds.length == 0) return;
        uint256 pid = policyIds[polSeed % policyIds.length];
        address a = ownerOf[pid];
        uint256 maxl = ins.getMaxLoanAmount(pid);
        if (maxl == 0) return;
        vm.prank(a);
        try ins.requestPolicyLoan(pid, maxl) { gLoansOut += maxl; } catch {}
    }

    function repayLoan(uint256 polSeed) external {
        calls["repayLoan"]++;
        if (policyIds.length == 0) return;
        uint256 pid = policyIds[polSeed % policyIds.length];
        if (!ins.loanActiveOf(pid)) return;
        address a = ownerOf[pid];
        (, , uint256 total) = ins.getLoanRepayAmount(pid);
        vm.prank(a);
        try ins.repayPolicyLoan(pid) { gLoanRepaid += total; } catch {}
    }

    function submitClaim(uint256 polSeed, uint256 amtSeed) external {
        calls["submitClaim"]++;
        if (policyIds.length == 0) return;
        uint256 pid = policyIds[polSeed % policyIds.length];
        address a = ownerOf[pid];
        if (ins.policyTotalPaid(pid) == 0) return;          // submitClaim 전제조건
        uint256 limit = ins.policyCoverageLimit(pid);
        uint256 claimed = ins.policyTotalClaimed(pid);
        if (claimed >= limit) return;
        uint256 amt = bound(amtSeed, 1, limit - claimed);
        bool autoEligible = amt <= (limit * 20) / 100;      // 오라클 자동지급 대상
        uint256 insBal = usdc.balanceOf(address(ins));
        uint256 balBefore = usdc.balanceOf(a);
        vm.prank(a);
        try ins.submitClaim(pid, amt, "D", "") {
            if (usdc.balanceOf(a) > balBefore) gClaimsPaid += amt;
        } catch {
            // 자동지급 대상인데 잔액 부족으로 revert → 지급능력 결손(승인미지급)
            if (autoEligible && insBal < amt) approvedUnpaid += amt;
        }
    }

    function maturityRefund(uint256 polSeed) external {
        calls["maturityRefund"]++;
        if (policyIds.length == 0) return;
        uint256 pid = policyIds[polSeed % policyIds.length];
        uint256 tp = ins.policyTotalPaid(pid);
        if (tp == 0 || !ins.isPolicyActive(pid)) return;
        uint256 refund = (tp * ins.policyRefundRate(pid)) / 100;
        uint256 balBefore = usdc.balanceOf(ownerOf[pid]);
        try ins.adminPayMaturityRefund(pid) {
            uint256 got = usdc.balanceOf(ownerOf[pid]) - balBefore;
            gRefundsPaid += got;
        } catch {
            maturedUnpaid += refund;
        }
    }

    function deposit(uint256 amtSeed) external {
        calls["deposit"]++;
        uint256 amt = bound(amtSeed, 1, 10_000) * DEC;
        usdc.mint(address(this), amt);
        ins.depositFunds(amt);
        gDeposits += amt;
    }

    function advance(uint256 daysSeed) external {
        calls["advance"]++;
        vm.warp(block.timestamp + bound(daysSeed, 1, 60) * 1 days);
    }

    function policyCount() external view returns (uint256) { return policyIds.length; }

    // ── ghost 기반 유도량 (I3용 현금담보) ─────────────────────────
    function cashCapOf(uint256 pid) external view returns (uint256) {
        uint256 cash = ins.policyTotalPaid(pid) - financedOf[pid];
        return (cash * ins.policyRefundRate(pid) / 100) * ins.maxLoanRatio() / 100;
    }
    function expectedBalance() external view returns (uint256) {
        return gDeposits + gCashPremiums + gLoanRepaid - gClaimsPaid - gRefundsPaid - gLoansOut;
    }
}
