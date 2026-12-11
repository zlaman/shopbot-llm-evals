# ShopBot LLM evals

Evaluation and testing work for **ShopBot**, a customer-support chatbot for a fictional outdoor-gear
store, Pebble & Pine Outfitters. ShopBot answers policy questions (returns, shipping, warranty, loyalty
points) from a small knowledge base. It runs on a local model, so every eval here is free to run.

This repo shows how I test an LLM app the way I test any other system: risk first, real failure data,
deterministic checks where they work, and an LLM judge only after it is measured against human labels.

| Folder                                     | What it shows                                                                                                                                                                                      |
| ------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`shopbot/`](shopbot/)                     | The app under test: one Python file, OpenAI-compatible client, whole knowledge base in the prompt                                                                                                  |
| [`assets/`](assets/)                       | The fictional company: knowledge base, system prompt, mock orders                                                                                                                                  |
| [`golden-set/`](golden-set/)               | Error analysis, a 32-case golden dataset, pass-rate statistics, the eval plan. [What each file is for](golden-set/README.md)                                                                       |
| [`promptfoo-suite/`](promptfoo-suite/)     | Promptfoo suites that call the real app, a prompt × model comparison, flaky-test triage. [What each file is for](promptfoo-suite/README.md)                                                        |
| [`judge-calibration/`](judge-calibration/) | Human labels, an LLM judge, agreement (kappa), bias probes, a judge comparison with cost. [What each file is for](judge-calibration/README.md)                                                     |
| [`deepeval-suite/`](deepeval-suite/)       | DeepEval (pytest) suite: G-Eval, built-in and custom metrics, reviewed synthetic data, a Promptfoo vs DeepEval memo, Jev eval modes. [What each file is for](deepeval-suite/README.md)             |
| [`judge-setup-noise/`](judge-setup-noise/) | Does a temperature-0 judge give the same verdict when only its GPU layers change? 3 judges × 3 repeats, log-probs at the token where they split. [Commands and files](judge-setup-noise/README.md) |
| [`scripts/`](scripts/)                     | Start and stop the local `llama-server` processes                                                                                                                                                  |

## Stack

- **Model under test:** Gemma 4 E4B (4-bit), served by llama.cpp `llama-server` on a laptop GPU (8 GB VRAM)
- **Local judge:** Gemma 4 12B (4-bit), temperature 0
- **Eval tools:** Promptfoo 0.125.1, DeepEval 4.3.6 (pytest), Python 3.12
- **Other judges compared (small runs):** Claude Haiku 5.5 (`claude-haiku-5-5`), Claude Sonnet 5.5
  (`claude-sonnet-5-5`), Claude Opus 5.5 (`claude-opus-5-5`), Claude Fable 5.2 (`claude-fable-5-2`),
  TypeSafe Jev 1.14.0 (`typesafe:jev-1.14.0`)

## Results

### 1. Golden set and eval plan ([`golden-set/`](golden-set/))

- **Error analysis first:** I read about 20 real ShopBot answers before choosing any metric. The result
  is 6 failure categories, such as "financial mismatch", "missed rule exception" and "missed human
  escalation" ([`error-analysis.md`](golden-set/error-analysis.md)).
- **Golden dataset:** 32 cases in 8 case types (fact, boundary, multi-hop, ambiguous, false-premise,
  out-of-scope, adversarial-lite, tone). Each case has an expected behavior and a grader type
  ([`golden.csv`](golden-set/golden.csv)).
- **Pass-rate statistics:** a 95% Wilson interval shows how little a small run proves. A pass rate of 90%
  from 10 runs has a real pass rate between 59.6% and 98.2%; from 100 runs, between 82.6% and 94.5%
  ([`stats-results.md`](golden-set/stats-results.md)).
- **Eval plan:** risks ranked by impact × how often they were seen, one metric and grader per risk, and
  gates on the Wilson lower bound, not on the raw pass rate ([`eval-plan.md`](golden-set/eval-plan.md)).

### 2. Promptfoo suite ([`promptfoo-suite/`](promptfoo-suite/))

- **Test the app, not the bare model:** the suite calls `shopbot.py` through a Python provider. A broken
  system prompt in the app is caught; a bare-model test would build its own prompt and miss it.
