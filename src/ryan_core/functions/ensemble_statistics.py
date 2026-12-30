"""Scalar ensemble statistics and optional selection of a real source observation.

Callers own cohort identity, units, clock checks and source order. Indices always
refer to the original input, even after filtering and stable sorting.
"""

from bisect import bisect_left, bisect_right
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from math import fsum, isfinite, ulp
from statistics import fmean
from typing import Literal, get_args

from ._midpoint import MidpointSummary as _MidpointSummary
from ._midpoint import midpoint_peaks as _midpoint_peaks

Statistic = Literal[
    "mean",
    "mean_nonzero",
    "median",
    "median_lower",
    "median_upper",
    "weighted_mean",
    "weighted_median",
    "percentile",
]
Representative = Literal[
    "none",
    "nearest",
    "nearest_lower",
    "nearest_upper",
    "at_or_above",
    "at_or_below",
    "lower_middle",
    "upper_middle",
]
Ranking = Literal["statistic", "representative"]


@dataclass(frozen=True, slots=True)
class EnsembleSummary:
    """Record an ensemble statistic, an optional source event and population counts.

    Attributes
    ----------
    statistic : Statistic
        Calculation used for the central value.
    value : float
        Calculated scalar in the observations' original unit.
    representative : Representative
        Rule used to select an observed value, if any.
    index : int or None
        Zero-based position in the original sequence, if selected.
    selected_value : float or None
        Actual selected observation in the same unit as ``value``.
    count : int
        Number of contributing observations.
    excluded : int
        Number of observations removed during filtering.
    percentile : float or None
        Requested percentile on the 0 to 100 scale, if applicable.
    exclude_zeroes : bool
        Whether zero-valued observations were excluded by policy.
    missing : {"reject", "exclude"}
        Policy for non-finite observations.
    expected_count : int or None
        Required input population before filtering, if specified.
    """

    statistic: Statistic
    value: float
    representative: Representative
    index: int | None
    selected_value: float | None
    count: int
    excluded: int
    percentile: float | None
    exclude_zeroes: bool
    missing: Literal["reject", "exclude"]
    expected_count: int | None

    def ranking_value(self, basis: Ranking) -> float:
        """Return the requested score for comparing duration bins.

        Parameters
        ----------
        basis : {"statistic", "representative"}
            Use the calculated scalar or the observed representative value.

        Returns
        -------
        float
            Score in the same unit as the input observations.

        Raises
        ------
        ValueError
            If the ranking basis is invalid or requires a missing
            representative.
        """
        return _MidpointSummary(self.value, self.selected_value).ranking_value(basis)


def upper_middle_position(row_count: int) -> int:
    """Calculate the zero-based upper-middle rank in ascending order.

    Parameters
    ----------
    row_count : int
        Number of rows in a nonempty population.

    Returns
    -------
    int
        Middle rank for an odd count or the greater middle rank for an even
        count.
    """
    return row_count // 2


def _population(
    values: Sequence[float],
    weights: Sequence[float] | None,
    *,
    exclude_zeroes: bool,
    missing: Literal["reject", "exclude"],
) -> list[int]:
    eligible: list[int] = []
    for index, value in enumerate(values):
        if not isfinite(value):
            if missing == "reject":
                msg = f"Non-finite observation at index {index}"
                raise ValueError(msg)
            continue
        if (exclude_zeroes and value == 0) or (weights is not None and weights[index] == 0):
            continue
        eligible.append(index)
    if not eligible:
        msg = "No contributing observations"
        raise ValueError(msg)
    if any(values[a] > values[b] for a, b in pairwise(eligible)):
        eligible.sort(key=lambda i: values[i])
    return eligible


