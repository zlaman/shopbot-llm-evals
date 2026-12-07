"""Helper script, AI-assisted (M05.3 judge comparison): Claude Haiku as a DeepEval judge, via the Claude Agent SDK.

Uses my Claude Pro login through the Claude Code CLI (no API key). Same settings as the M04
Promptfoo Haiku judge: no tools, 1 turn, no project settings, empty system prompt.
Haiku 5.5 thinks by default and its temperature can't be set (M04 notes): repeats can differ.

Usage in a test file:
    from haiku_judge import HaikuJudge
    JUDGE = HaikuJudge()
"""

import asyncio
import os

from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, TextBlock, query
from deepeval.models import DeepEvalBaseLLM

MODEL = "claude-haiku-5-5"


class HaikuJudge(DeepEvalBaseLLM):
    def __init__(self, model: str = MODEL):
        # The SDK uses an API key before the Pro login, silently (Review queue: Agent SDK auth).
        # Stop here so a key is never billed by mistake.
        if os.environ.get("ANTHROPIC_API_KEY"):
            raise RuntimeError("ANTHROPIC_API_KEY is set: unset it so the judge uses the Pro login, not the key")
        self.model_id = model
        self.calls = 0
        self.cost_usd = 0.0  # API-price estimate from the SDK; on Pro you pay with usage limits, not money
        super().__init__(model)

    def load_model(self):
        return self

    # Return (text, cost): DeepEval's base class hints "str", but its metric code accepts a (result, cost) tuple,
    # and DeepEval's own LocalModel returns one too. The pyright ignores below are for that hint only.
    async def a_generate(self, prompt: str, schema=None, **kwargs):  # pyright: ignore[reportIncompatibleMethodOverride]
        # schema is ignored on purpose: we return the plain text and DeepEval parses the JSON in it
        options = ClaudeAgentOptions(
            model=self.model_id,
            tools=[],
            max_turns=1,
            setting_sources=[],
            system_prompt="",
        )
        text, cost = "", 0.0
        async for message in query(prompt=prompt, options=options):
            if isinstance(message, AssistantMessage):
                text += "".join(b.text for b in message.content if isinstance(b, TextBlock))
            elif isinstance(message, ResultMessage):
                cost = message.total_cost_usd or 0.0
        self.calls += 1
        self.cost_usd += cost
        return text, cost  # DeepEval accepts (text, cost) and adds the cost to the metric

    def generate(self, prompt: str, schema=None, **kwargs):  # pyright: ignore[reportIncompatibleMethodOverride]
        return asyncio.run(self.a_generate(prompt, schema, **kwargs))

    def get_model_name(self):
        return f"{self.model_id} (Claude Agent SDK, Pro login)"
