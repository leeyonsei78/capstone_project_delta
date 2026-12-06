// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @notice Separate E2 scenario adapter; it does not modify the E1 contracts.
///         Amounts are integer Korean won for exact cross-engine arithmetic.
contract E2SevenPlusThree {
    uint8 public constant P1 = 1;
    uint8 public constant P2 = 2;
    uint8 public constant P3 = 4;

    uint256 public constant MONTHLY_PREMIUM = 1_003_420;
    uint256 public constant DIRECT_MONTHS = 84;
    uint256 public constant FINANCED_MONTHS = 36;
    uint256 public constant DIRECT_TOTAL = MONTHLY_PREMIUM * DIRECT_MONTHS;
    uint256 public constant FINANCED_TOTAL = MONTHLY_PREMIUM * FINANCED_MONTHS;
    uint256 public constant APR_BPS = 375;
    // Monthly events use 30 days; the quoted three-year annual rate uses 3*365
    // days for the aggregate settlement calculation.
    uint256 public constant TERM_DAYS = 3 * 365;
    uint256 public constant REFUND_RATE = 70;
    uint256 public constant MAX_LOAN_RATIO = 80;
    uint256 public constant FINANCED_CAP_PCT = 50;
    uint256 public constant P3_COVERAGE_K = 100;
    uint256 public constant COVERAGE_LIMIT = 100 * MONTHLY_PREMIUM;

    uint8 public immutable mask;
    bool public issued;
    bool public issueRejected;

    uint256 public balance;
    uint256 public cashPremiums;
    uint256 public financedPremiums;
    uint256 public booksPremiums;
    uint256 public totalPaid;
    uint256 public loansOut;
    uint256 public loanRepaid;
    uint256 public loanInterest;
    uint256 public loanAmount;
    bool public loanActive;
    bool public lastLoanAccepted;

    constructor(uint8 repairMask, bool preIssued) {
        require(repairMask <= (P1 | P2 | P3), "unsupported mask");
        mask = repairMask;
        issued = preIssued;
    }

    function tryIssue() external returns (bool) {
        if ((mask & P3) != 0 && COVERAGE_LIMIT > P3_COVERAGE_K * cashPremiums) {
            issueRejected = true;
            return false;
        }
        issued = true;
        return true;
    }

    function directPremium() external {
        require(issued, "not issued");
        balance += MONTHLY_PREMIUM;
        cashPremiums += MONTHLY_PREMIUM;
        booksPremiums += MONTHLY_PREMIUM;
        totalPaid += MONTHLY_PREMIUM;
    }

    function financePremium() external returns (bool) {
        require(issued, "not issued");
        if ((mask & P2) != 0) {
            uint256 cap = (cashPremiums * FINANCED_CAP_PCT) / 100;
            if (financedPremiums + MONTHLY_PREMIUM > cap) return false;
        }
        financedPremiums += MONTHLY_PREMIUM;
        totalPaid += MONTHLY_PREMIUM;
        if ((mask & P1) == 0) booksPremiums += MONTHLY_PREMIUM;
        return true;
    }

    function _maxLoan(uint256 basis) internal pure returns (uint256) {
        uint256 surrender = (basis * REFUND_RATE) / 100;
        return (surrender * MAX_LOAN_RATIO) / 100;
    }

    function collateralBasis() public view returns (uint256) {
        return (mask & P2) != 0 ? cashPremiums : totalPaid;
    }

    function maxLoan() public view returns (uint256) {
        return _maxLoan(collateralBasis());
    }

    function cashOnlyMaxLoan() public view returns (uint256) {
        return _maxLoan(cashPremiums);
    }

    function takeCashLoan(uint256 amount) external returns (bool) {
        if (
            !issued || loanActive || amount == 0 || amount > maxLoan() ||
            amount > balance
        ) {
            lastLoanAccepted = false;
            return false;
        }
        loanActive = true;
        loanAmount = amount;
        loansOut += amount;
        balance -= amount;
        lastLoanAccepted = true;
        return true;
    }

    function repayCashLoan(uint256 elapsedDays) external returns (bool) {
        if (!loanActive) return false;
        uint256 interest =
            (loanAmount * APR_BPS * elapsedDays) / (365 * 10_000);
        uint256 total = loanAmount + interest;
        balance += total;
        loanRepaid += total;
        loanInterest += interest;
        loanActive = false;
        loanAmount = 0;
        return true;
    }
}
