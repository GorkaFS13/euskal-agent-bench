"""LLM providers behind a single normalized chat interface.

Message format shared by all providers:
    {"role": "user", "content": str}
    {"role": "assistant", "content": str, "tool_calls": [ToolCall]}
    {"role": "tool", "tool_call_id": str, "name": str, "content": str}

Tool specs are the entries of src.tools.TOOLS; each provider converts them to
its native wire format, so approaches never depend on a specific vendor SDK.
"""

from __future__ import annotations

import json
import os
import urllib.request

from .types import ChatResponse, ToolCall


class MockProvider:
    """Deterministic offline provider for testing the harness itself."""

    name = "mock"

    def chat(self, messages: list, tools: list | None = None,
             system: str | None = None) -> ChatResponse:
        # one keyword per locale so mock runs exercise every language path
        return ChatResponse(text="ANSWER: mock\nRESPUESTA: mock\nERANTZUNA: mock")


class AnthropicProvider:
    """Claude via the official Anthropic SDK, with native tool use.

    Model comes from ANTHROPIC_MODEL (default: claude-opus-5). No server-side
    fallbacks on purpose: a refusal must count as a failed task, silently
    rerouting to another model would corrupt the comparison.
    """

    def __init__(self, model: str | None = None):
        import anthropic  # imported lazily so mock/ollama runs don't need the SDK

        self._client = anthropic.Anthropic()
        self.model = model or os.environ.get("ANTHROPIC_MODEL", "claude-opus-5")
        self.name = f"anthropic:{self.model}"

    def chat(self, messages: list, tools: list | None = None,
             system: str | None = None) -> ChatResponse:
        kwargs = {}
        if system:
            kwargs["system"] = system
        if tools:
            kwargs["tools"] = [
                {"name": t["name"], "description": t["description"],
                 "input_schema": t["input_schema"]}
                for t in tools
            ]
        response = self._client.messages.create(
            model=self.model,
            max_tokens=16000,
            messages=self._to_api_messages(messages),
            **kwargs,
        )
        usage = {"input_tokens": response.usage.input_tokens,
                 "output_tokens": response.usage.output_tokens}
        if response.stop_reason == "refusal":
            return ChatResponse(text="", refused=True, **usage)
        return ChatResponse(
            text="".join(b.text for b in response.content if b.type == "text"),
            tool_calls=[ToolCall(id=b.id, name=b.name, arguments=b.input)
                        for b in response.content if b.type == "tool_use"],
            **usage,
        )

    @staticmethod
    def _to_api_messages(messages: list) -> list:
        api_messages = []
        for message in messages:
            role = message["role"]
            if role == "user":
                api_messages.append({"role": "user", "content": message["content"]})
            elif role == "assistant":
                blocks = []
                if message.get("content"):
                    blocks.append({"type": "text", "text": message["content"]})
                for call in message.get("tool_calls", []):
                    blocks.append({"type": "tool_use", "id": call.id,
                                   "name": call.name, "input": call.arguments})
                api_messages.append({"role": "assistant", "content": blocks})
            elif role == "tool":
                block = {"type": "tool_result",
                         "tool_use_id": message["tool_call_id"],
                         "content": message["content"]}
                previous = api_messages[-1] if api_messages else None
                # parallel tool results must land in ONE user message
                if previous and previous["role"] == "user" and isinstance(previous["content"], list):
                    previous["content"].append(block)
                else:
                    api_messages.append({"role": "user", "content": [block]})
        return api_messages


class OllamaProvider:
    """Local models via the Ollama HTTP API (free, reproducible baseline).

    Tool use requires a tool-capable model (llama3.1+, qwen2.5, mistral...).
    """

    def __init__(self, model: str | None = None, host: str | None = None):
        self.model = model or os.environ.get("OLLAMA_MODEL", "llama3.1")
        self.host = (host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")).rstrip("/")
        self.name = f"ollama:{self.model}"

    def chat(self, messages: list, tools: list | None = None,
             system: str | None = None) -> ChatResponse:
        payload = {
            "model": self.model,
            "messages": self._to_api_messages(messages, system),
            "stream": False,
        }
        if tools:
            payload["tools"] = [
                {"type": "function",
                 "function": {"name": t["name"], "description": t["description"],
                              "parameters": t["input_schema"]}}
                for t in tools
            ]
        request = urllib.request.Request(
            f"{self.host}/api/chat", data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=300) as raw:
            data = json.loads(raw.read())
        reply = data["message"]
        return ChatResponse(
            text=reply.get("content", ""),
            tool_calls=[
                ToolCall(id=f"call_{i}", name=c["function"]["name"],
                         arguments=c["function"]["arguments"])
                for i, c in enumerate(reply.get("tool_calls") or [])
            ],
            input_tokens=data.get("prompt_eval_count", 0),
            output_tokens=data.get("eval_count", 0),
        )

    @staticmethod
    def _to_api_messages(messages: list, system: str | None) -> list:
        api_messages = [{"role": "system", "content": system}] if system else []
        for message in messages:
            role = message["role"]
            if role == "assistant":
                entry = {"role": "assistant", "content": message.get("content", "")}
                if message.get("tool_calls"):
                    entry["tool_calls"] = [
                        {"function": {"name": c.name, "arguments": c.arguments}}
                        for c in message["tool_calls"]
                    ]
                api_messages.append(entry)
            elif role == "tool":
                api_messages.append({"role": "tool", "content": message["content"]})
            else:
                api_messages.append({"role": "user", "content": message["content"]})
        return api_messages


def get_provider(name: str, model: str | None = None):
    if name == "mock":
        return MockProvider()
    if name == "anthropic":
        return AnthropicProvider(model)
    if name == "ollama":
        return OllamaProvider(model)
    raise ValueError(f"Unknown provider: {name}")
