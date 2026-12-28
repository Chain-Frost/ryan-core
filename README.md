# ryan-engineering-core

Unit conversion, validation, file handling, ensemble statistics and process support. This is a local migration rehearsal derived from Chain-Frost/ryan-tools at 28ea377a. It has no supported public release.

Import `ryan_core` from Python 3.11 or later. Install the local wheel with its declared dependencies in a clean environment. Run `python -m pytest --import-mode=importlib tests` against the installed package. GDAL features require the corresponding native runtime and Python bindings. Ryan Tools owns the end-user scripts, orchestration and complete installation.

## Included modules

- `ryan_core.functions.configuration_fields`
- `ryan_core.functions.csv_safety`
- `ryan_core.functions.dashboard_workflow`
- `ryan_core.functions.dataframe_helpers`
- `ryan_core.functions.engineering_units`
- `ryan_core.functions.ensemble_settings`
- `ryan_core.functions.ensemble_statistics`
- `ryan_core.functions.file_metadata`
- `ryan_core.functions.file_publication`
- `ryan_core.functions.file_utils`
- `ryan_core.functions.file_verification`
- `ryan_core.functions.live_dashboard`
- `ryan_core.functions.loguru_helpers`
- `ryan_core.functions.multiprocessing_helpers`
- `ryan_core.functions.numeric_validation`
- `ryan_core.functions.pandas.median_calc`
- `ryan_core.functions.path_stuff`
- `ryan_core.functions.project_criteria`

## Reproducing the trial

Use the accepted PyTUFLOW build from Ryan Tools at revision 14b4bc08fe016c1f5af28be49954008a56d23e64 for integration tests that exercise the batch validation API. Some tests require the shared Ryan Tools test data at commit b7fca6986abb870564452c6ed8f886461e2e8a10 under tests/test_data. Keep that data outside distributions. Native ASC_to_ASC and Windows-only checks remain separate.
