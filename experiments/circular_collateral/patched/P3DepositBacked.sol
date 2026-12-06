// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {DentalInsuranceAccountingBase} from "patched/DentalInsuranceAccountingBase.sol";

/// @notice E3-only P3-D admission variant.
///         It requires an actual token deposit before creating a policy.
contract P3DepositBacked is DentalInsuranceAccountingBase {
    uint8 public constant P1 = 1;
    uint8 public constant P2 = 2;
    uint8 public constant P3 = 4;
    uint256 public constant COVERAGE_MULTIPLIER = 100;
    uint256 public constant FINANCED_CAP_PCT = 50;

    uint8 public immutable mask;
    uint256 public cashPremiums;
    uint256 public financedPremiums;
    uint256 public approvedUnpaid;
    mapping(uint256 => uint256) public financedPremiumsOf;
    mapping(uint256 => uint256) public admissionDepositOf;
    mapping(uint256 => bool) private _financedLoan;

    event AdmissionDepositAccepted(uint256 indexed policyId, address indexed payer, uint256 amount);
    event PremiumBooked(uint256 indexed policyId, bool financed, uint256 amount);
    event ApprovedUnpaidChanged(uint256 amount);

    constructor(address token, uint8 repairMask) DentalInsuranceAccountingBase(token) {
        require(repairMask <= (P1 | P2 | P3), "Unsupported insurance mask");
        mask = repairMask;
    }

    function requiredAdmissionDeposit(uint256 coverageLimit) public pure returns (uint256) {
        uint256 quotient = coverageLimit / COVERAGE_MULTIPLIER;
        return coverageLimit % COVERAGE_MULTIPLIER == 0 ? quotient : quotient + 1;
    }

    function createPolicyWithDeposit(
        address patient,
        string calldata patientName,
        uint256 monthlyPremium,
        uint256 coverageLimit,
        uint256 maturityDate,
        uint256 maturityRefundRate,
        bool flexiblePayment,
        uint256 deposit
    ) external onlyOwner returns (uint256 policyId) {
        require(patient != address(0), "Invalid patient address");
        require(bytes(patientName).length > 0, "Patient name required");
        require(monthlyPremium > 0, "Premium must be > 0");
        require(coverageLimit > 0, "Coverage limit must be > 0");
        require(maturityDate > block.timestamp, "Maturity must be in future");
        require(maturityRefundRate <= 100, "Refund rate must be <= 100");
        require(deposit >= requiredAdmissionDeposit(coverageLimit), "Insufficient admission cash");
        require(
            stablecoin.transferFrom(patient, address(this), deposit),
            "Admission deposit transfer failed"
        );

        // Book the actual received cash before admission so the inherited
        // underwriting hook applies the same ledger condition atomically.
        cashPremiums += deposit;
        _depositAdmissionContext = true;
        policyId = _createPolicyInternal(
            patient,
            patientName,
            monthlyPremium,
            coverageLimit,
            maturityDate,
            maturityRefundRate,
            flexiblePayment
        );
        _depositAdmissionContext = false;

        Policy storage policy = policies[policyId];
        policy.totalPaid = deposit;
        admissionDepositOf[policyId] = deposit;
        totalPremiumsCollected += deposit;
        emit AdmissionDepositAccepted(policyId, patient, deposit);
        emit PremiumPaid(policyId, patient, deposit, policy.totalPaid, block.timestamp);
        _cedeToPool(policyId, deposit);
    }

    function cashPremiumsOf(uint256 id) public view returns (uint256) {
        return policies[id].totalPaid - financedPremiumsOf[id];
    }

    function _underwritingLimitMet(uint256 coverageLimit) internal view override returns (bool) {
        return (mask & P3) == 0 ||
            coverageLimit <= COVERAGE_MULTIPLIER * cashPremiums;
    }

    function _depositAdmissionEnabled() internal pure override returns (bool) {
        return true;
    }

    function _recordPremium(uint256 id, uint256 amount, bool financed) internal override {
        if (financed) {
            financedPremiumsOf[id] += amount;
            if ((mask & P2) != 0) {
                require(
                    financedPremiumsOf[id] <= cashPremiumsOf(id) * FINANCED_CAP_PCT / 100,
                    "Financed premium cap"
                );
            }
            _financedLoan[id] = true;
        }

        if (!financed || (mask & P1) == 0) {
            totalPremiumsCollected += amount;
        }
        if (!financed && (mask & (P1 | P3)) != 0) {
            cashPremiums += amount;
        }
        if ((mask & P1) != 0) {
            if (financed) financedPremiums += amount;
            emit PremiumBooked(id, financed, amount);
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
        if (approved) {
            approvedUnpaid += amount;
            _requireSolvency(0, _p3OutstandingObligations());
        } else {
            approvedUnpaid -= amount;
        }
        emit ApprovedUnpaidChanged(approvedUnpaid);
    }

    function _solvencyGateEnabled() internal view override returns (bool) {
        return (mask & P3) != 0;
    }

    function _p3OutstandingObligations() internal view override returns (uint256) {
        return approvedUnpaid + _maturityLiabilities(type(uint256).max);
    }

    function _p3OutstandingObligationsExcludingMaturity(uint256 excludedId)
        internal
        view
        override
        returns (uint256)
    {
        return approvedUnpaid + _maturityLiabilities(excludedId);
    }

    function _maturityLiabilities(uint256 excludedId)
        internal
        view
        returns (uint256 liabilities)
    {
        for (uint256 id = 1; id < nextPolicyId; ++id) {
            if (id == excludedId) continue;
            Policy storage policy = policies[id];
            if (
                !policy.active ||
                policy.maturityPaid ||
                block.timestamp < policy.maturityDate ||
                policy.totalPaid == 0
            ) continue;

            uint256 gross = _refundBasis(policy) * policy.maturityRefundRate / 100;
            PolicyLoan storage loan = policyLoans[id];
            if (loan.active) {
                uint256 owed = loan.loanAmount + getCurrentInterest(id);
                gross = owed >= gross ? 0 : gross - owed;
            }
            liabilities += gross;
        }
    }

    function accruedLiabilities() external view returns (uint256) {
        return _p3OutstandingObligations();
    }
}
