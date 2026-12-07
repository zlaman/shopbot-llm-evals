"""Helper script, AI-assisted (M05.3): ask ShopBot every golden question once and save the answers.

Why: generate first, grade later. The judge can then run alone on the full GPU (start-servers.sh judge),
and every grading run sees exactly the same answer texts.

Usage (from deepeval-suite, with only the model under test running: start-servers.sh sut):
    python generate_answers.py                # writes answers-YYYY-MM-DD.json (all 32 golden questions)
    python generate_answers.py answers-b.json # writes this file name instead
"""

import csv
import json
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "shopbot"))
from shopbot import answer, get_client

CSV_FILE = Path(__file__).parent.parent / "golden-set" / "golden.csv"


def main() -> None:
    out_file = Path(__file__).parent / (sys.argv[1] if len(sys.argv) > 1 else f"answers-{date.today()}.json")
    # the model under test, as llama-server reports it (file name + quantization), saved with the answers
    model_id = get_client().models.list().data[0].id
    with open(CSV_FILE, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    answers = {}
    start = time.time()
    for row in rows:
        t = time.time()
        answers[row["id"]] = {"question": row["question"], "answer": answer(row["question"])}
        print(f"case {row['id']}: {time.time() - t:.1f} s")

    result = {"generated": str(date.today()), "model_under_test": model_id, "answers": answers}
    out_file.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(answers)} answers saved to {out_file.name} in {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
