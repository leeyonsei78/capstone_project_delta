// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "./Handler.sol";

// 불변식 하네스 (03 §5). runs/depth/fail_on_revert 는 foundry.toml [invariant].
//
// I1(현금정합)은 B0에서도 성립해야 정상 → invariant_I1 통과가 기대값.
// I2/I3/I4 는 B0 결함 탐지기 → fuzzer가 반례를 찾아 FAIL 하는 것이 RQ1 증거다.
// 소운드 체크와 탐지기를 별 컨트랙트로 분리해, I1 통과 / I2~I4 실패를 각각 확인한다.

abstract contract Base is Test {
    Handler handler;
    DentalInsuranceHarness ins;
    function _init() internal {
        handler = new Handler();
        ins = handler.ins();
        targetContract(address(handler));
    }
}

// ── 건전성: I1 은 반드시 통과해야 한다 ──
contract InvariantI1Sound is Base {
    function setUp() public { _init(); }

    /// forge-config: default.invariant.runs = 256
    /// forge-config: default.invariant.depth = 100
    function invariant_I1_cashConservation() public view {
        assertEq(ins.getContractBalance(), handler.expectedBalance(),
                 "I1 cash conservation must hold");
    }
}

// ── 탐지기: B0 에서 반례가 나와야 한다 (FAIL = 기대) ──
contract InvariantI2Detect is Base {
    function setUp() public { _init(); }
    function invariant_I2_revenueAuthenticity() public view {
        assertEq(ins.totalPremiumsCollected(), handler.gCashPremiums(),
                 "I2: books must equal cash premiums");
    }
}

contract InvariantI3Detect is Base {
    function setUp() public { _init(); }
    function invariant_I3_nonCircularCollateral() public view {
        uint256[] memory ids = ins.getAllPolicyIds();
        for (uint256 i = 0; i < ids.length; i++) {
            uint256 id = ids[i];
            if (!ins.isPolicyActive(id) || !ins.loanActiveOf(id)) continue;
            assertLe(ins.loanAmountOf(id), handler.cashCapOf(id),
                     "I3: loan must be within cash-based collateral");
        }
    }
}

contract InvariantI4Detect is Base {
    function setUp() public { _init(); }
    function invariant_I4_solvencyHeadroom() public view {
        assertGe(ins.getContractBalance(), handler.approvedUnpaid() + handler.maturedUnpaid(),
                 "I4: balance must cover unpaid obligations");
    }
}
