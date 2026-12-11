# Judge setup noise: same judge, same text, temperature 0, different verdict

Does an LLM judge at temperature 0 give the same verdict when only its runtime setup changes? This folder holds
the experiment behind my LinkedIn article
[Same judge, same text, temperature 0: different verdict](https://www.linkedin.com/pulse/same-judge-text-temperature-0-different-verdict-oleksandr-zaika-jpqqc), with every command, script and result.

## What I tested

- **Answers under test:** 32 saved ShopBot answers
  ([`../deepeval-suite/answers-2026-11-27.json`](../deepeval-suite/answers-2026-11-27.json)), 1 per golden case,
  plus 6 hand-written probes with my PASS/FAIL labels (4 FAIL, 2 PASS) in
  [`../deepeval-suite/test_modes.py`](../deepeval-suite/test_modes.py). ShopBot is not called: only the judge runs.
- **Metrics:** the same Facts `GEval` (threshold 0.8) and `AnswerRelevancyMetric` (threshold 0.3) as the DeepEval
  suite ([`../deepeval-suite/suite.py`](../deepeval-suite/suite.py)). Probes get relevancy only.
- **3 judges, 3 repeats each:** Gemma 4 12B with all 48 layers on the GPU (`-ngl 999`), the same 12B with 24 of 48
  layers on the GPU (`-ngl 24`), and Claude Haiku 5.5 through the Claude Agent SDK. Per repeat: 32 answers × 2
  metrics + 6 probes × 1 metric = 70 results; × 3 repeats = 210 results per judge.
- **Fixed:** model file (exact Hugging Face commit and SHA256 below), llama.cpp build b11979 (commit `bf48103ad`),
  DeepEval 4.3.6, temperature 0, all other server flags, one laptop (RTX 3070 Ti Laptop GPU, 8 GB VRAM).

## Results

Full tables: [`results.md`](results.md). One row per case, judge, repeat and metric: [`results.csv`](results.csv)
(630 rows).

| Finding                                | Numbers                                                                                                            |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| Each 12B setup repeats itself          | 0 of 32 cases changed score in 3 repeats, on both setups, for both metrics                                         |
| Only `-ngl` changed                    | 6 of 64 case-metric pairs changed score; 1 verdict changed (case 29: Facts 0.70 FAIL → 0.80 PASS)                  |
| Haiku 5.5 (temperature can't be set)   | Facts score changed in 3 repeats on 21 of 32 cases, verdict on 1 of 32; relevancy score on 17 of 32 cases          |
| Probes vs my labels (relevancy, 0.3)   | Missed fails: 12B 3 of 4 on both setups, Haiku 1 of 4. False alarms: 0 of 2 for all 3 judges                       |
| Why `-ngl` changed case 29 (log-probs) | First 35 tokens identical; token 36: full GPU " from" 0.448 vs " as" 0.407, 24 layers " as" 0.429 vs " from" 0.417 |

Time for 32 answers × 3 repeats: 12B full GPU 768 s, 12B with 24 GPU layers 3133 s, Haiku 980 s.

## Files

| File                                                                                       | What it is                                                                                                                                |
| ------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------- |
| [`test_noise.py`](test_noise.py)                                                           | 32 saved answers × Facts + relevancy (imports the metrics from `../deepeval-suite/suite.py`)                                              |
| [`compare_judges.py`](compare_judges.py)                                                   | Reads the 6 saved DeepEval runs and writes `results.csv` and `results.md` (helper script, AI-assisted)                                    |
| [`logprob_probe.py`](logprob_probe.py)                                                     | Records the exact judge prompts, sends them to each setup with log-probs on, finds the first different token (helper script, AI-assisted) |
| [`logprob-prompts.json`](logprob-prompts.json)                                             | The 3 recorded judge prompts (case 29 Facts; polite probe relevancy, calls 1 and 2)                                                       |
| [`logprobs-full.json`](logprobs-full.json), [`logprobs-shared.json`](logprobs-shared.json) | Every output token with its top 5 alternatives, per setup                                                                                 |
| [`results.csv`](results.csv), [`results.md`](results.md)                                   | All 630 results and the summary tables                                                                                                    |
| [`pytest.ini`](pytest.ini)                                                                 | pytest setting for async tests                                                                                                            |

The raw DeepEval result files are not committed: they hold local paths. `results.csv` is the clean copy.

## Reproduce it

### 1. Get the exact judge model file

`-hf` in `llama-server` always loads the newest file in a Hugging Face repo, and `--offline` only works on a
machine that already has the file. So download the exact commit and check its hash:

```bash
../.venv/bin/pip install huggingface_hub     # gives the hf command
../.venv/bin/hf download google/gemma-4-12B-it-qat-q4_0-gguf gemma-4-12b-it-qat-q4_0.gguf \
  --revision 29d097773436b69ff9feafd636ab4cf873786537 --local-dir models
sha256sum models/gemma-4-12b-it-qat-q4_0.gguf
# expected: 93567e57a8fe10b23569b9d9ec38cd005deedf71e29477c421a4b83f418a538b
```

### 2. Run the 2 local judge setups (one at a time)

Use llama.cpp build b11979 or note your build: a different build can change scores too. The 2 commands differ only
in `-ngl`:

```bash
# A: all layers on the GPU
llama-server -m models/gemma-4-12b-it-qat-q4_0.gguf -fa on --jinja --temp 0 -ngl 999 \
  --parallel 1 --cache-ram 0 --no-mmproj -c 8192 --port 8081 --reasoning off

# B: 24 of 48 layers on the GPU
llama-server -m models/gemma-4-12b-it-qat-q4_0.gguf -fa on --jinja --temp 0 -ngl 24 \
  --parallel 1 --cache-ram 0 --no-mmproj -c 8192 --port 8081 --reasoning off
```

(On my laptop these are the `judge` and `judge-shared` modes of [`../scripts/start-servers.sh`](../scripts/start-servers.sh).)

With one server running, from this folder:

```bash
unset JUDGE
../.venv/bin/deepeval test run test_noise.py -r 3
cp .deepeval/.latest_test_run.json results-noise-full.json          # B: results-noise-shared.json
# the 6 probes live in the DeepEval suite: run them from there
cd ../deepeval-suite
../.venv/bin/deepeval test run test_modes.py -r 3 -- -k test_probe
cp .deepeval/.latest_test_run.json ../judge-setup-noise/results-noise-full-probes.json   # B: ...-shared-probes.json
cd ../judge-setup-noise
```

DeepEval saves the last run in `.deepeval/` of the folder you run from. These raw files are git-ignored.

### 3. Optional: Claude Haiku 5.5 as a third judge

Uses your Claude login through the Claude Agent SDK, about 530 calls for both runs. Unset `ANTHROPIC_API_KEY` first,
or the SDK bills that key ([`../deepeval-suite/haiku_judge.py`](../deepeval-suite/haiku_judge.py) refuses to run
while it is set).

```bash
export JUDGE=haiku
../.venv/bin/deepeval test run test_noise.py -r 3
cp .deepeval/.latest_test_run.json results-noise-haiku.json
cd ../deepeval-suite
../.venv/bin/deepeval test run test_modes.py -r 3 -- -k test_probe
cp .deepeval/.latest_test_run.json ../judge-setup-noise/results-noise-haiku-probes.json
cd ../judge-setup-noise
unset JUDGE
```

### 4. Compare, and find the token where the setups split

```bash
../.venv/bin/python compare_judges.py              # writes results.csv and results.md
# log-probs: capture runs once, on setup A (delete logprob-prompts.json to redo it)
../.venv/bin/python logprob_probe.py capture        # setup A running
../.venv/bin/python logprob_probe.py probe full     # setup A running
../.venv/bin/python logprob_probe.py probe shared   # setup B running
../.venv/bin/python logprob_probe.py compare full shared
```

If you skip the Haiku run, remove its line from `JUDGES` in `compare_judges.py`.

## Limits

- One laptop, one GPU, one local judge model, one runtime (llama.cpp).
- 32 saved answers without human labels, plus 6 probes labeled by one person.
- 3 repeats per judge: enough to show that the setup _can_ change a verdict, too few for a general rate.
- Haiku through the Claude Agent SDK on a subscription plan, not the API.
