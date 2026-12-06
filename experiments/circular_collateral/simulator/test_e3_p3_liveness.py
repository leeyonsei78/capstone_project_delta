from e3_p3_liveness import DEPOSIT_CASES, REQUIRED_DEPOSIT, evaluate


def test_strict_p3_rejects_zero_cash():
    result = evaluate("A0_strict_P3", "zero", 0)
    assert result["accepted"] is False
    assert result["rejection_class"] == "P3_admission_gate"


def test_p3d_boundary_is_exact():
    assert evaluate("A1_P3D", "below", REQUIRED_DEPOSIT - 1)["accepted"] is False
    assert evaluate("A1_P3D", "exact", REQUIRED_DEPOSIT)["accepted"] is True
    assert evaluate("A1_P3D", "above", REQUIRED_DEPOSIT + 1)["accepted"] is True
    assert [name for name, _ in DEPOSIT_CASES] == ["zero", "below", "exact", "above"]
