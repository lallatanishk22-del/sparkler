"""Program-aided solver: the free local model writes Python that computes the
answer; router/tools.py runs it. Turns math/code from a 'model does it in its
head' task (unreliable) into a 'model writes code, Python computes' task (reliable),
at zero Fireworks tokens."""
import re

from local import plain
from router import tools

_PROMPT = """You MUST solve this by writing Python code. Do NOT answer directly,
even if the answer seems obvious. Write a short Python program that computes the
answer and prints ONLY the final answer. Respond with ONLY the code inside a
```python code block.

Question: {q}"""


def _extract_code(text: str):
    m = re.search(r"```(?:python)?\s*(.*?)```", text, re.DOTALL)
    if m:
        return m.group(1).strip()
    if "print(" in text:  # model skipped the fences but wrote code
        return text.strip()
    return None


def solve(prompt: str, model: str = plain.LOCAL_MODEL) -> dict:
    r = plain.answer(_PROMPT.format(q=prompt), model=model)
    code = _extract_code(r["answer"])
    ok, output = (False, "")
    if code:
        ok, output = tools.run_python(code)
    return {
        "answer": output if ok else "",
        "ok": bool(ok and output),
        "code": code,
        "prompt_tokens": r["prompt_tokens"],
        "completion_tokens": r["completion_tokens"],
        "latency_s": r["latency_s"],
        "model": model,
    }
