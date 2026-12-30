"""Pint-backed validation and conversion for supported engineering units.

Annual mean rainfall and event intensity have separate unit families. Source
probability conventions and coordinate datums do not participate in unit
conversion. Selected hydraulic units are recognized for metadata only.
"""

from dataclasses import dataclass, field
from fractions import Fraction
from functools import cache
from math import isfinite
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pint import UnitRegistry


@dataclass(frozen=True)
class _Unit:
    family: str
    pint_name: str | None


# Only declared engineering labels enter the conversion registry.
_DEFINITIONS = (
    ("area", "m**2", ("m²", "m2", "m^2", "m**2", "square meter", "square metre")),
    ("area", "ha", ("ha", "hectare")),
    (
        "area",
        "km**2",
        ("km²", "km2", "km^2", "km**2", "square kilometer", "square kilometre"),
    ),
    ("area", "ft**2", ("ft²", "ft2", "ft^2", "ft**2", "square foot", "square feet")),
    ("area", "in**2", ("in²", "in2", "in^2", "in**2", "square inch", "square inches")),
    ("length", "mm", ("mm", "millimeter", "millimetre")),
    ("length", "cm", ("cm", "centimeter", "centimetre")),
    ("length", "m", ("m", "meter", "metre")),
    ("length", "km", ("km", "kilometer", "kilometre")),
    ("length", "ft", ("ft", "foot", "feet")),
    ("length", "in", ("in", "inch", "inches")),
    ("ratio", "dimensionless", ("dimensionless", "m/m", "ft/ft", "fraction", "1")),
    ("ratio", "m/km", ("m/km",)),
    ("ratio", "percent", ("%", "percent")),
    ("angle", "degree", ("degree", "deg", "°")),
    (
        "annual_rainfall",
        "mm/year",
        ("mm/year", "mm/yr", "millimeter/year", "millimetre/year"),
    ),
    (
        "annual_rainfall",
        "cm/year",
        ("cm/year", "cm/yr", "centimeter/year", "centimetre/year"),
    ),
    ("annual_rainfall", "m/year", ("m/year", "m/yr", "meter/year", "metre/year")),
    ("time", "s", ("s", "second")),
    ("time", "min", ("min", "minute")),
    ("time", "h", ("h", "hr", "hour")),
    ("velocity", "m/s", ("m/s", "meter/second", "metre/second")),
    ("velocity", "km/h", ("km/h", "km/hr", "kilometer/hour", "kilometre/hour")),
    ("velocity", "ft/s", ("ft/s", "fps", "foot/second", "feet/second")),
    ("intensity", "mm/h", ("mm/h", "mm/hr", "millimeter/hour", "millimetre/hour")),
    ("intensity", "mm/min", ("mm/min", "millimeter/minute", "millimetre/minute")),
    ("intensity", "mm/s", ("mm/s", "millimeter/second", "millimetre/second")),
    (
        "flow",
        "m**3/s",
        ("m³/s", "m3/s", "m^3/s", "m**3/s", "cms", "cubic meter/second", "cubic metre/second"),
    ),
    ("flow", "ft**3/s", ("ft³/s", "ft3/s", "ft^3/s", "ft**3/s", "cfs", "cubic foot/second", "cubic feet/second")),
    ("flow", "L/s", ("L/s", "liter/second", "litre/second")),
    ("volume", "m**3", ("m³", "m3", "m^3", "m**3", "cubic meter", "cubic metre")),
    ("volume", "mm * km**2", ("mm km²", "mm km2")),
    ("volume", "L", ("L", "liter", "litre")),
    ("unit_discharge", "m**2/s", ("m²/s", "m2/s", "m^2/s", "m**2/s")),
    ("manning_roughness", None, ("s/m^(1/3)",)),
    ("weir_discharge_coefficient", None, ("m^(1/2)/s",)),
    ("hydraulic_section_factor", None, ("m^(8/3)",)),
)
_UNITS = {alias: _Unit(family, pint_name) for family, pint_name, aliases in _DEFINITIONS for alias in aliases}


@cache
def _registry() -> "UnitRegistry[Fraction]":
    from pint import UnitRegistry

    # Exact Pint factors preserve results at published calibration limits.
    # Pint accepts Fraction here despite the parameter's inferred float type.
    return UnitRegistry[Fraction](non_int_type=Fraction)  # pyright: ignore[reportArgumentType]


def _finite_number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return value if isfinite(value) else None
    except OverflowError:
        return None


def _compatible_units(source: object, target: object) -> tuple[_Unit, _Unit]:
    if not isinstance(source, str) or not isinstance(target, str):
        msg = "Units must be explicit text labels"
        raise ValueError(msg)
    try:
        source_unit, target_unit = _UNITS[source], _UNITS[target]
    except KeyError as exc:
        msg = f"Unknown unit {exc.args[0]!r}"
        raise ValueError(msg) from exc
    if source_unit.family != target_unit.family:
        msg = f"Incompatible units {source!r} and {target!r}"
        raise ValueError(msg)
    return source_unit, target_unit


def _known_unit(unit: object) -> _Unit | None:
    return _UNITS.get(unit) if isinstance(unit, str) else None


def is_known_unit(unit: object) -> bool:
    """Check whether a label belongs to the engineering unit registry.

    Parameters
    ----------
    unit : object
        Candidate label. Text must match a registered spelling exactly.

    Returns
    -------
    bool
        True for a registered conversion or metadata label.
    """
    return _known_unit(unit) is not None


