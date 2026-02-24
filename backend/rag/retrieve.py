from __future__ import annotations

import os
from functools import lru_cache
from typing import List, Tuple

from fastapi import HTTPException
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings


def embedding_function_factory(model: str | None = None):
    return OllamaEmbeddings(model=model or os.getenv("EMBED_MODEL", "nomic-embed-text"))


@lru_cache(maxsize=1)
def get_vectorstore(persist_directory: str) -> Chroma:
    if not os.path.exists(persist_directory):
        raise HTTPException(
            status_code=400,
            detail="Vector store not built yet. Please run ingestion first.",
        )
    return Chroma(
        persist_directory=persist_directory,
        embedding_function=embedding_function_factory(),
    )


def retrieve_documents(
    question: str,
    persist_directory: str,
    k: int,
    threshold: float,
    lang: str | None = None,
) -> Tuple[List[Document], List[Tuple[Document, float]]]:
    vectordb = get_vectorstore(persist_directory)
    fetch_k = k * 2 if lang else k
    results = vectordb.similarity_search_with_relevance_scores(question, k=fetch_k)
    filtered = results
    if lang:
        filtered = [(doc, score) for doc, score in results if doc.metadata.get("lang") == lang]
        if len(filtered) < max(3, k // 2):
            filtered = results
    docs = [doc for doc, score in filtered if score >= threshold][:k]
    return docs, results


def add_feedback_document(
    persist_directory: str, text: str, metadata: dict | None = None
) -> None:
    vectordb = get_vectorstore(persist_directory)
    meta = metadata.copy() if metadata else {}
    meta.setdefault("source_title", "HITL Feedback")
    meta.setdefault("doc_type", "HITL")
    meta.setdefault("lang", meta.get("lang", "en"))
    vectordb.add_texts(
        [text],
        metadatas=[meta],
    )
