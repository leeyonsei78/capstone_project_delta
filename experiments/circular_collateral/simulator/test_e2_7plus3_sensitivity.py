from e2_7plus3_sensitivity import evaluate, normal_loan_boundary


def test_main_case_matches_expected_sensitivity_values():
    row = evaluate(84, 36, 375)
    assert row["b0_books_krw"] == 120_410_400
    assert row["b0_collateral_inflation_krw"] == 20_228_948
    assert row["p2_accepted_financed_months"] == 36
    assert row["p2_rejected_financed_months"] == 0


def test_p2_boundary_rejects_only_above_half_cash():
    row = evaluate(84, 60, 375)
    assert row["p2_cap_months"] == 42
    assert row["p2_accepted_financed_months"] == 42
    assert row["p2_rejected_financed_months"] == 18


def test_cash_loan_boundary_is_not_overly_restrictive():
    rows = normal_loan_boundary()
    assert all(row["accepted"] for row in rows if row["expected_in_range"])
    assert all(not row["accepted"] for row in rows if not row["expected_in_range"])
