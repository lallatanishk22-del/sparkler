"""Eval harness: run the fixed task set through the router and report
accuracy, token spend, latency, and estimated cost.

Accuracy judge is a placeholder (substring match) - swap for something
stronger (LLM-as-judge / exact-match per task type) once the real task
set with proper expected answers is available.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from router import config, router  # noqa: E402

TASKS_PATH = Path(__file__).resolve().parent.parent / "tasks" / "sample_tasks.json"
RESULTS_PATH = Path(__file__).resolve().parent / "results.json"


def judge(answer: str, expected_contains: str) -> bool:
    return expected_contains.strip().lower() in answer.strip().lower()


def run() -> None:
    tasks = json.loads(TASKS_PATH.read_text())
    results = []

    for task in tasks:
        try:
            result = router.route(task["prompt"])
        except RuntimeError as e:
            print(f"[{task['id']}] SKIPPED: {e}")
            continue

        correct = judge(result["answer"], task["expected_contains"])
        fw_tokens = result["fireworks_prompt_tokens"] + result["fireworks_completion_tokens"]
        cost = 0.0
        if result["fireworks_model"]:
            rate = config.FIREWORKS_PRICING_PER_1M.get(result["fireworks_model"], 0.0)
            cost = fw_tokens / 1_000_000 * rate

        row = {
            "task_id": task["id"],
            "decision": result["decision"],
            "model_used": result["model_used"],
            "confidence": result["confidence"],
            "correct": correct,
            "local_tokens": result["local_tokens"],
            "fireworks_tokens": fw_tokens,
            "estimated_cost_usd": round(cost, 6),
            "latency_s": round(result["latency_s"], 2),
            "answer": result["answer"],
        }
        results.append(row)
        print(f"[{task['id']}] {result['decision']:<9} model={result['model_used']:<45} "
              f"correct={correct} fw_tokens={fw_tokens} latency={row['latency_s']}s")

    RESULTS_PATH.write_text(json.dumps(results, indent=2))

    n = len(results)
    if n == 0:
        print("No tasks ran.")
        return
    accuracy = sum(r["correct"] for r in results) / n
    total_fw_tokens = sum(r["fireworks_tokens"] for r in results)
    total_local_tokens = sum(r["local_tokens"] for r in results)
    total_cost = sum(r["estimated_cost_usd"] for r in results)
    escalated = sum(1 for r in results if r["decision"] == "escalated")

    print("\n--- summary ---")
    print(f"tasks: {n}  accuracy: {accuracy:.0%}  escalated: {escalated}/{n}")
    print(f"fireworks tokens: {total_fw_tokens}  local tokens: {total_local_tokens}")
    print(f"estimated fireworks cost: ${total_cost:.6f}")
    print(f"results written to {RESULTS_PATH}")


if __name__ == "__main__":
    run()
