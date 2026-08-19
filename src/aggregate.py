"""Fold all results/*.json cell files into results/summary.json.

The summary is the single input for the README tables (src.report) and the
leaderboard site (src.site).

Usage:
    python -m src.aggregate
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .evaluate import resolve_expected, score
from .locales import LANGS

DIMENSIONS = ["extraction", "reasoning", "tool_use", "format"]
MAX_GALLERY = 10


def analyze_failures(runs: list[dict], tasks_by_id: dict, lang: str) -> tuple[list[dict], int]:
    """Distinct failure examples for the gallery, plus the language-leak count.

    A *language leak* is an answer that fails its own language's expected value
    but would pass another language's (e.g. 'Monday' on a Basque-contract task).
    """
    failures, seen, leaks = [], set(), 0
    for run in runs:
        for rec in run["records"]:
            if rec["passed"] or rec.get("error"):
                continue
            task = tasks_by_id.get(rec["id"])
            if task is None:
                continue
            leaked_to = None
            if rec["answer"] is not None:
                leaked_to = next((o for o in LANGS if o != lang
                                  and score(task, rec["answer"], o)), None)
            if leaked_to:
                leaks += 1
            key = (rec["id"], rec["answer"])
            if key in seen:
                continue
            seen.add(key)
            prompt = task["prompts"][lang].replace("\n", " ")
            failures.append({
                "id": rec["id"], "dimension": rec["dimension"],
                "prompt_excerpt": prompt[:110] + ("…" if len(prompt) > 110 else ""),
                "answer": rec["answer"],
                "expected": str(resolve_expected(task["expected"], lang)),
                "leaked_to": leaked_to,
            })
    return failures[:MAX_GALLERY], leaks


def build_summary(result_files: list[Path], tasks: list[dict] | None = None) -> dict:
    tasks_by_id = {t["id"]: t for t in tasks} if tasks else {}
    cells = []
    for path in sorted(result_files):
        data = json.loads(path.read_text())
        if data["provider"] == "mock":  # smoke-test cells never reach the leaderboard
            continue
        runs = data["runs"]
        n = len(runs)
        by_dimension = {}
        for dim in DIMENSIONS:
            passes = [r["summary"]["by_dimension"].get(dim, {}).get("passed", 0) for r in runs]
            totals = [r["summary"]["by_dimension"].get(dim, {}).get("total", 0) for r in runs]
            if sum(totals):
                by_dimension[dim] = {
                    "accuracy": sum(passes) / sum(totals),
                    "passed": sum(passes) / n, "total": totals[0],
                }
        failures, leaks = analyze_failures(runs, tasks_by_id, data["lang"])
        tool_calls = sum(r["summary"]["tool_calls"] for r in runs)
        tool_bad = sum(
            sum(rec["tool_errors"] + rec["tool_unknown"] for rec in r["records"])
            for r in runs
        )
        cells.append({
            "approach": data["approach"], "model": data["model"], "lang": data["lang"],
            "n_runs": n,
            "accuracy_mean": data["aggregate"]["accuracy_mean"],
            "accuracy_std": data["aggregate"]["accuracy_std"],
            "contract_rate": data["aggregate"]["contract_rate_mean"],
            "tool_valid_rate": (tool_calls - tool_bad) / tool_calls if tool_calls else None,
            "tool_unknown": sum(r["summary"]["tool_unknown"] for r in runs),
            "language_leaks": leaks, "failures": failures,
            "by_dimension": by_dimension,
            "tokens_mean": data["aggregate"]["total_tokens"] / n,
            "mean_latency_s": sum(r["summary"]["mean_latency_s"] for r in runs) / n,
            "cost_usd": data["aggregate"]["cost_usd"],
        })
    return {
        "cells": cells,
        "total_cost_usd": round(sum(c["cost_usd"] for c in cells), 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", default="results")
    parser.add_argument("--tasks", default="tasks/tasks.json")
    args = parser.parse_args()
    files = [p for p in Path(args.results).glob("*.json") if p.name != "summary.json"]
    if not files:
        print(f"No result files in {args.results}/")
        return
    tasks = json.loads(Path(args.tasks).read_text())
    summary = build_summary(files, tasks)
    out = Path(args.results) / "summary.json"
    out.write_text(json.dumps(summary, indent=2))
    print(f"{len(summary['cells'])} cells → {out} (total spend ${summary['total_cost_usd']})")


if __name__ == "__main__":
    main()
