# ryan-core

Unit conversion, validation, file handling, ensemble statistics and process support. This is an isolated migration candidate for [Ryan Tools #449](https://github.com/Chain-Frost/ryan-tools/issues/449). It has no authorised public release.

## Use the local wheel

With Python 3.11–3.15, place the five trial wheels and their third-party dependencies in a local wheelhouse. Select only the features you need. Ryan Tools selects all package-managed features.

```console
python -m pip install --no-index --find-links ./wheelhouse "ryan-core==26.12.28.1"
```

```python
from ryan_core.functions.engineering_units import convert_value
assert convert_value(2500, 'L', 'm³') == 2.5
```

The base dependencies are loguru, pint>=0.25.2. Install `ryan-core[full]` for all package-managed profiles.

| Profile | Requirements |
|---|---|
| `statistics` | `numpy` |
| `dataframe` | `pandas` |
| `dashboard` | `colorama`, `rich`, `typing_extensions>=4.12` |
| `full` | `ryan-core[statistics,dataframe,dashboard]` |

Keep the unit registry and numerical contracts independent of applications. Never put a site-specific path map here. Statistics, data frames and dashboards belong in optional profiles.

## Validation and ownership

Run `python -m pytest tests` with the full installed wheel and pytest. Use the shared test-data checkout at revision `b7fca6986abb870564452c6ed8f886461e2e8a10` under `tests/test_data` for file discovery tests. Core tests also need psutil. GIS tests may require external GDAL bindings. Native tools are qualified separately. The complete installer, copied wrappers, MCP, embedded initialiser and orchestration remain with Ryan Tools.

See [LICENSE](LICENSE) and [NOTICES.md](NOTICES.md) before redistribution.
