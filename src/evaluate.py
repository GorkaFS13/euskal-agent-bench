"""Scoring: compare a model's final answer against a task's expected value.

Multilingual subtleties handled here:
- expected values may differ per language (e.g. Thursday / jueves / osteguna):
  `expected.value` is either a scalar or a {lang: value} dict
- numeric answers may use either decimal convention ("1,500.40" vs "1.500,40"):
  both interpretations are tried, a pass on either counts
"""

from __future__ import annotations

import re

NUMERIC_TOLERANCE = 1e-6

_NUMBER_TOKEN = re.compile(r"-?[\d.,]*\d")


def resolve_expected(expected: dict, lang: str):
    value = expected["value"]
    return value[lang] if isinstance(value, dict) else value


def _numeric_candidates(raw: str) -> set[float]:
    match = _NUMBER_TOKEN.search(raw)
    if not match:
        return set()
    token = match.group()
    candidates = set()
    for thousands, decimal in ((",", "."), (".", ",")):
        normalized = token.replace(thousands, "").replace(decimal, ".")
        try:
            candidates.add(float(normalized))
        except ValueError:
            pass
    return candidates


def score(task: dict, answer: str | None, lang: str) -> bool:
    if answer is None:
        return False
    expected = task["expected"]
    kind = expected["type"]
    value = resolve_expected(expected, lang)
    if kind == "exact":
        return answer.strip().lower() == str(value).strip().lower()
    if kind == "exact_cs":  # case-sensitive: used by the format dimension
        return answer.strip() == str(value).strip()
    if kind == "contains":
        return str(value).strip().lower() in answer.strip().lower()
    if kind == "numeric":
        return any(abs(c - float(value)) <= NUMERIC_TOLERANCE
                   for c in _numeric_candidates(answer))
    raise ValueError(f"Unknown expected type: {kind}")
