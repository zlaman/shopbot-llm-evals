"""Helper script, AI-assisted (article 2, step 3, 2026-12-09): compare the 3 judge setups.

Reads the 6 DeepEval result files of runs A, B and C (32 saved answers × 3 repeats + 6 labeled probes × 3 repeats
per judge) and writes:
  - results.csv : one row per case, judge, repeat and metric
  - results.md  : the summary tables used in the article

The 6 input files are DeepEval's .deepeval/.latest_test_run.json, copied after each run (README.md, step 2).
They are git-ignored (they hold local paths); results.csv is the clean copy.
Usage (from this folder): python compare_judges.py
"""

import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "deepeval-suite"))  # test_modes.py: the 6 labeled probes
from test_modes import PROBES

HERE = Path(__file__).parent
OUT = HERE
JUDGES = {  # judge name -> (32-case file, probes file, run times in s as printed by DeepEval on my laptop)
    "12B full GPU (-ngl 999)": ("results-noise-full.json", "results-noise-full-probes.json", (768.3, 93.26)),
    "12B shared (-ngl 24)": ("results-noise-shared.json", "results-noise-shared-probes.json", (3133.49, 326.05)),
    "Haiku 5.5 (Agent SDK)": ("results-noise-haiku.json", "results-noise-haiku-probes.json", (980.31, 158.28)),
}
LABELS = {p[0]: p[3] for p in PROBES}  # probe id -> human label (True = PASS)


def load(file_name: str) -> dict:
    """{(metric, item): [(repeat, score, passed), ...]}"""
    data = json.loads((HERE / file_name).read_text(encoding="utf-8"))["testRunData"]["testCases"]
    out: dict = {}
    for tc in data:
        item, repeat, _ = re.match(r".*\[(.+?)-(\d+)-(\d+)\]", tc["name"]).groups()
        for md in tc["metricsData"]:
            out.setdefault((md["name"], item), []).append((int(repeat), round(md["score"], 2), bool(md["success"])))
    return out


def spread(results) -> str:
    scores = sorted({s for _, s, _ in results})
    return f"{scores[0]:.2f}" if len(scores) == 1 else f"{scores[0]:.2f}–{scores[-1]:.2f}"


def verdict(results) -> str:
    passed = sum(1 for _, _, ok in results if ok)
    return "PASS" if passed == len(results) else "FAIL" if passed == 0 else f"{passed} of {len(results)} PASS"


def main():
    cases = {j: load(f[0]) for j, f in JUDGES.items()}
    probes = {j: load(f[1]) for j, f in JUDGES.items()}
    names = list(JUDGES)
    metrics = ["Facts [GEval]", "Answer Relevancy"]

    with open(OUT / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["set", "item", "judge", "repeat", "metric", "score", "verdict", "human_label"])
        for set_name, source in (("golden", cases), ("probe", probes)):
            for j in names:
                for (metric, item), results in sorted(source[j].items(), key=lambda kv: (kv[0][0], kv[0][1])):
                    for repeat, score, ok in sorted(results):
                        label = ("PASS" if LABELS[item] else "FAIL") if set_name == "probe" else ""
                        w.writerow([set_name, item, j, repeat, metric, f"{score:.2f}", "PASS" if ok else "FAIL", label])

    md = ["# Judge setup experiment: results (2026-12-09)", ""]
    md += ["Same 32 saved ShopBot answers and 6 labeled probes for every judge; 3 repeats each.",
           "Thresholds: Facts 0.8, answer relevancy 0.3. Source: `results.csv` (built by `compare_judges.py`).", ""]

    md += ["## Table 1: does each judge repeat itself? (32 cases, 3 repeats)", "",
           "| Judge | Facts: cases with a score change | Facts: cases with a verdict change | Relevancy: cases with a score change | Relevancy: cases with a verdict change | Time for 96 results |",
           "|---|---|---|---|---|---|"]
    for j in names:
        row = [j]
        for m in metrics:
            items = [k for k in cases[j] if k[0] == m]
            row.append(f"{sum(1 for k in items if len({s for _, s, _ in cases[j][k]}) > 1)} of {len(items)}")
            row.append(f"{sum(1 for k in items if len({ok for _, _, ok in cases[j][k]}) > 1)} of {len(items)}")
        row.append(f"{JUDGES[j][2][0]:.0f} s")
        md.append("| " + " | ".join(row) + " |")

    a, b = names[0], names[1]
    md += ["", f"## Table 2: {a} vs {b} (only `-ngl` changed): cases with a different score", "",
           "| Metric | Case | Full GPU | Shared | Verdict changed? |", "|---|---|---|---|---|"]
    changed = 0
    for m in metrics:
        for k in sorted((k for k in cases[a] if k[0] == m), key=lambda k: int(k[1])):
            if spread(cases[a][k]) != spread(cases[b][k]):
                changed += 1
                vc = "**yes**" if verdict(cases[a][k]) != verdict(cases[b][k]) else "no"
                md.append(f"| {m} | {k[1]} | {spread(cases[a][k])} {verdict(cases[a][k])} | "
                          f"{spread(cases[b][k])} {verdict(cases[b][k])} | {vc} |")
    md += ["", f"{changed} of 64 case-metric pairs changed score."]

    h = names[2]
    md += ["", f"## Table 3: {h} vs {a}: Facts cases with a different verdict", "",
           "| Case | 12B full GPU | Haiku (3 repeats) |", "|---|---|---|"]
    for k in sorted((k for k in cases[a] if k[0] == metrics[0]), key=lambda k: int(k[1])):
        if verdict(cases[a][k]) != verdict(cases[h][k]):
            md.append(f"| {k[1]} | {spread(cases[a][k])} {verdict(cases[a][k])} | {spread(cases[h][k])} {verdict(cases[h][k])} |")
    md += ["", "No human labels on the 32 cases: this table shows disagreement, not which judge is right."]

    md += ["", "## Table 4: 6 labeled probes, answer relevancy (threshold 0.3)", "",
           "| Probe | Human label | " + " | ".join(names) + " |", "|---|---|" + "---|" * len(names)]
    for pid in LABELS:
        k = ("Answer Relevancy", pid)
        md.append(f"| {pid} | {'PASS' if LABELS[pid] else 'FAIL'} | " +
                  " | ".join(f"{spread(probes[j][k])} {verdict(probes[j][k])}" for j in names) + " |")
    row_missed, row_fa = ["Missed fails (of 4 FAIL labels)", ""], ["False alarms (of 2 PASS labels)", ""]
    for j in names:
        missed = sum(1 for pid, lab in LABELS.items() if not lab and verdict(probes[j][("Answer Relevancy", pid)]) != "FAIL")
        fa = sum(1 for pid, lab in LABELS.items() if lab and verdict(probes[j][("Answer Relevancy", pid)]) != "PASS")
        row_missed.append(str(missed))
        row_fa.append(str(fa))
    md += ["| " + " | ".join(row_missed) + " |", "| " + " | ".join(row_fa) + " |"]
    md += ["", "A verdict like '2 of 3 PASS' counts as a missed fail (FAIL label) or a false alarm (PASS label)."]

    (OUT / "results.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
