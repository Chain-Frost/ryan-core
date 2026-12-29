"""Exercise exclusive publication on real Windows and Linux filesystems."""

import sys
from pathlib import Path

import pytest

from ryan_core.functions.file_publication import staged_new_output

pytestmark = pytest.mark.skipif(
    sys.platform not in {"win32", "linux"},
    reason="Exercises the real Windows and Linux exclusive rename operations",
)


def _write_payload(path: Path, *, tree: bool) -> None:
    if tree:
        path = path / "nested" / "payload.txt"
        path.parent.mkdir(parents=True)
    path.write_bytes(b"complete output")


@pytest.mark.parametrize("tree", [False, True], ids=["file", "tree"])
def test_staged_new_output_publishes_complete_payload(tmp_path: Path, *, tree: bool) -> None:
    destination = tmp_path / "result"
    with staged_new_output(destination) as stage:
        assert stage.parent.parent == tmp_path
        assert not stage.exists()
        _write_payload(stage, tree=tree)
        assert not destination.exists()

    payload = destination / "nested" / "payload.txt" if tree else destination
    assert payload.read_bytes() == b"complete output"
    assert list(tmp_path.iterdir()) == [destination]


@pytest.mark.parametrize("tree", [False, True], ids=["file", "tree"])
@pytest.mark.parametrize("already_exists", [True, False], ids=["existing", "race"])
def test_staged_new_output_preserves_competing_destination(tmp_path: Path, *, tree: bool, already_exists: bool) -> None:
    destination = tmp_path / "result"

    def create_competing_destination() -> None:
        # An ordinary rename on Linux could replace an empty directory.
        if tree:
            destination.mkdir()
        else:
            destination.write_bytes(b"competing output")

    if already_exists:
        create_competing_destination()

    def publish() -> None:
        with staged_new_output(destination) as stage:
            assert not already_exists
            _write_payload(stage, tree=tree)
            create_competing_destination()

    with pytest.raises(FileExistsError):
        publish()

    if tree:
        assert list(destination.iterdir()) == []
    else:
        assert destination.read_bytes() == b"competing output"
    assert list(tmp_path.iterdir()) == [destination]


def test_staged_new_output_cleans_up_missing_payload(tmp_path: Path) -> None:
    with pytest.raises(OSError, match="Missing or invalid staged output"), staged_new_output(tmp_path / "result"):
        pass
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("tree", [False, True], ids=["file", "tree"])
def test_staged_new_output_cleans_up_after_failure(tmp_path: Path, *, tree: bool) -> None:
    def publish() -> None:
        with staged_new_output(tmp_path / "result") as stage:
            _write_payload(stage, tree=tree)
            message = "failed validation"
            raise RuntimeError(message)

    with pytest.raises(RuntimeError, match="failed validation"):
        publish()
    assert not list(tmp_path.iterdir())
