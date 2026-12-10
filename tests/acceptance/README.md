# Acceptance tests

Black-box checks of pipeline outputs (files, CSV headers/rows, cross-file consistency, exit codes).
Each test names its REQ ID in its function name, e.g. `test_REQ_007_summary_matches_lizard`,
so slices can select them with `pytest -k "REQ_007"`. Use the `pipeline` fixture from `tests/conftest.py`.
