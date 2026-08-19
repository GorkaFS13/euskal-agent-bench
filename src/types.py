"""Shared types passed between providers, approaches and the runner."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class ChatResponse:
    """Normalized response from any provider, with or without tool calls."""

    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    refused: bool = False


@dataclass
class RunResult:
    """What an approach hands back to the runner for one task.

    The tool_* counters are the agentic telemetry behind RQ2: does the
    agentic stack itself degrade in a low-resource language?
    """

    text: str
    input_tokens: int = 0
    output_tokens: int = 0
    llm_calls: int = 0
    tool_calls: int = 0     # total tool calls emitted by the model
    tool_errors: int = 0    # calls that failed to execute (bad arguments, tool raised)
    tool_unknown: int = 0   # calls to tools that do not exist (hallucinated)
