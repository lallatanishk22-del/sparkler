"""Thin client for Fireworks' OpenAI-compatible chat completions endpoint."""
import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()

DEFAULT_BASE_URL = "https://api.fireworks.ai/inference/v1"


# Token-minimizing system prompt. First principles: the score = input tokens +
# output tokens, and output usually dominates. This trims output by telling the
# model to skip preamble/restatement/explanation, WITHOUT forbidding content the
# task needs (a summary still summarizes, a plan still lists steps) - so it saves
# tokens without risking the accuracy gate.
_SYSTEM_PROMPT = (
    "Answer directly and concisely. Give only what the task asks for, with no "
    "preamble, no restating the question, and no extra explanation."
)


def call(prompt: str, model: str, max_tokens: int = 512, reasoning_effort: str = "low") -> dict:
    """reasoning_effort="low" cuts hidden reasoning tokens on Fireworks'
    reasoning-model catalog significantly (measured ~2x fewer completion
    tokens on a trivial prompt) - matters directly for the token score.
    A concise system prompt trims output tokens further."""
    api_key = os.environ.get("FIREWORKS_API_KEY")
    if not api_key:
        raise RuntimeError(
            "FIREWORKS_API_KEY is not set. Add it to .env (see .env.example)."
        )
    base_url = os.environ.get("FIREWORKS_BASE_URL", DEFAULT_BASE_URL)

    start = time.monotonic()
    resp = requests.post(
        f"{base_url}/chat/completions",
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": max_tokens,
            "reasoning_effort": reasoning_effort,
        },
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    latency_s = time.monotonic() - start

    usage = data.get("usage", {})
    message = data["choices"][0]["message"]
    answer = (message.get("content") or message.get("reasoning_content") or "").strip()
    return {
        "answer": answer,
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": usage.get("completion_tokens", 0),
        "latency_s": latency_s,
        "model": model,
    }
