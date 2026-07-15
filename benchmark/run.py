"""Run every candidate model on every benchmark task, score, and persist results."""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from router.config import FIREWORKS_PRICING_PER_1M  # noqa: E402
from benchmark.candidates import all_candidates  # noqa: E402
from benchmark.runner import run_local, run_fireworks  # noqa: E402
from benchmark.scorer import score  # noqa: E402

TASKS_PATH = Path(__file__).parent / "tasks.json"
RESULTS_JSON = Path(__file__).parent / "results.json"
RESULTS_CSV = Path(__file__).parent / "results.csv"


def run_all() -> list[dict]:
    tasks = json.loads(TASKS_PATH.read_text())
    candidates = all_candidates()
    results = []

    for cand in candidates:
        for task in tasks:
            if cand["kind"] == "local":
                r = run_local(cand["id"], task["prompt"])
            else:
                r = run_fireworks(cand["id"], task["prompt"])

            row = {
                "model": cand["id"],
                "kind": cand["kind"],
                "task_id": task["id"],
                "category": task["category"],
                "success": r["success"],
                "error": r["error"],
                "ttft_s": round(r["ttft_s"], 3) if r["ttft_s"] is not None else None,
                "total_latency_s": round(r["total_latency_s"], 3),
                "prompt_tokens": r["prompt_tokens"],
                "completion_tokens": r["completion_tokens"],
                "total_tokens": r["prompt_tokens"] + r["completion_tokens"],
                "answer": r["answer"][:300],
            }

            if r["success"]:
                s = score(task, r["answer"])
                row["correct"] = s["correct"]
                row["judge_score"] = s.get("judge_score")
                row["json_valid"] = s.get("json_valid")
            else:
                row["correct"] = False
                row["judge_score"] = None
                row["json_valid"] = None

            rate = FIREWORKS_PRICING_PER_1M.get(cand["id"], 0.0) if cand["kind"] == "fireworks" else 0.0
            row["estimated_cost_usd"] = round(row["total_tokens"] / 1_000_000 * rate, 6)

            results.append(row)
            status = "OK" if row["success"] else "FAIL"
            print(f"[{status}] {cand['id']:<55} {task['id']:<16} "
                  f"correct={row['correct']} tokens={row['total_tokens']} "
                  f"ttft={row['ttft_s']}")

    return results


def write_outputs(results: list[dict]) -> None:
    RESULTS_JSON.write_text(json.dumps(results, indent=2))
    if results:
        with open(RESULTS_CSV, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
            writer.writeheader()
            writer.writerows(results)
    print(f"\nWrote {RESULTS_JSON} and {RESULTS_CSV}")


if __name__ == "__main__":
    results = run_all()
    write_outputs(results)
