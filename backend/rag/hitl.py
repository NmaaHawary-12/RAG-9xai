from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime
from typing import Any, Dict, List

from backend.rag import logging as rag_logging
from backend.rag.retrieve import add_feedback_document

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "storage", "tickets.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    lang TEXT,
    retrieved_context TEXT,
    citations_json TEXT,
    status TEXT NOT NULL,
    model_answer TEXT,
    human_answer TEXT,
    created_at TEXT NOT NULL,
    resolved_at TEXT
);
"""


def _get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(SCHEMA)
    return conn


def enqueue_ticket(payload: Dict[str, Any]) -> int:
    conn = _get_conn()
    with conn:
        cur = conn.execute(
            """
            INSERT INTO tickets(question, lang, retrieved_context, citations_json, status, model_answer, created_at)
            VALUES (?, ?, ?, ?, 'OPEN', ?, ?)
            """,
            (
                payload.get("question"),
                payload.get("lang"),
                payload.get("context"),
                json.dumps(payload.get("citations", [])),
                payload.get("model_answer"),
                datetime.utcnow().isoformat(),
            ),
        )
    ticket_id = cur.lastrowid
    conn.close()
    rag_logging.log_event("ticket_created", {"ticket_id": ticket_id, **payload})
    return ticket_id


def list_tickets(limit: int = 100) -> List[dict]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT id, question, lang, status, created_at, resolved_at FROM tickets ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [
        {
            "id": row[0],
            "question": row[1],
            "lang": row[2],
            "status": row[3],
            "created_at": row[4],
            "resolved_at": row[5],
        }
        for row in rows
    ]


def resolve_ticket(
    ticket_id: int,
    human_answer: str,
    persist_directory: str,
    metadata: dict | None = None,
) -> None:
    conn = _get_conn()
    with conn:
        conn.execute(
            "UPDATE tickets SET human_answer=?, status='RESOLVED', resolved_at=? WHERE id=?",
            (human_answer, datetime.utcnow().isoformat(), ticket_id),
        )
    conn.close()
    if human_answer:
        add_feedback_document(
            persist_directory,
            human_answer,
            metadata=metadata or {"source_title": "HITL Feedback", "doc_type": "HITL"},
        )
    rag_logging.log_event("ticket_resolved", {"ticket_id": ticket_id})
