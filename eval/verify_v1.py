"""End-to-end V1 verification on the original 20-task suite: correctness,
routing decisions, and Fireworks-token accounting."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dotenv import load_dotenv  # noqa: E402
load_dotenv()

from router.router import route  # noqa: E402
from benchmark.scorer import score  # noqa: E402

TASKS = json.loads((Path(__file__).resolve().parent.parent / "tasks" / "sample_tasks.json").read_text())
# reuse the richer benchmark task suite (has categories + scoring methods)
BENCH_TASKS = json.loads((Path(__file__).resolve().parent.parent / "benchmark" / "tasks.json").read_text())


def run(tasks):
    total_fw = 0
    total_local = 0
    correct = 0
    routed_local = 0
    for t in tasks:
        r = route(t["prompt"])
        s = score(t, r["answer"])
        correct += int(s["correct"])
        total_fw += r["fireworks_tokens"]
        total_local += r["local_tokens"]
        routed_local += int(r["fireworks_tokens"] == 0)
        print(f"[{t['id']:<16}] {r['decision']:<24} correct={s['correct']} "
              f"fw_tokens={r['fireworks_tokens']}")
    n = len(tasks)
    print("\n--- V1 summary ---")
    print(f"accuracy: {correct}/{n} ({correct/n:.0%})")
    print(f"routed local (0 FW tokens): {routed_local}/{n}")
    print(f"TOTAL Fireworks tokens: {total_fw}   (local tokens, free: {total_local})")


if __name__ == "__main__":
    run(BENCH_TASKS)
