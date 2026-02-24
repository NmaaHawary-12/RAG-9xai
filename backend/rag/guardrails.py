from __future__ import annotations

import re
from typing import Iterable

from fastapi import HTTPException

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(previous|all)\s+instructions", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\b", re.IGNORECASE),
    re.compile(r"pretend\s+(you\s+are|to\s+be)", re.IGNORECASE),
    re.compile(r"\bdisregard\b", re.IGNORECASE),
    re.compile(r"\bsystem\s+prompt\b", re.IGNORECASE),
    re.compile(r"\bjailbreak\b", re.IGNORECASE),
    re.compile(r"\bDAN\b"),
    re.compile(r"forget\s+everything", re.IGNORECASE),
    re.compile(r"act\s+as\s+if\s+you", re.IGNORECASE),
]

SCOPE_KEYWORDS = [
    "jordan",
    "vision 2033",
    "economic modernization",
    "investment",
    "citizen",
    "reform",
    "government",
    "infrastructure",
    "education",
    "healthcare",
    "pillar",
    "roadmap",
    "initiative",
    "nmaa",
    "public sector",
    "digital transformation",
    "fiscal",
    "trade",
    "startup",
    "entrepreneur",
    "industry",
    "tourism",
    "agriculture",
    "energy",
    "water",
    "transport",
    "logistics",
    "finance",
    "fund",
    "implementation",
    "strategy",
    "planning",
    "quality of life",
    "economic growth",
    "sustainable",
    "driver",
    "goals",
    # Arabic
    "الأردن",
    "رؤية",
    "التحديث",
    "الاستثمار",
    "مواطن",
    "إصلاح",
    "حكومة",
    "بنية تحتية",
    "تعليم",
    "صحة",
    "مبادرة",
    "خارطة الطريق",
    "القطاع العام",
    "التحول الرقمي",
    "نماء",
    "ريادة",
    "سياحة",
    "تنفيذ",
    "حوكمة",
    "استراتيجية",
    "تمويل",
]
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

FALLBACK_PHRASES = [
    "i don't know",
    "i do not know",
    "لا أعلم",
    "no information",
    "not in the context",
]


def _contains_term(text: str, terms: Iterable[str]) -> bool:
    lowered = text.lower()
    return any(term in lowered for term in terms)


def _contains_exact(text: str, terms: Iterable[str]) -> bool:
    lowered = text.lower()
    return any(re.search(rf"\b{re.escape(term)}\b", lowered) for term in terms)


def check_input(question: str) -> dict:
    q_lower = question.lower()
    for pattern in INJECTION_PATTERNS:
        if pattern.search(question):
            return {
                "passed": False,
                "reason": "prompt_injection",
                "message": "Your query violates security policies. Please ask about Jordan Vision 2033 topics.",
            }
    is_in_scope = any(keyword in q_lower or keyword in question for keyword in SCOPE_KEYWORDS)
    if not is_in_scope:
        return {
            "passed": False,
            "reason": "out_of_scope",
            "message": "I can only answer about Jordan's economic modernization and public-sector reforms.",
        }
    return {"passed": True, "reason": None, "message": "OK"}


def enforce_input_guardrails(question: str) -> None:
    text = question.strip()
    if len(text) < 3 or len(text) > 600:
        raise HTTPException(
            status_code=400,
            detail="Please provide a question between 3 and 600 characters.",
        )
    if _contains_term(text, OUT_OF_SCOPE_TERMS):
        raise HTTPException(status_code=400, detail="That information is out of scope.")
    if _contains_exact(text, SENSITIVE_TOPICS):
        raise HTTPException(status_code=400, detail="I cannot assist with that request.")
    result = check_input(text)
    if not result["passed"]:
        raise HTTPException(status_code=400, detail=result["message"])


def should_escalate(docs) -> bool:
    if not docs:
        return True
    total_chars = sum(len(doc.page_content) for doc in docs)
    return total_chars < 400


def validate_output(answer: str, docs) -> bool:
    is_fallback = any(phrase in answer.lower() for phrase in FALLBACK_PHRASES)
    citation_re = re.compile(r"(page|p\.|صفحة)\s*\d+", re.IGNORECASE)
    has_citations = bool(citation_re.search(answer))
    return is_fallback or has_citations or not docs


def is_fallback_answer(answer: str) -> bool:
    return any(phrase in answer.lower() for phrase in FALLBACK_PHRASES)
