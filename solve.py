"""Submission entrypoint.

Interface (adjust to the container's actual contract once confirmed):
  - `python solve.py "prompt text"`    -> prints the answer
  - `echo "prompt" | python solve.py`  -> prints the answer
  - JSONL batch: `python solve.py --batch tasks.jsonl` where each line is
    {"id": ..., "prompt": ...}; prints one {"id","answer"} JSON per line.

Programmatic: `from router.router import solve; solve(prompt)`.
"""
import json
import sys

from dotenv import load_dotenv

load_dotenv()

from router.router import route, solve  # noqa: E402


def _batch(path):
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            task = json.loads(line)
            ans = solve(task["prompt"])
            print(json.dumps({"id": task.get("id"), "answer": ans}))


def main():
    args = sys.argv[1:]
    if args and args[0] == "--batch":
        _batch(args[1])
    elif args:
        print(solve(" ".join(args)))
    else:
        prompt = sys.stdin.read().strip()
        if prompt:
            print(solve(prompt))


if __name__ == "__main__":
    main()
