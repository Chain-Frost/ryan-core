"""Strict numeric validation and coercion shared by engineering data models."""

from math import isfinite
from typing import TypeGuard as _TypeGuard


def _is_real_number(value: object) -> _TypeGuard[int | float]:
    """Accept model magnitudes without treating a boolean flag as an integer."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def strict_finite_float(value: object, name: str) -> float:
    """Validate a real magnitude and convert it to a finite float.

    Parameters
    ----------
    value : object
        Candidate magnitude. Accepted types are int and float, excluding
        bool. Numeric text is rejected.
    name : str
        Field label used in error messages.

    Returns
    -------
    float
        Finite magnitude in the caller's original units.

    Raises
    ------
    ValueError
        If the type is invalid or the magnitude is non-finite or outside
        floating-point range.

    Examples
    --------
    >>> strict_finite_float(12, "rainfall depth (mm)")
    12.0
    """
    if not _is_real_number(value):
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
    """Validate a strictly positive integer.

    Parameters
    ----------
    value : object
        Candidate positive int. Booleans and floats are invalid.
    name : str
        Field label used in error messages.

    Returns
    -------
    int
        Original integer, with minimum accepted value of one.

    Raises
    ------
    ValueError
        If the candidate is outside the accepted type or range.
    """
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        msg = f"{name} must be a positive integer."
        raise ValueError(msg)
    return value


def finite_float(value: float, name: str, *, requirement: str = "finite") -> float:
    """Coerce a magnitude to a finite float.

    Parameters
    ----------
    value : float
        Magnitude to convert with float().
    name : str
        Field label used in error messages.
    requirement : str, optional
        Phrase used to describe the requirement in the finiteness error.

    Returns
    -------
    float
        Finite magnitude in the caller's original units.

    Raises
    ------
    ValueError
        If the converted value is NaN or infinite, or float() rejects the
        contents of the input.
    TypeError
        If float() cannot convert the input type.
    OverflowError
        If float() cannot represent the input magnitude.
    """
    result = float(value)
    if not isfinite(result):
        msg = f"{name} must be {requirement}."
        raise ValueError(msg)
    return result


def nonnegative_float(value: float, name: str, *, requirement: str | None = None) -> float:
    """Coerce a finite magnitude greater than or equal to zero.

    Parameters
    ----------
    value : float
        Magnitude to convert with float().
    name : str
        Field label used in error messages.
    requirement : str or None, optional
        Custom requirement phrase for finiteness and sign errors. A falsey
        value uses the default message for the failing check.

    Returns
    -------
    float
        Finite nonnegative magnitude in the caller's original units.

    Raises
    ------
    ValueError
        If the converted value is NaN, infinite, or negative, or
        float() rejects the contents of the input.
    TypeError
        If float() cannot convert the input type.
    OverflowError
        If float() cannot represent the input magnitude.
    """
    result = finite_float(value, name, requirement=requirement or "finite")
    if result < 0.0:
        msg = f"{name} must be {requirement or 'non-negative'}."
        raise ValueError(msg)
    return result


def positive_float(value: float, name: str, *, requirement: str | None = None) -> float:
    """Coerce a finite magnitude greater than zero.

    Parameters
    ----------
    value : float
        Magnitude to convert with float().
    name : str
        Field label used in error messages.
    requirement : str or None, optional
        Custom requirement phrase for finiteness and sign errors. A falsey
        value uses the default message for the failing check.

    Returns
    -------
    float
        Finite positive magnitude in the caller's original units.

    Raises
    ------
    ValueError
        If the converted value is NaN, infinite, or zero or negative, or
        float() rejects the contents of the input.
    TypeError
        If float() cannot convert the input type.
    OverflowError
        If float() cannot represent the input magnitude.
    """
    result = finite_float(value, name, requirement=requirement or "finite")
    if result <= 0.0:
        msg = f"{name} must be {requirement or 'strictly positive'}."
        raise ValueError(msg)
    return result
