from __future__ import annotations

from typing import List, Sequence

from langchain_core.documents import Document
from langchain_ollama import OllamaLLM

SYSTEM_PROMPT = (
    "You are a meticulous RAG assistant. Only answer with information drawn from "
    "the provided context. If the answer is not in the context, say you do not know. "
    "Cite the originating PDF page number whenever possible. Respond in the same "
    "language as the user question."
)


def run_generation(
    question: str, docs: Sequence[Document], model_name: str, lang: str
) -> str:
    context = "\n\n".join(
        f"[Page {d.metadata.get('page', '?')}] {d.page_content}" for d in docs
    )
    llm = OllamaLLM(model=model_name, temperature=0.2)
    prompt = f"""{SYSTEM_PROMPT}

Question: {question}

Context (language={lang}):
{context}

Answer in {lang}:"""
    return llm.invoke(prompt)
