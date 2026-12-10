"""Jev metrics for return rules (M05.7), used only by test_jev_eval.py.

Split out of suite.py on 2026-12-10 (no logic change): building a JevEval metric needs TYPESAFE_API_KEY, and it was
built whenever any test imported suite.py. Now only the Jev tests need the key. Set ENV_DIR_PATH to the folder
with your .env, or export TYPESAFE_API_KEY.
"""

from deepeval.metrics import JevEval
from deepeval.metrics.jev_eval import Choice
from deepeval.test_case import SingleTurnParams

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
