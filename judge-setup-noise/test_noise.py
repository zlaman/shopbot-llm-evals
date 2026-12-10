"""Judge setup experiment (article 2, 2026-12-08). Coach scaffold: same metrics as test_metrics.py, but on all
32 saved answers (no CASE_IDS filter) and without the leak metric (it is code, not a judge, so it can't change
between judge setups).

The answers come from answers-2026-11-27.json, so ShopBot is never called: only the judge changes between runs.
Run from this folder, one judge at a time (all commands: README.md):
    deepeval test run test_noise.py -r 3
"""

import csv
import sys
from pathlib import Path

import pytest
from deepeval.evaluate import assert_test
from deepeval.test_case import LLMTestCase

sys.path.insert(0, str(Path(__file__).parent.parent / "deepeval-suite"))  # suite.py: data, judge, metrics
from suite import ANSWERS_JSON, CSV_FILE, G_EVAL_METRIC, KB, RELEVANCY_METRIC

with open(CSV_FILE, encoding="utf-8") as f:
    ALL_ROWS = list(csv.DictReader(f))
assert len(ALL_ROWS) == 32, f"expected 32 golden cases, got {len(ALL_ROWS)}"


@pytest.mark.parametrize(argnames="row", argvalues=ALL_ROWS, ids=[r["id"] for r in ALL_ROWS])
def test_noise(row):
    case = LLMTestCase(
        input=row["question"],
        actual_output=ANSWERS_JSON[row["id"]]["answer"],
        expected_output=row["expected_behavior"],
        context=[KB],
    )
    assert_test(case, [G_EVAL_METRIC, RELEVANCY_METRIC])
