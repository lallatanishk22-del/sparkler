"""Aggregate benchmark/results.json into a leaderboard: overall + per-category
accuracy, latency, TTFT, tokens, failure rate. Flags Pareto-dominated models."""
import csv
import json
from collections import defaultdict
from pathlib import Path

RESULTS_PATH = Path(__file__).parent / "results.json"
LEADERBOARD_JSON = Path(__file__).parent / "leaderboard.json"
LEADERBOARD_CSV = Path(__file__).parent / "leaderboard.csv"


def build_leaderboard():
    rows = json.loads(RESULTS_PATH.read_text())
    by_model = defaultdict(list)
    for r in rows:
        by_model[r["model"]].append(r)

    leaderboard = []
    for model, task_rows in by_model.items():
        n = len(task_rows)
        correct = sum(1 for r in task_rows if r["correct"])
        failed = sum(1 for r in task_rows if not r["success"])
        latencies = [r["total_latency_s"] for r in task_rows]
        ttfts = [r["ttft_s"] for r in task_rows if r["ttft_s"] is not None]
        tokens = [r["total_tokens"] for r in task_rows if r["success"]]
        cost = sum(r["estimated_cost_usd"] for r in task_rows)

        by_category = defaultdict(lambda: {"n": 0, "correct": 0})
        for r in task_rows:
            by_category[r["category"]]["n"] += 1
            by_category[r["category"]]["correct"] += int(r["correct"])
        category_accuracy = {
            cat: round(v["correct"] / v["n"], 3) for cat, v in by_category.items()
        }

        leaderboard.append({
            "model": model,
            "kind": task_rows[0]["kind"],
            "n_tasks": n,
            "accuracy": round(correct / n, 3),
            "failure_rate": round(failed / n, 3),
            "avg_latency_s": round(sum(latencies) / n, 3),
            "avg_ttft_s": round(sum(ttfts) / len(ttfts), 3) if ttfts else None,
            "avg_tokens": round(sum(tokens) / len(tokens), 1) if tokens else 0,
            "total_tokens": sum(tokens),
            "estimated_cost_usd": round(cost, 6),
            "category_accuracy": category_accuracy,
        })

    leaderboard.sort(key=lambda x: (-x["accuracy"], x["avg_tokens"]))
    return leaderboard


def find_dominated(leaderboard):
    """A model is dominated if another model of the same kind has >= accuracy
    and <= avg_tokens (strictly better on at least one)."""
    dominated = []
    for a in leaderboard:
        if a["kind"] != "fireworks":
            continue
        for b in leaderboard:
            if b is a or b["kind"] != "fireworks":
                continue
            better_or_equal_acc = b["accuracy"] >= a["accuracy"]
            better_or_equal_tokens = b["avg_tokens"] <= a["avg_tokens"] or a["avg_tokens"] == 0
            strictly_better = b["accuracy"] > a["accuracy"] or b["avg_tokens"] < a["avg_tokens"]
            if better_or_equal_acc and better_or_equal_tokens and strictly_better:
                dominated.append((a["model"], b["model"]))
                break
    return dominated


def print_report(leaderboard, dominated):
    print(f"{'MODEL':<50} {'KIND':<10} {'ACC':<7} {'FAIL%':<7} {'AVG_TOK':<9} {'AVG_LAT':<9} {'AVG_TTFT':<9}")
    for r in leaderboard:
        print(f"{r['model']:<50} {r['kind']:<10} {r['accuracy']:<7} {r['failure_rate']:<7} "
              f"{r['avg_tokens']:<9} {r['avg_latency_s']:<9} {str(r['avg_ttft_s']):<9}")

    print("\n--- per-category accuracy ---")
    categories = sorted({c for r in leaderboard for c in r["category_accuracy"]})
    header = f"{'MODEL':<50}" + "".join(f"{c:<15}" for c in categories)
    print(header)
    for r in leaderboard:
        row = f"{r['model']:<50}" + "".join(f"{r['category_accuracy'].get(c, 0):<15}" for c in categories)
        print(row)

    print("\n--- Pareto-dominated Fireworks models (worse accuracy, no token advantage) ---")
    if dominated:
        for loser, winner in dominated:
            print(f"  {loser}  is dominated by  {winner}")
    else:
        print("  none")


if __name__ == "__main__":
    lb = build_leaderboard()
    dom = find_dominated(lb)
    print_report(lb, dom)

    LEADERBOARD_JSON.write_text(json.dumps({"leaderboard": lb, "dominated": dom}, indent=2))
    with open(LEADERBOARD_CSV, "w", newline="") as f:
        fieldnames = [k for k in lb[0].keys() if k != "category_accuracy"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in lb:
            writer.writerow({k: r[k] for k in fieldnames})
    print(f"\nWrote {LEADERBOARD_JSON} and {LEADERBOARD_CSV}")
