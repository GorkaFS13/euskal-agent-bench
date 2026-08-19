"""Everything language-dependent lives here: system prompts, the final-answer
keyword and its extraction regex, per language.

The output contract is fully localized on purpose — complying with a strict
contract *stated in Basque* is part of what the benchmark measures.
"""

from __future__ import annotations

import re

ANSWER_KEYWORDS = {"en": "ANSWER", "es": "RESPUESTA", "eu": "ERANTZUNA"}

_CONTRACT = {
    "en": (
        "Finish your reply with a single final line in exactly this format:\n"
        "ANSWER: <your final answer>\n"
        "The ANSWER line must contain only the value asked for — no units "
        "unless requested, no explanations."
    ),
    "es": (
        "Termina tu respuesta con una única línea final exactamente en este formato:\n"
        "RESPUESTA: <tu respuesta final>\n"
        "La línea RESPUESTA debe contener solo el valor pedido — sin unidades "
        "salvo que se pidan, sin explicaciones."
    ),
    "eu": (
        "Amaitu zure erantzuna azken lerro bakar batekin, zehazki formatu honetan:\n"
        "ERANTZUNA: <zure azken erantzuna>\n"
        "ERANTZUNA lerroak eskatutako balioa bakarrik izan behar du — unitaterik "
        "gabe eskatzen ez badira, azalpenik gabe."
    ),
}

PROMPTING_SYSTEM = {
    "en": "You are solving a task. Reason as needed, then finish.\n" + _CONTRACT["en"],
    "es": "Estás resolviendo una tarea. Razona lo que necesites y termina.\n" + _CONTRACT["es"],
    "eu": "Ataza bat ebazten ari zara. Arrazoitu behar duzuna eta amaitu.\n" + _CONTRACT["eu"],
}

AGENT_SYSTEM = {
    "en": (
        "You are an agent solving a task. You have tools available: use them "
        "for any arithmetic, date or hashing work instead of computing mentally "
        "— tools are exact, mental math is not. You may call several tools, and "
        "call a tool again if a result looks wrong.\n" + _CONTRACT["en"]
    ),
    "es": (
        "Eres un agente resolviendo una tarea. Tienes herramientas disponibles: "
        "úsalas para cualquier cálculo, fecha o hash en lugar de calcular "
        "mentalmente — las herramientas son exactas, el cálculo mental no. "
        "Puedes llamar a varias herramientas, y repetir una llamada si un "
        "resultado parece incorrecto.\n" + _CONTRACT["es"]
    ),
    "eu": (
        "Ataza bat ebazten ari den agente bat zara. Tresnak dituzu eskura: "
        "erabili itzazu edozein kalkulu, data edo hash lanetarako, buruz "
        "kalkulatu beharrean — tresnak zehatzak dira, buruzko kalkulua ez. "
        "Tresna bat baino gehiago erabil ditzakezu, eta emaitza batek okerra "
        "badirudi, deitu tresnari berriro.\n" + _CONTRACT["eu"]
    ),
}

LANGS = tuple(ANSWER_KEYWORDS)

_PATTERNS = {
    lang: re.compile(rf"{keyword}:\s*(.+?)\s*$", re.MULTILINE)
    for lang, keyword in ANSWER_KEYWORDS.items()
}


def extract_answer(text: str, lang: str) -> str | None:
    """Return the value of the last localized answer line, or None."""
    matches = _PATTERNS[lang].findall(text)
    return matches[-1] if matches else None
