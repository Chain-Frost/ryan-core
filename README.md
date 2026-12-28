# ryan-core

Shared engineering units, numeric validation, file discovery, ensemble statistics and process helpers.

This package is staged with the Ryan Tools migration.
[Architecture and rollout status](https://github.com/Chain-Frost/ryan-tools/issues/449)

## Install from a local wheelhouse

Use Python 3.11 through 3.15. Put the reviewed wheel and its dependencies for
your platform and Python version in `wheelhouse`. The five Ryan specialist
packages in this migration use version `26.12.28.1`.

```console
python -m pip install --no-index --find-links ./wheelhouse "ryan-core==26.12.28.1"
```

```python
from ryan_core.functions.engineering_units import convert_value

assert convert_value(2500, "L", "m³") == 2.5
```

## Optional features

| Extra | Adds |
| --- | --- |
| `statistics` | NumPy-backed ensemble statistics |
| `dataframe` | Pandas helpers |
| `dashboard` | Console dashboards and live progress |
| `full` | All package-managed extras |

To select an extra, use `ryan-core[full]==26.12.28.1` or replace `full` with the
extra you need. Ryan Tools installs `[full]` for the specialist packages.

## Validate the installed wheel

Run these commands from the repository root in a clean environment with the base
wheel installed.

```console
python -m pip check
python -I ci/smoke.py
```

Install `pytest` and `psutil` alongside the wheel with `[full]`. The file discovery
tests require the pinned Ryan Tools test data in `tests/test_data`. From the
repository root, run these commands.

```console
git clone https://github.com/Chain-Frost/ryan-tools-test-data.git tests/test_data
git -C tests/test_data checkout --detach b7fca6986abb870564452c6ed8f886461e2e8a10
python -m pytest -q tests
```

See [LICENSE](LICENSE) and [NOTICES.md](NOTICES.md) before redistribution.
