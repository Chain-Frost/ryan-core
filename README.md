# ryan-core

Shared engineering units, numeric validation, file discovery, ensemble statistics and process helpers.

## Install from PyPI

Use Python 3.11 or later. The CI runtime matrix covers Python 3.11, 3.13 and 3.15.

```console
python -m pip install ryan-core
```

The base wheel uses the Python standard library for numeric validation,
unit recognition, scalar statistics, CSV safety and file fingerprints.
The release on [PyPI](https://pypi.org/project/ryan-core/) may precede
these changes. When upgrading an application that previously relied
on Pint or Loguru, request the features it uses.

For conversions that change the scale of a value, install
`python -m pip install "ryan-core[units]"`.

```python
from ryan_core.functions.engineering_units import convert_value

assert convert_value(2500, "L", "m³") == 2.5
assert convert_value(1, "cfs", "m³/s") == 0.028316846592
```

The engineering registry accepts inches and feet, their square units, cubic
feet per second and feet per second. It also recognizes the metadata labels
`s/m^(1/3)`, `m^(1/2)/s` and `m^(8/3)` for Manning roughness, weir discharge
coefficients and hydraulic section factors. The conversion API rejects these
metadata labels.

Use `strict_finite_float` and `strict_positive_integer` in
`ryan_core.functions.numeric_validation` for model inputs that require
numbers of the specified type. Both raise `ValueError` for invalid inputs.

`ryan_core.functions.csv_safety.write_safe_csv` creates a new CSV with a
UTF-8 BOM by default. `overwrite=True` stages the full CSV before atomically
replacing the destination. `include_bom=False` writes plain UTF-8.

## Scalar ensemble selection

The current source adds an explicit selection policy for reports that compare
a statistic to the rounded binary64 midpoint of its bracketing observations.
For example, these two policies produce the same mean but different observed
peaks.

```python
from ryan_core.functions.ensemble_statistics import summarise_ordered_peaks

peaks = [0.1] * 5 + [0.2] * 5
standard = summarise_ordered_peaks(peaks, "mean", "nearest_upper")
rounded = summarise_ordered_peaks(peaks, "mean", "nearest_upper", selection="rounded_midpoint")
assert standard.selected_value == 0.2
assert rounded.selected_value == 0.1
```

The default uses the arithmetic residual to resolve near ties. The rounded
policy gives exact hits priority, then compares to the rounded midpoint. It
also accepts an optional finite `observed_mean` for the same population when
the statistic is `"mean"`. Supply ascending finite peaks. The rounded policy
returns the first index at the selected magnitude. PyRORB preserves all
matching event identities and checks cohort completeness, clocks and units
separately. This calculation makes no claim about native RORBwin behaviour.

## Optional features

Choose extras for the features you import. A plain install of this source
version has no mandatory runtime dependencies.

| Extra | Adds |
| --- | --- |
| `units` | Pint for scaled conversions with `convert_value` and `Quantity.to` |
| `logging` | Loguru for file discovery, path utilities, logging and process helpers |
| `statistics` | NumPy for ensemble percentiles |
| `dataframe` | Pandas helpers and logging |
| `dashboard` | Console dashboards, live progress and logging |
| `full` | All package-managed extras |

For example, install `ryan-core[units,logging]` to retain the former base
dependencies, or `ryan-core[full]` for the complete package. Ryan Tools
installs the full profile. The [wheel smoke test](ci/stdlib_smoke.py)
checks that the base APIs also work without site packages.

## Install offline

Put the selected wheel and its Python dependencies for your platform and
Python version in `wheelhouse`. Provision any native or separately managed
requirements for the features you use.

```console
python -m pip install --no-index --find-links ./wheelhouse ryan-core
```

Add an extra inside the package requirement when needed, for example
`ryan-core[full]`.

## API and development

This repository owns the shared primitives used by the specialist packages. The [source API](src/ryan_core/functions/engineering_units.py) uses the `ryan_core` namespace.
[Ryan Tools](https://github.com/Chain-Frost/ryan-tools) owns full workflows, scripts, MCP integration and
legacy import compatibility. See the [compatibility map](https://github.com/Chain-Frost/ryan-tools/blob/main/repo-scripts/migration/compatibility-map.tsv)
for existing imports and their owners.

See [AGENTS.md](AGENTS.md) for installed-wheel validation and the
[CI workflow](.github/workflows/ryan-core-ci.yml) for exact job setup.
See [LICENSE](LICENSE) and [NOTICES.md](NOTICES.md) before redistribution.
