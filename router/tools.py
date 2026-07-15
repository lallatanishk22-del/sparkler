"""The 'calculator': a restricted Python executor. Runs a short snippet in a
sandbox with only safe builtins and a hard timeout, captures its printed output.

This is what lets the free local model handle math/code without doing the
arithmetic in its head: the model writes the code, Python computes the answer.
Note: safe for our own simple arithmetic/code snippets; not a hardened sandbox
for hostile input.
"""
import contextlib
import io
import signal

_SAFE_BUILTINS = {
    "print": print, "len": len, "sum": sum, "range": range, "abs": abs,
    "min": min, "max": max, "round": round, "sorted": sorted, "int": int,
    "float": float, "str": str, "list": list, "dict": dict, "set": set,
    "tuple": tuple, "enumerate": enumerate, "zip": zip, "map": map,
    "filter": filter, "pow": pow, "divmod": divmod, "reversed": reversed,
    "all": all, "any": any, "bool": bool,
}


class _Timeout(Exception):
    pass


def _handler(signum, frame):
    raise _Timeout()


def run_python(code: str, timeout: int = 5):
    """Returns (ok, output_string). ok is False on any error/timeout."""
    out = io.StringIO()
    old = signal.signal(signal.SIGALRM, _handler)
    signal.alarm(timeout)
    try:
        with contextlib.redirect_stdout(out):
            exec(code, {"__builtins__": _SAFE_BUILTINS}, {})  # noqa: S102
        return True, out.getvalue().strip()
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)
