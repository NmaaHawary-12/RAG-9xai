from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from langchain_core.documents import Document

from backend.rag import citations, guardrails, ingest, logging as rag_logging
from backend.rag.generate import run_generation
from backend.rag.hitl import enqueue_ticket, list_tickets, resolve_ticket
from backend.rag.language import detect_lang
from backend.rag.retrieve import get_vectorstore, retrieve_documents


@dataclass
class RAGConfig:
    base_dir: str = field(default_factory=lambda: os.path.dirname(__file__))
    pdf_path: str = field(default_factory=lambda: os.path.join(os.path.dirname(__file__), "..", "your.pdf"))
    persist_dir: str = field(
        default_factory=lambda: os.path.join(os.path.dirname(__file__), "storage", "chroma_db")
    )
    retriever_k: int = int(os.getenv("RETRIEVER_K", "8"))
    relevance_threshold: float = float(os.getenv("RELEVANCE_THRESHOLD", "0.1"))
    embedding_model: str = os.getenv("EMBED_MODEL", "nomic-embed-text")
    llm_model: str = os.getenv("LLM_MODEL", "llama3.2:3b")
    metadata: Dict[str, str] = field(
        default_factory=lambda: {
            "source_title": "Jordan Economic Modernisation Vision 2023–2033",
            "doc_type": "EMV",
            "lang": "en",
            "source_url": "https://www.jordanvision.jo",
        }
    )


class RAGService:
    def __init__(self, config: RAGConfig | None = None) -> None:
        self.config = config or RAGConfig()

    # ------------------------------------------------------------------ ingest
    def build_index(self, pdf_path: str | None = None, rebuild: bool = False) -> int:
        path = pdf_path or self.config.pdf_path
        chunk_count = ingest.build_index(
            pdf_path=path,
            persist_directory=self.config.persist_dir,
            metadata=self.config.metadata,
            rebuild=rebuild,
        )
        rag_logging.log_event(
            "index_rebuilt", {"chunks": chunk_count, "pdf_path": os.path.abspath(path)}
        )
        return chunk_count

    # ----------------------------------------------------------------- answers
    def answer(self, question: str) -> Tuple[str, List[Document], List[dict], str]:
        guardrails.enforce_input_guardrails(question)
        lang = detect_lang(question)
        docs, scored = retrieve_documents(
            question=question,
            persist_directory=self.config.persist_dir,
            k=self.config.retriever_k,
            threshold=self.config.relevance_threshold,
            lang=lang,
        )
        if not docs:
            ticket_id = enqueue_ticket(
                {"type": "low_context", "question": question, "lang": lang, "context": "", "citations": []}
            )
            rag_logging.log_event(
                "answer_fallback",
                {"question": question, "reason": "no_relevant_docs", "scores": [s for _, s in scored]},
            )
            return (
                f"I don't know. I've escalated this question for human review (ticket #{ticket_id}).",
                [],
                [],
                lang,
            )
        if guardrails.should_escalate(docs):
            context_str = "\n\n".join(
                f"[Page {doc.metadata.get('page', '?')}] {doc.page_content}" for doc in docs
            )
            cite_payload = citations.build_citations(docs)
            ticket_id = enqueue_ticket(
                {
                    "type": "low_confidence",
                    "question": question,
                    "lang": lang,
                    "context": context_str,
                    "citations": cite_payload,
                }
            )
            return (
                f"The available context is limited, so I've escalated this question (ticket #{ticket_id}).",
                [],
                cite_payload,
                lang,
            )

        answer_text = run_generation(question, docs, self.config.llm_model, lang)
        cite_payload = [] if guardrails.is_fallback_answer(answer_text) else citations.build_citations(docs)
        if not guardrails.validate_output(answer_text, docs):
            context_str = "\n\n".join(
                f"[Page {doc.metadata.get('page', '?')}] {doc.page_content}" for doc in docs
            )
            ticket_id = enqueue_ticket(
                {
                    "type": "output_validation",
                    "question": question,
                    "lang": lang,
                    "context": context_str,
                    "citations": cite_payload,
                    "model_answer": answer_text,
                }
            )
            return (
                f"I couldn't verify this answer against the official context, so I've escalated it (ticket #{ticket_id}).",
                [],
                cite_payload,
                lang,
            )
        rag_logging.log_event(
            "answer_success",
            {"question": question, "citations": cite_payload, "doc_pages": [doc.metadata.get("page") for doc in docs]},
        )
        return answer_text, docs, cite_payload, lang

    # ------------------------------------------------------------------ status
    def status(self) -> str:
        return "ready" if os.path.exists(self.config.persist_dir) else "needs_index"

    def vectorstore_info(self) -> int:
        vs = get_vectorstore(self.config.persist_dir)
        return vs._collection.count()

    def manual_escalate(self, question: str, lang: str | None = None, context: str | None = None) -> int:
        lang = lang or detect_lang(question)
        ticket_id = enqueue_ticket(
            {"type": "manual", "question": question, "lang": lang, "context": context or "", "citations": []}
        )
        return ticket_id

    def list_tickets(self) -> List[dict]:
        return list_tickets()

    def resolve_ticket(self, ticket_id: int, human_answer: str, lang: str | None = None) -> None:
        metadata = {"lang": lang or "en", "source_title": "HITL Feedback", "doc_type": "HITL"}
        resolve_ticket(ticket_id, human_answer, self.config.persist_dir, metadata=metadata)
