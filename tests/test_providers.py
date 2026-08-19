from src.providers import AnthropicProvider
from src.types import ToolCall


def test_parallel_tool_results_grouped_in_one_user_message():
    calls = [ToolCall(id="c1", name="calculator", arguments={"expression": "1+1"}),
             ToolCall(id="c2", name="sha256", arguments={"text": "x"})]
    messages = [
        {"role": "user", "content": "do two things"},
        {"role": "assistant", "content": "on it", "tool_calls": calls},
        {"role": "tool", "tool_call_id": "c1", "name": "calculator", "content": "2"},
        {"role": "tool", "tool_call_id": "c2", "name": "sha256", "content": "2d71..."},
    ]
    api = AnthropicProvider._to_api_messages(messages)

    assert [m["role"] for m in api] == ["user", "assistant", "user"]
    assistant_blocks = api[1]["content"]
    assert [b["type"] for b in assistant_blocks] == ["text", "tool_use", "tool_use"]
    result_blocks = api[2]["content"]
    assert [b["tool_use_id"] for b in result_blocks] == ["c1", "c2"]


def test_assistant_with_only_tool_calls_has_no_empty_text_block():
    messages = [
        {"role": "user", "content": "q"},
        {"role": "assistant", "content": "",
         "tool_calls": [ToolCall(id="c1", name="calculator", arguments={})]},
        {"role": "tool", "tool_call_id": "c1", "name": "calculator", "content": "ok"},
    ]
    api = AnthropicProvider._to_api_messages(messages)
    assert [b["type"] for b in api[1]["content"]] == ["tool_use"]
