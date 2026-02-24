from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from backend.rag_service import RAGService

rag_service = RAGService()
app = FastAPI(title="Economic Vision RAG API", version="0.2.0")


class AskRequest(BaseModel):
    question: str


class ContextSnippet(BaseModel):
    page: str | int
    preview: str


class Citation(BaseModel):
    source_title: str
    doc_type: str
    page: str
    snippet: str
    source_url: str | None = None
    lang: str | None = None


class AskResponse(BaseModel):
    answer: str
    contexts: list[ContextSnippet]
    citations: list[Citation]
    lang: str


class EscalateRequest(BaseModel):
    question: str
    lang: str | None = None
    context: str | None = None


class EscalateResponse(BaseModel):
    ticket_id: int


class TicketInfo(BaseModel):
    id: int
    question: str
    lang: str | None
    status: str
    created_at: str
    resolved_at: str | None


class ResolveTicketRequest(BaseModel):
    human_answer: str
    lang: str | None = None


class IndexRequest(BaseModel):
    pdf_path: str | None = None
    rebuild: bool = False


@app.get("/health")
async def health():
    return {"status": rag_service.status()}


@app.post("/index")
async def build_index(request: IndexRequest):
    chunks = rag_service.build_index(request.pdf_path, rebuild=request.rebuild)
    return {"status": "ok", "chunks": chunks}


@app.post("/ask", response_model=AskResponse)
async def ask_question(request: AskRequest):
    answer, docs, cite_payload, lang = rag_service.answer(request.question)
    contexts = [
        ContextSnippet(
            page=doc.metadata.get("page", "?"),
            preview=doc.page_content[:400],
        )
        for doc in docs
    ]
    citations_response = [Citation(**c) for c in cite_payload]
    return AskResponse(answer=answer, contexts=contexts, citations=citations_response, lang=lang)


@app.get("/", response_class=HTMLResponse)
async def placeholder():
    return """
    <html>
        <head><title>RAG Backend</title></head>
        <body>
            <h1>Economic Vision RAG API</h1>
            <p>Backend is running. Start the React frontend with <code>npm run dev</code> and it will call these endpoints.</p>
        </body>
    </html>
    """


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=False)


@app.post("/escalate", response_model=EscalateResponse)
async def escalate(request: EscalateRequest):
    ticket_id = rag_service.manual_escalate(request.question, request.lang, request.context)
    return EscalateResponse(ticket_id=ticket_id)


@app.get("/tickets", response_model=list[TicketInfo])
async def list_tickets():
    tickets = rag_service.list_tickets()
    return [TicketInfo(**ticket) for ticket in tickets]


@app.post("/tickets/{ticket_id}/resolve")
async def resolve(ticket_id: int, request: ResolveTicketRequest):
    if not request.human_answer.strip():
        raise HTTPException(status_code=400, detail="human_answer is required.")
    rag_service.resolve_ticket(ticket_id, request.human_answer.strip(), lang=request.lang)
    return {"status": "resolved", "ticket_id": ticket_id}
