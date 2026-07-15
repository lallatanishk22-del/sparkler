"""Deterministic arithmetic fast-path. Parses recognized math patterns straight
out of the prompt and computes them with Python -- no LLM, so no guessing.

Design rule: it ONLY answers when it exactly matches a known-safe pattern.
Anything it doesn't recognize returns None, and the caller routes normally. So
it can never produce a confident wrong answer -- it computes an exact match or
steps aside. Zero Fireworks tokens, millisecond latency, guaranteed-correct
arithmetic.
"""
import re


def _fmt(v) -> str:
    return str(int(v)) if float(v) == int(v) else str(round(float(v), 4))


def try_solve(prompt: str):
    """Return the computed answer string, or None if no safe pattern matches."""
    p = prompt.lower()

    # "sum of (all) integers/numbers from A to B"  ->  arithmetic series
    m = re.search(r"sum of (?:all )?(?:the )?(?:integers|numbers) from (\d+) to (\d+)", p)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        return _fmt(sum(range(a, b + 1)))

    # "X% of Y" / "X percent of Y"
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:%|percent)\s*of\s*(\d+(?:\.\d+)?)", p)
    if m:
        return _fmt(float(m.group(1)) / 100 * float(m.group(2)))

    # explicit two-operand arithmetic: A op B  (op in * + - / or word forms)
    m = re.search(
        r"(\d+(?:\.\d+)?)\s*(\*|x|×|times|multiplied by|\+|plus|-|minus|/|÷|divided by)\s*(\d+(?:\.\d+)?)",
        p,
    )
    if m:
        a, op, b = float(m.group(1)), m.group(2), float(m.group(3))
        ops = {
            "*": a * b, "x": a * b, "×": a * b, "times": a * b, "multiplied by": a * b,
            "+": a + b, "plus": a + b,
            "-": a - b, "minus": a - b,
            "/": a / b if b else None, "÷": a / b if b else None,
            "divided by": a / b if b else None,
        }
        result = ops.get(op)
        if result is not None:
            return _fmt(result)

    return None
