"""Local model runner (Ollama). Zero Fireworks tokens."""
import json
import time

import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
LOCAL_MODEL = "qwen2.5:7b"

_PROMPT_TEMPLATE = """Answer the user's question as accurately as possible.
Then rate your own confidence that your answer is fully correct, from 1 (guessing) to 10 (certain).

Be strict and conservative when rating confidence. Rate LOW (1-4) if the question requires:
- precise multi-step arithmetic or exact numeric computation
- exact dates, statistics, or facts you might misremember
- recent events or information that may be outdated
- careful multi-step reasoning where a small slip changes the answer
Rate HIGH (7-10) only for things you are certain of: common knowledge, simple
facts, or reasoning you can fully verify step by step in your own answer.

Respond ONLY with JSON in this exact shape:
{{"answer": "<your answer>", "confidence": <integer 1-10>}}

Question: {question}
"""


def answer(prompt: str, model: str = LOCAL_MODEL) -> dict:
    """Run a prompt through the local model. Returns answer, confidence, tokens, latency."""
    start = time.monotonic()
    resp = requests.post(
        OLLAMA_URL,
        json={
            "model": model,
            "prompt": _PROMPT_TEMPLATE.format(question=prompt),
            "format": "json",
            "stream": False,
        },
        timeout=120,
    )
    resp.raise_for_status()
    data = resp.json()
    latency_s = time.monotonic() - start

    try:
        parsed = json.loads(data["response"])
        text = str(parsed.get("answer", "")).strip()
        confidence = int(parsed.get("confidence", 1))
    except (json.JSONDecodeError, KeyError, TypeError, ValueError):
        text = data.get("response", "").strip()
        confidence = 1  # unparsable output -> treat as low confidence, force escalation

    return {
        "answer": text,
        "confidence": max(1, min(10, confidence)),
        "prompt_tokens": data.get("prompt_eval_count", 0),
        "completion_tokens": data.get("eval_count", 0),
        "latency_s": latency_s,
        "model": model,
    }
