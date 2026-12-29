"""Exercise the dependency-light Core subset directly from the wheel with python -I -S."""

import sys
from collections.abc import Callable
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory


def _check_missing_extra(call: Callable[[], object], dependency: str, extra: str | None = None) -> None:
    try:
        call()
    except ModuleNotFoundError as exc:
        if exc.name != dependency or (extra and f"ryan-core[{extra}]" not in str(exc)):
            raise
    else:
        msg = f"Optional operation bypassed {dependency}"
        raise RuntimeError(msg)


def check_wheel() -> None:
    if not sys.flags.isolated or not sys.flags.no_site:
        msg = "Use python -I -S ci/stdlib_smoke.py"
        raise RuntimeError(msg)
    (wheel,) = Path("dist").glob("*.whl")
    sys.path.insert(0, str(wheel.resolve()))
    from ryan_core.functions.engineering_units import convert_value, is_known_unit
    from ryan_core.functions.ensemble_statistics import summarise_ordered_peaks
    from ryan_core.functions.file_verification import sha256_file
    from ryan_core.functions.numeric_validation import strict_finite_float

    peaks = [0.1] * 5 + [0.2] * 5
    standard = summarise_ordered_peaks(peaks, "mean", "nearest_upper")
    rounded = summarise_ordered_peaks(peaks, "mean", "nearest_upper", selection="rounded_midpoint", observed_mean=0.15)
    if (standard.selected_value, rounded.selected_value) != (0.2, 0.1):
        msg = "Ensemble policies disagree with expected representatives"
        raise ValueError(msg)
    if not is_known_unit("mm/h") or strict_finite_float(25, "Depth") != 25:
        msg = "Unit recognition or validation failed"
        raise ValueError(msg)
    _check_missing_extra(lambda: convert_value(2500, "L", "m³"), "pint", "units")
    _check_missing_extra(lambda: import_module("ryan_core.functions.file_utils"), "loguru")
    with TemporaryDirectory() as folder:
        path = Path(folder) / "sample"
        path.write_bytes(b"data")
        if sha256_file(path) != sha256(b"data").hexdigest():
            msg = "File fingerprint mismatch"
            raise ValueError(msg)


if __name__ == "__main__":
    check_wheel()
