"""Public API for scalar ensemble statistics and representative event selection."""

from .functions.ensemble_statistics import (
    EnsembleSummary,
    Ranking,
    Representative,
    Statistic,
    summarise_ensemble,
    summarise_ordered_peaks,
)

__all__ = [
    "EnsembleSummary",
    "Ranking",
    "Representative",
    "Statistic",
    "summarise_ensemble",
    "summarise_ordered_peaks",
]