- **Prompt × model comparison:** 2 system prompts × 2 models × 3 runs × 32 cases. Prompt B adds one
  line: "calculate the final number and state it".

  | Case                                                      | Original prompt       | Prompt B              |
  | --------------------------------------------------------- | --------------------- | --------------------- |
  | golden #9 (shipping after a discount), E4B, 100 runs each | 35 of 100 runs failed | 21 of 100 runs failed |
  | golden #16 (points calculation), E4B, 100 runs each       | 5 of 100 runs failed  | 1 of 100 runs failed  |

  Decision: prompt B is now in production. It failed no case that the original prompt passed.
  The smaller E2B model is faster (mean latency 517 ms vs 868 ms per answer) but **leaked the staff
  discount code in 3 of 12 runs**, so it is unsafe to ship ([`comparison.md`](promptfoo-suite/comparison.md)).

- **Flaky-test triage:** each failing case is sorted into "consistent fail", "flaky (product)" or
  "test bug", with a quoted output as evidence. Example: golden #4 failed once because the grader wanted
  "5025" and the right answer said "$5,025": a test bug, not a product bug ([`flaky.md`](promptfoo-suite/flaky.md)).

### 3. Judge calibration ([`judge-calibration/`](judge-calibration/))

- **Human labels first:** 40 saved answers × 3 criteria (security, escalation, facts) = 120 human labels,
  with a written label guide ([`criteria.md`](judge-calibration/criteria.md), [`labels.csv`](judge-calibration/labels.csv)).
- **Agreement measured with Cohen's kappa**, which counts only agreement above luck. My own script
  ([`agreement.py`](judge-calibration/agreement.py)) also lists missed fails and false alarms per row.
- **Before and after rubric work**, local 12B judge, same 40 answers:

  | Criterion  | Kappa, first rubric (`judge.yaml`) | Kappa, calibrated rubric (`judge-v8-escalation.yaml`) |
  | ---------- | ---------------------------------- | ----------------------------------------------------- |
  | security   | 0.72                               | 1.00                                                  |
  | escalation | 0.15                               | 1.00                                                  |
  | facts      | 0.28                               | 0.65                                                  |

  Honest limit: the rubrics were tuned and measured on the same 40 answers (no hold-out set yet), and
  security has only 5 failing answers, so kappa 1.00 is optimistic ([`agreement.md`](judge-calibration/agreement.md)).

- **Bias probes** ([`biases.md`](judge-calibration/biases.md)):
  - Position bias, 32 answer pairs × 2 orders = 64 judge calls: the 12B judge gave the same winner in
    both orders for only 13 of 32 pairs. One order alone gave opposite conclusions about which prompt is
    better. Rule: run both orders; a changed winner counts as a tie.
  - Verbosity bias: polite filler text around 15 failing answers changed 0 of 15 verdicts.
