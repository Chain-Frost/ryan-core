"""Rounded scalar compatibility must leave the default ensemble rules intact."""

from math import inf, nextafter
from typing import Literal

import pytest

from ryan_core.functions.ensemble_statistics import Representative, summarise_ordered_peaks

_NEXT = nextafter(1.0, inf)


@pytest.mark.parametrize(
    ("lower", "upper", "statistic", "rule", "standard", "rounded"),
    [
        (0.1, 0.2, "mean", "nearest_upper", 0.2, 0.1),
        (1.0, _NEXT, "mean", "nearest_lower", 1.0, _NEXT),
        (1.0, _NEXT, "median", "nearest_upper", _NEXT, 1.0),
    ],
)
def test_rounded_midpoint_divergences(
    lower: float,
    upper: float,
    statistic: Literal["mean", "median"],
    rule: Representative,
    standard: float,
    rounded: float,
) -> None:
    peaks = [lower] * 5 + [upper] * 5
    default = summarise_ordered_peaks(peaks, statistic, rule)
    explicit = summarise_ordered_peaks(peaks, statistic, rule, selection="rounded_midpoint")
    assert default.selected_value == standard
    assert explicit.selected_value == rounded
    assert default.value == explicit.value
    assert explicit.ranking_value("statistic") == explicit.value
    assert explicit.ranking_value("representative") == rounded
    assert explicit.index == peaks.index(rounded)


@pytest.mark.parametrize(
    ("rule", "expected"),
    [
        ("none", None),
        ("nearest_lower", 4.0),
        ("nearest_upper", 5.0),
        ("lower_middle", 4.0),
        ("upper_middle", 5.0),
        ("at_or_below", 4.0),
        ("at_or_above", 5.0),
    ],
)
def test_explicit_midpoint_ties(rule: Representative, expected: float | None) -> None:
    values = [float(index) for index in range(10)]
    result = summarise_ordered_peaks(values, "median", rule, selection="rounded_midpoint")
    assert result.selected_value == expected
    assert result.value == 4.5


def test_supplied_mean_and_boundaries() -> None:
    values = [0.1] * 5 + [0.2] * 5
    result = summarise_ordered_peaks(
        values, "mean", "nearest_upper", selection="rounded_midpoint", observed_mean=nextafter(0.15, inf)
    )
    assert result.value == nextafter(0.15, inf)
    assert result.selected_value == 0.2
    boundary = summarise_ordered_peaks(
        [0.1] * 3, "mean", "at_or_above", selection="rounded_midpoint", observed_mean=nextafter(0.1, inf)
    )
    assert boundary.selected_value == boundary.value == 0.1


@pytest.mark.parametrize("bad_mean", [inf, -inf, float("nan"), True, 10**400])
def test_invalid_mean(bad_mean: float) -> None:
    with pytest.raises(ValueError, match="Observed mean"):
        summarise_ordered_peaks([1.0], "mean", "none", selection="rounded_midpoint", observed_mean=bad_mean)


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ([], "No contributing observations"),
        ([inf], "Expected a nonempty group of finite peaks"),
        ([1.0, 0.0], "Expected ascending peaks"),
        ([False], "Expected a nonempty group of finite peaks"),
    ],
)
def test_invalid_peaks(values: list[float], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        summarise_ordered_peaks(values, "mean", "none", selection="rounded_midpoint")


def test_reject_ambiguous_policies() -> None:
    with pytest.raises(ValueError, match="tie policy"):
        summarise_ordered_peaks([1.0], "mean", "nearest", selection="rounded_midpoint")
    with pytest.raises(ValueError, match="observed mean"):
        summarise_ordered_peaks([1.0], "mean", "none", observed_mean=1.0)
    with pytest.raises(ValueError, match="mean statistic"):
        summarise_ordered_peaks([1.0], "median", "none", selection="rounded_midpoint", observed_mean=1.0)
