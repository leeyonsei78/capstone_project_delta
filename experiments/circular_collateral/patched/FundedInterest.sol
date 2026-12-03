// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Math} from "@openzeppelin/contracts/utils/math/Math.sol";

abstract contract FundedInterest {
    uint256 private constant WAD = 1e18;

    function _compound(uint256 principal, uint256 aprBps, uint256 daysElapsed) internal pure returns (uint256) {
        if (principal == 0 || daysElapsed == 0 || aprBps == 0) return principal;
        uint256 base = WAD + Math.mulDiv(aprBps, WAD, 365 * 10_000);
        uint256 factor = WAD;
        while (daysElapsed != 0) {
            if ((daysElapsed & 1) != 0) factor = Math.mulDiv(factor, base, WAD);
            daysElapsed >>= 1;
            if (daysElapsed != 0) base = Math.mulDiv(base, base, WAD);
        }
        return Math.mulDiv(principal, factor, WAD);
    }
}
