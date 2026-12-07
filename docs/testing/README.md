# Testing (Section 7 of the documentation)

Test runs of 7 December 2026:

| File | What it shows |
|---|---|
| `run_unit.png`, `test_unit_output.txt` | unit tests for all 22 user stories: 39 of 39 passed (`python -m unittest -v test_unit`) |
| `run_sprint7.png`, `test_sprint7_output.txt` | acceptance (Given / When / Then), end-to-end and regression checks: 77 of 77 passed (`python test_sprint7.py`) |

Test code: [`test_unit.py`](../../test_unit.py), [`test_sprint4.py`](../../test_sprint4.py) … [`test_sprint7.py`](../../test_sprint7.py), [`check_mobile.py`](../../check_mobile.py). Bug log: [`BUG_LOG.md`](../../BUG_LOG.md).
