"""results/summary.json → docs/index.html — the public leaderboard.

Static, self-contained (inline CSS, inline SVG, no JS libraries), theme-aware
(light/dark via prefers-color-scheme and data-theme), served by GitHub Pages.

Usage:
    python -m src.site
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from .aggregate import DIMENSIONS
from .locales import LANGS

LANG_LABELS = {"en": "English", "es": "Español", "eu": "Euskara"}
SITE_URL = "https://gorkafs13.github.io/euskal-agent-bench/"
APPROACH_ORDER = {"prompting": 0, "single-agent": 1}

# validated reference palette: first three categorical slots (all-pairs safe)
CSS = """
:root {
  color-scheme: light;
  --surface: #fcfcfb; --page: #f9f9f7;
  --ink: #0b0b0b; --ink-2: #52514e; --muted: #898781;
  --grid: #e1e0d9; --axis: #c3c2b7; --border: rgba(11,11,11,0.10);
  --lang-en: #2a78d6; --lang-es: #eb6834; --lang-eu: #1baf7a;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
    --surface: #1a1a19; --page: #0d0d0d;
    --ink: #ffffff; --ink-2: #c3c2b7; --muted: #898781;
    --grid: #2c2c2a; --axis: #383835; --border: rgba(255,255,255,0.10);
    --lang-en: #3987e5; --lang-es: #d95926; --lang-eu: #199e70;
  }
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --surface: #1a1a19; --page: #0d0d0d;
  --ink: #ffffff; --ink-2: #c3c2b7; --muted: #898781;
  --grid: #2c2c2a; --axis: #383835; --border: rgba(255,255,255,0.10);
  --lang-en: #3987e5; --lang-es: #d95926; --lang-eu: #199e70;
}
* { box-sizing: border-box; margin: 0; }
body {
  background: var(--page); color: var(--ink);
  font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
  line-height: 1.5;
}
.wrap { max-width: 1000px; margin: 0 auto; padding: 40px 20px 64px; }
header h1 { font-size: 1.9rem; letter-spacing: -0.02em; }
header .tag { color: var(--ink-2); font-size: 1.05rem; margin-top: 4px; }
header .links { margin-top: 10px; font-size: 0.9rem; }
header .links a { color: var(--lang-en); text-decoration: none; }
header .links a:hover { text-decoration: underline; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
         gap: 12px; margin: 28px 0; }
.tile { background: var(--surface); border: 1px solid var(--border);
        border-radius: 10px; padding: 16px 18px; }
.tile .v { font-size: 1.9rem; font-weight: 650; letter-spacing: -0.02em; }
.tile .k { color: var(--ink-2); font-size: 0.85rem; margin-top: 2px; }
.card { background: var(--surface); border: 1px solid var(--border);
        border-radius: 10px; padding: 20px 22px; margin: 18px 0; }
.card h2 { font-size: 1.05rem; margin-bottom: 2px; }
.card .sub { color: var(--ink-2); font-size: 0.85rem; margin-bottom: 14px; }
.legend { display: flex; gap: 16px; flex-wrap: wrap; font-size: 0.82rem;
          color: var(--ink-2); margin-bottom: 10px; }
.legend .swatch { display: inline-block; width: 10px; height: 10px;
                  border-radius: 3px; margin-right: 6px; vertical-align: baseline; }
svg { width: 100%; height: auto; display: block; }
svg text { font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }
.panels { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }
.gallery { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; }
.fcard { border: 1px solid var(--border); border-radius: 8px; padding: 12px 14px;
         display: flex; flex-direction: column; gap: 6px; }
.fcard .q { color: var(--ink-2); font-size: 0.8rem; }
.fcard .row { font-size: 0.85rem; }
.fcard .row code { font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
                   font-size: 0.82rem; }
.chip { display: inline-block; font-size: 0.72rem; color: var(--ink-2);
        border: 1px solid var(--border); border-radius: 99px; padding: 1px 8px;
        margin-right: 6px; }
