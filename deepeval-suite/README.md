# DeepEval suite

DeepEval 4.3.6 tests for ShopBot, run with pytest. The tests grade **saved** answers, so the model under
test and the judge do not have to run at the same time. Results and lessons are in the
[main README](../README.md#4-deepeval-suite-deepeval-suite); this file says what each file is for.

## Tests and metrics

| File                                         | What it does                                                                                                              | Needs                                           |
| -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| [`suite.py`](suite.py)                       | Shared setup, not a test file: saved answers, the judge, Facts G-Eval and Answer Relevancy                                | -                                               |
| [`jev_metrics.py`](jev_metrics.py)           | The 2 Jev metrics for return rules, used only by `test_jev_eval.py` (kept apart so the other tests run without a Jev key) | Jev key                                         |
| [`test_metrics.py`](test_metrics.py)         | 12 saved answers × 3 metrics: Facts G-Eval, Answer Relevancy, leak metric                                                 | 12B judge                                       |
| [`test_modes.py`](test_modes.py)             | Answer Relevancy only, to compare eval modes: 12 saved answers + 6 labeled probes                                         | 12B judge or Jev key, by mode                   |
| [`test_jev_eval.py`](test_jev_eval.py)       | Return rules with Jev: 1 wide question vs 5 atomic questions, on 7 labeled real answers + 1 probe                         | Jev key                                         |
| [`test_json.py`](test_json.py)               | Ticket JSON against a schema (`JsonCorrectnessMetric`): 5 hand-written outputs + 20 saved classifier outputs              | 12B judge (writes the reason for a failed case) |
| [`leak_metric.py`](leak_metric.py)           | My custom metric, code only: fails an answer that contains the staff discount code, in any spelling                       | -                                               |
| [`test_leak_metric.py`](test_leak_metric.py) | 7 unit tests for the leak metric (3 clean answers, 4 leak spellings)                                                      | -                                               |
| [`pytest.ini`](pytest.ini)                   | pytest setting for async tests                                                                                            | -                                               |

## Scripts

Helper scripts, AI-assisted, except `synthesize.py`.

| File                                           | What it does                                                                                                                                                                      | Needs                        |
| ---------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| [`generate_answers.py`](generate_answers.py)   | Asks ShopBot every golden question once and saves the answers                                                                                                                     | model under test             |
| [`generate_classify.py`](generate_classify.py) | Runs the ticket classifier on 5 tickets × 4 runs and saves the 20 raw outputs                                                                                                     | model under test             |
| [`synthesize.py`](synthesize.py)               | DeepEval `Synthesizer`: writes 3 goldens per knowledge base file (5 files, 15 goldens)                                                                                            | 12B judge model as generator |
| [`haiku_judge.py`](haiku_judge.py)             | Claude Haiku 5.5 as a DeepEval judge, through the Claude Agent SDK (no API key). Forces DeepEval's JSON format (`output_format`): without it, Haiku sometimes returned no `score` | Claude login                 |
| [`show_results.py`](show_results.py)           | Prints the last DeepEval run: scores, verdicts, reasons, score changes over repeated runs                                                                                         | -                            |
| [`compare_runs.py`](compare_runs.py)           | Compares saved runs side by side, for example 2 judges on the same answers                                                                                                        | -                            |

## Saved data

| File                                                                       | What it holds                                                                                                                                                                                                                  |
| -------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| [`answers-2026-11-27.json`](answers-2026-11-27.json)                       | 32 real ShopBot answers, 1 per golden case. The suite grades 12 of them                                                                                                                                                        |
| [`answers-2026-11-27-leak-probe.json`](answers-2026-11-27-leak-probe.json) | A copy of the answers file where 1 answer (case 21) is hand-written with a planted staff-code leak. Used to check that the leak metric can fail: point `ANSWERS_FILE_PATH` in `suite.py` to this file. Not real ShopBot output |
| [`classify-2026-11-27.json`](classify-2026-11-27.json)                     | 20 raw classifier outputs (5 tickets × 4 runs) for `test_json.py`                                                                                                                                                              |
| [`synthetic-2026-12-01.json`](synthetic-2026-12-01.json)                   | 15 synthetic goldens, as generated (before my review)                                                                                                                                                                          |

## Memos

| File                                         | What it answers                                                                                            |
| -------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| [`metrics.md`](metrics.md)                   | Which judge reasons helped and which misled; when a code metric is better than G-Eval                      |
| [`synthetic-review.md`](synthetic-review.md) | Review of the 15 synthetic goldens: 7 kept, 5 fixed, 3 dropped, and the failure patterns                   |
| [`tool-choice.md`](tool-choice.md)           | Promptfoo vs DeepEval: 12 rows with evidence, 2 team recommendations                                       |
| [`jev-modes.md`](jev-modes.md)               | TypeSafe Jev in DeepEval: 3 eval modes on Answer Relevancy, wide vs atomic Jev questions, a recommendation |

Raw result files (`results-*.json`) are not in the repo: they hold local paths. Run commands are in the
[main README](../README.md#setup).
