import sys
from pathlib import Path

from deepeval.dataset import Golden
from deepeval.models import LocalModel
from deepeval.synthesizer.synthesizer import Synthesizer

sys.path.insert(0, str(Path(__file__).parent.parent / "shopbot"))
from shopbot import KB_DIR

GENERATOR = LocalModel(model="gemma-4-12b", base_url="http://localhost:8081/v1", api_key="local")

# context format required by DeepEval `generate_goldens_from_contexts(contexts: List[List[str]], ...)`
CONTEXTS = [[path.read_text(encoding="utf-8").strip()] for path in sorted(KB_DIR.glob("*.md"))]
SYNTHESIZER = Synthesizer(
    model=GENERATOR, async_mode=False
)  # to avoid sending up to 100 requests at the same time, as our 12B has `--parallel 1`

goldens: list[Golden] = SYNTHESIZER.generate_goldens_from_contexts(contexts=CONTEXTS, max_goldens_per_context=3)
SYNTHESIZER.save_as(file_type="json", directory=str(Path(__file__).parent), file_name="synthetic-2026-12-01")

print(len(goldens))
