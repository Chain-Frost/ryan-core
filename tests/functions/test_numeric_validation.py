"""Exercise strict scalar validation separately from legacy coercion."""

from decimal import Decimal

import pytest

from ryan_core.functions.numeric_validation import strict_finite_float, strict_positive_integer


@pytest.mark.parametrize("value", [0, -2, 2.5])
def test_strict_finite_float_returns_float(value: float) -> None:
    result = strict_finite_float(value, "depth")
    assert isinstance(result, float)
    assert result == value


@pytest.mark.parametrize(
    ("value", "message"),
    [
        (True, "depth must be a finite real number"),
        ("2", "depth must be a finite real number"),
        (Decimal(2), "depth must be a finite real number"),
        (None, "depth must be a finite real number"),
        (float("inf"), "depth must be finite"),
        (float("-inf"), "depth must be finite"),
        (float("nan"), "depth must be finite"),
        (10**400, "depth is outside floating-point range"),
    ],
)
def test_strict_finite_float_reports_invalid_values(value: object, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        strict_finite_float(value, "depth")


@pytest.mark.parametrize("value", [True, False, "2", 2.0, 0, -1, None])
def test_strict_positive_integer_reports_invalid_values(value: object) -> None:
    with pytest.raises(ValueError, match="count must be a positive integer"):
        strict_positive_integer(value, "count")


def test_strict_positive_integer_preserves_integer_value() -> None:
    assert strict_positive_integer(10**400, "count") == 10**400
