"""Check that wheel recipes describe and exercise their public API."""

import json
from importlib import import_module
from importlib.resources import files
from typing import TypedDict, cast


class _Capability(TypedDict):
    id: str
    module: str
    function: str
    title: str
    keywords: list[str]
    inputs: dict[str, str]
    result: dict[str, str]
    limits: str
    example: str
    expected: str
    requires: list[str]
    native: bool


def test_installed_capability_recipes() -> None:
    catalogue = files("ryan_core").joinpath("capabilities.json").read_text(encoding="utf-8")
    capabilities = cast("list[_Capability]", json.loads(catalogue))
    assert {entry["id"] for entry in capabilities} == {
        "units.convert_value",
        "ensemble.summarise_ensemble",
        "ensemble.summarise_ordered_peaks",
    }
    assert len(capabilities) == 3
    for entry in capabilities:
        assert entry["title"]
        assert entry["keywords"]
        assert entry["inputs"]
        assert entry["result"]
        assert entry["limits"]
        assert entry["expected"]
        assert entry["requires"] == []
        assert entry["native"] is False
        assert callable(getattr(import_module(entry["module"]), entry["function"]))
        assert f"from {entry['module']} import {entry['function']}" in entry["example"]
        exec(compile(entry["example"], entry["id"], "exec"), {})  # noqa: S102 - repository-owned wheel recipes
