"""Helper script, AI-assisted (M05.2): print the last DeepEval run from .deepeval/.latest_test_run.json.

Usage (from deepeval-suite):
    python show_results.py            # every case: question, live answer, expected, verdict, reason
    python show_results.py 6 7        # only these case IDs
    python show_results.py --summary  # only the summary tables (no answers, no reasons)
    python show_results.py 14 --logs  # also the judge's working: statements + verdicts, G-Eval steps
    python show_results.py --file results-metrics.json 10   # read a saved copy instead of the latest run

At the end it prints 2 tables: score per case and metric, and pass/fail counts per metric.
Updated in M05.3: summary tables, --summary and --logs flags; spread table after repeated runs (-r N).
"""

import json
import re
import sys
import textwrap
from pathlib import Path

RESULTS_FILE = Path(__file__).parent / ".deepeval" / ".latest_test_run.json"


def split_run(name: str) -> tuple:
    # "test_golden[6]" -> ("6", None, None)
    # repeated run (-r 5): "test_golden[6-2-5]" -> ("6", "2", "5"); "test_off_topic[2-5]" -> ("test_off_topic", "2", "5")
    if "[" not in name:
        return name, None, None
    base, inner = name.split("[", 1)
    inner = inner.rstrip("]")
    m = re.fullmatch(r"(?:(.+)-)?(\d+)-(\d+)", inner)
    if m:
        return (m.group(1) or base), m.group(2), m.group(3)
    return inner, None, None


def case_id(name: str) -> str:
    case, run, total = split_run(name)
    return f"{case} run {run} of {total}" if run else case


def show(label: str, text: str) -> None:
    # label on the first line, wrapped text indented under it
    print(textwrap.fill(text or "", 100, initial_indent=f"  {label:<9}", subsequent_indent=" " * 11))


def summary(cases: list) -> None:
    # table 1: one row per case, one column per metric ("0.40 F" = score 0.40, failed)
    names = []
    for case in cases:
        for m in case["metricsData"]:
            if m["name"] not in names:
                names.append(m["name"])
    if not cases:
        print("No cases match the given IDs.")
        return
    width = max([12] + [len(n) for n in names])
    print("Score per case (P = pass, F = fail)")
    idw = max([6] + [len(case_id(c["name"])) + 2 for c in cases])  # case column width
    print(f"{'case':<{idw}}" + "".join(f"{n:<{width + 2}}" for n in names))
    for case in cases:
        scores = {m["name"]: m for m in case["metricsData"]}
        cells = []
        for n in names:
            m = scores.get(n)
            cell = "-" if m is None else f"{m['score']:.2f} {'P' if m['success'] else 'F'}"
            cells.append(f"{cell:<{width + 2}}")
        print(f"{case_id(case['name']):<{idw}}" + "".join(cells))
    # table 2: counts per metric
    print("\nPer metric")
    for n in names:
        ms = [m for case in cases for m in case["metricsData"] if m["name"] == n]
        passed = sum(1 for m in ms if m["success"])
        scores = [m["score"] for m in ms]
        print(
            f"  {n:<{width}}  {len(ms)} cases, {passed} passed, {len(ms) - passed} failed, "
            f"score {min(scores):.2f} to {max(scores):.2f}, threshold {ms[0]['threshold']}"
        )


def spread(cases: list) -> None:
    # repeated runs only: per case and metric, lowest and highest score, and how many runs passed
    groups = {}
    for case in cases:
        cid, run, total = split_run(case["name"])
        for m in case["metricsData"]:
            groups.setdefault((cid, m["name"]), []).append(m)
    names = list(dict.fromkeys(n for _, n in groups))
    ids = list(dict.fromkeys(c for c, _ in groups))
    width = max(42, *(len(n) for n in names))  # fits "0.30-0.70, 3 of 5 passed  verdict changed"
    idw = max(6, *(len(i) + 2 for i in ids))
    print("\nSpread over repeated runs (lowest to highest score, runs passed)")
    print(f"{'case':<{idw}}" + "".join(f"{n:<{width + 2}}" for n in names))
    changed = {n: 0 for n in names}
    for cid in ids:
        cells = []
        for n in names:
            ms = groups.get((cid, n), [])
            scores = [m["score"] for m in ms]
            passed = sum(1 for m in ms if m["success"])
            if 0 < passed < len(ms):
                changed[n] += 1
            mark = "  verdict changed" if 0 < passed < len(ms) else ""
            cell = f"{min(scores):.2f}-{max(scores):.2f}, {passed} of {len(ms)} passed{mark}"
            cells.append(f"{cell:<{width + 2}}")
        print(f"{cid:<{idw}}" + "".join(cells))
    for n in names:
        print(f"  {n}: verdict changed on {changed[n]} of {len(ids)} cases")


def main() -> None:
    args = sys.argv[1:]
    only_summary = "--summary" in args
    logs = "--logs" in args
    wanted = {a for a in args if not a.startswith("--")}
    results_file = RESULTS_FILE
    if "--file" in args:
        results_file = Path(args[args.index("--file") + 1])
        args = [a for a in args if a not in ("--file", str(results_file))]
        wanted = {a for a in args if not a.startswith("--")}
    run = json.loads(results_file.read_text(encoding="utf-8"))["testRunData"]
    cases = run["testCases"]
    print(
        f"{results_file.name}: {len(cases)} cases, {run['testPassed']} passed, "
        f"{run['testFailed']} failed, {run['runDuration']:.0f} s\n"
    )
    if wanted:
        # match on the case ID only, so "20" also selects "20 run 1 of 3" (fixed M05.7)
        cases = [c for c in cases if split_run(c["name"])[0] in wanted]
    for case in [] if only_summary else cases:
        cid = case_id(case["name"])
        print(f"case {cid}")
        show("question", case.get("input"))
        show("answer", case.get("actualOutput"))  # live ShopBot answer from this run
        show("expected", case.get("expectedOutput"))
        for m in case["metricsData"]:
            verdict = "PASS" if m["success"] else "FAIL"
            print(f"  {m['name']} | {verdict} | score {m['score']} (threshold {m['threshold']})")
            show("reason", m.get("reason"))
            if logs and m.get("verboseLogs"):
                print(textwrap.indent(m["verboseLogs"].strip(), " " * 11))
        print()
    summary(cases)
    if any(split_run(c["name"])[1] for c in cases):
        spread(cases)


if __name__ == "__main__":
    main()
