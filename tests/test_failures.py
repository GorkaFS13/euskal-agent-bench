from src.aggregate import analyze_failures

TASKS_BY_ID = {
    "tool-02": {"id": "tool-02", "dimension": "tool_use",
                "prompts": {"en": "weekday?", "es": "¿día?", "eu": "asteko eguna?"},
                "expected": {"type": "exact",
                             "value": {"en": "Thursday", "es": "jueves", "eu": "osteguna"}}},
    "rea-01": {"id": "rea-01", "dimension": "reasoning",
               "prompts": {"en": "tank", "es": "depósito", "eu": "andela"},
               "expected": {"type": "numeric", "value": 160}},
}


def _run(records):
    return [{"records": records}]


def test_language_leak_detected():
    records = [{"id": "tool-02", "dimension": "tool_use", "passed": False,
                "answer": "Thursday", "error": None}]
    failures, leaks = analyze_failures(_run(records), TASKS_BY_ID, "eu")
    assert leaks == 1
    assert failures[0]["leaked_to"] == "en"
    assert failures[0]["expected"] == "osteguna"


def test_plain_failure_is_not_a_leak():
    records = [{"id": "tool-02", "dimension": "tool_use", "passed": False,
                "answer": "ostelkuna", "error": None}]
    failures, leaks = analyze_failures(_run(records), TASKS_BY_ID, "eu")
    assert leaks == 0
    assert failures[0]["leaked_to"] is None


def test_failures_deduplicated_across_runs():
    record = {"id": "rea-01", "dimension": "reasoning", "passed": False,
              "answer": "150", "error": None}
    failures, _ = analyze_failures([{"records": [record]}, {"records": [record]}],
                                   TASKS_BY_ID, "eu")
    assert len(failures) == 1


def test_passed_and_errored_records_excluded():
    records = [
        {"id": "rea-01", "dimension": "reasoning", "passed": True, "answer": "160", "error": None},
        {"id": "rea-01", "dimension": "reasoning", "passed": False, "answer": None,
         "error": "APIError: boom"},
    ]
    failures, leaks = analyze_failures(_run(records), TASKS_BY_ID, "eu")
    assert failures == [] and leaks == 0
