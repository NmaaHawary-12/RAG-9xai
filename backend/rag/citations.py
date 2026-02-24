from __future__ import annotations

from typing import List

from langchain_core.documents import Document


def build_citations(docs: List[Document], max_items: int = 5) -> List[dict]:
    citations = []
    for doc in docs[:max_items]:
        citations.append(
            {
                "source_title": doc.metadata.get(
                    "source_title", "Jordan Economic Modernisation Vision 2023–2033"
                ),
                "doc_type": doc.metadata.get("doc_type", "Unknown"),
                "page": str(doc.metadata.get("page", "?")),
                "source_url": doc.metadata.get("source_url", ""),
                "lang": doc.metadata.get("lang", "en"),
                "snippet": doc.page_content[:280].replace("\n", " "),
            }
        )
    return citations