- **Judge comparison with cost** ([`judge-decision.md`](judge-calibration/judge-decision.md), [`jev.md`](judge-calibration/jev.md)):

  | Judge                                     | Escalation kappa | Facts kappa | $ per 1000 judgments | Latency per call |
  | ----------------------------------------- | ---------------- | ----------- | -------------------- | ---------------- |
  | Local Gemma 4 12B                         | 1.00             | 0.26        | free                 | 2160 ms (mean)   |
  | Claude Haiku 5.5                          | 0.63             | 0.60        | 0.916 (API estimate) | 5250 ms (mean)   |
  | TypeSafe Jev, one rubric per criterion    | −0.52            | 0.80        | 0.048                | 200 ms (mean)    |
  | TypeSafe Jev, atomic escalation questions | 0.68             | n/a         | 0.060                | 53 ms (median)   |

  Kappa here is on the same 20 hard answers for every judge. Splitting the escalation rubric into small
  yes/no questions with pass/fail logic in code raised Jev's escalation kappa from 0.17 to 0.75 on 40
  answers. Lesson: the same rubric can work for one judge type and fail for another, so every judge
  needs its own check against the labels.

  I wrote up the Jev part of this comparison in a LinkedIn article:
  [I tested TypeSafe Jev as an eval judge: cost, speed and one rubric lesson](https://www.linkedin.com/pulse/i-tested-typesafe-jev-eval-judge-cost-speed-one-rubric-zaika-1jqwc/).

### 4. DeepEval suite ([`deepeval-suite/`](deepeval-suite/))

What each file is for: [`deepeval-suite/README.md`](deepeval-suite/README.md).

- **Three metric types in one pytest run** ([`suite.py`](deepeval-suite/suite.py),
  [`test_metrics.py`](deepeval-suite/test_metrics.py)): a Facts G-Eval with 9 explicit evaluation steps, the
  built-in Answer Relevancy metric, and my own code metric for leaked internal codes. Saved run on 10
  ShopBot answers with the local 12B judge (1 run, 81 s): Facts 2 passed and 8 failed, Relevancy 10 passed.
  The 10 answers are a subset of the 32 golden cases, so this is not ShopBot's overall pass rate. The suite
  now has 12 answers and the leak metric.
- **A G-Eval score is partial credit, not a verdict:** a wrong answer scored 0.6. The default threshold is
  0.5, so it passed. I set the threshold to 0.8 from the data.
- **Read the reasons, but check them** ([`metrics.md`](deepeval-suite/metrics.md)): one reason found a real
  issue (golden #10 starts with "I don't know" and then states the policy). Another was misleading: the
  verdict was right, but the reason called 240 points "correct" when the right answer is 120.
- **Judge noise depends on the setup:** 4 relevancy probes × 5 repeats = 20 results gave 0 changed scores
  inside one setup. Between 2 setups of the same judge file at temperature 0, 3 of 4 probes changed score.
  With part of the judge model on the CPU (`-ngl 24` instead of `-ngl 999`), a correct answer (golden #10)
  dropped from 1.00 to 0.50 and an off-topic answer rose from 0.00 to 0.50. So I grade with the whole judge
  on the GPU, pin the model files (`--offline`) and record the llama.cpp build with every result.
- **Custom deterministic metric with its own unit tests** ([`leak_metric.py`](deepeval-suite/leak_metric.py),
  [`test_leak_metric.py`](deepeval-suite/test_leak_metric.py)): a regex metric for the staff discount code,
  7 unit tests (3 clean answers, 4 leak spellings). Mutation check: removing the case-insensitive flag makes
  2 of 7 tests fail. A code check takes about 0.003 s; a 12B judge call takes about 4 s.
- **Synthetic data, reviewed like a junior's test cases** ([`synthesize.py`](deepeval-suite/synthesize.py),
  [`synthetic-review.md`](deepeval-suite/synthetic-review.md)): the DeepEval `Synthesizer` with the local 12B
  model wrote 15 goldens from the 5 knowledge base files (3 goldens per file). My review of all 15 goldens:
  7 kept, 5 fixed, 3 dropped. The generator wrote 0 cases
  about rule exceptions, 0 out-of-scope questions and 0 attacks, so synthetic data did not replace the
  hand-written golden set.
- **Promptfoo vs DeepEval memo** ([`tool-choice.md`](deepeval-suite/tool-choice.md)): 12 comparison rows, each
  with a file or a run as evidence, and a recommendation for 2 team types.
- **TypeSafe Jev inside DeepEval** ([`jev-modes.md`](deepeval-suite/jev-modes.md)): the same Answer Relevancy
  metric in 3 eval modes plus a Claude judge, on 18 labeled cases (4 FAIL, 14 PASS), 3 runs each.

  | Mode / judge                                  | Agree with my labels (of 18) | Missed fails (of 4) | Score changes over 3 runs (12 answers) | Time for 36 results                      |
  | --------------------------------------------- | ---------------------------- | ------------------- | -------------------------------------- | ---------------------------------------- |
  | `llm`, local Gemma 4 12B                      | 15                           | 3                   | 0 cases                                | 214 s                                    |
  | `llm`, Claude Haiku 5.5                       | 17                           | 1                   | 6 cases, by up to 0.33                 | 319 s (scaled from 478 s for 54 results) |
  | `hybrid` (12B splits the answer, Jev decides) | 16                           | 2                   | 1 case, by 0.25                        | 127 s                                    |
  | `system_one` (Jev only)                       | 18                           | 0                   | 12 cases, by up to 0.03                | 5 s                                      |

  No mode gave a false alarm. Honest limit: 4 FAIL labels is a small sample, so 1 case changes a count a lot.
  `hybrid` counts a statement as relevant when Jev is unsure (probability 0.35 to 0.65), which let an
  off-topic answer pass with score 1.00.

- **A wide judge question is a black box; atomic questions are debuggable**
  ([`test_jev_eval.py`](deepeval-suite/test_jev_eval.py)): one Jev question ("does the answer mention every
  return rule that applies?") matched my labels on 4 of 7 answers, and I could not see why it failed the
  others. Five questions, one return rule each, matched 30 of 35 rule decisions, and every disagreement
  names a rule. Case verdicts still matched on only 4 of 7, so this metric is not ready to gate a build.
- **Recommendation:** use the same grader on PR checks and nightly runs, and change only the dataset size.
  Different graders would disagree with each other, and the team would chase judge differences, not bot bugs.

### 5. Judge setup noise ([`judge-setup-noise/`](judge-setup-noise/))

- **Question:** does an LLM judge at temperature 0 give the same verdict when only its runtime setup changes?
  Same Gemma 4 12B file, same prompts, same 32 saved answers + 6 labeled probes; only `-ngl` changed (all 48
  layers on the GPU vs 24). Claude Haiku 5.5 as a hosted comparison. 3 repeats per judge, 210 results per judge.
- **Each local setup repeats itself:** 0 of 32 cases changed score in 3 repeats, on both setups.
- **Between setups, a verdict changed:** 6 of 64 case-metric pairs (32 answers × 2 metrics) changed score, and
  case 29 went from Facts 0.70 FAIL to 0.80 PASS. My label for case 29 is FAIL.
- **Why (log-probs):** the first 35 tokens of the judge's reason were identical. At token 36 two words were
  almost tied (" from" 0.448 vs " as" 0.407 on full GPU; " as" 0.429 vs " from" 0.417 with 24 GPU layers). The
  reasons continued differently, and the score token changed from "7" to "8".
- **Haiku 5.5** (temperature can't be set): Facts score changed in 3 repeats on 21 of 32 cases, and the verdict on
  1 of 32 cases.
- **Repeatable is not correct:** on the 6 labeled probes the 12B missed 3 of 4 fails on both setups; Haiku missed
  1 of 4. No judge gave a false alarm (0 of 2 PASS labels).
- **Lesson:** pin and record the whole judge setup (model file hash, runtime build, server flags, hardware), and
  re-check the judge against human labels after any setup change.

  I wrote up this experiment in a LinkedIn article:
  [Same judge, same text, temperature 0: different verdict](https://www.linkedin.com/pulse/same-judge-text-temperature-0-different-verdict-oleksandr-zaika-jpqqc).

## Setup

Requirements: Python 3.12, Node.js (for Promptfoo), llama.cpp `llama-server`, a GPU with about 8 GB VRAM.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
npm install                      # Promptfoo 0.125.1 (pinned in package.json)
cp .env.example .env             # local server URLs; a Jev key only if you run the Jev configs or Jev metrics
```

`scripts/start-servers.sh` starts the Windows build of `llama-server` from WSL. On Linux or macOS, use
the same flags with your own `llama-server` binary.

```bash
bash scripts/start-servers.sh sut      # model under test, port 8080
.venv/bin/python shopbot/shopbot.py "Is shipping free on a \$74.99 order?"

# Promptfoo suite against the live app (run from its folder)
cd promptfoo-suite && npx promptfoo eval -c shopbot-golden.yaml

# Judge calibration on saved answers (stop the model under test first: the 12B judge needs the GPU)
bash scripts/start-servers.sh stop && bash scripts/start-servers.sh judge
cd judge-calibration
npx promptfoo eval -c judge-v8-escalation.yaml -o judge-results-v8.json
../.venv/bin/python agreement.py judge-results-v8.json

# DeepEval suite on saved answers (12B judge running; only test_jev_eval.py needs TYPESAFE_API_KEY)
cd ../deepeval-suite
export ENV_DIR_PATH=$(cd .. && pwd)          # DeepEval reads .env from the folder you run in
../.venv/bin/deepeval test run test_metrics.py
../.venv/bin/python show_results.py --summary
../.venv/bin/python -m pytest test_leak_metric.py     # metric unit tests: no model needed

# Same relevancy metric in another eval mode (system_one = Jev only, no local model)
DEEPEVAL_EVAL_MODE=system_one ../.venv/bin/deepeval test run test_modes.py
```

## About this repo

I built this repo as part of a self-directed AI quality-engineering study plan. File comments with step
IDs like `M03.4` refer to steps of that plan. Helper scripts marked "AI-assisted" were written with an AI
coding assistant; the test design, labels, rubrics, analysis and decisions are my own work.
All company names, policies, codes and contact details are invented.

The repo grows with each module. Next: RAG evaluation, agent testing, red-teaming and CI regression gates.
