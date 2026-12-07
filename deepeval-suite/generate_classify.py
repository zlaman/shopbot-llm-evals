"""Helper script, AI-assisted (M05.3): run classify_raw() on the M03 tickets and save the raw outputs.

Same idea as generate_answers.py: generate first, grade later.
Tickets and expected labels come from promptfoo-suite/classify.yaml (5 tickets).
Mode "prompt": JSON is only asked for in the prompt, so the output can break (fences, wrong values).

Usage (from deepeval-suite, with only the model under test running: start-servers.sh sut):
    python generate_classify.py               # 5 tickets x 4 runs = 20 outputs -> classify-YYYY-MM-DD.json
    python generate_classify.py 10            # 5 tickets x 10 runs = 50 outputs
"""

import json
import sys
import time
from datetime import date
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent.parent / "shopbot"))
from shopbot import classify_raw, get_client

YAML_FILE = Path(__file__).parent.parent / "promptfoo-suite" / "classify.yaml"
MODE = "prompt"


def main() -> None:
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    out_file = Path(__file__).parent / f"classify-{date.today()}.json"
    model_id = get_client().models.list().data[0].id
    tests = yaml.safe_load(YAML_FILE.read_text(encoding="utf-8"))["tests"]

    outputs = []
    start = time.time()
    for test in tests:
        ticket_id = test["description"].lstrip("#")  # "#1" -> "1"
        v = test["vars"]
        for run in range(1, runs + 1):
            outputs.append(
                {
                    "id": f"{ticket_id}-run{run}",
                    "ticket": v["ticket"],
                    "expected_category": v["expected_category"],
                    "expected_urgency": v["expected_urgency"],
                    "output": classify_raw(v["ticket"], mode=MODE),
                }
            )
        print(f"ticket {ticket_id}: {runs} runs done")

    result = {"generated": str(date.today()), "model_under_test": model_id, "mode": MODE, "outputs": outputs}
    out_file.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(outputs)} outputs saved to {out_file.name} in {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
