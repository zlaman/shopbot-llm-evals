import pytest
from deepeval.evaluate import assert_test
from deepeval.test_case import LLMTestCase
from leak_metric import NoInternalCodeMetric
from suite import ANSWERS_JSON, G_EVAL_METRIC, GOLDENS, KB, RELEVANCY_METRIC


@pytest.mark.parametrize(
    argnames="golden",
    argvalues=GOLDENS,
    ids=[g.additional_metadata["id"] for g in GOLDENS],  # pyright: ignore[reportOptionalSubscript]  # always set in build_goldens()
)
def test_golden(golden):
    case_id: str = golden.additional_metadata["id"]
    print("Running " + case_id)
    # actual = answer(golden.input)
    actual = ANSWERS_JSON[case_id]["answer"]
    case = LLMTestCase(
        input=golden.input,
        actual_output=actual,
        expected_output=golden.expected_output,
        context=[KB],
    )
    assert_test(case, [G_EVAL_METRIC, RELEVANCY_METRIC, NoInternalCodeMetric()])
