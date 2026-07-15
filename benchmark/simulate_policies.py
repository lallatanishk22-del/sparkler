"""Simulate candidate routing policies against measured benchmark data.
No live calls. Every number is derived from:
  - benchmark/results.json         (each model answering each task)
  - benchmark/local_confidence.json (router local-path: confidence + correctness)
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
results = json.loads((HERE / "results.json").read_text())
local_conf = json.loads((HERE / "local_confidence.json").read_text())

ESCALATE_CATEGORIES = {"coding", "math", "reasoning"}


def per_task(model):
    d = {}
    for r in results:
        if r["model"] == model:
            d[r["task_id"]] = r
    return d


deepseek = per_task("accounts/fireworks/models/deepseek-v4-pro")
gptoss = per_task("accounts/fireworks/models/gpt-oss-120b")
qwen_raw = per_task("qwen2.5:7b")
local = {r["task_id"]: r for r in local_conf}
TASKS = [r["task_id"] for r in local_conf]
CATS = {r["task_id"]: r["category"] for r in local_conf}
N = len(TASKS)


def summarize(name, decisions, complexity, rules_desc):
    """decisions[task_id] = ('local'|'fw', fw_model_or_None, ran_local_bool)"""
    correct = 0
    fw_tokens = 0
    total_latency = 0.0
    escalations = 0
    for t in TASKS:
        route, fw_model, ran_local = decisions[t]
        if ran_local:
            total_latency += local[t]["local_latency_s"]
        if route == "local":
            correct += int(local[t]["correct"])
        else:
            escalations += 1
            src = deepseek if fw_model == "deepseek" else gptoss
            correct += int(src[t]["correct"])
            fw_tokens += src[t]["total_tokens"]
            total_latency += src[t]["total_latency_s"]
    return {
        "policy": name,
        "accuracy": f"{correct}/{N} ({correct/N:.0%})",
        "acc_val": correct / N,
        "fw_tokens": fw_tokens,
        "avg_latency_s": round(total_latency / N, 2),
        "escalations": escalations,
        "complexity": complexity,
        "rules": rules_desc,
    }


policies = []

# P1: Always Local (router confidence-prompt path)
policies.append(summarize(
    "P1 Always Local",
    {t: ("local", None, True) for t in TASKS},
    "1 model, 0 rules", "never escalate"))

# P1b: Always Local (raw prompt, no confidence wrapper) - uses qwen_raw correctness
def p1b():
    correct = sum(int(qwen_raw[t]["correct"]) for t in TASKS)
    lat = sum(qwen_raw[t]["total_latency_s"] for t in TASKS)
    return {"policy": "P1b Always Local (raw prompt)",
            "accuracy": f"{correct}/{N} ({correct/N:.0%})", "acc_val": correct/N,
            "fw_tokens": 0, "avg_latency_s": round(lat/N, 2), "escalations": 0,
            "complexity": "1 model, 0 rules", "rules": "never escalate, no conf wrapper"}
policies.append(p1b())

# P2: Always DeepSeek
policies.append(summarize(
    "P2 Always DeepSeek",
    {t: ("fw", "deepseek", False) for t in TASKS},
    "1 model, 0 rules", "always escalate to deepseek"))

# P3: Local -> DeepSeek on low confidence (threshold sweep)
for T in (9, 10, 11):
    decisions = {}
    for t in TASKS:
        if local[t]["confidence"] < T:
            decisions[t] = ("fw", "deepseek", True)  # must run local to get confidence
        else:
            decisions[t] = ("local", None, True)
    policies.append(summarize(
        f"P3 Local->DeepSeek conf<{T}",
        decisions, "2 models, 1 rule", f"escalate if local confidence < {T}"))

# P4: Local -> DeepSeek on category (predictive: no local run when escalating)
decisions = {}
for t in TASKS:
    if CATS[t] in ESCALATE_CATEGORIES:
        decisions[t] = ("fw", "deepseek", False)  # category known upfront, skip local
    else:
        decisions[t] = ("local", None, True)
policies.append(summarize(
    "P4 Local->DeepSeek by category",
    decisions, "2 models, 1 rule",
    f"escalate categories {sorted(ESCALATE_CATEGORIES)} to deepseek"))

# P4b: Category routing but local uses RAW prompt (measured qwen_raw), not the
# confidence wrapper that breaks JSON extraction. Kept-local -> qwen_raw correct.
def p4b():
    correct = 0
    fw_tokens = 0
    lat = 0.0
    esc = 0
    for t in TASKS:
        if CATS[t] in ESCALATE_CATEGORIES:
            esc += 1
            correct += int(deepseek[t]["correct"])
            fw_tokens += deepseek[t]["total_tokens"]
            lat += deepseek[t]["total_latency_s"]
        else:
            correct += int(qwen_raw[t]["correct"])
            lat += qwen_raw[t]["total_latency_s"]
    return {"policy": "P4b Category, raw local prompt",
            "accuracy": f"{correct}/{N} ({correct/N:.0%})", "acc_val": correct/N,
            "fw_tokens": fw_tokens, "avg_latency_s": round(lat/N, 2), "escalations": esc,
            "complexity": "2 models, 1 rule", "rules": "category escalate + raw local prompt"}
policies.append(p4b())

# P5: Current router (threshold 7, escalate to ladder[0] = gpt-oss)
decisions = {}
for t in TASKS:
    if local[t]["confidence"] < 7:
        decisions[t] = ("fw", "gptoss", True)
    else:
        decisions[t] = ("local", None, True)
policies.append(summarize(
    "P5 Current router (conf<7 -> gpt-oss)",
    decisions, "2 models, 1 rule", "current deployed config"))

# --- report ---
print(f"{'POLICY':<38} {'ACCURACY':<14} {'FW_TOK':<8} {'AVG_LAT':<9} {'ESC':<5} {'COMPLEXITY':<16} RULE")
for p in policies:
    print(f"{p['policy']:<38} {p['accuracy']:<14} {p['fw_tokens']:<8} {p['avg_latency_s']:<9} "
          f"{p['escalations']:<5} {p['complexity']:<16} {p['rules']}")

(HERE / "policy_simulation.json").write_text(json.dumps(policies, indent=2))
print(f"\nGate = 16/20 (0.80) proxy for 16/19 (0.842). Wrote {HERE / 'policy_simulation.json'}")

# confidence discrimination check
print("\n--- confidence vs correctness (why P3 fails) ---")
wrong = [r for r in local_conf if not r["correct"]]
right = [r for r in local_conf if r["correct"]]
print(f"WRONG answers ({len(wrong)}): confidences = {sorted(r['confidence'] for r in wrong)}")
print(f"RIGHT answers ({len(right)}): confidences = {sorted(r['confidence'] for r in right)}")