@cache
def _scale(start: str, end: str) -> Fraction:
    return _registry().convert(Fraction(1), start, end)  # pyright: ignore[reportUnknownMemberType]


def _factor(source: str, target: str) -> Fraction:
    source_unit, target_unit = _compatible_units(source, target)
    if source_unit.pint_name is None or target_unit.pint_name is None:
        msg = f"Conversion is unavailable for hydraulic metadata units {source!r} and {target!r}"
        raise ValueError(msg)
    if source_unit == target_unit:
        return Fraction(1)
    return _scale(source_unit.pint_name, target_unit.pint_name)


def convert_exact(value: Fraction, source: str, target: str) -> Fraction:
    """Convert a rational magnitude using an exact multiplicative scale factor.

    Parameters
    ----------
    value : fractions.Fraction
        Magnitude in the source unit.
    source : str
        Registered label for the input unit.
    target : str
        Registered label for an output unit in the same family.

    Returns
    -------
    fractions.Fraction
        Exact magnitude in the target unit.

    Raises
    ------
    TypeError
        If the input magnitude is a different type.
    ValueError
        If either label is invalid, the families differ, or a unit is for
        hydraulic metadata only.

    Examples
    --------
    >>> convert_exact(Fraction(1), "ft", "m") == Fraction(381, 1250)
    True
    """
    if not isinstance(value, Fraction):  # pyright: ignore[reportUnnecessaryIsInstance]  # Validate untyped callers.
        msg = "Exact conversion requires a Fraction"
        raise TypeError(msg)
    return value * _factor(source, target)


def convert_value(value: float, source: str, target: str) -> float:
    """Convert a finite magnitude between compatible engineering units.

    Parameters
    ----------
    value : int or float
        Finite magnitude in the source unit. Boolean values are invalid.
    source : str
        Registered label for the input unit.
    target : str
        Registered label for an output unit in the same family.

    Returns
    -------
    int or float
        Magnitude in the target unit. Unit-scale and zero conversions
        preserve the input value. An integer input with an integral
        converted result yields an integer.

    Raises
    ------
    ValueError
        If a magnitude is invalid, a scaled result overflows or rounds to
        zero from a nonzero value, or the labels are invalid, incompatible,
        or restricted to hydraulic metadata.

    Notes
    -----
    Scaled conversions use the decimal spelling of the magnitude and an
    exact Pint factor before rounding to floating point. Annual rainfall
    and event intensity use separate families.
    """
    factor = _factor(source, target)
    number = _finite_number(value)
    if number is None:
        msg = "Unit conversion requires a finite numeric value"
        raise ValueError(msg)
    if factor == 1 or number == 0:
        return number
    converted = Fraction(str(number)) * factor
    try:
        result = float(converted)
    except OverflowError as exc:
        msg = f"Value out of range in {target!r}"
        raise ValueError(msg) from exc
    if result == 0:
        msg = f"Value out of range in {target!r}"
        raise ValueError(msg)
    if isinstance(number, int) and converted.denominator == 1:
        return converted.numerator
    return result


@dataclass(frozen=True)
class Quantity:
    """Store a declared magnitude, unit and optional source declaration.

    Construction retains invalid declarations for workflows that report held
    inputs. Use ``to`` when a method requires a different scale.

    Parameters
    ----------
    value : object
        Declared magnitude, retained as supplied.
    unit : str
        Declared unit label, retained as supplied.
    supplied : Quantity or None, optional
        Initial declaration when this quantity records a conversion.
    """

    value: object
    unit: str
    supplied: "Quantity | None" = field(default=None, repr=False, compare=False, kw_only=True)

    def to(self, unit: str) -> "Quantity":
        """Convert the quantity and preserve its initial declaration.

        Parameters
        ----------
        unit : str
            Registered target unit label in the same family.

        Returns
        -------
        Quantity
            Magnitude in the target unit with original declaration recorded
            in ``supplied``. An identical target label returns this instance.

        Raises
        ------
        ValueError
            If the magnitude or conversion is invalid. See ``convert_value``.
        """
        number = _finite_number(self.value)
        if number is None:
            msg = "Unit conversion requires a finite numeric value"
            raise ValueError(msg)
        value = convert_value(number, self.unit, unit)
        if unit == self.unit:
            return self
        return Quantity(value, unit, supplied=self.supplied or self)

    def matches_unit(self, unit: str) -> bool:
        """Check whether two registered labels describe the same unit and scale.

        Parameters
        ----------
        unit : str
            Expected unit label.

        Returns
        -------
        bool
            True when both labels resolve to the same unit, including
            hydraulic metadata units. The magnitude does not affect the check.
        """
        source_unit = _known_unit(self.unit)
        return source_unit is not None and source_unit == _known_unit(unit)

    def value_in(self, unit: str) -> float | None:
        """Read the finite magnitude if the declared unit matches.

        Parameters
        ----------
        unit : str
            Expected unit label. Equivalent registered spellings are valid.

        Returns
        -------
        int, float or None
            Magnitude as supplied if finite and the labels describe the same
            unit and scale. A mismatch or an invalid magnitude yields None.
        """
        if not self.matches_unit(unit):
            return None
        return _finite_number(self.value)
