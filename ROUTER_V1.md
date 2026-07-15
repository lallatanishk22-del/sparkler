# Router V1 — Design & Evidence

Evidence-backed category router for the AMD/Fireworks Track 1 hackathon.
Scoring: pass the accuracy gate (≥16/19), then rank by fewest Fireworks tokens.
Local inference costs zero Fireworks tokens.

## Policy

| Task category | Route to | Fireworks tokens |
|---|---|---|
| extraction | local qwen2.5:7b | 0 |
| classification | local qwen2.5:7b | 0 |
| everything else (math, coding, reasoning, summarization, planning, unknown) | deepseek-v4-pro | billed |

No confidence gate. No escalation ladder. One hosted model.

## Why each decision (traceable to the 20-task benchmark)

**Local for extraction + classification.** In `benchmark/results.json`, qwen2.5:7b
scored 3/3 on classification and 3/3 on extraction (with the plain prompt), at zero
Fireworks tokens. These are the two *objectively* scored categories where qwen was
perfect, so keeping them local is the safe way to cut tokens.

**Escalate math / coding / reasoning.** qwen scored only 2/3 on each — systematic
misses on exact-computation items (`math1`, `coding1`, `reasoning2`). DeepSeek scored
3/3. These categories cannot be trusted locally against the accuracy gate.

**Escalate summarization + planning despite qwen scoring well.** qwen was 2/2 and 3/3
here, but those categories were scored by a qwen-based judge grading qwen's own output
(circular), and the real gate uses an unknown judge. The benchmark does not provide
*trustworthy* support for local handling, so we escalate them — consistent with
"default to DeepSeek when uncertain."

**DeepSeek V4 Pro as the single hosted model.** In the benchmark it was Pareto-dominant:
20/20 accuracy at 158 avg tokens — the lowest token count of any hosted model, beating
gpt-oss-120b (171), kimi-k2p6 (226), glm-5p2 (246), glm-5p1 (266) on accuracy AND tokens.
kimi-k2p5 returned HTTP 500 on all 20 calls and is excluded. A ladder adds complexity
with no measured benefit, so there is one target.

**No confidence gate.** Measured: qwen rated all 4 of its wrong answers 10/10 confidence;
P(correct | confidence=10) = 0.73. Confidence carries no usable signal, and the previous
confidence-cascade router escalated nothing and scored 80% (below the gate). Removed.

`reasoning_effort="low"` is set on hosted calls — measured to roughly halve completion
tokens on Fireworks' reasoning models with no accuracy loss on the benchmark.

## Verification (all passed)

- **End-to-end (20 tasks):** 20/20 correct; 6 routed local at 0 Fireworks tokens;
  3091 total Fireworks tokens (vs 3152 for Always-DeepSeek).
- **Submission interface:** `solve.py` supports arg, stdin, and `--batch file.jsonl`;
  `router.router.solve(prompt)->str` for programmatic use.
- **Token accounting:** invariant holds across all tasks — local decisions bill 0
  Fireworks tokens; hosted decisions bill 0 local tokens; 0 violations.
- **Error handling:** Fireworks failure falls back to local; local failure falls back to
  Fireworks; both record `fallback_error` and never crash or lose a task. Fallback is an
  *availability* safety net, not an accuracy guarantee.

## Known risks (bounded, not blocking)

1. **Extraction fragility.** On one unseen hand-test, qwen extracted the whole sentence
   instead of the name (`{"name":"Sam went home."}`). The frozen benchmark supports
   extraction-local (3/3), but it is the shakier of the two local categories. Mitigation
   is one line: remove `"extraction"` from `LOCAL_CATEGORIES` in `router/config.py` to
   send it to DeepSeek (safer, slightly more tokens). Bounded because extraction is a
   minority of tasks and the gate has margin.
2. **Category detection is heuristic.** `router/classifier.py` keyword-matches the known
   task shapes; unmatched prompts default to DeepSeek (gate-safe, costs tokens).
3. **Submission interface is assumed.** The container's exact invocation contract is
   unconfirmed; `solve.py` covers the common patterns but must be checked against the
   real spec.

## Files

- `router/router.py` — routing + fallback + token accounting
- `router/classifier.py` — heuristic categorizer
- `router/config.py` — policy constants (evidence-cited)
- `router/fireworks_client.py` — hosted client (`reasoning_effort=low`)
- `local/plain.py` — plain local call (no confidence wrapper)
- `solve.py` — submission entrypoint
- `eval/verify_v1.py` — end-to-end verification
