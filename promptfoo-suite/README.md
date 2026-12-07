# Promptfoo suite

Promptfoo 0.125.1 suites for ShopBot: first on the bare model, then on the real app through a Python
provider, then a prompt × model comparison. Results are in the
[main README](../README.md#2-promptfoo-suite-promptfoo-suite); this file says what each file is for.

## Suites (Promptfoo configs)

| File | What it runs | Needs |
| --- | --- | --- |
| [`promptfooconfig.yaml`](promptfooconfig.yaml) | First suite: 5 return cases on the **bare model**, with the prompt built from `prompt.yaml`. Code checks only (contains, not-contains, regex) | model under test |
| [`prompt.yaml`](prompt.yaml) | Chat prompt for the first suite: system prompt + knowledge base + question | - |
| [`shopbot-golden.yaml`](shopbot-golden.yaml) | Main suite: all 32 golden cases against the **real app**, with a latency check of 2000 ms | model under test, embeddings server |
| [`compare.yaml`](compare.yaml) | The same 32 cases on 4 setups: 2 system prompts × 2 models (E4B, E2B) | both models, embeddings server |
| [`classify.yaml`](classify.yaml) | Ticket classifier: 5 tickets, JSON schema check and expected category, with weights and a threshold | model under test |

## Code behind the suites

| File | What it does |
| --- | --- |
| [`shopbot_provider.py`](shopbot_provider.py) | Python provider: Promptfoo calls the ShopBot functions `answer()` and `classify_raw()`, so the app's own prompt is tested. Takes a system prompt file and a server URL for the comparison |
| [`golden_tests.py`](golden_tests.py) | Builds the Promptfoo tests from `../golden-set/golden.csv`: one test per case, with checks from the `must_include`, `must_not_include` and `must_match` columns |
| [`system-prompt-a.md`](system-prompt-a.md) | The original system prompt, kept to rerun the comparison |
| [`system-prompt-b.md`](system-prompt-b.md) | Prompt B: the original plus one line ("calculate the final number and state it"). In production since 2026-11-11 |

## Helper scripts, AI-assisted

They read a Promptfoo results file (`-o results.json`). No model needed.

| File | What it prints |
| --- | --- |
| [`compare_report.py`](compare_report.py) | Per setup: passed cases per run, mean latency, failing cases |
| [`latency_report.py`](latency_report.py) | Latency per test and per setup |
| [`show_case.py`](show_case.py) | Every run of one golden case: setup, failed checks, full answer |

## Memos

| File | What it answers |
| --- | --- |
| [`results.md`](results.md) | First honest run summary: which of the 32 cases are graded by code, failures by category |
| [`comparison.md`](comparison.md) | Prompt A vs prompt B, E4B vs E2B: pass counts, 100-run checks on 2 cases, latency, the decision |
| [`flaky.md`](flaky.md) | Each failing case sorted into consistent fail, flaky (product) or test bug, with a quoted answer |

Raw result files (`*results*.json`) are not in the repo: they hold local paths. Run commands are in the
[main README](../README.md#setup).
