"""Router V1: evidence-backed category routing.

  - extraction / classification  -> local qwen2.5:7b   (0 Fireworks tokens)
  - everything else / uncertain   -> deepseek-v4-pro    (hosted)

No confidence gate, no escalation ladder. On engine failure, falls back to the
other engine so a transient error never loses a task outright.
"""
from local import plain as local_engine
from local import solver as local_solver
from router import classifier, config, deterministic, fireworks_client


def _local_result(prompt, note):
    r = local_engine.answer(prompt, model=config.LOCAL_MODEL)
    return {
        "answer": r["answer"],
        "decision": note,
        "model_used": r["model"],
        "fireworks_tokens": 0,
        "fireworks_prompt_tokens": 0,
        "fireworks_completion_tokens": 0,
        "local_tokens": r["prompt_tokens"] + r["completion_tokens"],
        "latency_s": r["latency_s"],
    }


def _fireworks_result(prompt, note):
    r = fireworks_client.call(prompt, model=config.FIREWORKS_MODEL,
                              max_tokens=config.FIREWORKS_MAX_TOKENS)
    return {
        "answer": r["answer"],
        "decision": note,
        "model_used": r["model"],
        "fireworks_tokens": r["prompt_tokens"] + r["completion_tokens"],
        "fireworks_prompt_tokens": r["prompt_tokens"],
        "fireworks_completion_tokens": r["completion_tokens"],
        "local_tokens": 0,
        "latency_s": r["latency_s"],
    }


def _solver_result(prompt, category):
    """math/coding via the program-aided solver. Returns None if the solver
    could not produce a runnable answer (caller then escalates to hosted)."""
    s = local_solver.solve(prompt, model=config.LOCAL_MODEL)
    if not s["ok"]:
        return None
    return {
        "answer": s["answer"],
        "decision": f"local-solver:{category}",
        "model_used": s["model"] + "+python",
        "fireworks_tokens": 0,
        "fireworks_prompt_tokens": 0,
        "fireworks_completion_tokens": 0,
        "local_tokens": s["prompt_tokens"] + s["completion_tokens"],
        "latency_s": s["latency_s"],
    }


def route(prompt: str) -> dict:
    # Deterministic arithmetic fast-path: if code can compute the exact answer,
    # do it (free, guaranteed). Only fires on recognized patterns; otherwise
    # falls through to normal routing. Never guesses.
    computed = deterministic.try_solve(prompt)
    if computed is not None:
        return {
            "answer": computed,
            "decision": "deterministic:arithmetic",
            "model_used": "python",
            "fireworks_tokens": 0, "fireworks_prompt_tokens": 0,
            "fireworks_completion_tokens": 0, "local_tokens": 0,
            "latency_s": 0.0, "category": "math",
        }

    category = classifier.categorize(prompt)

    if category in config.LOCAL_SOLVER_CATEGORIES:
        try:
            result = _solver_result(prompt, category)
        except Exception:
            result = None
        if result is None:  # solver failed -> escalate rather than risk a wrong answer
            result = _fireworks_result(prompt, f"fireworks:{category}-solver-fallback")
    elif category in config.LOCAL_CATEGORIES:
        try:
            result = _local_result(prompt, f"local:{category}")
        except Exception as e:
            result = _fireworks_result(prompt, "fireworks:local-fallback")
            result["fallback_error"] = str(e)
    else:
        try:
            result = _fireworks_result(prompt, f"fireworks:{category}")
        except Exception as e:
            result = _local_result(prompt, "local:fireworks-fallback")
            result["fallback_error"] = str(e)

    result["category"] = category
    return result


def solve(prompt: str) -> str:
    """Submission entrypoint: prompt in, answer string out."""
    return route(prompt)["answer"]
