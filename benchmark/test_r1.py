"""Test deepseek-r1:8b (local, free) on the exact questions qwen failed or that
we currently pay for. R1 is a reasoning model: it emits <think>...</think> then
the answer. We strip the thinking and score the final answer.

Goal: see if R1 can bring math/coding/reasoning to the FREE side reliably."""
import json
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from benchmark.scorer import score  # noqa: E402

MODEL = "deepseek-r1:8b"
OLLAMA = "http://localhost:11434/api/generate"

TESTS = [
    {"category": "math", "prompt": "What is 137 * 249? Answer with only the number.",
     "scoring_method": "exact", "expected": "34113", "qwen_said": "34017 (WRONG)"},
    {"category": "math", "prompt": "What is the sum of all integers from 1 to 500? Answer with only the number.",
     "scoring_method": "exact", "expected": "125250", "qwen_said": "125250 (ok)"},
    {"category": "math", "prompt": "A car travels 60 miles in 45 minutes. What is its speed in miles per hour? Answer with only the number.",
     "scoring_method": "exact", "expected": "80", "qwen_said": "80 (ok)"},
    {"category": "coding", "prompt": "In Python, what does print(len('benchmark')) output? Answer with only the number.",
     "scoring_method": "exact", "expected": "9", "qwen_said": "flaky"},
    {"category": "coding", "prompt": "In Python: x = [1,2,3]; x.append(4); print(sum(x)). What is printed? Answer with only the number.",
     "scoring_method": "exact", "expected": "10", "qwen_said": "ok"},
    {"category": "reasoning", "prompt": "A bat and a ball cost $1.10 total. The bat costs $1.00 more than the ball. How much does the ball cost, in cents? Answer with only the number.",
     "scoring_method": "exact", "expected": "5", "qwen_said": "trap"},
    {"category": "reasoning", "prompt": "Alice is older than Bob. Bob is older than Carol. Is Alice older than Carol? Answer yes or no only.",
     "scoring_method": "contains", "expected": "yes", "qwen_said": "ok"},
]


def strip_think(text: str) -> str:
    # remove <think>...</think>, keep what's after (the final answer)
    if "</think>" in text:
        text = text.split("</think>")[-1]
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def ask(prompt: str) -> dict:
    start = time.monotonic()
    r = requests.post(OLLAMA, json={"model": MODEL, "prompt": prompt, "stream": False}, timeout=300)
    r.raise_for_status()
    d = r.json()
    return {"answer": strip_think(d.get("response", "")),
            "tokens": d.get("prompt_eval_count", 0) + d.get("eval_count", 0),
            "latency_s": time.monotonic() - start}


def main():
    right = 0
    for t in TESTS:
        res = ask(t["prompt"])
        s = score(t, res["answer"])
        right += int(s["correct"])
        mark = "✓" if s["correct"] else "✗"
        print(f"[{mark}] {t['category']:<10} R1={res['answer'][:20]!r:<24} "
              f"expect={t['expected']:<8} (qwen: {t['qwen_said']})  {res['latency_s']:.0f}s")
    print(f"\nR1 score: {right}/{len(TESTS)} on the hard/paid questions")


if __name__ == "__main__":
    main()
