"""Helper script, AI-assisted (article 2, run D, 2026-12-09): why does -ngl change the judge's verdict?

Idea: send the judge the *same* prompt in both setups and ask llama-server for log-probs (the probability of
each output token and of the top alternatives). Find the first token where the 2 setups write something
different, and show how likely each choice was. If the 2 best tokens are almost equally likely, a tiny number
difference between GPU and CPU math is enough to change the pick.

Steps:
  1. capture: run the real DeepEval metric once and save the exact prompts it sends to the judge
     (logprob-prompts.json). Do this once, on the full-GPU judge, so both setups get identical prompts.
  2. probe:   send each saved prompt to the running judge with logprobs on; save every output token with its
     top 5 alternatives (logprobs-<setup>.json).
  3. compare: find the first different token per prompt and print both setups' probabilities there.

Usage (from this folder, venv active, one judge server on port 8081):
    python logprob_probe.py capture            # judge (full GPU) running; writes logprob-prompts.json
    python logprob_probe.py probe full         # judge (full GPU) running; writes logprobs-full.json
    python logprob_probe.py probe shared       # judge-shared running;    writes logprobs-shared.json
    python logprob_probe.py compare full shared
"""

import csv
import json
import math
import sys
from pathlib import Path

from openai import OpenAI

sys.path.insert(0, str(Path(__file__).parent.parent / "deepeval-suite"))  # suite.py, test_modes.py

HERE = Path(__file__).parent
PROMPTS_FILE = HERE / "logprob-prompts.json"
BASE_URL = "http://localhost:8081/v1"
TOP_N = 5

# Items that changed between the 2 setups in my runs (results.csv)
ITEMS = [
    # (item id, metric, how to build the test case)
    ("case29-facts", "facts", "case", "29"),  # Facts 0.70 FAIL (full GPU) vs 0.80 PASS (shared): the verdict change
    ("polite-relevancy", "relevancy", "probe", "polite"),  # relevancy 1.00 (full GPU) vs 0.50 (shared)
]
# Note 2026-12-09: polite-relevancy call 3 (the reason text, after the score is fixed) was removed from
# logprob-prompts.json: its prompt holds the score, so it differs by setup and can't be compared.


def build_case(kind: str, key: str):
    from deepeval.test_case import LLMTestCase
    from suite import ANSWERS_JSON, CSV_FILE, KB
    from test_modes import PROBES

    if kind == "case":
        with open(CSV_FILE, encoding="utf-8") as f:
            rows = {r["id"]: r for r in csv.DictReader(f)}
        r = rows[key]
        return LLMTestCase(
            input=r["question"],
            actual_output=ANSWERS_JSON[key]["answer"],
            expected_output=r["expected_behavior"],
            context=[KB],
        )
    probe = {p[0]: p for p in PROBES}[key]
    return LLMTestCase(input=probe[1], actual_output=probe[2])


def capture():
    """Run each metric once through DeepEval and record every prompt it sends to the judge, in order."""
    import os

    if os.environ.get("JUDGE") == "haiku":
        sys.exit("JUDGE=haiku is set: run 'unset JUDGE' so the capture uses the local 12B judge")
    if PROMPTS_FILE.exists():
        sys.exit(f"{PROMPTS_FILE.name} already exists: capture runs once, on the full-GPU judge. Delete the file to redo it.")
    from deepeval.models import LocalModel
    from suite import G_EVAL_METRIC, RELEVANCY_METRIC

    recorded: list[str] = []
    original_async, original_sync = LocalModel.a_generate, LocalModel.generate

    async def a_generate(self, prompt, *args, **kwargs):
        recorded.append(prompt)
        return await original_async(self, prompt, *args, **kwargs)

    def generate(self, prompt, *args, **kwargs):
        recorded.append(prompt)
        return original_sync(self, prompt, *args, **kwargs)

    LocalModel.a_generate, LocalModel.generate = a_generate, generate
    metrics = {"facts": G_EVAL_METRIC, "relevancy": RELEVANCY_METRIC}
    out = []
    for item_id, metric_name, kind, key in ITEMS:
        recorded.clear()
        metric = metrics[metric_name]
        metric.measure(build_case(kind, key), _show_indicator=False)
        print(f"{item_id}: score {metric.score:.2f}, {len(recorded)} judge prompt(s) captured")
        for i, prompt in enumerate(recorded, start=1):
            out.append({"item": item_id, "call": i, "prompt": prompt})
    PROMPTS_FILE.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"saved {len(out)} prompts to {PROMPTS_FILE.name}")


def probe(setup: str):
    """Send every saved prompt to the running judge with log-probs on (same settings as DeepEval's LocalModel)."""
    client = OpenAI(base_url=BASE_URL, api_key="local")
    prompts = json.loads(PROMPTS_FILE.read_text(encoding="utf-8"))
    results = []
    for p in prompts:
        response = client.chat.completions.create(
            model="gemma-4-12b",
            messages=[{"role": "user", "content": p["prompt"]}],
            temperature=0.0,
            logprobs=True,
            top_logprobs=TOP_N,
        )
        choice = response.choices[0]
        tokens = [
            {
                "token": t.token,
                "p": math.exp(t.logprob),
                "top": [{"token": a.token, "p": math.exp(a.logprob)} for a in (t.top_logprobs or [])],
            }
            for t in ((choice.logprobs.content if choice.logprobs else None) or [])
        ]
        results.append({"item": p["item"], "call": p["call"], "text": choice.message.content, "tokens": tokens})
        print(f"{p['item']} call {p['call']}: {len(tokens)} tokens")
    out_file = HERE / f"logprobs-{setup}.json"
    out_file.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"saved {out_file.name}")


def compare(setup_a: str, setup_b: str):
    """For each prompt: first token where the 2 setups differ, with both setups' top choices at that position."""
    a = json.loads((HERE / f"logprobs-{setup_a}.json").read_text(encoding="utf-8"))
    b = json.loads((HERE / f"logprobs-{setup_b}.json").read_text(encoding="utf-8"))
    b_by_key = {(r["item"], r["call"]): r for r in b}
    for ra in a:
        rb = b_by_key.get((ra["item"], ra["call"]))
        if rb is None:
            continue  # this prompt was not sent to setup b
        ta, tb = ra["tokens"], rb["tokens"]
        first = next((i for i, (x, y) in enumerate(zip(ta, tb)) if x["token"] != y["token"]), None)
        title = f"{ra['item']} call {ra['call']}"
        if first is None and len(ta) == len(tb):
            print(f"\n{title}: same output in both setups ({len(ta)} tokens)")
            continue
        if first is None:
            first = min(len(ta), len(tb))
        before = "".join(t["token"] for t in ta[max(0, first - 25):first])
        print(f"\n{title}: first different token at position {first + 1} of {len(ta)} / {len(tb)}")
        print(f"  text before it: ...{before!r}")
        for name, tokens in ((setup_a, ta), (setup_b, tb)):
            if first < len(tokens):
                t = tokens[first]
                alts = ", ".join(f"{x['token']!r} {x['p']:.3f}" for x in t["top"][:3])
                print(f"  {name:>6}: picked {t['token']!r} (p {t['p']:.3f}); top 3: {alts}")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "capture":
        capture()
    elif command == "probe" and len(sys.argv) == 3:
        probe(sys.argv[2])
    elif command == "compare" and len(sys.argv) == 4:
        compare(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
        sys.exit(1)
