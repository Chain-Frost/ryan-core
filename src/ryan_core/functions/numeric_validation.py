"""Strict numeric validation and coercion shared by engineering data models."""

from math import isfinite


def strict_finite_float(value: object, name: str) -> float:
    """Return a finite float from an int or float, excluding booleans."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        msg = f"{name} must be a finite real number."
        raise ValueError(msg)
    try:
        result = float(value)
    except OverflowError as exc:
        msg = f"{name} is outside floating-point range."
        raise ValueError(msg) from exc
    if not isfinite(result):
        msg = f"{name} must be finite."
        raise ValueError(msg)
    return result


def strict_positive_integer(value: object, name: str) -> int:
    """Return a positive integer, excluding booleans and floats."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        msg = f"{name} must be a positive integer."
        raise ValueError(msg)
    return value


def finite_float(value: float, name: str, *, requirement: str = "finite") -> float:
    """Coerce a finite value with an optional caller-specific diagnostic."""
    result = float(value)
    if not isfinite(result):
        msg = f"{name} must be {requirement}."
        raise ValueError(msg)
    return result


def nonnegative_float(value: float, name: str, *, requirement: str | None = None) -> float:
    """Coerce a finite value greater than or equal to zero."""
    result = finite_float(value, name, requirement=requirement or "finite")
    if result < 0.0:
        msg = f"{name} must be {requirement or 'non-negative'}."
        raise ValueError(msg)
    return result


def positive_float(value: float, name: str, *, requirement: str | None = None) -> float:
    """Coerce a finite value greater than zero."""
    result = finite_float(value, name, requirement=requirement or "finite")
    if result <= 0.0:
        msg = f"{name} must be {requirement or 'strictly positive'}."
        raise ValueError(msg)
    return result
