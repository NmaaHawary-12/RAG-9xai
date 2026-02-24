from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any, Dict

LOG_PATH = os.path.join(os.path.dirname(__file__), "..", "storage", "logs.jsonl")


def log_event(event: str, payload: Dict[str, Any]) -> None:
    record = {"timestamp": datetime.utcnow().isoformat(), "event": event, **payload}
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
