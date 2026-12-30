# ryan-core development

## Package requirements

- Keep the unit registry, validation and file utilities independent of application configuration and site-specific path mappings.
- Preserve unit definitions, numerical tolerances, exception behavior and file ordering. Keep Pint in the base installation and import it only for scaled conversions. Loguru, percentiles, data frames and dashboards have separate extras.
- Run the base smoke test independently of optional dependencies. For file discovery, use the pinned test-data revision documented below.

## Shared development requirements

- Write Python 3.11-compatible code. Use built-in generics, explicit units and typed public functions.
- Keep imports independent of `ryan_library`. Put shared primitives in `ryan_core`. Ryan Tools owns compatibility shims and full workflows. Check the [API manifest guidance](https://github.com/Chain-Frost/ryan-tools/blob/main/repo-scripts/migration/API.md) and [compatibility map](https://github.com/Chain-Frost/ryan-tools/blob/main/repo-scripts/migration/compatibility-map.tsv) before changing a supported API.
- Keep diagnostics and provenance. Document changes to invalid-input behavior, output schemas or ordering.
- Preserve imported history and use squash merges for subsequent pull requests. Publication requires explicit authorization.

## Validate changes

Use the [CI workflow](.github/workflows/ryan-core-ci.yml) for the exact setup and
dependency pins. From the repository root, run the style and wheel checks.

```console
ruff check src tests ci
ruff format --check src tests ci
python -m build --wheel
python -m twine check --strict dist/*
python ci/policy.py ryan-core --wheel
python -I -S ci/stdlib_smoke.py
```

Install the built base wheel in a clean environment and check the installed package.

```console
python -m pip check
python -I ci/smoke.py
```

In a separate clean runtime environment, install the built wheel with `[full]`,
`pytest`, `hypothesis` and `psutil`. The runtime suite uses the pinned test-only checkout below for file discovery. Do not include it in installs or wheel contents.

```console
git clone https://github.com/Chain-Frost/ryan-tools-test-data.git tests/test_data
git -C tests/test_data checkout --detach b7fca6986abb870564452c6ed8f886461e2e8a10
```

```console
python -m pip check
python -I ci/smoke.py --full
python -m pytest -q tests
```

Run the installed runtime checks on Windows Python 3.11 and 3.15 and Ubuntu
Python 3.13 as configured in CI. Exercise affected Ryan Tools compatibility
imports in the installed consumer when changing the supported API.

Run strict typing on Python 3.14. Install the typing dependencies and versions from the workflow’s Strict typing job.

```console
pyright --project ci/pyrightconfig.json
```

## Scientific docstrings

Follow the [shared NumPy documentation standard](https://github.com/Chain-Frost/ryan-tools/blob/main/docs/DEVELOPMENT_GUIDE.md#scientific-documentation-standard).
Document only applicable units, assumptions, evidence, bounds and result interpretation.
Update the API and passing example minimums when expanding the reviewed scope.
Keep deterministic examples small and use regression tests for numerical qualification.
Add import-safe modules to both the scientific-docstrings list in pyproject.toml and the Ruff NumPy
scope in ruff.toml. The pinned specialist runtime action checks public functions and runs those
examples against the installed wheel once on Windows Python 3.11. Keep numpydoc out of runtime extras.
