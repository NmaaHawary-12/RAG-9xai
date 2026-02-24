from __future__ import annotations

import re


def detect_lang(text: str) -> str:
    """Return 'ar' if Arabic script is detected, otherwise 'en'."""
    return "ar" if re.search(r"[\u0600-\u06FF]", text) else "en"
