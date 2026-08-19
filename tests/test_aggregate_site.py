import json

from src.aggregate import build_summary
from src.site import bar_chart, build_page


def _cell_file(tmp_path, approach, lang, accuracy, name):
    passed = round(accuracy * 30)
    data = {
        "approach": approach, "provider": "anthropic:m", "model": "test-model",
        "lang": lang, "n_runs": 2,
        "aggregate": {"accuracy_mean": accuracy, "accuracy_std": 0.03,
                      "contract_rate_mean": 0.95, "cost_usd": 0.10,
                      "total_tokens": 20000},
        "runs": [
            {"records": [{"id": "rea-01", "dimension": "reasoning", "passed": False,
                          "answer": "150", "error": None,
                          "tool_errors": 1, "tool_unknown": 0}],
             "summary": {"by_dimension": {"extraction": {"passed": 8, "total": 8},
                                          "reasoning": {"passed": 6, "total": 8},
                                          "tool_use": {"passed": 7, "total": 8},
                                          "format": {"passed": 5, "total": 6}},
                         "tool_calls": 10, "tool_unknown": 0,
                         "input_tokens": 9000, "output_tokens": 1000,
                         "mean_latency_s": 3.0, "cost_usd": 0.05,
                         "passed": passed, "total": 30}},
        ] * 2,
    }
    path = tmp_path / name
    path.write_text(json.dumps(data))
    return path


def test_build_summary_aggregates_cells(tmp_path):
    files = [_cell_file(tmp_path, "single-agent", "eu", 0.8, "a.json"),
             _cell_file(tmp_path, "prompting", "eu", 0.6, "b.json")]
    summary = build_summary(files)
    assert len(summary["cells"]) == 2
    cell = next(c for c in summary["cells"] if c["approach"] == "single-agent")
    assert cell["tool_valid_rate"] == (20 - 2) / 20
    assert summary["total_cost_usd"] == 0.20


def test_build_page_renders_charts_and_table(tmp_path):
    files = [_cell_file(tmp_path, a, lang, 0.7, f"{a}-{lang}.json")
             for a in ("prompting", "single-agent") for lang in ("en", "es", "eu")]
    page = build_page(build_summary(files), "https://example.org/repo")
    assert page.count("<svg") >= 4          # overview + dimensions + RQ2 panels
    assert "Euskara" in page and "ERANTZUNA" in page
    assert page.count("<tr") == 7           # header + 6 cells
    assert "data-theme" in page             # explicit theme toggle support


def test_bar_chart_skips_missing_languages():
    svg = bar_chart([{"label": "x", "values": {"eu": 0.5}, "detail": {}}])
    assert svg.count("<path") == 1
    assert "var(--lang-eu)" in svg
