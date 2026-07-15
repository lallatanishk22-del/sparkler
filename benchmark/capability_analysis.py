"""Capability study of every benchmarked model. Measured data only.
Prints structured profiles; flags where the 20-task sample limits claims."""
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).parent
results = json.loads((HERE / "results.json").read_text())
local_conf = json.loads((HERE / "local_confidence.json").read_text())

by_model = defaultdict(dict)   # model -> task_id -> row
categories = set()
for r in results:
    by_model[r["model"]][r["task_id"]] = r
    categories.add(r["category"])
MODELS = list(by_model.keys())
TASK_IDS = sorted({r["task_id"] for r in results})
CATS = sorted(categories)
CAT_OF = {r["task_id"]: r["category"] for r in results}


def cat_accuracy(model):
    acc = {}
    for c in CATS:
        rows = [r for r in by_model[model].values() if r["category"] == c]
        acc[c] = (sum(int(x["correct"]) for x in rows), len(rows))
    return acc


def error_profile(model):
    http_err, wrong, json_bad, empty = [], [], [], []
    for tid, r in by_model[model].items():
        if not r["success"]:
            http_err.append(tid)
        elif not r["correct"]:
            if r.get("json_valid") is False:
                json_bad.append(tid)
            elif not r["answer"].strip():
                empty.append(tid)
            else:
                wrong.append(tid)
    return {"http_error": http_err, "wrong_answer": wrong,
            "malformed_json": json_bad, "empty": empty}


print("=" * 80)
print("1-3. PER-MODEL CAPABILITY / RELIABILITY / EFFICIENCY")
print("=" * 80)
for m in MODELS:
    rows = list(by_model[m].values())
    n = len(rows)
    correct = sum(int(r["correct"]) for r in rows)
    succ = sum(int(r["success"]) for r in rows)
    toks = [r["total_tokens"] for r in rows if r["success"]]
    lat = [r["total_latency_s"] for r in rows]
    ttft = [r["ttft_s"] for r in rows if r["ttft_s"] is not None]
    fw_tokens = sum(r["total_tokens"] for r in rows if r["kind"] == "fireworks" and r["success"])
    tok_per_correct = (sum(toks) / correct) if correct else float("inf")
    print(f"\n### {m}  ({rows[0]['kind']})")
    ca = cat_accuracy(m)
    print("  category acc: " + "  ".join(f"{c}={s}/{t}" for c, (s, t) in ca.items()))
    ep = error_profile(m)
    print(f"  errors: http={ep['http_error']} wrong={ep['wrong_answer']} "
          f"malformed_json={ep['malformed_json']} empty={ep['empty']}")
    print(f"  overall: {correct}/{n} correct, failure_rate={1-succ/n:.2f}")
    avg_tok = (sum(toks) / len(toks)) if toks else 0
    print(f"  efficiency: avg_tokens={avg_tok:.0f} "
          f"tok/correct={tok_per_correct:.0f} fw_tokens={fw_tokens} "
          f"avg_lat={sum(lat)/n:.2f}s avg_ttft={(sum(ttft)/len(ttft)) if ttft else 0:.2f}s")


print("\n" + "=" * 80)
print("4. CONFIDENCE / CALIBRATION  (only qwen2.5:7b has measured confidence)")
print("=" * 80)
wrong_c = sorted(r["confidence"] for r in local_conf if not r["correct"])
right_c = sorted(r["confidence"] for r in local_conf if r["correct"])
import statistics
print(f"  wrong-answer confidences: {wrong_c}  mean={statistics.mean(wrong_c):.1f}")
print(f"  right-answer confidences: {right_c}  mean={statistics.mean(right_c):.1f}")
# point-biserial-ish: does higher confidence => more correct?
hi = [r for r in local_conf if r["confidence"] == 10]
hi_acc = sum(int(r["correct"]) for r in hi) / len(hi)
print(f"  P(correct | confidence==10) = {hi_acc:.2f}  over {len(hi)} tasks")
print("  interpretation: if P(correct|conf=10) is well below 1.0, confidence is not usable as a gate")


print("\n" + "=" * 80)
print("5. COMPLEMENTARITY  (tasks A-correct & B-wrong, per ordered pair)")
print("=" * 80)
chat = [m for m in MODELS if by_model[m][TASK_IDS[0]]["kind"] in ("fireworks", "local")]
for a, b in combinations(MODELS, 2):
    a_only = [t for t in TASK_IDS if by_model[a][t]["correct"] and not by_model[b][t]["correct"]]
    b_only = [t for t in TASK_IDS if by_model[b][t]["correct"] and not by_model[a][t]["correct"]]
    if a_only or b_only:
        rel = "COMPLEMENTARY" if (a_only and b_only) else "one-sided"
        print(f"  {a.split('/')[-1]:<22} vs {b.split('/')[-1]:<22} "
              f"A_only={a_only} B_only={b_only}  [{rel}]")


print("\n" + "=" * 80)
print("6. PARETO (accuracy vs avg_tokens, hosted models; lower tokens better)")
print("=" * 80)
prof = {}
for m in MODELS:
    rows = list(by_model[m].values())
    correct = sum(int(r["correct"]) for r in rows)
    toks = [r["total_tokens"] for r in rows if r["success"]]
    prof[m] = (correct / len(rows), (sum(toks) / len(toks)) if toks else 0, rows[0]["kind"])
for m in MODELS:
    acc, tok, kind = prof[m]
    if kind != "fireworks":
        continue
    dominators = [o.split("/")[-1] for o in MODELS
                  if prof[o][2] == "fireworks" and o != m
                  and prof[o][0] >= acc and prof[o][1] <= tok
                  and (prof[o][0] > acc or prof[o][1] < tok)]
    verdict = f"DOMINATED by {dominators}" if dominators else "on Pareto frontier"
    print(f"  {m.split('/')[-1]:<22} acc={acc:.2f} avg_tok={tok:.0f}  -> {verdict}")


print("\n" + "=" * 80)
print("7. TEAM-OF-EXPERTS (best model per category by accuracy, tokens as tiebreak)")
print("=" * 80)
for c in CATS:
    ranked = []
    for m in MODELS:
        rows = [r for r in by_model[m].values() if r["category"] == c]
        s = sum(int(r["correct"]) for r in rows)
        toks = sum(r["total_tokens"] for r in rows if r["success"])
        ranked.append((s / len(rows), -toks, m, s, len(rows), toks))
    ranked.sort(reverse=True)
    best = ranked[0]
    print(f"  {c:<15} -> {best[2].split('/')[-1]:<22} acc={best[3]}/{best[4]} tokens={best[5]}")
