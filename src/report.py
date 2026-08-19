"""results/summary.json → markdown tables for the README.

Usage:
    python -m src.report
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .aggregate import DIMENSIONS
from .locales import LANGS

APPROACH_ORDER = {"prompting": 0, "single-agent": 1}


def sort_key(cell: dict):
    return (cell["model"], APPROACH_ORDER.get(cell["approach"], 99),
            LANGS.index(cell["lang"]) if cell["lang"] in LANGS else 99)


def accuracy_table(cells: list[dict]) -> str:
    rows = ["| Model | Approach | Lang | Accuracy | " + " | ".join(DIMENSIONS)
            + " | Contract | Tool-valid | $ |",
            "|" + "---|" * (len(DIMENSIONS) + 7)]
    for cell in sorted(cells, key=sort_key):
        dims = [f"{cell['by_dimension'][d]['accuracy']:.0%}"
                if d in cell["by_dimension"] else "—" for d in DIMENSIONS]
        std = f" ±{cell['accuracy_std']:.2f}" if cell["n_runs"] > 1 else ""
        tool_valid = ("—" if cell["tool_valid_rate"] is None
                      else f"{cell['tool_valid_rate']:.0%}")
        rows.append(
            f"| {cell['model']} | {cell['approach']} | {cell['lang']} "
            f"| {cell['accuracy_mean']:.0%}{std} | " + " | ".join(dims)
            + f" | {cell['contract_rate']:.0%} | {tool_valid} | {cell['cost_usd']:.2f} |"
        )
    return "\n".join(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", default="results/summary.json")
    args = parser.parse_args()
    summary = json.loads(Path(args.summary).read_text())
    print(accuracy_table(summary["cells"]))
    print(f"\nTotal spend: ${summary['total_cost_usd']}")


if __name__ == "__main__":
    main()
