# Scope

Relevancy (with 3 modes support: llm, hybrid and system_one) and JevEval metrics.

# Eval modes, Answer Relevancy (18 labeled cases: 4 FAIL, 14 PASS; 3 runs each)

| Mode        | Agree (of 18) | Missed fails (of 4) | False alarms (of 14) | Score changes over 3 runs (12 saved answers) | Time (36 results)                                | Cost (36 results) |
| ----------- | ------------- | ------------------- | -------------------- | -------------------------------------------- | ------------------------------------------------ | ----------------- |
| llm (12B)   | 15            | 3 (trail, B, worn)  | 0                    | 0 cases                                      | 214 s                                            | $0                |
| llm (Haiku) | 17            | 1 (worn)            | 0                    | 6 cases, by up to 0.33                       | 478 s (54 results) or 319 s scaled to 36 results | $0 (Pro)          |
| hybrid      | 16            | 2 (B, worn)         | 0                    | 1 case, by 0.25                              | 127 s                                            | $0.00083          |
| system_one  | 18            | 0                   | 0                    | 12 cases, by ≤ 0.03                          | 5 s                                              | $0.00069          |

# JevEval for return answers (7 real answers, labeled; 3 runs)

| Metric                      | Matches with my labels                                    | Can you see why it failed?          |
| --------------------------- | ----------------------------------------------------------- | ----------------------------------- |
| Wide (1 question, whole KB) | 4 of 7 case verdicts                                        | no                                  |
| Atomic (5 rules, no KB)     | 30 of 35 rule decisions; 4 of 7 verdicts (case 11 unstable) | yes, each disagreement names a rule |

# Mapping

How the 5 atomic rule questions (Return rules metric) map to the M02 failure categories ([`error-analysis.md`](../golden-set/error-analysis.md)).

| Rule question                                                 | M02 failure categories it catches                                                        | Example from this step                                          |
| ------------------------------------------------------------- | ---------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| 1 Return window (30 days; Summit 60)                          | missed boundary (30 vs 60 days); missed rule exception (Summit 60)                       | case 28: "partly": 30 days stated, Summit 60 missing            |
| 2 Opened electronics (15% fee, unless defective)              | financial mismatch (the 15% fee); missed rule exception ("unless defective")             | case 2: fee question, 15% fee not stated (my label: missing)    |
| 3 Final Sale (no returns or exchanges)                        | missed rule exception (no exception for Summit members)                                  | case 11: stated, Summit window does not override it             |
| 4 Return shipping (free for Summit and defective; else $6.95) | financial mismatch ($6.95 deducted); missed rule exception (free for Summit / defective) | case 2: "partly": Summit free + $6.95 stated, defective missing |
| 5 Gift returns (store credit to the recipient)                | financial mismatch (where the money goes)                                                | case 19: stated                                                 |
| X Condition (items must be unused, with original tags)        | incomplete answer (missing item condition)                                               | case X: Can I exchange worn item?                               |

**Options:**

- "states only part of it" (0.5) catches **incomplete answer**: the main fact is there, a condition is missing.
- "does not state it" (0.0) catches **missed rule exception** when the whole rule is skipped.

**Not covered by this metric:**

- missed human escalation (case 28 needs its own check)
- contradictory information (an answer can state the rule and also contradict it)
- a rule stated with a **wrong value** (no option for "states it wrongly"; financial mismatch only partly covered)
- return rules outside the 5 (condition, refunds timing, exchanges, how to start a return)

# Known limits

Hybrid mode has the following pass rule, Jev score:

- < 0.35 is no
- 0.35 - 0.65 is borderline, but considered as yes
- \> 0.65 is yes

  When Jev provides probability 0.35 to 0.65 - it is unsure, and DeepEval considers it as yes, that is a risk of missed fails.

# Recommendation

## AnswerRelevancyMetric

Use Jev in `AnswerRelevancyMetric` in `system_one` mode, after calibration. Locally, and on CI. In `system_one` mode, it is super quick - just 5 seconds for 36 runs and cheap $0.00069.
Noise is 0.03 - scores change by up to 0.03 between runs.
Agreed on 18 rows, but we need to calculate Kappa to see if it agreed by luck or no.
Additionally, it would be good to run it on big labeled datasets and measure the results.

### PR checks

system_one mode, because of fast performance, low cost, low noise, 18 of 18 labeled cases agree. Reduced dataset.

### Nightly runs

Same grader as PR checks, on the full labeled set (PR runs a smaller subset to keep the wait short).
Different graders on PR and nightly would disagree with each other, and the team would chase judge differences instead of bot bugs.

## JevEval

Jev as a fact checker looks to be usable with carefully created and tuned atomic rubrics. Regular wide rubrics with Jev make it as a black box returning un argumented answers.
Consider using Jev with `JevEval` metrics for llm as a judge, but with atomic graders and tuning. This may require several days to setup and tune.
Jev with `JevEval` and regular wide rubrics is hard to maintain - it is just unclear why it provides corresponding scores.

It would be good to explore if we can introduce weighted scores with JevEval and atomic rubrics, same as we did in Promptfoo with JS logic to calculate the final result based on the atomic scores.
For example, `Choice` question supports passing `weight=` parameter, that adjusts the rule count.

Implementing custom metrics based on Jev responses is also possible - after measure(), the metric has score_breakdown, a list with each question's value and whether it applied.
A small custom metric (as in M05.4 leak_metric.py) can read it and apply any rule. For example: "fail if any rule is 'does not state it', whatever the average".

LLM is a good base to start, it provides more clear reasons and will be easier to calibrate, tune, debug the issues.
So the quicker solution - use regular LLM with GEval metric. Models with configurable temperature are preferred, you will have less noise between the runs.

## PR checks

At the current state, use LLM because of clear and debuggable reasons. Reduced dataset to achieve reasonable evals run time for PR checks. For example 10-20 minutes.

## Nightly runs

Same grader as PR checks, on the full labeled set (PR runs a smaller subset to keep the wait short).
Different graders on PR and nightly would disagree with each other, and the team would chase judge differences instead of bot bugs.
