"""Measurement pass (zero Fireworks tokens): run the ACTUAL router local path
(confidence prompt) on every benchmark task, capture answer + self-confidence,
and score correctness. Needed to simulate confidence-gated policies with
evidence instead of assumption."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from local import runner as local_runner  # noqa: E402
from benchmark.scorer import score  # noqa: E402

TASKS = json.loads((Path(__file__).parent / "tasks.json").read_text())
OUT = Path(__file__).parent / "local_confidence.json"


def main():
    rows = []
    for task in TASKS:
        r = local_runner.answer(task["prompt"])
        s = score(task, r["answer"])
        row = {
            "task_id": task["id"],
            "category": task["category"],
            "confidence": r["confidence"],
            "correct": s["correct"],
            "local_tokens": r["prompt_tokens"] + r["completion_tokens"],
            "local_latency_s": round(r["latency_s"], 3),
            "answer": r["answer"][:200],
        }
        rows.append(row)
        print(f"{task['id']:<16} conf={r['confidence']:<3} correct={s['correct']} "
              f"lat={row['local_latency_s']}s")
    OUT.write_text(json.dumps(rows, indent=2))
    print(f"\nWrote {OUT}")


if __name__ == "__main__":
    main()
