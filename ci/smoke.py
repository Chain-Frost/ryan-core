"""Check public imports in an isolated base or full wheel installation."""

import argparse
import sys

from ryan_core.functions.engineering_units import convert_value, is_known_unit
from ryan_core.functions.ensemble_statistics import summarise_ordered_peaks
from ryan_core.functions.numeric_validation import strict_finite_float


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


parser = argparse.ArgumentParser()
parser.add_argument("--full", action="store_true")
args = parser.parse_args()

require(is_known_unit("m³") and strict_finite_float(1, "flow") == 1.0, "Base unit recognition or validation failed")
peaks = [0.1] * 5 + [0.2] * 5
summary = summarise_ordered_peaks(peaks, "mean", "nearest_upper", selection="rounded_midpoint")
require(summary.selected_value == 0.1, "Base ensemble selection failed")
require(convert_value(2, "m", "metre") == 2, "Same-scale unit aliases failed")
require("pint" not in sys.modules, "Pint loaded before a scaled conversion")
require(convert_value(2500, "L", "m³") == 2.5 and "pint" in sys.modules, "Pint conversion failed")
if args.full:
    from ryan_core.functions.file_utils import find_files_parallel

    require(callable(find_files_parallel), "Full API check failed")
