"""Lightweight choices for editable storm-report wrappers, with equivalent text settings."""

from argparse import ArgumentParser
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal, Self, TypeAlias

from .ensemble_statistics import EnsembleSummary, summarise_ensemble, summarise_ordered_peaks


class _Choice(StrEnum):
    @classmethod
    def _missing_(cls, value: object) -> Self | None:
        if isinstance(value, str):
            key = value.strip().lower()
            for item in cls:
                if item.value == key:
                    return item
        msg = f"{value!r} is not a valid {cls.__name__}. Choose from {', '.join(item.value for item in cls)}"
        raise ValueError(msg)


class MEAN(_Choice):
    """Choose an observed response relative to the inclusive arithmetic mean."""

    NEAREST_LOWER = "nearest_lower"
    NEAREST_UPPER = "nearest_upper"
    AT_OR_BELOW = "at_or_below"
    AT_OR_ABOVE = "at_or_above"


class RANK(_Choice):
    """Choose which peak determines the critical storm duration."""

    STATISTIC = "statistic"
    REPRESENTATIVE = "representative"


class MIDDLE(_Choice):
    """Pick an actual middle observation in ascending order."""

    LOWER_MIDDLE = "lower_middle"
    UPPER_MIDDLE = "upper_middle"


class TP(_Choice):
    """Aggregate closure hours within a complete annualisation cohort."""

    MEAN = "mean"
    MEDIAN = "median"
    MEDIAN_LOWER = "median_lower"
    MEDIAN_UPPER = "median_upper"
    UPPER_MEDIAN = "upper_median"  # Existing annualisation spelling.


class RASTER(_Choice):
    """Separate the raster cell value from the source ID assigned to that cell."""

    ASC_TO_ASC = "asc_to_asc"
    ARITHMETIC = "arithmetic"
    CLOSEST_SOURCE = "closest_source"


MeanRepresentative: TypeAlias = MEAN | Literal["nearest_lower", "nearest_upper", "at_or_above", "at_or_below"]
CriticalRanking: TypeAlias = RANK | Literal["statistic", "representative"]
MedianRank: TypeAlias = MIDDLE | Literal["lower_middle", "upper_middle"]
_TPText: TypeAlias = Literal["mean", "median", "median_lower", "median_upper", "upper_median"]
TPStatistic: TypeAlias = TP | _TPText
_RasterText: TypeAlias = Literal["asc_to_asc", "closest_source", "arithmetic"]
RasterMean: TypeAlias = RASTER | _RasterText

MEAN_HELP = (
    "Choose a real run relative to the arithmetic mean including zeroes. "
    "nearest_lower and nearest_upper choose the closest response, breaking equal distances down or up. "
    "at_or_below and at_or_above always stay on the specified side of the mean."
)
RANK_HELP = (
    "Choose the critical duration by the highest calculated statistic (statistic) or by the highest "
    "selected run value (representative). The two methods can select different durations."
)
MIDDLE_HELP = (
    "Sort contributing values from smallest to largest. With ten values, lower_middle selects the fifth "
    "and upper_middle the sixth. Both select the middle value for odd counts."
)
TP_HELP = (
    "For annualisation, mean averages all closure hours. Median averages the middle pair for an even count. "
    "Neither adopts a TP. median_lower and median_upper select the actual lower or upper middle TP. "
    "upper_median is an alias for median_upper."
)


def tp_statistic(value: str) -> _TPText:
    """Validate the setting for temporal pattern aggregation for annualisation.

    Parameters
    ----------
    value : str
        Product option, ignoring surrounding whitespace and letter case.

    Returns
    -------
    str
        Corresponding enum value for the downstream calculation.

    Raises
    ------
    ValueError
        Unsupported option.
    """
    return TP(value).value


def raster_mean(value: str) -> _RasterText:
    """Validate the setting for raster mean and source selection.

    Parameters
    ----------
    value : str
        Product option, ignoring surrounding whitespace and letter case.

    Returns
    -------
    str
        Corresponding enum value for the downstream calculation.

    Raises
    ------
    ValueError
        Unsupported option.
    """
    return RASTER(value).value


class STAT(_Choice):
    """Calculate a value for each duration independently of event selection."""

    MEAN = "mean"
    MEDIAN = "median"
    MEDIAN_LOWER = "median_lower"
    MEDIAN_UPPER = "median_upper"


class REP(_Choice):
    """Choose a contributing event relative to the calculated value or by rank."""

    NONE = "none"
    NEAREST_LOWER = "nearest_lower"
    NEAREST_UPPER = "nearest_upper"
    AT_OR_BELOW = "at_or_below"
    AT_OR_ABOVE = "at_or_above"
    LOWER_MIDDLE = "lower_middle"
    UPPER_MIDDLE = "upper_middle"


Statistic: TypeAlias = STAT | Literal["mean", "median", "median_lower", "median_upper"]
Representative: TypeAlias = (
    REP
    | Literal["none", "nearest_lower", "nearest_upper", "at_or_below", "at_or_above", "lower_middle", "upper_middle"]
)

STAT_HELP = (
    "Calculate the arithmetic mean, conventional median (average the middle pair), "
    "or lower/upper median (fifth/sixth of ten ascending values). This does not select a run."
)
REP_HELP = (
    "Select a run independently. nearest_lower/nearest_upper break equal distances down/up. "
    "at_or_below/at_or_above choose the closest on that side. lower_middle/upper_middle choose by rank. "
    "Use none for no event and statistic ranking."
)


