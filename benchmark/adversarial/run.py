"""Run qwen2.5:7b, lfm2.5, deepseek-v4-pro on the 350-task adversarial set.
Reuses the ORIGINAL runner + scorer unchanged. Flushes progress to disk so a
long run can be monitored. Also runs a qwen confidence pass for hypothesis 5."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from benchmark.runner import run_local, run_fireworks  # noqa: E402
from benchmark.scorer import score  # noqa: E402
from local import runner as conf_runner  # noqa: E402

HERE = Path(__file__).parent
TASKS = json.loads((HERE / "tasks.json").read_text())
RESULTS = HERE / "results.json"
CONF = HERE / "qwen_confidence.json"

MODELS = [
    {"id": "qwen2.5:7b", "kind": "local"},
    {"id": "lfm2.5:latest", "kind": "local"},
    {"id": "accounts/fireworks/models/deepseek-v4-pro", "kind": "fireworks"},
]


def main():
    results = []
    for cand in MODELS:
        for i, task in enumerate(TASKS):
            if cand["kind"] == "local":
                r = run_local(cand["id"], task["prompt"])
            else:
                r = run_fireworks(cand["id"], task["prompt"])
            row = {"model": cand["id"], "kind": cand["kind"], "task_id": task["id"],
                   "category": task["category"], "success": r["success"], "error": r["error"],
                   "ttft_s": round(r["ttft_s"], 3) if r["ttft_s"] is not None else None,
                   "total_latency_s": round(r["total_latency_s"], 3),
                   "prompt_tokens": r["prompt_tokens"], "completion_tokens": r["completion_tokens"],
                   "total_tokens": r["prompt_tokens"] + r["completion_tokens"]}
            if r["success"]:
                s = score(task, r["answer"])
                row["correct"] = s["correct"]
                row["json_valid"] = s.get("json_valid")
            else:
                row["correct"] = False
                row["json_valid"] = None
            results.append(row)
            if i % 25 == 0:
                RESULTS.write_text(json.dumps(results, indent=2))
                print(f"  {cand['id']} {i}/{len(TASKS)}", flush=True)
        RESULTS.write_text(json.dumps(results, indent=2))
        print(f"DONE {cand['id']}", flush=True)

    # hypothesis 5: qwen confidence on new tasks
    conf_rows = []
    for i, task in enumerate(TASKS):
        cr = conf_runner.answer(task["prompt"])
        s = score(task, cr["answer"])
        conf_rows.append({"task_id": task["id"], "category": task["category"],
                          "confidence": cr["confidence"], "correct": s["correct"]})
        if i % 25 == 0:
            CONF.write_text(json.dumps(conf_rows, indent=2))
            print(f"  conf {i}/{len(TASKS)}", flush=True)
    CONF.write_text(json.dumps(conf_rows, indent=2))
    print("DONE confidence", flush=True)


if __name__ == "__main__":
    main()
