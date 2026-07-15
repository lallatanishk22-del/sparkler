"""Plain local (Ollama) call: pass the task prompt through verbatim, no
confidence wrapper. The benchmark showed the JSON confidence wrapper broke
qwen's extraction (3/3 -> malformed); passing the prompt as-is keeps it clean."""
import time

import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
LOCAL_MODEL = "qwen2.5:7b"


def answer(prompt: str, model: str = LOCAL_MODEL, timeout: int = 120) -> dict:
    start = time.monotonic()
    resp = requests.post(
        OLLAMA_URL,
        json={"model": model, "prompt": prompt, "stream": False},
        timeout=timeout,
    )
    resp.raise_for_status()
    data = resp.json()
    return {
        "answer": data.get("response", "").strip(),
        "prompt_tokens": data.get("prompt_eval_count", 0),
        "completion_tokens": data.get("eval_count", 0),
        "latency_s": time.monotonic() - start,
        "model": model,
    }
