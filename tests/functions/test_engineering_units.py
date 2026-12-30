"""Shared engineering unit families and conversion contracts."""

from fractions import Fraction

import pytest

from ryan_core.functions.engineering_units import (
    Quantity,
    convert_exact,
    convert_value,
    is_known_unit,
)


def test_storage_volume_and_unit_discharge() -> None:
    assert convert_value(2500, "L", "m³") == 2.5
    assert Quantity(1, "m2/s").matches_unit("m²/s")
    assert is_known_unit("m^3")
    assert not is_known_unit("unknown")
    with pytest.raises(ValueError, match="Incompatible"):
        convert_value(1, "m³/s", "m²/s")
    with pytest.raises(ValueError, match="Incompatible"):
        convert_value(1, "m²/s", "m²")


@pytest.mark.parametrize(
    ("source", "target", "expected"),
    [
        ("feet", "m", 0.3048),
        ("in", "mm", 25.4),
        ("ft²", "m2", 0.09290304),
        ("in2", "m2", 0.00064516),
        ("cfs", "cms", 0.028316846592),
        ("ft3/s", "m³/s", 0.028316846592),
        ("fps", "m/s", 0.3048),
    ],
)
def test_imperial_conversions(source: str, target: str, expected: float) -> None:
    assert convert_value(1, source, target) == expected
    assert convert_value(expected, target, source) == 1


@pytest.mark.parametrize("label", ["s/m^(1/3)", "m^(1/2)/s", "m^(8/3)"])
def test_hydraulic_metadata_labels_support_same_unit_matching(label: str) -> None:
    assert is_known_unit(label)
    assert Quantity(1, label).value_in(label) == 1
    assert Quantity(1, label).value_in("1") is None
    with pytest.raises(ValueError, match="metadata"):
        convert_value(0, label, label)


def test_coefficient_expressions_do_not_enter_the_conversion_registry() -> None:
    with pytest.raises(ValueError, match="Unknown unit"):
        convert_value(1, "m^(1/2)/s", "ft^(1/2)/s")


def test_hy8_english_tailwater_slope() -> None:
    """HY-8 authored channel and side slopes are ratios in both unit systems."""
    assert Quantity(0.01, "ft/ft").matches_unit("m/m")
    assert convert_value(0.01, "ft/ft", "percent") == 1
    with pytest.raises(ValueError, match="Incompatible"):
        convert_value(0.01, "ft/ft", "ft")


def test_annual_rainfall_scales_within_its_own_unit_family() -> None:
    annual_depth = Fraction(51, 40)
    assert convert_exact(annual_depth, "m/year", "mm/yr") == 1275
    with pytest.raises(ValueError, match="Incompatible"):
        convert_exact(annual_depth, "m/year", "mm/h")
    with pytest.raises(ValueError, match="Incompatible"):
        convert_value(1, "mm/h", "mm/year")


def test_precise_rainfall_and_clocks() -> None:
    assert convert_exact(Fraction(1, 3), "mm km²", "m³") == Fraction(1000, 3)
    assert convert_exact(Fraction(1), "mm km2", "L") == 1_000_000
    assert convert_exact(Fraction(1), "inch", "mm") == Fraction(127, 5)
    assert convert_exact(Fraction(1, 3600), "h", "second") == 1
    assert convert_exact(Fraction(1), "mm/h", "mm/s") == Fraction(1, 3600)
    assert convert_exact(Fraction(1), "ha", "km²") == Fraction(1, 100)
    assert convert_exact(Fraction(1), "%", "dimensionless") == Fraction(1, 100)
    with pytest.raises(ValueError, match="Incompatible"):
        convert_exact(Fraction(0), "mm", "s")
    for value, source, target in [(1e308, "km", "mm"), (5e-324, "mm", "m")]:
        with pytest.raises(ValueError, match="out of range"):
            convert_value(value, source, target)
