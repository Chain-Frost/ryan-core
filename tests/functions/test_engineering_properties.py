"""Bounded, reproducible property checks for two shared calculation contracts."""

from fractions import Fraction
from statistics import median, median_high, median_low

from hypothesis import given, settings
from hypothesis import strategies as st

from ryan_core.functions.engineering_units import convert_exact
from ryan_core.functions.ensemble_statistics import summarise_ensemble


@settings(max_examples=64, derandomize=True, deadline=None)
@given(st.integers(-1_000_000, 1_000_000), st.integers(1, 1000))
def test_area_aliases_preserve_exact_magnitudes(numerator: int, denominator: int) -> None:
    area = Fraction(numerator, denominator)
    square_metres = convert_exact(area, "km2", "m²")
    assert square_metres == area * 1_000_000
    assert convert_exact(square_metres, "m2", "km²") == area


@settings(max_examples=100, derandomize=True, deadline=None)
@given(st.lists(st.integers(-50, 50), min_size=1, max_size=40))
def test_median_selection_preserves_source_identity(samples: list[int]) -> None:
    # Small integral peaks deliberately include ties and exactly representable midpoints.
    for values in (samples, samples[::-1]):
        lower = summarise_ensemble(values, statistic="median_lower", representative="lower_middle")
        upper = summarise_ensemble(values, statistic="median_upper", representative="upper_middle")
        assert lower.value == median_low(samples)
        assert upper.value == median_high(samples)
        assert summarise_ensemble(values, statistic="median").value == median(samples)
        for result in (lower, upper):
            assert result.index is not None
            assert values[result.index] == result.selected_value == result.value
