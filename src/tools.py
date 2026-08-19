"""Tools available to the agent, with localized descriptions.

Tool *names* stay in English (they are code identifiers, as in real systems);
the *description* the model reads is served in the task's language — whether
tool selection survives a Basque description is part of what RQ2 measures.

Each tool is pure and deterministic. execute_tool never raises: it returns
(content, status) where status is 'ok' | 'error' | 'unknown', feeding the
agentic telemetry.
"""

from __future__ import annotations

import ast
import hashlib
import math
import operator
from datetime import date

_BIN_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.USub: operator.neg, ast.UAdd: operator.pos}
_FUNCTIONS = {"sqrt": math.sqrt, "abs": abs, "round": round}


def _eval_node(node: ast.AST) -> float:
    # AST whitelist instead of eval(): the expression comes from an LLM
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        return _BIN_OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id in _FUNCTIONS and not node.keywords):
        return _FUNCTIONS[node.func.id](*[_eval_node(arg) for arg in node.args])
    raise ValueError(f"Unsupported expression element: {ast.dump(node)[:60]}")


def calculator(expression: str) -> str:
    value = _eval_node(ast.parse(expression, mode="eval").body)
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value)


def date_info(day: str) -> str:
    parsed = date.fromisoformat(day)
    return f"{day}: weekday={parsed.strftime('%A')}, iso_week={parsed.isocalendar()[1]}"


def days_between(start: str, end: str) -> str:
    return str((date.fromisoformat(end) - date.fromisoformat(start)).days)


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


TOOLS = [
    {
        "name": "calculator",
        "descriptions": {
            "en": ("Evaluate an arithmetic expression exactly. Supports + - * / // % ** "
                   "parentheses and the functions sqrt(x), abs(x), round(x). Use this for "
                   "any non-trivial arithmetic instead of computing mentally."),
            "es": ("Evalúa una expresión aritmética de forma exacta. Soporta + - * / // % ** "
                   "paréntesis y las funciones sqrt(x), abs(x), round(x). Úsala para cualquier "
                   "cálculo no trivial en lugar de calcular mentalmente."),
            "eu": ("Ebaluatu adierazpen aritmetiko bat zehaztasun osoz. Onartzen ditu + - * / // % ** "
                   "parentesiak eta sqrt(x), abs(x), round(x) funtzioak. Erabili edozein kalkulu "
                   "ez-tribialetarako, buruz kalkulatu beharrean."),
        },
        "input_schema": {
            "type": "object",
            "properties": {"expression": {"type": "string", "description": "e.g. '847293 * 652187'"}},
            "required": ["expression"],
        },
        "fn": calculator,
    },
    {
        "name": "date_info",
        "descriptions": {
            "en": "Get the weekday and ISO week for a calendar date (YYYY-MM-DD).",
            "es": "Obtén el día de la semana y la semana ISO de una fecha (YYYY-MM-DD).",
            "eu": "Lortu data baten asteko eguna eta ISO astea (YYYY-MM-DD).",
        },
        "input_schema": {
            "type": "object",
            "properties": {"day": {"type": "string", "description": "YYYY-MM-DD"}},
            "required": ["day"],
        },
        "fn": date_info,
    },
    {
        "name": "days_between",
        "descriptions": {
            "en": "Number of days from start date (exclusive) to end date (inclusive).",
            "es": "Número de días desde la fecha inicial (exclusiva) hasta la final (inclusiva).",
            "eu": "Egun kopurua hasierako datatik (kanpoan) amaierako datara (barruan).",
        },
        "input_schema": {
            "type": "object",
            "properties": {
                "start": {"type": "string", "description": "YYYY-MM-DD"},
                "end": {"type": "string", "description": "YYYY-MM-DD"},
            },
            "required": ["start", "end"],
        },
        "fn": days_between,
    },
    {
        "name": "sha256",
        "descriptions": {
            "en": "SHA-256 hash of a UTF-8 string, as lowercase hex.",
            "es": "Hash SHA-256 de una cadena UTF-8, en hexadecimal en minúsculas.",
            "eu": "UTF-8 kate baten SHA-256 hash-a, hamaseitar minuskulatan.",
        },
        "input_schema": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
        "fn": sha256,
    },
]

_BY_NAME = {tool["name"]: tool for tool in TOOLS}


def tools_for_lang(lang: str) -> list[dict]:
    """Tool specs with the description resolved to one language."""
    return [
        {"name": t["name"], "description": t["descriptions"][lang],
         "input_schema": t["input_schema"]}
        for t in TOOLS
    ]


def execute_tool(name: str, arguments: dict) -> tuple[str, str]:
    tool = _BY_NAME.get(name)
    if tool is None:
        return f"ERROR: unknown tool '{name}'", "unknown"
    try:
        return tool["fn"](**arguments), "ok"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}", "error"
