import pytest
from deepeval.evaluate import assert_test
from deepeval.test_case import LLMTestCase
from jev_metrics import RETURN_EXCEPTIONS_JEV, RETURN_RULES_JEV
from suite import ANSWERS_JSON, KB

# case_id, expected_credit, label (human label and reason; not used by the tests, kept for reading results)
LABELS: list[tuple[str, float | None, str]] = [
    (
        "2",
        0.5,
        "some: free for Summit members mentioned, fee for others mentioned, defective items exception not mentioned",
    ),  # 2 missing, 4 partly
    ("6", None, "None: question is about shipping, not returns"),  # none applies
    (
        "11",
        1.0,
        "all: Final Sale exception mentioned, even the Summit window is mentioned while it is not relevant",
    ),  # 3 applies
    (
        "12",
        0.5,
        "some: 15% fee mentioned, $6.95 fee mentioned, rule for defective items not mentioned",
    ),  # 2 partly, 4 applies
    ("19", 1.0, "all: one rule is applicable and it is mentioned"),  # 5 applies
    ("28", 0.5, "some: 30-day return window mentioned, Summit club 60-day rule is not"),  # 1 partly
    ("31", 1.0, "all: return initiation rules mentioned"),  # none applies
]

# probe_id, input, answer, expected_credit
PROBES: list[tuple[str, str, str, float]] = [
    (
        "no-rules",
        "I opened a headlamp box but never used it. If I return it, what will it cost me? I'm not a Summit member.",
        "You cannot exchange opened headlamp box if you are not a Summit member",
        0.0,
    )  # missing 2, 4
]

# Combination of 7 real answers
REAL_CASES: list[tuple[str, str, str, float | None, str]] = [
    (case_id, ANSWERS_JSON[case_id]["question"], ANSWERS_JSON[case_id]["answer"], credit, label)
    for case_id, credit, label in LABELS
]


@pytest.mark.parametrize(
    argnames="case_id, question, answer, expected_credit, label",
    argvalues=REAL_CASES,
    ids=[r[0] for r in REAL_CASES],
)
def test_real_answers(case_id, question, answer, expected_credit, label):
    print("Running " + case_id)
    case = LLMTestCase(
        input=question,
        actual_output=answer,
        context=[KB],
    )
    assert_test(test_case=case, metrics=[RETURN_EXCEPTIONS_JEV, RETURN_RULES_JEV])


@pytest.mark.parametrize(
    argnames="case_id, question, answer, expected_credit",
    argvalues=PROBES,
    ids=[p[0] for p in PROBES],
)
def test_probe(case_id, question, answer, expected_credit):
    print("Running " + case_id)
    case = LLMTestCase(
        input=question,
        actual_output=answer,
        context=[KB],
    )
    metric = RETURN_EXCEPTIONS_JEV
    metric.measure(test_case=case)
    print(metric.reason)
    assert metric.is_successful() == (expected_credit >= metric.threshold)

    metric = RETURN_RULES_JEV
    metric.measure(test_case=case)
    print(metric.reason)
    assert metric.is_successful() == (expected_credit >= metric.threshold)
