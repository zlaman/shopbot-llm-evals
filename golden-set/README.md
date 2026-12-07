# Golden set and eval plan

Error analysis on real ShopBot answers, the golden dataset built from it, pass-rate statistics and the eval
plan. Results are in the [main README](../README.md#1-golden-set-and-eval-plan-golden-set); this file says
what each file is for.

## My work

| File                                     | What it is                                                                                                                                                                                            |
| ---------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`questions.txt`](questions.txt)         | 15 questions I wrote for the first look at ShopBot, in 5 groups (easy, combinations, off topic, vague, boundary)                                                                                      |
| [`error-analysis.md`](error-analysis.md) | The 15 questions with ShopBot's answers and my note on each, then the 6 failure categories with counts                                                                                                |
| [`golden.csv`](golden.csv)               | The golden dataset: 32 cases in 8 case types. Each case has the question, the failure category it targets, the expected behavior, the grader type, and the strings a code check must or must not find |
| [`stats.py`](stats.py)                   | 95% Wilson interval for a pass rate, and a simulation: in how many of 2000 simulated builds a drop in the pass rate is caught                                                                         |
| [`stats-results.md`](stats-results.md)   | The numbers from `stats.py` and what they mean for the size of a run                                                                                                                                  |
| [`eval-plan.md`](eval-plan.md)           | The test strategy: risks ranked, one metric and grader per risk, the dataset and how it grows, the gates                                                                                              |

## Helper script and saved data

| File                                   | What it is                                                                                                                                                    |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`run_questions.py`](run_questions.py) | Helper script, AI-assisted: asks ShopBot each question from `questions.txt` once and writes the notes template and `answers.json`. Needs the model under test |
| [`answers.json`](answers.json)         | The 15 raw answers from that run (2026-11-04), kept so later work can compare against them                                                                    |

Other folders read `golden.csv`: [`promptfoo-suite/golden_tests.py`](../promptfoo-suite/golden_tests.py)
and [`deepeval-suite/suite.py`](../deepeval-suite/suite.py).
