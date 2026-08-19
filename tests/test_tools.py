from src.tools import calculator, execute_tool, tools_for_lang


def test_calculator_exact_big_multiplication():
    assert calculator("847293 * 652187") == "552593479791"


def test_calculator_rejects_code_injection():
    content, status = execute_tool("calculator", {"expression": "__import__('os').system('id')"})
    assert status == "error" and content.startswith("ERROR:")


def test_execute_tool_statuses():
    assert execute_tool("calculator", {"expression": "2+2"}) == ("4", "ok")
    assert execute_tool("nonexistent_tool", {})[1] == "unknown"
    assert execute_tool("date_info", {"day": "not-a-date"})[1] == "error"
    assert execute_tool("date_info", {"wrong_kwarg": "x"})[1] == "error"


def test_sha256_and_dates():
    assert execute_tool("sha256", {"text": "agent"})[0].startswith("d4f0bc5a")
    assert execute_tool("days_between", {"start": "2023-11-28", "end": "2026-02-14"}) == ("809", "ok")
    assert "Thursday" in execute_tool("date_info", {"day": "1994-03-17"})[0]


def test_tools_localized_descriptions():
    for lang, marker in (("en", "Evaluate"), ("es", "Evalúa"), ("eu", "Ebaluatu")):
        specs = tools_for_lang(lang)
        assert len(specs) == 4
        calc = next(t for t in specs if t["name"] == "calculator")
        assert calc["description"].startswith(marker)
        assert "fn" not in calc  # the callable must never reach a provider payload