def _measure(
    ordered: list[float], statistic: Statistic, weights: list[float] | None, percentile: float | None
) -> float:
    if statistic in ("mean", "mean_nonzero"):
        return fmean(ordered)
    # Already sorted. Avoid another sort per requested statistic.
    lower, upper = ordered[(len(ordered) - 1) // 2], ordered[len(ordered) // 2]
    if statistic == "median":
        return lower if lower == upper else (lower + upper) / 2
    if statistic == "median_lower":
        return lower
    if statistic == "median_upper":
        return upper
    if weights is not None:
        if statistic == "weighted_mean":
            return fmean(ordered, weights)
        # First attained value with at least half the mass. Compare both
        # sides directly so an exact half does not advance to the next peak.
        left, right = 0, len(ordered) - 1
        while left < right:
            mid = (left + right) // 2
            if fsum(weights[: mid + 1]) >= fsum(weights[mid + 1 :]):
                right = mid
            else:
                left = mid + 1
        return ordered[left]
    if percentile is None:
        msg = "A percentile in [0, 100] is required"
        raise ValueError(msg)
    from numpy import percentile as linear_percentile

    return float(linear_percentile(ordered, percentile, method="linear"))


def representative_position(ordered: list[float], target: float, rule: Representative) -> int | None:
    """Select a representative position from finite ascending values.

    Parameters
    ----------
    ordered : list of float
        Nonempty finite observations in ascending order and a common unit.
    target : float
        Finite selection target in the same unit as the observations.
        Directional and nearest rules clamp it to the observed range.
    rule : Representative
        Selection rule. The middle rules count observations. The directional
        rules choose the closest value at or above or at or below the target.
        Nearest rules compare distances, with explicit lower or upper tie
        preferences where requested.

    Returns
    -------
    int or None
        Zero-based position in ``ordered``, or None for ``"none"``.
        Directional and explicit nearest rules use the first position at a
        duplicated value.

    Raises
    ------
    ValueError
        If ``"nearest"`` encounters duplicate nearest observations or a tie
        between bracketing values.

    Notes
    -----
    Distances to the two bracketing values are treated as tied if their
    difference is at most two units in the last place of the smaller
    distance. Use ``"nearest_lower"`` or ``"nearest_upper"`` to resolve ties.
    """
    if rule == "none":
        return None
    if rule == "upper_middle":
        return upper_middle_position(len(ordered))
    if rule == "lower_middle":
        return (len(ordered) - 1) // 2
    # A rounded mean can fall just outside a constant population.
    target = min(max(target, ordered[0]), ordered[-1])
    if rule == "at_or_above":
        return next(i for i, value in enumerate(ordered) if value >= target)
    if rule == "at_or_below":
        return ordered.index(max(value for value in ordered if value <= target))
    return _nearest_position(ordered, target, rule)


def _rounded_mean_match(ordered: list[float], index: int, rule: Representative) -> tuple[int, bool]:
    """Resolve a mean that rounded onto one of two very close contributors."""
    target = ordered[index]
    after = bisect_right(ordered, target, lo=index)
    # Only a neighbour within two rounding steps can compete with this hit.
    close_below = index > 0 and target - ordered[index - 1] <= 2 * ulp(target)
    close_above = after < len(ordered) and ordered[after] - target <= 2 * ulp(target)
    if not (close_below or close_above):
        return index, False
    offset = fsum(term for value in ordered for term in (value, -target))
    if not ((offset < 0 and close_below) or (offset > 0 and close_above)):
        return index, False
    neighbour = after if offset > 0 else index - 1
    # Compare twice the displacement with one full step in the same units.
    # Dividing by the population first can round away a half-step.
    displacement = 2 * abs(offset)
    step = len(ordered) * abs(ordered[neighbour] - target)
    tied = displacement == step
    preferred = "nearest_upper" if offset > 0 else "nearest_lower"
    return (neighbour if displacement > step or (tied and rule == preferred) else index), tied


def _nearest_position(
    ordered: list[float], target: float, rule: Representative, *, arithmetic_mean: bool = False
) -> int:
    """Compare only the bracketing responses. Exact matches always outrank neighbours."""
    upper = bisect_left(ordered, target)
    chosen = upper
    tied = False
    if arithmetic_mean and ordered[upper] == target:
        chosen, tied = _rounded_mean_match(ordered, upper, rule)
    elif upper and ordered[upper] != target:
        left = target - ordered[upper - 1]
        right = ordered[upper] - target
        # Near a midpoint, recover the mean residual without subtracting two
        # rounded totals. A step at the target can dwarf a real difference
        # between close responses, so bound the tie test by the gaps alone.
        if arithmetic_mean and abs(left - right) <= 2 * max(ulp(target), ulp(min(left, right))):
            residual = fsum(term for value in ordered for term in (value, -target)) / len(ordered)
            left += residual
            right -= residual
        tied = abs(left - right) <= 2 * ulp(min(left, right))
        if (tied and rule == "nearest_lower") or (not tied and left < right):
            chosen = upper - 1
    first = bisect_left(ordered, ordered[chosen])
    if rule == "nearest" and (tied or (first + 1 < len(ordered) and ordered[first + 1] == ordered[first])):
        msg = "Multiple nearest observations. Specify a tie policy"
        raise ValueError(msg)
    return first


def summarise_ensemble(
    values: Sequence[float],
    *,
    statistic: Statistic,
    representative: Representative = "none",
    weights: Sequence[float] | None = None,
    percentile: float | None = None,
    exclude_zeroes: bool = False,
    missing: Literal["reject", "exclude"] = "reject",
    expected_count: int | None = None,
) -> EnsembleSummary:
    """Calculate a scalar for one ensemble and optionally select an observed event.

    Parameters
    ----------
    values : sequence of float
        Observations from one comparable cohort, expressed in a common unit.
        The caller checks cohort identity, units and time coverage. Order
        equal values by temporal pattern or source ID to control tie results.
    statistic : Statistic
        Arithmetic mean, nonzero mean, median, lower or upper middle value,
        weighted mean, weighted median, or linear percentile. The median
        averages the two middle values for even populations.
    representative : Representative, optional
        Rule for selecting an observed event. Use ``"none"`` to omit it,
        a nearest or directional rule to compare with the calculated scalar,
        or a middle rule to select by observation rank.
    weights : sequence of float or None, optional
        One finite nonnegative relative weight per observation. Required for
        weighted statistics only. Zero weight removes an observation.
    percentile : float or None, optional
        Percentile on the inclusive 0 to 100 scale. Required for
        ``"percentile"`` only, which uses NumPy's linear interpolation.
    exclude_zeroes : bool, optional
        Remove zero-valued observations when true. The nonzero mean always
        removes zero values.
    missing : {"reject", "exclude"}, optional
        Reject non-finite observations or remove them from the calculation.
    expected_count : int or None, optional
        Required total population size before any filtering.

    Returns
    -------
    EnsembleSummary
        Calculated statistic, optional selected value and original input
        index, contributing and excluded counts, and calculation settings.
        Both magnitudes use the same unit as the observations.

    Raises
    ------
    ValueError
        If a rule or statistic argument is invalid, the total count differs
        from the expected count, a non-finite observation is rejected, no
        observations contribute, the statistic is non-finite, or a unique
        nearest event is required but unavailable.

    Notes
    -----
    The weighted median is the first ascending observation whose cumulative
    weight reaches at least half the contributing weight. Middle
    representative rules count eligible observations, regardless of weight.

    Examples
    --------
    >>> result = summarise_ensemble(
    ...     [8.0, 2.0, 5.0], statistic="weighted_median",
    ...     weights=[1.0, 1.0, 0.0], representative="nearest_lower",
    ... )
    >>> result.value, result.index, result.count, result.excluded
    (2.0, 1, 2, 1)
    """
    if statistic not in get_args(Statistic) or representative not in get_args(Representative):
        msg = "Unknown statistic or representative rule"
        raise ValueError(msg)
    if missing not in ("reject", "exclude"):
        msg = "Unknown missing-value policy"
        raise ValueError(msg)
    if expected_count is not None and len(values) != expected_count:
        msg = f"Expected {expected_count} observations, received {len(values)}"
        raise ValueError(msg)
    wants_percentile = statistic == "percentile"
    if wants_percentile != (percentile is not None) or (percentile is not None and not 0 <= percentile <= 100):
        msg = "Supply percentile in [0, 100] only for the percentile statistic"
        raise ValueError(msg)
    if (statistic in ("weighted_mean", "weighted_median")) != (weights is not None):
        msg = "Supply weights only for weighted statistics"
        raise ValueError(msg)
    if weights is not None and (len(weights) != len(values) or any(not isfinite(w) or w < 0 for w in weights)):
        msg = "Expected one finite nonnegative weight per observation"
        raise ValueError(msg)
    drop_zeroes = exclude_zeroes or statistic == "mean_nonzero"
    indices = _population(values, weights, exclude_zeroes=drop_zeroes, missing=missing)
    ordered = [float(values[i]) for i in indices]
    masses = [float(weights[i]) for i in indices] if weights is not None else None
    return _summarise_ordered(
        ordered,
        statistic,
        representative,
        indices=indices,
        excluded=len(values) - len(indices),
        masses=masses,
        percentile=percentile,
        drop_zeroes=drop_zeroes,
        missing=missing,
        expected_count=expected_count,
    )


def summarise_ordered_peaks(
    ordered: list[float],
    statistic: Literal["mean", "median", "median_lower", "median_upper"],
    representative: Representative,
    *,
    selection: Literal["standard", "rounded_midpoint"] = "standard",
    observed_mean: float | None = None,
) -> EnsembleSummary:
    """Calculate a statistic and optional representative for ascending peaks.

    Parameters
    ----------
    ordered : list of float
        Nonempty finite peak magnitudes in ascending order and a common
        unit. Validate the cohort before using the standard policy.
    statistic : {"mean", "median", "median_lower", "median_upper"}
        Arithmetic mean, conventional median, or either middle order statistic.
    representative : Representative
        Rule for selecting an observed event. The rounded midpoint policy
        requires an explicit tie rule when selecting by nearest distance.
    selection : {"standard", "rounded_midpoint"}, optional
        The standard policy uses the arithmetic residual for near-mean
        ties. The rounded midpoint policy compares the reported scalar
        with the rounded midpoint of the bracketing observations.
    observed_mean : float or None, optional
        Precomputed arithmetic mean of the same peaks in their original
        unit. Only supported with ``"mean"`` and ``"rounded_midpoint"``.

    Returns
    -------
    EnsembleSummary
        Calculated and optional selected magnitudes in the original unit,
        optional position in ``ordered``, and population counts. The rounded
        midpoint policy returns the first position at the selected magnitude.

    Raises
    ------
    ValueError
        If the peak sequence is empty, the policy and mean are
        incompatible, the statistic is non-finite, or the requested
        representative is ambiguous under the chosen policy. The rounded
        midpoint policy also rejects non-finite or unsorted peaks.
    """
    if not ordered:
        msg = "No contributing observations"
        raise ValueError(msg)
    if selection == "standard" and observed_mean is None:
        return _summarise_ordered(ordered, statistic, representative)
    if selection != "rounded_midpoint":
        msg = "Expected standard selection or rounded_midpoint for an observed mean"
        raise ValueError(msg)
    if representative == "nearest":
        msg = "Rounded midpoint selection requires an explicit tie policy"
        raise ValueError(msg)
    result = _midpoint_peaks(ordered, statistic, representative, observed_mean=observed_mean)
    position = None if result.selected_value is None else bisect_left(ordered, result.selected_value)
    return EnsembleSummary(
        statistic,
        result.value,
        representative,
        position,
        result.selected_value,
        len(ordered),
        0,
        None,
        False,
        "reject",
        None,
    )


def _summarise_ordered(
    ordered: list[float],
    statistic: Statistic,
    representative: Representative,
    *,
    indices: Sequence[int] | None = None,
    excluded: int = 0,
    masses: list[float] | None = None,
    percentile: float | None = None,
    drop_zeroes: bool = False,
    missing: Literal["reject", "exclude"] = "reject",
    expected_count: int | None = None,
) -> EnsembleSummary:
    """Apply a resolved policy to nonempty, finite, ascending contributors."""
    value = _measure(ordered, statistic, masses, percentile)
    if not isfinite(value):
        msg = "Non-finite ensemble statistic"
        raise ValueError(msg)
    # A rounded mean can be one ulp outside the sample range, e.g. three
    # identical 0.1 values. Every supported measure lies within these bounds.
    value = min(ordered[-1], max(ordered[0], value))
    # The conventional median is exactly halfway between its neighbours.
    # Subtracting a rounded midpoint can spuriously break a tie (e.g. 0.1 and 0.2).
    if statistic == "median" and representative == "nearest" and len(ordered) % 2 == 0:
        msg = "Multiple nearest observations. Specify a tie policy"
        raise ValueError(msg)
    if statistic == "median" and representative in ("nearest_lower", "nearest_upper"):
        rank = (len(ordered) - 1) // 2 if representative == "nearest_lower" else len(ordered) // 2
        position = bisect_left(ordered, ordered[rank])
    elif statistic in ("mean", "mean_nonzero") and representative in ("nearest", "nearest_lower", "nearest_upper"):
        position = _nearest_position(ordered, value, representative, arithmetic_mean=True)
    else:
        position = representative_position(ordered, value, representative)
    return EnsembleSummary(
        statistic,
        value,
        representative,
        indices[position] if indices is not None and position is not None else position,
        ordered[position] if position is not None else None,
        len(ordered),
        excluded,
        percentile,
        drop_zeroes,
        missing,
        expected_count,
    )
