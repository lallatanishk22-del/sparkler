# Fireworks Router — Hybrid Token-Efficient Routing Agent

Hackathon Track 1 (Beginner Friendly · AI Agent Track).

## The brief

Build an AI agent that completes a fixed set of tasks autonomously, deciding in
real time which Fireworks AI model is the cheapest one that can still answer
accurately. Fewest tokens wins, as long as accuracy stays above the threshold.

## Scoring rules

- Judged on **token count + output accuracy** only.
- Final scoring runs on a **standardized environment** (container). Develop anywhere.
- Only inference routed through `FIREWORKS_BASE_URL` counts toward the token score.
- **Local models inside the container count fully toward accuracy and cost
  zero Fireworks tokens** — the best possible ranking outcome.
- Run a local eval step to check output quality before submitting.

## Strategy

1. **Local-first**: answer everything possible with a local model (0 Fireworks tokens).
2. **Confidence gate**: score the local answer; only escalate when it looks weak.
3. **Cheapest-sufficient escalation**: when escalating, pick the smallest
   Fireworks model that historically passes that task type, not the biggest.
4. **Token discipline**: minimal prompts, no few-shot padding, capped max_tokens.
5. **Local eval harness** to measure accuracy vs. token spend before submitting.

## Layout (planned)

```
router/        # routing logic: classifier + confidence gate + escalation ladder
local/         # local model runner
eval/          # local eval harness: accuracy + token count report
tasks/         # the fixed task set (once we have it)
```
