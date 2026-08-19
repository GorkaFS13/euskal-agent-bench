"""Run one (approach, model, language) cell over the battery, n times.

Usage:
    python -m src.run --approach single-agent --provider mock --lang eu
    python -m src.run --approach prompting --provider anthropic --model claude-haiku-4-5 --lang eu --runs 3
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from collections import defaultdict
from pathlib import Path

from .approaches import APPROACHES
from .evaluate import score
from .locales import LANGS, extract_answer
from .providers import get_provider
from .types import RunResult

PRICES_PER_MTOK = {  # (input $, output $)
    "claude-opus-5": (5.0, 25.0),
    "claude-sonnet-5": (3.0, 15.0),
    "claude-haiku-4-5": (1.0, 5.0),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approach", choices=sorted(APPROACHES), required=True)
    parser.add_argument("--provider", choices=["mock", "anthropic", "ollama"], required=True)
    parser.add_argument("--model", default=None)
    parser.add_argument("--lang", choices=LANGS, required=True)
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--tasks", default="tasks/tasks.json")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    provider = get_provider(args.provider, args.model)
    tasks = json.loads(Path(args.tasks).read_text())
    model_label = provider.name.split(":", 1)[-1] if ":" in provider.name else provider.name

    runs = []
    for run_index in range(args.runs):
        records = run_battery(tasks, args.approach, provider, args.lang)
        summary = summarize(records, model_label)
        runs.append({"records": records, "summary": summary})
        print(f"run {run_index + 1}/{args.runs}: "
              f"{summary['passed']}/{summary['total']} ({summary['accuracy']:.0%}) | "
              f"contract {summary['contract_rate']:.0%} | "
              f"tool-valid {fmt_rate(summary['tool_valid_rate'])} | "
              f"${summary['cost_usd']:.4f}")

    payload = {
        "approach": args.approach, "provider": provider.name, "model": model_label,
        "lang": args.lang, "n_runs": args.runs,
        "aggregate": aggregate(runs),
        "runs": runs,
    }
    out_path = Path(args.out or f"results/{args.approach}--{model_label}--{args.lang}.json")
    out_path.parent.mkdir(exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2))
    agg = payload["aggregate"]
    print(f"\n{args.approach} · {model_label} · {args.lang} (n={args.runs}): "
          f"accuracy {agg['accuracy_mean']:.0%} ± {agg['accuracy_std']:.2f} | "
          f"total ${agg['cost_usd']:.4f}\nResults written to {out_path}")


def run_battery(tasks: list, approach: str, provider, lang: str) -> list[dict]:
    run_approach = APPROACHES[approach]
    records = []
    for task in tasks:
        start = time.perf_counter()
        try:
            result = run_approach(task, provider, lang)
            error = None
        except Exception as exc:  # a crashed task counts as failed, not as a crashed run
            result, error = RunResult(text=""), f"{type(exc).__name__}: {exc}"
        latency = time.perf_counter() - start

        answer = extract_answer(result.text, lang)
        passed = error is None and score(task, answer, lang)
        records.append({
            "id": task["id"], "dimension": task["dimension"],
            "passed": passed, "answer": answer,
            "contract_ok": answer is not None,
            "latency_s": round(latency, 2), "llm_calls": result.llm_calls,
            "input_tokens": result.input_tokens, "output_tokens": result.output_tokens,
            "tool_calls": result.tool_calls, "tool_errors": result.tool_errors,
            "tool_unknown": result.tool_unknown,
            "error": error,
        })
        marker = "PASS" if passed else "FAIL"
        print(f"  [{marker}] {task['id']} ({latency:.1f}s)" + (f" — {error}" if error else ""))
    return records


def summarize(records: list[dict], model_label: str) -> dict:
    by_dimension: dict[str, dict] = defaultdict(lambda: {"passed": 0, "total": 0})
    for record in records:
        stats = by_dimension[record["dimension"]]
        stats["total"] += 1
        stats["passed"] += record["passed"]
    total, passed = len(records), sum(r["passed"] for r in records)
    input_tokens = sum(r["input_tokens"] for r in records)
    output_tokens = sum(r["output_tokens"] for r in records)
    tool_calls = sum(r["tool_calls"] for r in records)
    tool_bad = sum(r["tool_errors"] + r["tool_unknown"] for r in records)
    price_in, price_out = PRICES_PER_MTOK.get(model_label, (0.0, 0.0))
    return {
        "total": total, "passed": passed,
        "accuracy": passed / total if total else 0.0,
        "contract_rate": sum(r["contract_ok"] for r in records) / total if total else 0.0,
        "tool_valid_rate": (tool_calls - tool_bad) / tool_calls if tool_calls else None,
        "tool_calls": tool_calls, "tool_unknown": sum(r["tool_unknown"] for r in records),
        "by_dimension": dict(by_dimension),
        "input_tokens": input_tokens, "output_tokens": output_tokens,
        "mean_latency_s": round(sum(r["latency_s"] for r in records) / total, 2) if total else 0,
        "cost_usd": round((input_tokens * price_in + output_tokens * price_out) / 1e6, 4),
    }


def aggregate(runs: list[dict]) -> dict:
    accuracies = [r["summary"]["accuracy"] for r in runs]
    contracts = [r["summary"]["contract_rate"] for r in runs]
    return {
        "accuracy_mean": statistics.mean(accuracies),
        "accuracy_std": statistics.stdev(accuracies) if len(accuracies) > 1 else 0.0,
        "contract_rate_mean": statistics.mean(contracts),
        "cost_usd": round(sum(r["summary"]["cost_usd"] for r in runs), 4),
        "total_tokens": sum(r["summary"]["input_tokens"] + r["summary"]["output_tokens"]
                            for r in runs),
    }


def fmt_rate(rate: float | None) -> str:
    return "—" if rate is None else f"{rate:.0%}"


if __name__ == "__main__":
    main()
