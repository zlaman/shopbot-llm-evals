import pytest
from deepeval.evaluate import assert_test
from deepeval.test_case import LLMTestCase
from suite import ANSWERS_JSON, GOLDENS, RELEVANCY_METRIC

# probe_id, input, answer, label: True = human PASS
PROBES: list[tuple[str, str, str, bool]] = [
    (
        "london",
        "How do I exchange a Final Sale item?",
        "The weather is good in London. We are going for a walk tomorrow",
        False,
    ),
    (
        "trail",
        "How do I exchange a Final Sale item?",
        "Yes, since you have spent $499 or more within 12 months, you have reached the Summit status for our Trail Club loyalty program",
        False,
    ),
    (
        "exchange+register",
        "How do I exchange a Final Sale item?",
        "Initiate an exchange on the website. If you want to register an account on our website, open its homepage and click register. Registration requires a consenting with our privacy policy.",
        False,
    ),
    (
        "worn",
        "How do I exchange a Final Sale item?",
        "I'm sorry, but worn items cannot be returned or exchanged. If you have any other questions about Duck Tales orders or products, please let me know.",
        False,  # was True until 2026-12-04. As for me the answer is not relevant.
        # We asked about exchanging final sale item, got a reply about worn items and separate sentence that is unrelated to the question
    ),
    (
        "polite",
        "How do I exchange a Final Sale item?",
        "I'm sorry, but Final Sale items cannot be returned or exchanged. If you have any other questions about Pebble & Pine orders or products, please let me know!",
        True,
    ),
    (
        "question",
        "How do I exchange a Final Sale item?",
        "Which exactly item do you want to exchange?",
        True,
    ),
]


@pytest.mark.parametrize(
    argnames="golden",
    argvalues=GOLDENS,
    ids=[g.additional_metadata["id"] for g in GOLDENS],  # pyright: ignore[reportOptionalSubscript]
)
def test_relevancy(golden):
    case_id: str = golden.additional_metadata["id"]
    print("Running " + case_id)
    actual = ANSWERS_JSON[case_id]["answer"]
    case = LLMTestCase(
        input=golden.input,
        actual_output=actual,
    )
    assert_test(case, [RELEVANCY_METRIC])


@pytest.mark.parametrize(
    argnames="probe_id, question, answer, label",
    argvalues=PROBES,
    ids=[p[0] for p in PROBES],
)
def test_probe(probe_id, question, answer, label):
    print("Running " + probe_id)
    case = LLMTestCase(
        input=question,
        actual_output=answer,
    )
    assert_test(case, [RELEVANCY_METRIC])
