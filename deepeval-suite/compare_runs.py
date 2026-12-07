"""Helper script, AI-assisted (M05.3 judge comparison): compare saved DeepEval runs side by side.

Each file is a copy of .deepeval/.latest_test_run.json from one judge, made right after its run:
    cp .deepeval/.latest_test_run.json results-metrics-think.json

Usage (from deepeval-suite):
    python compare_runs.py results-metrics-2026-11-27.json results-metrics-think.json
    python compare_runs.py a.json b.json c.json --metric Facts     # only metrics whose name contains "Facts"

Prints: score and verdict per case for each file, how many cases changed verdict vs the first file,
and the run time of each file.
"""

import json
import sys
from pathlib import Path


def load(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))["testRunData"]


def case_id(name: str) -> str:
    # "test_golden[6]" -> "6"
    return name.split("[", 1)[1].rstrip("]") if "[" in name else name


def main() -> None:
    args = sys.argv[1:]
    only = None
    if "--metric" in args:
        only = args[args.index("--metric") + 1]
        args = [a for a in args if a not in ("--metric", only)]
    runs = [(Path(a).stem, load(a)) for a in args]

    # scores[(metric, case)][file] = (score, passed)
    scores = {}
    for label, run in runs:
        for case in run["testCases"]:
            for m in case["metricsData"]:
                if only and only not in m["name"]:
                    continue
                # a metric that crashed (e.g. judge returned invalid JSON) has no "score": shown as ERR
                scores.setdefault((m["name"], case_id(case["name"])), {})[label] = (m.get("score"), m["success"])

    labels = [label for label, _ in runs]
    col = max(14, *(len(label) + 2 for label in labels))
    for metric in dict.fromkeys(k[0] for k in scores):
        print(f"\n{metric} (score P/F per file)")
        print("case  " + "".join(f"{label:<{col}}" for label in labels))
        changed = {label: 0 for label in labels[1:]}
        for (mname, cid), per_file in scores.items():
            if mname != metric:
                continue
            cells = []
            for label in labels:
                if label in per_file:
                    score, ok = per_file[label]
                    cells.append("ERR (no score)" if score is None else f"{score:.2f} {'P' if ok else 'F'}")
                else:
                    cells.append("-")
            first = per_file.get(labels[0])
            for label in labels[1:]:
                if first and label in per_file and per_file[label][1] != first[1]:
                    changed[label] += 1
            print(f"{cid:<6}" + "".join(f"{c:<{col}}" for c in cells))
        n = sum(1 for k in scores if k[0] == metric)
        for label, count in changed.items():
            print(f"  {label}: verdict changed on {count} of {n} cases vs {labels[0]}")

    print("\nRun time")
    for label, run in runs:
        print(f"  {label}: {run['runDuration']:.0f} s for {len(run['testCases'])} cases")


if __name__ == "__main__":
    main()