.chip.leak { color: var(--lang-es); border-color: var(--lang-es); font-weight: 600; }
.tablewrap { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-size: 0.85rem; }
th, td { text-align: right; padding: 7px 10px; border-bottom: 1px solid var(--grid); }
th { color: var(--ink-2); font-weight: 600; }
th:first-child, td:first-child, th:nth-child(2), td:nth-child(2),
th:nth-child(3), td:nth-child(3) { text-align: left; }
td { font-variant-numeric: tabular-nums; white-space: nowrap; }
tr.lang-eu td { font-weight: 600; }
footer { color: var(--muted); font-size: 0.82rem; margin-top: 36px; }
footer a { color: var(--ink-2); }
"""


def pct(value: float | None) -> str:
    return "—" if value is None else f"{round(value * 100)}%"


def bar_chart(groups: list[dict], width: int = 940, highlight_eu: bool = True) -> str:
    """Grouped bars: one group per entry, one bar per language (0..1 values).

    groups: [{label, values: {lang: float|None}, detail: {lang: str}}]
    """
    top, bottom, left, right = 16, 42, 40, 8
    plot_h = 190
    height = top + plot_h + bottom
    n = len(groups)
    group_w = (width - left - right) / max(n, 1)
    bar_w = min(26, (group_w - 24) / len(LANGS))
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" '
             f'aria-label="Grouped bar chart">']
    for tick in (0, 0.25, 0.5, 0.75, 1.0):
        y = top + plot_h * (1 - tick)
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width - right}" y2="{y:.1f}" '
                     f'stroke="var(--grid)" stroke-width="1"/>')
        parts.append(f'<text x="{left - 8}" y="{y + 4:.1f}" text-anchor="end" '
                     f'font-size="11" fill="var(--muted)">{round(tick * 100)}</text>')
    for gi, group in enumerate(groups):
        gx = left + gi * group_w + group_w / 2
        total_bars_w = bar_w * len(LANGS) + 2 * (len(LANGS) - 1)
        x0 = gx - total_bars_w / 2
        for li, lang in enumerate(LANGS):
            value = group["values"].get(lang)
            if value is None:
                continue
            bh = max(plot_h * value, 2)
            x = x0 + li * (bar_w + 2)
            y = top + plot_h - bh
            r = min(4, bh / 2, bar_w / 2)
            path = (f"M{x:.1f},{y + r:.1f} a{r},{r} 0 0 1 {r},{-r} "
                    f"h{bar_w - 2 * r:.1f} a{r},{r} 0 0 1 {r},{r} "
                    f"v{bh - r:.1f} h{-bar_w:.1f} Z")
            tip = html.escape(f"{group['label']} · {LANG_LABELS[lang]}: "
                              + group["detail"].get(lang, pct(value)))
            parts.append(f'<path d="{path}" fill="var(--lang-{lang})">'
                         f"<title>{tip}</title></path>")
            if highlight_eu and lang == "eu":
                parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{y - 5:.1f}" '
                             f'text-anchor="middle" font-size="11" font-weight="600" '
                             f'fill="var(--ink-2)">{pct(value)}</text>')
        label = html.escape(group["label"])
        parts.append(f'<text x="{gx:.1f}" y="{top + plot_h + 18}" text-anchor="middle" '
                     f'font-size="11.5" fill="var(--ink-2)">{label}</text>')
        if group.get("sublabel"):
            parts.append(f'<text x="{gx:.1f}" y="{top + plot_h + 33}" text-anchor="middle" '
                         f'font-size="10.5" fill="var(--muted)">'
                         f'{html.escape(group["sublabel"])}</text>')
    parts.append(f'<line x1="{left}" y1="{top + plot_h}" x2="{width - right}" '
                 f'y2="{top + plot_h}" stroke="var(--axis)" stroke-width="1"/>')
    parts.append("</svg>")
    return "".join(parts)


def legend() -> str:
    items = "".join(
        f'<span><span class="swatch" style="background:var(--lang-{lang})"></span>'
        f"{LANG_LABELS[lang]}</span>" for lang in LANGS
    )
    return f'<div class="legend">{items}</div>'


def sort_key(cell: dict):
    return (cell["model"], APPROACH_ORDER.get(cell["approach"], 99),
            LANGS.index(cell["lang"]) if cell["lang"] in LANGS else 99)


def cell_map(cells: list[dict]) -> dict:
    return {(c["model"], c["approach"], c["lang"]): c for c in cells}


def flagship(cells: list[dict]):
    """The model with the most complete single-agent language coverage."""
    best = None
    for cell in cells:
        if cell["approach"] != "single-agent":
            continue
        coverage = sum(1 for c in cells
                       if c["model"] == cell["model"] and c["approach"] == "single-agent")
        key = (coverage, cell["accuracy_mean"])
        if best is None or key > best[0]:
            best = (key, cell["model"])
    return best[1] if best else (cells[0]["model"] if cells else None)


def build_tiles(cells: list[dict]) -> str:
    lookup = cell_map(cells)
    model = flagship(cells)
    eu = lookup.get((model, "single-agent", "eu"))
    en = lookup.get((model, "single-agent", "en"))
    eu_prompt = lookup.get((model, "prompting", "eu"))
    tiles = []
    if eu:
        tiles.append((pct(eu["accuracy_mean"]), f"agent accuracy in Basque · {model}"))
    if eu and en:
        drop = (en["accuracy_mean"] - eu["accuracy_mean"]) * 100
        tiles.append((f"{drop:+.0f} pts" if drop else "0 pts",
                      "English → Basque accuracy gap (agent)"))
    if eu:
        tiles.append((pct(eu["contract_rate"]), "Basque output-contract compliance (agent)"))
    if eu_prompt and eu:
        lift = (eu["accuracy_mean"] - eu_prompt["accuracy_mean"]) * 100
        tiles.append((f"{lift:+.0f} pts", "what tools add in Basque (agent − prompting)"))
    total_leaks = sum(c.get("language_leaks", 0) for c in cells if c["lang"] == "eu")
    if total_leaks:
        tiles.append((str(total_leaks), "language leaks: Basque tasks answered in another language"))
    return "".join(f'<div class="tile"><div class="v">{v}</div><div class="k">{k}</div></div>'
                   for v, k in tiles)


def build_overview_chart(cells: list[dict]) -> str:
    lookup = cell_map(cells)
    combos = sorted({(c["model"], c["approach"]) for c in cells},
                    key=lambda ma: (ma[0], APPROACH_ORDER.get(ma[1], 99)))
    groups = []
    for model, approach in combos:
        values, detail = {}, {}
        for lang in LANGS:
            cell = lookup.get((model, approach, lang))
            if cell:
                values[lang] = cell["accuracy_mean"]
                std = f" ± {cell['accuracy_std']:.2f}" if cell["n_runs"] > 1 else ""
                detail[lang] = (f"accuracy {pct(cell['accuracy_mean'])}{std} "
                                f"(n={cell['n_runs']})")
        groups.append({"label": approach, "sublabel": model,
                       "values": values, "detail": detail})
    return bar_chart(groups)


def build_dimension_panels(cells: list[dict]) -> str:
    lookup = cell_map(cells)
    model = flagship(cells)
    panels = []
    for approach in ("prompting", "single-agent"):
        groups = []
        for dim in DIMENSIONS:
            values, detail = {}, {}
            for lang in LANGS:
                cell = lookup.get((model, approach, lang))
                if cell and dim in cell["by_dimension"]:
                    values[lang] = cell["by_dimension"][dim]["accuracy"]
                    detail[lang] = f"{dim}: {pct(values[lang])}"
            groups.append({"label": dim.replace("_", " "), "values": values,
                           "detail": detail})
        if any(g["values"] for g in groups):
            panels.append(f"<div><h3 style='font-size:0.92rem;color:var(--ink-2);"
                          f"margin-bottom:8px'>{approach} · {html.escape(model)}</h3>"
                          + bar_chart(groups, width=460) + "</div>")
    return f'<div class="panels">{"".join(panels)}</div>' if panels else ""


def build_rq2_panels(cells: list[dict]) -> str:
    lookup = cell_map(cells)
    combos = sorted({(c["model"], c["approach"]) for c in cells
                     if c["approach"] == "single-agent"})
    contract_groups, tool_groups = [], []
    for model, approach in combos:
        cvals, cdet, tvals, tdet = {}, {}, {}, {}
        for lang in LANGS:
            cell = lookup.get((model, approach, lang))
            if not cell:
                continue
            cvals[lang] = cell["contract_rate"]
            cdet[lang] = (f"contract compliance {pct(cell['contract_rate'])} · "
                          f"language leaks: {cell.get('language_leaks', 0)}")
            if cell["tool_valid_rate"] is not None:
                tvals[lang] = cell["tool_valid_rate"]
                tdet[lang] = (f"valid tool calls {pct(cell['tool_valid_rate'])} · "
                              f"hallucinated: {cell['tool_unknown']}")
        contract_groups.append({"label": model, "values": cvals, "detail": cdet})
        tool_groups.append({"label": model, "values": tvals, "detail": tdet})
    if not contract_groups:
        return ""
    return (f'<div class="panels">'
            f"<div><h3 style='font-size:0.92rem;color:var(--ink-2);margin-bottom:8px'>"
            f"Output-contract compliance (agent)</h3>{bar_chart(contract_groups, width=460)}</div>"
            f"<div><h3 style='font-size:0.92rem;color:var(--ink-2);margin-bottom:8px'>"
            f"Valid tool-call rate (agent)</h3>{bar_chart(tool_groups, width=460)}</div>"
            f"</div>")


def build_gallery(cells: list[dict]) -> str:
    seen, cards = set(), []
    for cell in sorted((c for c in cells if c["lang"] == "eu"), key=sort_key):
        for failure in cell.get("failures", []):
            key = (failure["id"], failure["answer"])
            if key in seen:
                continue
            seen.add(key)
            answer = ("<em>no answer line</em>" if failure["answer"] is None
                      else f"<code>{html.escape(failure['answer'])}</code>")
            leak = (f'<span class="chip leak">answered in '
                    f'{LANG_LABELS.get(failure["leaked_to"], failure["leaked_to"])}</span>'
                    if failure["leaked_to"] else "")
            cards.append(
                f'<div class="fcard">'
                f'<div><span class="chip">{failure["dimension"].replace("_", " ")}</span>'
                f'<span class="chip">{html.escape(cell["model"])} · {cell["approach"]}</span>{leak}</div>'
                f'<div class="q">{html.escape(failure["prompt_excerpt"])}</div>'
                f'<div class="row">model said: {answer}</div>'
                f'<div class="row">expected: <code>{html.escape(failure["expected"])}</code></div>'
                f"</div>")
    if not cards:
        return ""
    return (f'<div class="card"><h2>What failure looks like in Basque</h2>'
            f'<div class="sub">Real (deduplicated) failing answers from the Basque cells — '
            f'misspelled Basque words, answers leaking into another language, '
            f'format drift.</div><div class="gallery">{"".join(cards[:12])}</div></div>')


def build_table(cells: list[dict]) -> str:
    head = ("<tr><th>Model</th><th>Approach</th><th>Lang</th><th>Accuracy</th>"
            + "".join(f"<th>{d.replace('_', ' ')}</th>" for d in DIMENSIONS)
            + "<th>Contract</th><th>Tool-valid</th><th>n</th><th>$</th></tr>")
    rows = []
    for cell in sorted(cells, key=sort_key):
        dims = "".join(
            f"<td>{pct(cell['by_dimension'][d]['accuracy']) if d in cell['by_dimension'] else '—'}</td>"
            for d in DIMENSIONS)
        std = f" ±{cell['accuracy_std']:.2f}" if cell["n_runs"] > 1 else ""
        rows.append(
            f'<tr class="lang-{cell["lang"]}"><td>{html.escape(cell["model"])}</td>'
            f'<td>{cell["approach"]}</td><td>{LANG_LABELS.get(cell["lang"], cell["lang"])}</td>'
            f'<td>{pct(cell["accuracy_mean"])}{std}</td>{dims}'
            f'<td>{pct(cell["contract_rate"])}</td><td>{pct(cell["tool_valid_rate"])}</td>'
            f'<td>{cell["n_runs"]}</td><td>{cell["cost_usd"]:.2f}</td></tr>')
    return f'<div class="tablewrap"><table>{head}{"".join(rows)}</table></div>'


def build_page(summary: dict, repo_url: str) -> str:
    cells = summary["cells"]
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>euskal-agent-bench</title>
<meta name="description" content="Do LLM agents work in Basque? An agentic benchmark across English, Spanish and Basque.">
<meta property="og:type" content="website">
<meta property="og:title" content="euskal-agent-bench — do LLM agents work in Basque?">
<meta property="og:description" content="Same 30-task battery in English, Spanish and Basque: Basque keeps its reasoning but loses the agentic layer — tool use, format compliance, and answers that leak into other languages.">
<meta property="og:url" content="{SITE_URL}">
<meta property="og:image" content="{SITE_URL}og.png">
<meta name="twitter:card" content="summary_large_image">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>euskal-agent-bench</h1>
  <div class="tag">Do LLM agents <em>work</em> in Basque? — the same 30-task battery, run in English, Spanish and Basque, as plain prompting and as a tool-using agent.</div>
  <div class="links"><a href="{repo_url}">Code, battery &amp; methodology on GitHub →</a></div>
</header>
<div class="tiles">{build_tiles(cells)}</div>
<div class="card">
  <h2>Accuracy by language</h2>
  <div class="sub">Mean accuracy over the 30-task battery. Hover any bar for detail; Basque bars are labeled.</div>
  {legend()}
  {build_overview_chart(cells)}
</div>
<div class="card">
  <h2>Where does Basque lose points?</h2>
  <div class="sub">Accuracy by capability dimension, flagship model.</div>
  {legend()}
  {build_dimension_panels(cells)}
</div>
<div class="card">
  <h2>Does the agentic stack itself degrade?</h2>
  <div class="sub">Two failure modes measured separately from task accuracy: breaking the localized output contract (ANSWER: / RESPUESTA: / ERANTZUNA:), and emitting invalid or hallucinated tool calls.</div>
  {legend()}
  {build_rq2_panels(cells)}
</div>
{build_gallery(cells)}
<div class="card">
  <h2>All cells</h2>
  <div class="sub">Every (model × approach × language) cell. Basque rows in bold.</div>
  {build_table(cells)}
</div>
<footer>
  Expected values verified with code · localized output contracts are part of what is measured ·
  total API spend for this leaderboard: ${summary["total_cost_usd"]} ·
  built by <a href="https://github.com/GorkaFS13">Gorka Fernandez Sandin</a> (UPV/EHU).
  Prior art: HiTZ's Latxa &amp; Eus* suites measure Basque knowledge; this measures Basque <em>agentic behavior</em>.
</footer>
</div>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", default="results/summary.json")
    parser.add_argument("--out", default="docs/index.html")
    parser.add_argument("--repo", default="https://github.com/GorkaFS13/euskal-agent-bench")
    args = parser.parse_args()
    summary = json.loads(Path(args.summary).read_text())
    out = Path(args.out)
    out.parent.mkdir(exist_ok=True)
    out.write_text(build_page(summary, args.repo))
    print(f"{len(summary['cells'])} cells → {out}")


if __name__ == "__main__":
    main()
