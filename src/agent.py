"""The tool-use loop, with agentic telemetry.

Every tool call the model emits is counted and classified (ok / execution
error / hallucinated tool) — the raw material for RQ2.
"""

from __future__ import annotations

from .tools import execute_tool
from .types import RunResult

MAX_TURNS = 8


def run_tool_loop(prompt: str, provider, system: str, tools: list[dict],
                  max_turns: int = MAX_TURNS) -> RunResult:
    messages = [{"role": "user", "content": prompt}]
    result = RunResult(text="")

    for _ in range(max_turns):
        response = provider.chat(messages, tools=tools, system=system)
        result.llm_calls += 1
        result.input_tokens += response.input_tokens
        result.output_tokens += response.output_tokens

        if response.refused:
            return result
        result.text = response.text
        if not response.tool_calls:
            return result

        messages.append({"role": "assistant", "content": response.text,
                         "tool_calls": response.tool_calls})
        for call in response.tool_calls:
            content, status = execute_tool(call.name, call.arguments)
            result.tool_calls += 1
            if status == "error":
                result.tool_errors += 1
            elif status == "unknown":
                result.tool_unknown += 1
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "name": call.name, "content": content})

    result.text = ""  # turn budget exhausted without a final answer
    return result
