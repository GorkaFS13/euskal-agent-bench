import json
from collections import Counter
from pathlib import Path

from src.locales import LANGS

TASKS = json.loads((Path(__file__).parent.parent / "tasks" / "tasks.json").read_text())


def test_battery_size_and_dimensions():
    assert len(TASKS) == 30
    counts = Counter(t["dimension"] for t in TASKS)
    assert counts == {"extraction": 8, "reasoning": 8, "tool_use": 8, "format": 6}


def test_every_task_has_all_languages_and_unique_ids():
    assert len({t["id"] for t in TASKS}) == len(TASKS)
    for task in TASKS:
        assert set(task["prompts"]) == set(LANGS), task["id"]
        for lang in LANGS:
            assert task["prompts"][lang].strip(), f"{task['id']}:{lang} empty"


def test_expected_values_are_well_formed():
    for task in TASKS:
        expected = task["expected"]
        assert expected["type"] in {"exact", "exact_cs", "contains", "numeric"}, task["id"]
        value = expected["value"]
        if isinstance(value, dict):  # per-language expected must cover every language
            assert set(value) == set(LANGS), task["id"]


def test_parallel_prompts_differ_across_languages():
    # localized prompts must not be identical copies (except shared payloads
    # like log lines make them similar — the question part must differ)
    for task in TASKS:
        assert task["prompts"]["eu"] != task["prompts"]["en"], task["id"]