@dataclass(frozen=True, slots=True)
class Policy:
    """Resolved choices for one product. Use policy() for editable or CLI settings."""

    statistic: STAT
    representative: REP
    critical_ranking: RANK

    def __post_init__(self) -> None:
        """Require an adopted event for representative ranking."""
        if self.representative == REP.NONE and self.critical_ranking == RANK.REPRESENTATIVE:
            msg = "Cannot rank by representative with representative=none. Use critical_ranking=statistic."
            raise ValueError(msg)

    def summarise(self, values: Sequence[float]) -> EnsembleSummary:
        """Summarise an unweighted group in source order.

        Parameters
        ----------
        values : sequence of float
            Finite observations in a common unit. Zeroes contribute.

        Returns
        -------
        EnsembleSummary
            Statistic and optional adopted value in the source unit. The
            selected index refers to the supplied sequence.

        Raises
        ------
        ValueError
            Empty population or invalid observations.
        """
        return summarise_ensemble(values, statistic=self.statistic.value, representative=self.representative.value)

    def summarise_ordered(self, values: list[float]) -> EnsembleSummary:
        """Summarise a group already sorted by increasing magnitude.

        Parameters
        ----------
        values : list of float
            Caller-validated finite observations in a common unit. Preserve
            source order among equal values before calling.

        Returns
        -------
        EnsembleSummary
            Statistic and optional adopted value in source units. The index
            refers to the sorted list, so retain the corresponding run IDs.

        Raises
        ------
        ValueError
            Empty population or a nonfinite calculated statistic.
        """
        return summarise_ordered_peaks(values, self.statistic.value, self.representative.value)

    def describe(self) -> str:
        """Describe the resolved choices for report provenance.

        Returns
        -------
        str
            Statistic, representative and ranking including applied defaults.
        """
        return f"statistic={self.statistic}, representative={self.representative}, critical_ranking={self.critical_ranking}"


def policy(
    statistic: str | None = None,
    representative: str | None = None,
    critical_ranking: str | None = None,
    *,
    default_statistic: str,
    default_representative: str,
    default_ranking: str = "statistic",
) -> Policy:
    """Resolve a statistic, adopted event and critical duration ranking.

    Parameters
    ----------
    statistic : str, optional
        Mean, midpoint median or observed lower or upper median.
    representative : str, optional
        Event selection rule. The string "none" disables adoption.
    critical_ranking : str, optional
        Rank durations by the statistic or the adopted value. If omitted,
        use statistic ranking when adoption is disabled.
    default_statistic : str
        Product preset when statistic is None.
    default_representative : str
        Product preset when representative is None.
    default_ranking : str, optional
        Product ranking when an event is selected and no ranking was given.

    Returns
    -------
    Policy
        Validated choices without any change to the source observations.

    Raises
    ------
    ValueError
        Unknown setting or representative ranking without an adopted event.

    Examples
    --------
    >>> choice = policy(default_statistic="mean", default_representative="nearest_lower")
    >>> summary = choice.summarise([8.0, 0.0])
    >>> summary.value, summary.selected_value, summary.index
    (4.0, 0.0, 1)
    """
    stat = STAT(default_statistic if statistic is None else statistic)
    rep = REP(default_representative if representative is None else representative)
    if critical_ranking is None:
        critical_ranking = RANK.STATISTIC if rep == REP.NONE else default_ranking
    return Policy(stat, rep, RANK(critical_ranking))


def add_selection_arguments(parser: ArgumentParser) -> None:
    """Register single-policy overrides.

    Parameters
    ----------
    parser : argparse.ArgumentParser
        Parser updated in place before command-line parsing.
    """
    parser.add_argument("--statistic", type=STAT, choices=list(STAT), help=STAT_HELP)
    parser.add_argument("--representative", type=REP, choices=list(REP), help=REP_HELP)
    parser.add_argument("--critical-ranking", type=RANK, choices=list(RANK), help=RANK_HELP)


def add_comparison_argument(parser: ArgumentParser) -> None:
    """Register repeatable named selections over the same population.

    Parameters
    ----------
    parser : argparse.ArgumentParser
        Parser updated in place before command-line parsing.
    """
    parser.add_argument(
        "--selection",
        nargs=4,
        action="append",
        metavar=("NAME", "STATISTIC", "REPRESENTATIVE", "RANKING"),
        help=f"Compare named choices on the same data. Repeat to add selections. {STAT_HELP} {REP_HELP} {RANK_HELP}",
    )


def comparison_policies(
    configured: Sequence[Sequence[str]],
    override: Sequence[Sequence[str]] | None,
    *,
    single_override: bool,
) -> dict[str, Policy]:
    """Resolve named comparisons before discovering source runs.

    Parameters
    ----------
    configured : sequence of sequences of str
        Editable rows of name, statistic, representative and ranking.
    override : sequence of sequences of str, optional
        Explicit rows replacing the entire configured list. None keeps it.
    single_override : bool
        Suppress configured comparisons for a single-policy override.

    Returns
    -------
    dict of str to Policy
        Policies in request order by stripped name. Empty for a single
        selection or when no rows are supplied.

    Raises
    ------
    ValueError
        Mixed command-line modes, malformed rows, empty names, names that
        coincide after case folding or incompatible choices.
    """
    if single_override:
        if override:
            msg = "Use --selection or the single-selection options in a command."
            raise ValueError(msg)
        return {}
    result: dict[str, Policy] = {}
    for spec in configured if override is None else override:
        if len(spec) != 4:
            msg = "Each selection requires NAME STATISTIC REPRESENTATIVE RANKING."
            raise ValueError(msg)
        name, statistic, representative, ranking = spec
        name = name.strip()
        if not name or name.casefold() in {item.casefold() for item in result}:
            msg = f"Expected a distinct, non-empty selection name. Received {name!r}."
            raise ValueError(msg)
        result[name] = Policy(STAT(statistic), REP(representative), RANK(ranking))
    return result
