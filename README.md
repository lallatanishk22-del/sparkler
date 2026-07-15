<div align="center">

# ✨ Sparkler

### Reach for the cheap sparkler before you set off the fireworks

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![Fireworks AI](https://img.shields.io/badge/Fireworks_AI-DeepSeek_V4_Pro-orange)
![Local](https://img.shields.io/badge/Local-qwen2.5%3A7b-success)

*Every routing decision is backed by measured benchmark data — not intuition.*

</div>

---

## 💡 The idea

Most routers send every task to a paid model. **This one doesn't.** For each task it
picks the **cheapest engine that can still answer correctly** — Python first, a free
local model second, a paid Fireworks call only when nothing cheaper can be trusted —
so accuracy stays above the gate while **Fireworks token usage drops toward zero.**

Only inference through `FIREWORKS_BASE_URL` costs tokens. Local inference (Python + a
local model) is **free** — so the whole game is doing as much as possible for free
*without* dropping below the accuracy threshold.

---

## 🧭 How it routes

```
                          ┌─────────────────────────┐
          Prompt  ───────▶│         ROUTER          │
                          └────────────┬────────────┘
                                       │
        ┌──────────────────────────────┼──────────────────────────────┐
        ▼                              ▼                               ▼
 ┌─────────────┐              ┌─────────────────┐            ┌───────────────────┐
 │ Arithmetic  │              │ Classification  │            │  Everything else  │
 │             │              │                 │            │   / uncertain     │
 │  🐍 Python  │              │ 🖥️ qwen2.5:7b   │            │ ☁️ DeepSeek V4 Pro│
 │  exact·free │              │  local · free   │            │  Fireworks (paid) │
 └─────────────┘              └─────────────────┘            └───────────────────┘
   0 tokens                      0 tokens                        billed tokens
```

| Task type | Routed to | Fireworks tokens | Why (measured) |
|---|---|:---:|---|
| **Recognizable arithmetic** | 🐍 Python | **0** | LLMs *guess* numbers — 3 models all failed `137 × 249`. Python computes it exactly. |
| **Classification** | 🖥️ Local qwen2.5:7b | **0** | 100% accuracy on the benchmark, at zero cost. |
| **Everything else / uncertain** | ☁️ DeepSeek V4 Pro | billed | Pareto-best hosted model: top accuracy, fewest tokens. |

> 🔬 **No confidence gate** (measured non-predictive) and **no model ladder** (one hosted
> model dominated). Full evidence: **[ROUTER_V1.md](ROUTER_V1.md)** and the [`benchmark/`](benchmark/) folder.

---

## 🚀 Quick start

### 🐳 With Docker (local model baked in — self-contained)

```bash
docker build -t sparkler .

# single prompt
docker run --rm -e FIREWORKS_API_KEY=YOUR_KEY sparkler "What is 25% of 200?"

# batch: one {"id","prompt"} per line  →  one {"id","answer"} per line
docker run --rm -e FIREWORKS_API_KEY=YOUR_KEY -v "$PWD/tasks:/data" \
  sparkler --batch /data/tasks.jsonl
```

### 💻 Locally (development)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
ollama pull qwen2.5:7b            # local model (requires Ollama)
cp .env.example .env              # add your FIREWORKS_API_KEY

python solve.py "Classify the sentiment, one word: I love this."
python eval/verify_v1.py          # end-to-end verification
```

---

## 🧱 Project layout

| Path | What's inside |
|---|---|
| [`router/`](router/) | Routing logic — classifier, deterministic arithmetic, Fireworks client |
| [`local/`](local/) | Local model runner (Ollama) |
| [`benchmark/`](benchmark/) | The measurement suite that produced **every** routing decision |
| [`eval/`](eval/) | End-to-end verification harness |
| `solve.py` | CLI entrypoint — arg · stdin · `--batch` |
| `Dockerfile` | Self-contained container (local model baked in) |

---

## 📊 What the benchmark found

- **LLMs guess numbers, they don't compute them.** qwen (34017), DeepSeek-R1 (too slow),
  and Qwen-Math (33783) all failed `137 × 249`. Python returns `34113` — free, instant.
- **Self-reported confidence is noise.** `P(correct | confidence = 10) = 0.73`. Not usable
  as a routing signal — so it isn't used.
- **DeepSeek V4 Pro dominates the hosted models** — highest accuracy *and* fewest tokens.

---

<div align="center">

*Deterministic where possible, local where reliable, paid only when it counts.*

</div>
