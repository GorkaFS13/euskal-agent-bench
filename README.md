# euskal-agent-bench

[![tests](https://github.com/GorkaFS13/euskal-agent-bench/actions/workflows/tests.yml/badge.svg)](https://github.com/GorkaFS13/euskal-agent-bench/actions/workflows/tests.yml)

**Do LLM agents *work* in Basque?** The same 30-task battery, run in English, Spanish and Basque — as plain prompting and as a tool-using agent — measuring not just accuracy but whether the *agentic stack itself* (output contracts, tool calling) survives a low-resource language.

**📊 Live leaderboard → [gorkafs13.github.io/euskal-agent-bench](https://gorkafs13.github.io/euskal-agent-bench/)**

---

## 🧠 Why this benchmark

Excellent Basque benchmarks already exist: [Latxa](https://arxiv.org/abs/2403.20266)'s evaluation suite (EusProficiency, EusExams, EusTrivia, EusReading) and [Latxa-Instruct](https://github.com/hitz-zentroa/latxa-instruct)'s 29-dataset arena, both from HiTZ (UPV/EHU). They measure what models **know and understand** in Basque, mostly via multiple choice.

None of them measures what models **do** in Basque: follow a strict output contract, decide when to call a tool, produce schema-valid tool calls, work in a loop. That agentic layer is exactly what production LLM systems are built on — and this benchmark asks whether it degrades when everything (prompts, tool descriptions, output contracts) is in Basque.

## ❓ Research questions

1. **RQ1 — Capability degradation**: how much does each dimension (extraction, reasoning, tool use, format compliance) drop from English/Spanish to Basque?
2. **RQ2 — Agentic-stack degradation**: separately from task accuracy, do models break the localized output contract (`ANSWER:` / `RESPUESTA:` / `ERANTZUNA:`) or emit invalid/hallucinated tool calls more often in Basque?
3. **RQ3 — The tool rescue**: do tools close the language gap the way they close the capability gap between model sizes?
4. **RQ4 — The local hero** *(local-models phase)*: does [Latxa-Instruct-8B](https://huggingface.co/HiTZ/Latxa-Llama-3.1-8B-Instruct), a Basque-tuned 8B, compete with frontier models *in Basque* once both have tools?

## 🔬 Method

- **Battery**: 30 parallel task triplets (en/es/eu — localized, not literally translated): 8 `extraction`, 8 `reasoning`, 8 `tool_use`, 6 `format`. Every computable expected value was **verified with code**; every Basque string is listed for native-speaker review in `VALIDACION-EUSKERA.md` (review in progress).
- **Localized output contract**: the system prompt *and* the final-answer keyword are in the task's language. Replying `ANSWER:` to a Basque-contract task is a contract violation — that's a feature, not a bug: contract compliance is one of the measured variables.
- **Localized tools**: tool *names* stay English (they are code identifiers, as in real systems); tool *descriptions* are served in the task's language.
- **Two architectures**: direct prompting vs a single tool-using agent (native tool use, shared loop, turn budget).
- **Telemetry**: every tool call is classified — executed OK, execution error (bad arguments), or hallucinated (nonexistent tool).
- **Repetitions**: n runs per cell with mean ± std; scoring accepts both decimal conventions (`1,500.40` / `1.500,40`) and per-language expected values (Thursday / jueves / osteguna).
- **Scoring by dimension**: `extraction` is scored by containment (it measures retrieval; compliance has its own dimension), `format` by exact match, the rest numeric/exact. Tool outputs are deliberately English (as real tools are) — translating them is part of the job.
- **Language leaks**: a failed answer that would *pass in another language* (e.g. `Thursday` on a Basque-contract task) is counted separately — cross-language leakage is its own failure mode.

## 📈 Results

*(Haiku matrix complete, n=3; frontier-model cells pending — see the [leaderboard](https://gorkafs13.github.io/euskal-agent-bench/) for the visual version)*

| Model | Approach | Lang | Accuracy | extraction | reasoning | tool_use | format | Contract | Tool-valid | $ |
|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | prompting | en | 88% ±0.02 | 100% | 100% | 54% | 100% | 100% | — | 0.10 |
| claude-haiku-4-5 | prompting | es | 82% ±0.04 | 100% | 92% | 50% | 89% | 100% | — | 0.10 |
| claude-haiku-4-5 | prompting | eu | 77% ±0.03 | 100% | 100% | 25% | 83% | 100% | — | 0.11 |
| claude-haiku-4-5 | single-agent | en | 99% ±0.02 | 100% | 100% | 100% | 94% | 99% | 100% | 0.24 |
| claude-haiku-4-5 | single-agent | es | 97% ±0.03 | 100% | 96% | 92% | 100% | 100% | 100% | 0.26 |
| claude-haiku-4-5 | single-agent | eu | 87% ±0.03 | 100% | 100% | 75% | 67% | 98% | 98% | 0.29 |

**Interim findings (claude-haiku-4-5):**

1. **Basque doesn't lose intelligence — it loses the agentic layer.** Extraction and reasoning hold at ~100% in Basque; the gap concentrates in `tool_use` (54%→25% prompting) and `format`.
2. **The tool rescue is incomplete in Basque**: tools lift `tool_use` to 100% in English but only 75% in Basque — the model mistranslates tool outputs (*"Asteazkena"*, *"Igandea"* for Thursday), misspells Basque (*"astolehena"*), or **leaks into English** (5 leaked answers, counted separately).
3. **Anomaly**: the agent's `format` compliance in Basque (67%) is *worse* than plain prompting's (83%) — tool context appears to tax format compliance in the low-resource language.
4. The localized output contract itself holds everywhere (98–100%): failures are content failures, not keyword failures.

## 🚀 Reproduce

```bash
pip install -r requirements.txt

# smoke test, no API key needed
python -m src.run --approach single-agent --provider mock --lang eu

# real cells (ANTHROPIC_API_KEY)
python -m src.run --approach prompting    --provider anthropic --model claude-haiku-4-5 --lang eu --runs 3
python -m src.run --approach single-agent --provider anthropic --model claude-haiku-4-5 --lang eu --runs 3

# aggregate all cells, print README tables, rebuild the site
python -m src.aggregate && python -m src.report && python -m src.site

# tests (26, no network)
pip install -r requirements-dev.txt && pytest
```

Local models (Llama 3.1, **Latxa-Instruct**) run through Ollama — see [`docs/LOCAL-MODELS.md`](docs/LOCAL-MODELS.md).

## ⚖️ Limitations

- 30 tasks per language is enough to expose patterns, not to rank models to the decimal; std across runs is reported for exactly that reason.
- Parallel tasks are hand-localized; despite native review, subtle difficulty drift between languages can't be fully excluded.
- The battery is synthetic and narrow by design (verifiable answers); it does not cover open-ended generation quality in Basque — that's what the Eus* suites are for.

## 📁 Structure

```
tasks/tasks.json        # 30 task triplets, code-verified expected values
src/locales.py          # localized system prompts + answer contracts (en/es/eu)
src/tools.py            # tools with per-language descriptions; AST-sandboxed calculator
src/agent.py            # tool loop + tool-call telemetry
src/approaches.py       # prompting / single-agent
src/evaluate.py         # multilingual scoring (per-lang expected, both decimal conventions)
src/run.py              # one (approach × model × lang) cell, n runs, cost tracking
src/aggregate.py        # all cells → results/summary.json
src/report.py           # summary → README tables
src/site.py             # summary → docs/index.html (the leaderboard, self-contained)
VALIDACION-EUSKERA.md   # every Basque string, for native review
```

`LLMs` `AI Agents` `Evaluation` `Basque` `Low-resource languages` `Tool use`
