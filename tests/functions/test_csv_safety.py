"""Formula escaping preserves the caller's explicitly chosen numeric-text policy."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from ryan_core.functions.csv_safety import safe_cell, write_safe_csv


@pytest.mark.parametrize("value", [None, 0, -22.5, "", "reference A"])
def test_safe_values_are_preserved(value: object) -> None:
    assert safe_cell(value) is value


@pytest.mark.parametrize("value", ["-22.5", " +.5e-2 ", "-0."])
def test_signed_numeric_text_requires_opt_in(value: str) -> None:
    assert safe_cell(value) == "'" + value
    assert safe_cell(value, allow_signed_numeric_text=True) == value


@pytest.mark.parametrize("value", ["  =2+1", "\t+1+1", "-2*3", " @SUM(A1)", "+inf", "-1e400", "+1_000"])
def test_formula_like_text_is_escaped_even_with_numeric_opt_in(value: str) -> None:
    assert safe_cell(value, allow_signed_numeric_text=True) == "'" + value


def test_write_safe_csv_requires_opt_in_to_replace(tmp_path: Path) -> None:
    target = tmp_path / "table.csv"
    write_safe_csv(target, ("label",), [{"label": "original"}])
    assert target.read_bytes() == b"\xef\xbb\xbflabel\r\noriginal\r\n"
    with pytest.raises(FileExistsError):
        write_safe_csv(target, ("label",), [{"label": "new"}])
    assert target.read_text(encoding="utf-8-sig") == "label\noriginal\n"

    write_safe_csv(target, ("label",), [{"label": "=2+2"}], overwrite=True, include_bom=False)
    assert target.read_bytes() == b"label\r\n'=2+2\r\n"
    assert list(tmp_path.iterdir()) == [target]


@pytest.mark.parametrize("destination_exists", [True, False])
def test_overwrite_does_not_publish_a_partial_csv(tmp_path: Path, destination_exists: bool) -> None:
    target = tmp_path / "table.csv"
    if destination_exists:
        target.write_bytes(b"original")

    def rows() -> Iterator[dict[str, str]]:
        yield {"label": "first row"}
        msg = "failed to generate next row"
        raise ValueError(msg)

    with pytest.raises(ValueError, match="failed to generate next row"):
        write_safe_csv(target, ("label",), rows(), overwrite=True)

    if destination_exists:
        assert target.read_bytes() == b"original"
        assert list(tmp_path.iterdir()) == [target]
    else:
        assert list(tmp_path.iterdir()) == []


def test_overwrite_publishes_only_after_rows_are_complete(tmp_path: Path) -> None:
    target = tmp_path / "table.csv"
    target.write_bytes(b"original")

    def rows() -> Iterator[dict[str, str]]:
        yield {"label": "first row"}
        assert target.read_bytes() == b"original"
        yield {"label": "second row"}

    write_safe_csv(target, ("label",), rows(), overwrite=True)
    assert target.read_text(encoding="utf-8-sig") == "label\nfirst row\nsecond row\n"
