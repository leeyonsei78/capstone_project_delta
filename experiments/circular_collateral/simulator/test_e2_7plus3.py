from e2_7plus3 import (
    AGGREGATE_INTEREST,
    DIRECT_TOTAL,
    FINANCED_TOTAL,
    Ledger,
    MONTHLY_PREMIUM,
    combined_result,
)


def test_e2_premium_arithmetic():
    assert MONTHLY_PREMIUM * 84 == DIRECT_TOTAL == 84_287_280
    assert MONTHLY_PREMIUM * 36 == FINANCED_TOTAL == 36_123_120
    assert AGGREGATE_INTEREST == 4_063_851


def test_p2_excludes_financed_premiums_from_collateral():
    _, b0 = combined_result(0, "B0")
    _, p2 = combined_result(2, "P2")
    assert b0["circular_collateral_inflation"] > 0
    assert p2["circular_collateral_inflation"] == 0
    assert p2["circular_financed_months"] == 36


def test_repaired_normal_loan_has_no_false_positive():
    for mask in (1, 2, 4, 3, 7):
        _, result = combined_result(mask, str(mask))
        assert result["normal_loan_accepted"] is True
