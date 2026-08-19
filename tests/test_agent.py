from src.agent import MAX_TURNS, run_tool_loop
from src.tools import tools_for_lang
from src.types import ChatResponse, ToolCall


class ScriptedProvider:
    name = "scripted"

    def __init__(self, responses):
        self.responses = list(responses)
        self.seen_messages = []

    def chat(self, messages, tools=None, system=None):
        self.seen_messages.append([dict(m) for m in messages])
        return self.responses.pop(0)


TOOLS = tools_for_lang("eu")


def test_agent_executes_tool_and_counts_telemetry():
    provider = ScriptedProvider([
        ChatResponse(text="", input_tokens=10, output_tokens=5, tool_calls=[
            ToolCall(id="c1", name="calculator", arguments={"expression": "2+2"}),
            ToolCall(id="c2", name="teleport", arguments={}),          # hallucinated
            ToolCall(id="c3", name="date_info", arguments={"day": "bad"}),  # exec error
        ]),
        ChatResponse(text="ERANTZUNA: 4", input_tokens=20, output_tokens=3),
    ])
    result = run_tool_loop("zenbat da 2+2?", provider, system="sys", tools=TOOLS)

    assert result.text == "ERANTZUNA: 4"
    assert (result.tool_calls, result.tool_errors, result.tool_unknown) == (3, 1, 1)
    assert result.llm_calls == 2
    tool_messages = [m for m in provider.seen_messages[1] if m["role"] == "tool"]
    assert tool_messages[0]["content"] == "4"
    assert tool_messages[1]["content"].startswith("ERROR: unknown tool")


def test_agent_stops_at_turn_budget_with_empty_text():
    looping = ChatResponse(text="partial", tool_calls=[
        ToolCall(id="c", name="calculator", arguments={"expression": "1+1"})])
    provider = ScriptedProvider([looping] * MAX_TURNS)
    result = run_tool_loop("q", provider, system="sys", tools=TOOLS)
    assert result.llm_calls == MAX_TURNS
    assert result.text == ""


def test_agent_refusal_returns_empty():
    provider = ScriptedProvider([ChatResponse(text="", refused=True)])
    result = run_tool_loop("q", provider, system="sys", tools=TOOLS)
    assert result.text == "" and result.llm_calls == 1
