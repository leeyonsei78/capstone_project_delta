// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

// 테스트 전용 뷰 상속 — 원본 .sol은 수정하지 않는다 (03 R2).
import "dental/DentalInsurance.sol";
// 컴파일 대상에 포함(바이트코드 keccak 산출용) — 사용/수정하지 않음.
import {ReserveFund} from "dental/ReserveFund.sol";
import {AltInvestmentFund} from "dental/AltInvestmentFund.sol";
import "dental/ReinsurancePool.sol";
import "dental/MockUSDC.sol";

contract DentalInsuranceHarness is DentalInsurance {
    constructor(address _stablecoin) DentalInsurance(_stablecoin) {}

    function isPolicyActive(uint256 id) external view returns (bool) {
        return policies[id].active;
    }
    function policyTotalPaid(uint256 id) external view returns (uint256) {
        return policies[id].totalPaid;
    }
    function policyRefundRate(uint256 id) external view returns (uint256) {
        return policies[id].maturityRefundRate;
    }
    function policyTotalClaimed(uint256 id) external view returns (uint256) {
        return policies[id].totalClaimed;
    }
    function policyMonthlyPremium(uint256 id) external view returns (uint256) {
        return policies[id].monthlyPremium;
    }
    function policyCoverageLimit(uint256 id) external view returns (uint256) {
        return policies[id].coverageLimit;
    }
    function loanAmountOf(uint256 id) external view returns (uint256) {
        return policyLoans[id].loanAmount;
    }
    function loanActiveOf(uint256 id) external view returns (bool) {
        return policyLoans[id].active;
    }
}
