# ryan-core

Shared engineering units, numeric validation, file discovery, ensemble statistics and process helpers.

## Install from PyPI

Use Python 3.11 or later. The CI runtime matrix covers Python 3.11, 3.13 and 3.15.

```console
python -m pip install ryan-core
```

See [release 26.12.28.1 on PyPI](https://pypi.org/project/ryan-core/26.12.28.1/) for release files and metadata.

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

## Optional features

| Extra | Adds |
| --- | --- |
| `statistics` | NumPy-backed ensemble statistics |
| `dataframe` | Pandas helpers |
| `dashboard` | Console dashboards and live progress |
| `full` | All package-managed extras |

For example, install all package-managed features with
`python -m pip install "ryan-core[full]"`. Choose an individual extra for a
smaller environment. Ryan Tools installs the `full` profiles.

## Install offline

Put the selected wheel and its Python dependencies for your platform and
Python version in `wheelhouse`. Provision any native or separately managed
requirements for the features you use.

```console
python -m pip install --no-index --find-links ./wheelhouse "ryan-core==26.12.28.1"
```

Add an extra inside the package requirement when needed, for example
`ryan-core[full]==26.12.28.1`.

## API and development

This repository owns the shared primitives used by the specialist packages. The [source API](src/ryan_core/functions/engineering_units.py) uses the `ryan_core` namespace.
[Ryan Tools](https://github.com/Chain-Frost/ryan-tools) owns full workflows, scripts, MCP integration and
legacy import compatibility. See the [compatibility map](https://github.com/Chain-Frost/ryan-tools/blob/main/repo-scripts/migration/compatibility-map.tsv)
for existing imports and their owners.

See [AGENTS.md](AGENTS.md) for installed-wheel validation and the
[CI workflow](.github/workflows/ryan-core-ci.yml) for exact job setup.
See [LICENSE](LICENSE) and [NOTICES.md](NOTICES.md) before redistribution.
