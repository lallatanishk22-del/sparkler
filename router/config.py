"""Router V1 configuration. Every value is traceable to the 20-task benchmark
(benchmark/results.json, benchmark/leaderboard.json, benchmark/policy_simulation.json).

Design: category routing, no confidence gate, single hosted model.
"""

# Categories kept on the free local model (qwen2.5:7b).
# Only classification: a closed-set label task (sentiment / spam / sentence-type)
# where qwen was 3/3 in the benchmark and robust on hand-tests. Low generalization
# risk, so it's the safe token saving.
#
# extraction was REMOVED from local (was 3/3 in-benchmark) after a demonstrated
# generalization failure during verification: on an unseen phrasing qwen returned
# {"name": "Sam went home."} instead of "Sam". Cost of escalating it is ~132
# Fireworks tokens/task (measured); the accuracy gate is catastrophic if failed,
# so removing a proven failure mode outweighs the small token saving.
#
# summarization/planning are also NOT local: their benchmark "success" was scored
# by qwen judging qwen (circular), and the real gate uses an unknown judge.
LOCAL_CATEGORIES = {"classification"}

# DISABLED for submission (proven unsafe on 2026-07-11 measurement).
# The program-aided solver was supposed to make the local model reliable on
# math/coding by writing Python that computes the answer. But the model cheats:
# it does the arithmetic in its head and writes `print(9)` instead of
# `print(len('benchmark'))`, so Python just prints the model's guess. Observed a
# confident WRONG answer (`print(10)` for len('benchmark')==9) that bypassed the
# fallback -- catastrophic for the accuracy gate. Reverted to hosted for these
# categories. The solver code is kept for post-hackathon work (needs a mechanism
# that forces real computation, e.g. running the code embedded in the question).
LOCAL_SOLVER_CATEGORIES = set()

LOCAL_MODEL = "qwen2.5:7b"

# Single hosted escalation target. deepseek-v4-pro was Pareto-dominant in the
# benchmark: 20/20 accuracy at the fewest tokens (158 avg) of any hosted model,
# beating gpt-oss / glm / kimi on accuracy AND tokens. No ladder needed.
FIREWORKS_MODEL = "accounts/fireworks/models/deepseek-v4-pro"

# Cap on hosted output tokens (Fireworks tokens are the scored metric).
FIREWORKS_MAX_TOKENS = 512
