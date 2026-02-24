from __future__ import annotations

from typing import List, Sequence

from langchain_core.documents import Document
from langchain_ollama import OllamaLLM

SYSTEM_PROMPT = """
You are Jordan Vision 2033’s official advisory assistant.
Follow these guardrails strictly:
- Answer ONLY with information contained in the provided context.
- If the context is insufficient, reply with: "I don't know."
- Keep responses concise, professional, and structured.
- Always mention the PDF page numbers you relied on.
- Respond in the same language as the user.
"""


def run_generation(
    question: str, docs: Sequence[Document], model_name: str, lang: str
) -> str:
    context = "\n\n".join(
        f"[Page {d.metadata.get('page', '?')}] {d.page_content}" for d in docs
    )
    llm = OllamaLLM(model=model_name, temperature=0.2)
    prompt = f"""{SYSTEM_PROMPT.strip()}

Question:
{question}

Context (language={lang}):
{context}

Answer in {lang}:"""
    return llm.invoke(prompt)
