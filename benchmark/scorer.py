"""Per-task scoring: objective checks where possible, local-model judge only
for genuinely subjective categories (summarization, planning)."""
import json
import re

from benchmark.runner import run_local

JUDGE_MODEL = "qwen2.5:7b"

_JUDGE_PROMPT = """Rate how well this response accomplishes the task, from 1 (bad/irrelevant) to 5 (excellent).
Respond ONLY with JSON: {{"score": <integer 1-5>}}

Task: {task}
Response: {response}
"""


def _normalize(s: str) -> str:
    return re.sub(r"[^a-z0-9.\-]", "", s.lower())


def score(task: dict, answer: str) -> dict:
    method = task["scoring_method"]

    if method == "exact":
        expected_norm = _normalize(str(task["expected"]))
        answer_norm = _normalize(answer)
        correct = expected_norm == answer_norm or expected_norm in answer_norm
        return {"correct": correct, "judge_score": None}

    if method == "contains":
        correct = str(task["expected"]).lower() in answer.lower()
        return {"correct": correct, "judge_score": None}

    if method == "json_fields":
        correct = False
        parsed = None
        match = re.search(r"\{.*\}", answer, re.DOTALL)
        if match:
            try:
                parsed = json.loads(match.group(0))
            except json.JSONDecodeError:
                parsed = None
        if isinstance(parsed, dict):
            correct = all(
                str(parsed.get(k, "")).strip().lower() == str(v).strip().lower()
                for k, v in task["expected"].items()
            )
        return {"correct": correct, "judge_score": None, "json_valid": parsed is not None}

    if method == "judge":
        if not answer.strip():
            return {"correct": False, "judge_score": 0}
        result = run_local(
            JUDGE_MODEL,
            _JUDGE_PROMPT.format(task=task["prompt"], response=answer),
        )
        judge_score = 0
        try:
            m = re.search(r"\{.*\}", result["answer"], re.DOTALL)
            judge_score = int(json.loads(m.group(0))["score"]) if m else 0
        except (json.JSONDecodeError, KeyError, ValueError, TypeError, AttributeError):
            judge_score = 0
        return {"correct": judge_score >= 4, "judge_score": judge_score}

    raise ValueError(f"unknown scoring method: {method}")
