"""The two architectures under comparison, parameterized by language."""

from __future__ import annotations

from .agent import run_tool_loop
from .locales import AGENT_SYSTEM, PROMPTING_SYSTEM
from .tools import tools_for_lang
from .types import RunResult


def run_prompting(task: dict, provider, lang: str) -> RunResult:
    response = provider.chat(
        [{"role": "user", "content": task["prompts"][lang]}],
        system=PROMPTING_SYSTEM[lang],
    )
    return RunResult(
        text="" if response.refused else response.text,
        input_tokens=response.input_tokens,
        output_tokens=response.output_tokens,
        llm_calls=1,
    )


def run_single_agent(task: dict, provider, lang: str) -> RunResult:
    return run_tool_loop(
        task["prompts"][lang], provider,
        system=AGENT_SYSTEM[lang], tools=tools_for_lang(lang),
    )


APPROACHES = {
    "prompting": run_prompting,
    "single-agent": run_single_agent,
}
