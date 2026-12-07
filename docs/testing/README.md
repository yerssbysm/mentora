# Testing (Section 7 of the documentation)

## Usability testing with real users (5 December 2026)

[`Mentora_usability_testing_results.xlsx`](Mentora_usability_testing_results.xlsx): moderated test of all 22 user tasks with 5 students who did not take part in development (laptop and their own phones, EN / RU / KZ interface). Names are published with the participants' consent.

| Sheet | What it shows |
|---|---|
| Participants | group, device, language, date and SUS score of each participant |
| Task results | Success / With help / Failed / N/A per task and participant, success rate, average time, notes |
| Problems | 67 problems (3 Critical, 16 Major, 48 Minor) with category, tags and the decision (fix before release / backlog) |
| SUS | answers to the 10 SUS statements; scores 72.5, 82.5, 47.5, 70, 67.5, average 68 (target 70) |

Result: 97 of 108 task attempts completed without help (90%, target 80%).

## Automated tests (7 December 2026)

| File | What it shows |
|---|---|
| `run_unit.png`, `test_unit_output.txt` | unit tests for all 22 user stories: 39 of 39 passed (`python -m unittest -v test_unit`) |
| `run_sprint7.png`, `test_sprint7_output.txt` | acceptance (Given / When / Then), end-to-end and regression checks: 77 of 77 passed (`python test_sprint7.py`) |

Test code: [`test_unit.py`](../../test_unit.py), [`test_sprint4.py`](../../test_sprint4.py) … [`test_sprint7.py`](../../test_sprint7.py), [`check_mobile.py`](../../check_mobile.py). Bug log: [`BUG_LOG.md`](../../BUG_LOG.md).
