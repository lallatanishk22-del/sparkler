"""Streaming call wrappers that measure TTFT + total latency for both local
(Ollama) and Fireworks models, on the same interface."""
import json
import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()

OLLAMA_URL = "http://localhost:11434/api/generate"


def run_local(model: str, prompt: str, timeout: int = 120) -> dict:
    start = time.monotonic()
    ttft_s = None
    text = ""
    prompt_tokens = 0
    completion_tokens = 0
    try:
        resp = requests.post(
            OLLAMA_URL,
            json={"model": model, "prompt": prompt, "stream": True},
            timeout=timeout,
            stream=True,
        )
        resp.raise_for_status()
        for line in resp.iter_lines():
            if not line:
                continue
            chunk = json.loads(line)
            piece = chunk.get("response", "")
            if piece and ttft_s is None:
                ttft_s = time.monotonic() - start
            text += piece
            if chunk.get("done"):
                prompt_tokens = chunk.get("prompt_eval_count", 0)
                completion_tokens = chunk.get("eval_count", 0)
        total_s = time.monotonic() - start
        return {
            "success": True, "error": None, "answer": text.strip(),
            "ttft_s": ttft_s if ttft_s is not None else total_s,
            "total_latency_s": total_s,
            "prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
        }
    except Exception as e:
        return {
            "success": False, "error": str(e), "answer": "",
            "ttft_s": None, "total_latency_s": time.monotonic() - start,
            "prompt_tokens": 0, "completion_tokens": 0,
        }


def run_fireworks(model: str, prompt: str, max_tokens: int = 300, timeout: int = 60) -> dict:
    api_key = os.environ.get("FIREWORKS_API_KEY")
    base_url = os.environ.get("FIREWORKS_BASE_URL", "https://api.fireworks.ai/inference/v1")
    start = time.monotonic()
    ttft_s = None
    content = ""
    reasoning = ""
    prompt_tokens = 0
    completion_tokens = 0
    try:
        resp = requests.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens,
                "reasoning_effort": "low",
                "stream": True,
                "stream_options": {"include_usage": True},
            },
            timeout=timeout,
            stream=True,
        )
        if resp.status_code != 200:
            return {
                "success": False, "error": f"HTTP {resp.status_code}: {resp.text[:200]}",
                "answer": "", "ttft_s": None, "total_latency_s": time.monotonic() - start,
                "prompt_tokens": 0, "completion_tokens": 0,
            }
        for line in resp.iter_lines():
            if not line:
                continue
            line = line.decode("utf-8")
            if not line.startswith("data: "):
                continue
            payload = line[len("data: "):]
            if payload.strip() == "[DONE]":
                break
            chunk = json.loads(payload)
            usage = chunk.get("usage")
            if usage:
                prompt_tokens = usage.get("prompt_tokens", 0)
                completion_tokens = usage.get("completion_tokens", 0)
            choices = chunk.get("choices") or []
            if choices:
                delta = choices[0].get("delta", {})
                piece = delta.get("content") or delta.get("reasoning_content") or ""
                if piece and ttft_s is None:
                    ttft_s = time.monotonic() - start
                if delta.get("content"):
                    content += delta["content"]
                elif delta.get("reasoning_content"):
                    reasoning += delta["reasoning_content"]
        total_s = time.monotonic() - start
        answer = content.strip() or reasoning.strip()
        if not completion_tokens:
            completion_tokens = max(1, len(content + reasoning) // 4)
        return {
            "success": True, "error": None, "answer": answer,
            "ttft_s": ttft_s if ttft_s is not None else total_s,
            "total_latency_s": total_s,
            "prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
        }
    except Exception as e:
        return {
            "success": False, "error": str(e), "answer": "",
            "ttft_s": None, "total_latency_s": time.monotonic() - start,
            "prompt_tokens": 0, "completion_tokens": 0,
        }
