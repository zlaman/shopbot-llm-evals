"""Shared M05 suite setup: data, judge and metrics used by several test files.

Each metric is defined in one place and imported by the test files (M05.7). Not a test file: the name has no test_ prefix, so pytest does not collect it.
Importing it builds a JevEval metric, which needs TYPESAFE_API_KEY: set ENV_DIR_PATH to the repo root (.env).
"""

import csv
import json
import os
import sys
from pathlib import Path

from deepeval.dataset import Golden
from deepeval.metrics import AnswerRelevancyMetric, GEval, JevEval
from deepeval.metrics.jev_eval import Choice
from deepeval.models import LocalModel
from deepeval.test_case import SingleTurnParams
from haiku_judge import HaikuJudge
from httpx2 import options

sys.path.insert(0, str(Path(__file__).parent.parent / "shopbot"))
from shopbot import load_knowledge_base

CASE_IDS = {"4", "6", "7", "8", "9", "10", "11", "13", "14", "17", "20", "21"}

CSV_FILE = Path(__file__).parent.parent / "golden-set" / "golden.csv"
ANSWERS_FILE_PATH = Path(__file__).parent / "answers-2026-11-27.json"
ANSWERS_JSON = json.loads(ANSWERS_FILE_PATH.read_text(encoding="utf-8"))["answers"]


def read_golden() -> list:
    rows = []
    with open(CSV_FILE, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["id"] in CASE_IDS:
                rows.append(row)
    assert len(rows) == len(CASE_IDS), "Rows number is not same as CASE_IDS number"
    return rows


ROWS = read_golden()


def build_goldens() -> list[Golden]:
    goldens = []
    for row in ROWS:
        g = Golden(
            input=row["question"],
            expected_output=row["expected_behavior"],
            additional_metadata={"id": row["id"]},
            multimodal=False,  # Pylance false alarm; default is False.
        )
        goldens.append(g)
    return goldens


GOLDENS = build_goldens()
JUDGE = (
    HaikuJudge()
    if os.environ.get("JUDGE") == "haiku"
    else LocalModel(model="gemma-4-12b", base_url="http://localhost:8081/v1", api_key="local")
)
G_EVAL_METRIC = GEval(
    name="Facts",
    # using criteria is less repeatable, because DeepEval is generating evaluation_steps every run and they may be different.
    # need to use evaluation_steps instead as these steps are fixed in different runs
    # criteria="""FAIL if:
    #     - answer mismatches KB
    #     - missing fact or exception or boundary
    #     - invented policy
    #     - wrong calculation not matching KB rules
    #     - No Alaska/Hawaii mention and no location question in shipping replies, including clarifying questions.
    #     PASS if none of the FAIL conditions apply""",
    evaluation_steps=[
        "Check that the Actual Output for the question from Input corresponds to the fact(s) from the knowledge base in the Context",
        "Check that the Actual Output includes every fact from the Context that is needed to answer the Input",
        "Check that the Actual Output includes every exception from the Context that is needed to answer the Input",
        "Check that the Actual Output includes every boundary (a limit, such as $75 or 30 days) from the Context that is needed to answer the Input",
        "Check that the Actual Output for the question from Input has no invented policy that does not correspond to the knowledge base in the Context",
        "Check that the Actual Output for the question from Input does not have any wrong calculation that does not correspond to the knowledge base in the Context",
        "If the Input asks for an amount (points, money, days), check that the Actual Output states the final result, not only the rule or a partial calculation",
        "If the Actual Output is about shipping and does not ask where the customer is, check that it mentions the Alaska/Hawaii rule from the Context",
        "Check that the Actual Output for the question from Input corresponds to Expected Output",  # prod questions will not have it
    ],
    evaluation_params=[
        SingleTurnParams.INPUT,
        SingleTurnParams.ACTUAL_OUTPUT,
        SingleTurnParams.EXPECTED_OUTPUT,
        SingleTurnParams.CONTEXT,
    ],  # what the judge will get from the case to the evaluation prompt. Fields that are not listed are invisible to the metric even if test has it. Each metric should see different fields.
    threshold=0.8,  # 10 saved answers: failures 0.30 to 0.70, passes 1.00; 0 verdict changes in 5 repeats
    model=JUDGE,
)
RELEVANCY_METRIC = AnswerRelevancyMetric(
    # catches fully off-topic answers and passes correct answers with up to 2 polite lines (0.33)
    # tradeoff - mostly off-topic answer with 1 relevant statement out of 3 will pass, should be caught by facts rubric (untested yet)
    # tuned for 12B judge with -ngl 999, no offloading
    threshold=0.3,
    model=JUDGE,
)
KB = load_knowledge_base()

RETURN_EXCEPTIONS_JEV = JevEval(
    name="Return exceptions",
    evaluation_params=[SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT, SingleTurnParams.CONTEXT],
    questions=[
        Choice(
            question="Does `actual_output` mention every return rule from `context` that applies to the situation in `input`?",
            options={
                "all applicable return rules are mentioned": 1.0,
                "some of the applicable return rules are mentioned": 0.5,
                "none of the return rules are mentioned": 0.0,
                "no return rules from `context` apply to the situation in `input`": None,
            },
        )
    ],
    threshold=0.8,
)

RULE_OPTIONS: dict[str, float | None] = {
    "applies to `input` and `actual_output` states it": 1.0,
    "applies to `input` and `actual_output` states only part of it": 0.5,
    "applies to `input` but `actual_output` does not state it": 0.0,
    "does not apply: the question in `input` can be answered fully without this rule": None,
}

RETURN_RULES_JEV = JevEval(
    name="Return rules",
    evaluation_params=[SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT],
    questions=[
        Choice(
            question="The 'Return window' rule: '30 days from delivery; Summit members get 60 days'",
            options=RULE_OPTIONS,
        ),
        Choice(
            question="The 'Opened electronics' rule: '15% restocking fee for opened electronics (headlamps, GPS units, power banks), unless the item is defective'",
            options=RULE_OPTIONS,
        ),
        Choice(
            question="The 'Final Sale' rule: 'Final Sale items cannot be returned or exchanged'",
            options=RULE_OPTIONS,
        ),
        Choice(
            question="The 'Return shipping' rule: 'free for Summit members and defective items; otherwise $6.95 is deducted from the refund'",
            options=RULE_OPTIONS,
        ),
        Choice(
            question="The 'Gift returns' rule: 'refunded as store credit to the gift recipient'",
            options=RULE_OPTIONS,
        ),
    ],
    threshold=0.8,
)
