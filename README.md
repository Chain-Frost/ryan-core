# Ryan Core

Use Ryan Core to check engineering inputs, convert units and select representative events from
an ensemble. It provides the shared calculations used by the other Ryan libraries.

| Task | Start here |
| --- | --- |
| Convert a reported flow to m³/s | [Discharge example](#validate-and-convert-a-discharge) |
| Choose a representative peak near the ensemble mean | [Tie handling](#scalar-ensemble-selection) |
| Reject invalid values before a calculation | [Numeric validation](src/ryan_core/functions/numeric_validation.py) |
| Write a CSV without accidentally replacing a report | [CSV writer](src/ryan_core/functions/csv_safety.py) |

## Install from PyPI

Use Python 3.11 or later. The first example uses the base package.

```console
python -m pip install ryan-core
```

[Optional features](#optional-features) · [Offline installation](#install-offline) ·
[PyPI releases](https://pypi.org/project/ryan-core/) · [Validation](#validation-and-related-projects)

## Validate and convert a discharge

A peak of 125 cubic feet per second converts to **3.540 m³/s** at three decimal places.
Check that the input is finite before converting it. Keep the unrounded value for subsequent calculations.

```python
from ryan_core.functions.numeric_validation import strict_finite_float
from ryan_core.units import convert_value

flow_cfs = strict_finite_float(125, "peak discharge")
flow_m3s = convert_value(flow_cfs, "cfs", "m³/s")
print(f"{flow_m3s:.3f} m³/s")  # 3.540 m³/s
```

The base package installs Pint for engineering conversions and imports it
only when a conversion needs a different scale. Numeric validation, unit
recognition, scalar statistics, CSV safety and file fingerprints work
with the Python standard library alone.

### Which units can I convert?

The engineering registry accepts inches and feet, their square units, cubic
feet per second and feet per second. It also recognizes the metadata labels
`s/m^(1/3)`, `m^(1/2)/s` and `m^(8/3)` for Manning roughness, weir discharge
coefficients and hydraulic section factors. The conversion API rejects these
metadata labels.

### Input and report checks

Use `strict_finite_float` and `strict_positive_integer` in
`ryan_core.functions.numeric_validation` for model inputs that require
numbers of the specified type. Both raise `ValueError` for invalid inputs.

`ryan_core.functions.csv_safety.write_safe_csv` creates a new CSV with a
UTF-8 BOM by default. `overwrite=True` stages the full CSV before atomically
replacing the destination. `include_bom=False` writes plain UTF-8.

## Scalar ensemble selection

For a report that selects an observed peak near an ensemble mean, choose
the tie policy explicitly. The two policies below produce the same mean
and select different observed peaks.

```python
from ryan_core.statistics import summarise_ordered_peaks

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
returns the first index at the selected magnitude. [PyRORB](https://github.com/Chain-Frost/pyrorb)
preserves all matching event identities and checks cohort completeness, clocks
and units separately. Native RORBwin behaviour requires separate validation.

### Audit an adopted event

The selection rules are software conventions. Preserve the statistic, representative,
ranking basis, units, membership and stable source order with a design comparison.
The caller establishes a comparable duration, event and physical quantity.

| Decision | Default and override | Evidence |
| --- | --- | --- |
| Population | Keep zeros, reject non-finite values and return no event. Exclusion is explicit. An optional expected size checks the supplied count before filtering, without validating event identities. | V1, [population defaults and failure](tests/functions/test_ensemble_statistics.py) |
| Equal distances | Specify lower or upper for an ambiguous nearest observation. Equal magnitudes retain the first matching input for nearest selection. | V2 arithmetic and V1 permutation check in `test_filtered_mean_tie_preserves_first_contributing_source` |
| Ordered mean | Standard arithmetic comparison is the default. Request rounded midpoint explicitly for compatibility. An observed mean requires that policy and the same cohort. | V1, [midpoint divergence and invalid inputs](tests/functions/test_midpoint.py) |
| Critical duration | Choose the statistic or representative to rank bins. Ranking by a missing representative fails. | V1, `test_ranking_by_selected_peak_can_reverse_critical_duration` |

For a six-slot example with one missing observation and one excluded zero, the four
remaining peaks of 2, 2, 6 and 6 m³/s average exactly 4 m³/s. The two directions
select 2 and 6 m³/s respectively under every input ordering. The integer arithmetic
and binary division by four are exact, so the benchmark uses zero absolute and
relative tolerance. Match source indices and counts exactly. The floating-point
tie allowance in [the implementation](src/ryan_core/functions/ensemble_statistics.py)
is a rounding rule, not a measurement tolerance or permission to merge nearby storms.

## Offline recipes

The installed wheel includes [`capabilities.json`](src/ryan_core/capabilities.json)
with runnable recipes for discharge conversion, median peak discharge and mean
peak selection. Each entry lists the public function, its inputs and units,
the expected result and the limits of the calculation. Applications can read
the catalogue without importing an optional dependency or contacting a service.

```python
import json
from importlib.resources import files

recipes = json.loads(files("ryan_core").joinpath("capabilities.json").read_text(encoding="utf-8"))
```

## Optional features

Choose extras for the features you import. Applications that use the file
discovery or process helpers should include the logging extra.

| Extra | Adds |
| --- | --- |
| `logging` | Loguru for file discovery, path utilities, logging and process helpers |
| `statistics` | NumPy for ensemble percentiles |
| `dataframe` | Pandas helpers and logging |
| `dashboard` | Console dashboards, live progress and logging |
| `full` | All package-managed extras |

For example, install `ryan-core[logging]` to retain the former base
dependencies, or `ryan-core[full]` for the complete package. Ryan Tools
installs the full profile. The [wheel smoke test](ci/stdlib_smoke.py)
checks the standard-library subset without site packages.

## Install offline

Put the selected wheel and its Python dependencies for your platform and
Python version in `wheelhouse`. Provision any native or separately managed
requirements for the features you use.

```console
python -m pip install --no-index --find-links ./wheelhouse "ryan-core"
```

Add an extra inside the package requirement when needed, for example
`ryan-core[full]`.

## Validation and related projects

The [unit API](src/ryan_core/functions/engineering_units.py) defines accepted
aliases and unit families. Keep original units and conversion assumptions in
engineering records. See the [engineering calculation standard](https://github.com/Chain-Frost/ryan-tools/blob/main/docs/ENGINEERING_CALCULATION_STANDARD.md).

The specialist packages use these shared primitives for their engineering workflows.
[Ryan Tools](https://github.com/Chain-Frost/ryan-tools) owns full workflows, scripts, MCP integration and
legacy import compatibility. See the [compatibility map](https://github.com/Chain-Frost/ryan-tools/blob/main/repo-scripts/migration/compatibility-map.tsv)
for existing imports and their owners.

See [AGENTS.md](AGENTS.md) for installed-wheel validation and the
[CI workflow](.github/workflows/ryan-core-ci.yml) for exact job setup.
See [LICENSE](LICENSE) and [NOTICES.md](NOTICES.md) before redistribution.
