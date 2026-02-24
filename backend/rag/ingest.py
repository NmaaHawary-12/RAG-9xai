from __future__ import annotations

import os
import shutil
import re
from typing import Any, Dict, List

from fastapi import HTTPException
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma

from backend.rag.retrieve import embedding_function_factory

DEFAULT_METADATA = {
    "source_title": "Jordan Economic Modernisation Vision 2023–2033",
    "doc_type": "EMV",
    "lang": "en",
    "source_url": "https://www.jordanvision.jo",
}


def _annotate_documents(docs: List[Any], metadata: Dict[str, str]) -> None:
    for doc in docs:
        doc.metadata.setdefault("page", doc.metadata.get("page", "?"))
        for key, value in metadata.items():
            doc.metadata[key] = value
        doc.metadata.setdefault("section_title", _extract_heading(doc.page_content))
        doc.page_content = _normalize_text(doc.page_content)


def _extract_heading(text: str) -> str:
    for line in text.splitlines():
        clean = line.strip()
        if not clean:
            continue
        # Skip overly long lines that are likely body text
        if len(clean) > 180:
            continue
        return clean[:180]
    return "General"


def _normalize_text(text: str) -> str:
    text = re.sub(r"\s+\n", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def build_index(
    pdf_path: str,
    persist_directory: str,
    metadata: Dict[str, str] | None = None,
    rebuild: bool = False,
) -> int:
    if not os.path.exists(pdf_path):
        raise HTTPException(status_code=404, detail=f"PDF not found: {pdf_path}")

    if rebuild and os.path.exists(persist_directory):
        shutil.rmtree(persist_directory)

    loader = PyPDFLoader(pdf_path)
    docs = loader.load()
    meta = {**DEFAULT_METADATA, **(metadata or {})}
    _annotate_documents(docs, meta)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=900,
        chunk_overlap=150,
        separators=["\n### ", "\n## ", "\n# ", "\n\n", "\n", ". ", " "],
    )
    chunks = splitter.split_documents(docs)

    Chroma.from_documents(
        documents=chunks,
        embedding=embedding_function_factory(),
        persist_directory=persist_directory,
    )
    return len(chunks)
