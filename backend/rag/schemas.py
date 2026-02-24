from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class SourceMetadata:
    source_title: str
    doc_type: str
    lang: str
    source_url: str
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GuardrailResult:
    ok: bool
    reason: str | None = None


@dataclass
class RetrievalResult:
    answer: str
    citations: List[dict]
