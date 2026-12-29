import pytest

from ryan_core.functions import multiprocessing_helpers


def test_calculate_pool_size_single_core(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure a single CPU core always yields one worker."""

    monkeypatch.setattr(multiprocessing_helpers.multiprocessing, "cpu_count", lambda: 1)
    # Even if files are 100, capped by cores
    assert multiprocessing_helpers.calculate_pool_size(num_files=100) == 1


def test_calculate_pool_size_multi_core(monkeypatch: pytest.MonkeyPatch) -> None:
    # Set to 4 cores, max threads should be cores - 1 = 3
    monkeypatch.setattr(multiprocessing_helpers.multiprocessing, "cpu_count", lambda: 4)
    # splits = 30 // 3 = 10, cap is 3
    assert multiprocessing_helpers.calculate_pool_size(num_files=30) == 3
    assert multiprocessing_helpers.calculate_pool_size(num_files=6) == 2


def test_calculate_pool_size_large_core_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    # Even with 32 cores, our code caps at 20 cores (19 threads)
    monkeypatch.setattr(multiprocessing_helpers.multiprocessing, "cpu_count", lambda: 32)
    # splits = 120 // 3 = 40, cap is min(20-1, 40) = 19
    assert multiprocessing_helpers.calculate_pool_size(num_files=120) == 19


def test_calculate_pool_size_small_files(monkeypatch: pytest.MonkeyPatch) -> None:
    # 2 files // 3 = 0, but max(..., 1) ensures at least 1 split
    monkeypatch.setattr(multiprocessing_helpers.multiprocessing, "cpu_count", lambda: 4)
    # cap is min(3, 1) = 1
    assert multiprocessing_helpers.calculate_pool_size(num_files=2) == 1
