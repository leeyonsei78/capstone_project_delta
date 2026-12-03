// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {DentalInsuranceAccountingBase} from "patched/DentalInsuranceAccountingBase.sol";

contract P_atomic is DentalInsuranceAccountingBase {
    uint8 public constant P1 = 1;
    uint8 public constant P2 = 2;
    uint8 public constant P3 = 4;
    uint8 public constant P4 = 8; // P4 applies to the separate fund contracts.
    uint256 public constant COVERAGE_MULTIPLIER = 100;
    uint8 public immutable mask;

    uint256 public cashPremiums;
    uint256 public financedPremiums;
    uint256 public approvedUnpaid;
    mapping(uint256 => uint256) public financedPremiumsOf;
    mapping(uint256 => bool) private _financedLoan;

    enum FundingSource { Cash, Receivable }
    event PremiumBooked(uint256 indexed policyId, FundingSource fundingSource, uint256 amount);
    event ApprovedUnpaidChanged(uint256 amount);

    constructor(address token, uint8 repairMask) DentalInsuranceAccountingBase(token) {
        require(repairMask <= (P1 | P2 | P3 | P4), "Unsupported insurance mask");
        mask = repairMask;
    }

    function cashPremiumsOf(uint256 id) public view returns (uint256) {
        return policies[id].totalPaid - financedPremiumsOf[id];
    }

    function _underwritingLimitMet(uint256 limit) internal view override returns (bool) {
        // ceil(limit / 100) without multiplying the ledger balance.
        return (mask & P3) == 0 || limit == 0 || (limit - 1) / COVERAGE_MULTIPLIER < cashPremiums;
    }

    function receivableOf(uint256 id) external view returns (uint256) {
        PolicyLoan storage loan = policyLoans[id];
        return _financedLoan[id] && loan.active ? loan.loanAmount : 0;
    }

    function _recordPremium(uint256 id, uint256 amount, bool financed) internal override {
        if (financed) {
            financedPremiumsOf[id] += amount;
            if ((mask & P2) != 0) {
                require(financedPremiumsOf[id] <= cashPremiumsOf(id) / 2, "Financed premium cap");
            }
            _financedLoan[id] = true;
        }
        if (!financed || (mask & P1) == 0) totalPremiumsCollected += amount;
        if (!financed && (mask & (P1 | P3)) != 0) cashPremiums += amount;
        if ((mask & P1) != 0) {
            if (financed) financedPremiums += amount;
            emit PremiumBooked(id, financed ? FundingSource.Receivable : FundingSource.Cash, amount);
        }
    }

    function _refundBasis(Policy storage policy) internal view override returns (uint256) {
        return (mask & P2) != 0 ? cashPremiumsOf(policy.id) : policy.totalPaid;
    }

    function _onCashLoan(uint256 id) internal override {
        delete _financedLoan[id];
    }

    function _onApproval(uint256 amount, bool approved) internal override {
        if ((mask & P1) == 0) return;
        if (approved) approvedUnpaid += amount;
        else approvedUnpaid -= amount;
        emit ApprovedUnpaidChanged(approvedUnpaid);
    }

    // Maturities accrue as time passes, including between transactions.
    function accruedLiabilities() external view returns (uint256 liabilities) {
        require((mask & P1) != 0, "P1 disabled");
        liabilities = approvedUnpaid;
        for (uint256 id = 1; id < nextPolicyId; ++id) {
            Policy storage policy = policies[id];
            if (!policy.active || block.timestamp < policy.maturityDate) continue;
            uint256 gross = _refundBasis(policy) * policy.maturityRefundRate / 100;
            PolicyLoan storage loan = policyLoans[id];
            uint256 owed = loan.active ? loan.loanAmount + getCurrentInterest(id) : 0;
            if (gross > owed) liabilities += gross - owed;
        }
    }
}
