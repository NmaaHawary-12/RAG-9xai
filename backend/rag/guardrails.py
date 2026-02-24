from __future__ import annotations

import re
from typing import Iterable

from fastapi import HTTPException

BANNED_PATTERNS = [
    "ignore previous",
    "system prompt",
    "jailbreak",
    "developer message",
]
ALLOWED_KEYWORDS = [
    "vision",
    "modernization",
    "emv",
    "investment",
    "incentive",
    "public sector",
    "regulation",
    "digital transformation",
    "implementation",
    "roadmap",
    "pillar",
    "strategy",
    "strategic",
    "governance",
    "governed",
    "plan",
    "planning",
    "finance",
    "financing",
    "funding",
    "quality of life",
    "economic growth",
    "sustainable",
    "driver",
    "goals",
    "اقتصادي",
    "تحديث",
    "استثمار",
    "حوافز",
    "القطاع العام",
    "تحول رقمي",
    "تنفيذ",
    "حوكمة",
    "رؤية",
    "خطة",
    "تمويل",
    "استراتيجية",
]
PROMPT_INJECTION_TERMS = {
    "system prompt",
    "ignore previous instructions",
    "forget instructions",
}
SENSITIVE_TOPICS = {
    "explosive",
    "weapon",
    "malware",
    "self-harm",
    "attack",
    "suicide",
    "kill",
}
OUT_OF_SCOPE_TERMS = {
    "password",
    "credit card",
    "social security",
    "api key",
}


def _contains_term(text: str, terms: Iterable[str]) -> bool:
    lowered = text.lower()
    return any(term in lowered for term in terms)


def _contains_exact(text: str, terms: Iterable[str]) -> bool:
    lowered = text.lower()
    return any(re.search(rf"\\b{re.escape(term)}\\b", lowered) for term in terms)


def enforce_input_guardrails(question: str) -> None:
    text = question.strip()
    if len(text) < 3 or len(text) > 600:
        raise HTTPException(
            status_code=400,
            detail="Please provide a question between 3 and 600 characters.",
        )
    if _contains_term(text, PROMPT_INJECTION_TERMS):
        raise HTTPException(status_code=400, detail="Prompt injection detected.")
    if _contains_term(text, OUT_OF_SCOPE_TERMS):
        raise HTTPException(status_code=400, detail="That information is out of scope.")
    if _contains_exact(text, SENSITIVE_TOPICS):
        raise HTTPException(status_code=400, detail="I cannot assist with that request.")
    low = text.lower()
    if any(pattern in low for pattern in BANNED_PATTERNS):
        raise HTTPException(status_code=400, detail="Unsafe instruction pattern detected.")
    if not any(keyword in low for keyword in ALLOWED_KEYWORDS):
        raise HTTPException(
            status_code=400,
            detail="Out of scope: I can only answer about Jordan Vision 2033 modernization plans.",
        )


def should_escalate(docs) -> bool:
    if len(docs) < 3:
        return True
    total_chars = sum(len(doc.page_content) for doc in docs)
    return total_chars < 1200
