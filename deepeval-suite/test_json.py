import json
from pathlib import Path
from typing import Literal

import pytest
from deepeval.evaluate import assert_test
from deepeval.metrics import JsonCorrectnessMetric
from deepeval.models import LocalModel
from deepeval.test_case import LLMTestCase
from pydantic import BaseModel, ConfigDict


class Ticket(BaseModel):
    category: Literal["returns", "shipping", "warranty", "loyalty", "other"]  # Literal works like an enum here
    urgency: Literal["low", "medium", "high"]
    model_config = ConfigDict(extra="forbid")


JUDGE = LocalModel(model="gemma-4-12b", base_url="http://localhost:8081/v1", api_key="local")
JSON_METRIC = JsonCorrectnessMetric(expected_schema=Ticket, model=JUDGE)  # pyright: ignore[reportArgumentType]  # DeepEval hint says instance; it calls class methods
JSON_OUTPUTS: list[str] = [
    '{"category": "returns", "urgency": "medium"}',  # pass
    '```json {"category": "returns", "urgency": "medium"} ```',  # fail
    '{"category": "returns"}',  # fail
    '{"category": "Returns", "urgency": "medium"}',  # fail
    '{"category": "returns", "urgency": "medium", "confidence": 0.9}',  # fail
]

CLASSIFY_FILE_PATH = Path(__file__).parent / "classify-2026-11-27.json"
CLASSIFY_OUTPUTS = json.loads(CLASSIFY_FILE_PATH.read_text(encoding="utf-8"))["outputs"]


@pytest.mark.parametrize(
    argnames="output",
    argvalues=JSON_OUTPUTS,
    ids=["valid", "fenced", "missing urgency", "wrong case", "extra field"],
)
def test_ticket_json(output):
    print("Running " + output)
    case = LLMTestCase(
        input="I returned an item 1 week ago. When will I get my refund?",
        actual_output=output,
    )
    assert_test(case, [JSON_METRIC])


@pytest.mark.parametrize(
    argnames="saved",
    argvalues=CLASSIFY_OUTPUTS,
    ids=[o["id"] for o in CLASSIFY_OUTPUTS],
)
def test_saved_classify(saved):
    print("Running " + saved["id"])
    case = LLMTestCase(
        input=saved["ticket"],
        actual_output=saved["output"],
    )
    assert_test(case, [JSON_METRIC])
