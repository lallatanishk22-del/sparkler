"""Agreement gate: ask two different free local models the same question. If
they agree, trust it (0 Fireworks tokens). If they disagree, the caller escalates
to the hosted model. Two models with different weaknesses rarely produce the SAME
wrong answer, so agreement is a much safer 'keep it free' signal than one model
alone (which happily gave confident wrong guesses)."""
import re

from local import plain

MODELS = ("qwen2.5:7b", "lfm2.5:latest")


def _canonical(text: str) -> str:
    """Reduce an answer to a comparable form: a number if it contains one,
    else lowercased text. Makes '80.0' and '80' compare equal."""
    nums = re.findall(r"-?\d+\.?\d*", text.replace(",", ""))
    if nums:
        v = float(nums[0])
        return str(int(v)) if v == int(v) else str(v)
    return text.strip().lower()


def solve(prompt: str, models=MODELS) -> dict:
    answers, raw, tokens, latency = [], [], 0, 0.0
    for m in models:
        r = plain.answer(prompt, model=m)
        answers.append(_canonical(r["answer"]))
        raw.append(r["answer"])
        tokens += r["prompt_tokens"] + r["completion_tokens"]
        latency += r["latency_s"]
    agree = len(set(answers)) == 1 and answers[0] != ""
    return {
        "answer": raw[0] if agree else "",
        "ok": agree,
        "canonical": answers,
        "local_tokens": tokens,
        "latency_s": latency,
    }
