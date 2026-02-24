from __future__ import annotations

import os
import shutil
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

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
    chunks = splitter.split_documents(docs)

    Chroma.from_documents(
        documents=chunks,
        embedding=embedding_function_factory(),
        persist_directory=persist_directory,
    )
    return len(chunks)
