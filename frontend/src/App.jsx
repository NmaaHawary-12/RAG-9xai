import { useMemo, useRef, useState } from "react";
import axios from "axios";

const TOPIC_CARDS = [
  {
    title: "Investment Opportunities",
    description: "Where can citizens and investors focus over the next decade?",
    prompt: "What are the key investment opportunities in Jordan Vision 2033?"
  },
  {
    title: "Economic Reforms",
    description: "Learn about the economic modernization pillars and goals.",
    prompt: "Summarize the economic modernization pillars of the vision."
  },
  {
    title: "Citizen Services",
    description: "Understand how quality-of-life initiatives affect residents.",
    prompt: "How will Jordan Vision 2033 improve public services for citizens?"
  },
  {
    title: "Government Initiatives",
    description: "Explore national programs supporting the roadmap.",
    prompt: "Which government initiatives are highlighted in the roadmap?"
  }
];

const initialMessages = [
  {
    id: "welcome",
    role: "assistant",
    content:
      "Welcome to Jordan Vision 2033. Ask me about investment, reforms, citizen services, or any detail from the modernization roadmap."
  }
];

export default function App() {
  const [messages, setMessages] = useState(initialMessages);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const listRef = useRef(null);

  const scrollToBottom = () => {
    requestAnimationFrame(() => {
      listRef.current?.scrollTo({
        top: listRef.current.scrollHeight,
        behavior: "smooth"
      });
    });
  };

  const askBackend = async (question) => {
    setBusy(true);
    setMessages((prev) => [...prev, { id: crypto.randomUUID(), role: "user", content: question }]);
    setDraft("");
    scrollToBottom();

    try {
      const { data } = await axios.post("/ask", { question });
      const contexts = data.contexts
        .map((ctx) => `• Page ${ctx.page}: ${ctx.preview.trim()}`)
        .join("\n");
      const citationBlock = (data.citations || [])
        .map((cite) => `• ${cite.source_title} (p.${cite.page}) - ${cite.snippet}`)
        .join("\n");
      let answerText = data.answer;
      if (contexts) {
        answerText += `\n\n_Context_\n${contexts}`;
      }
      if (citationBlock) {
        answerText += `\n\n_Citations_\n${citationBlock}`;
      }
      setMessages((prev) => [
        ...prev,
        { id: crypto.randomUUID(), role: "assistant", content: answerText }
      ]);
    } catch (err) {
      const errMsg = err.response?.data?.detail ?? err.message;
      setMessages((prev) => [
        ...prev,
        { id: crypto.randomUUID(), role: "assistant", content: `I couldn't answer: ${errMsg}` }
      ]);
    } finally {
      setBusy(false);
      scrollToBottom();
    }
  };

  const rebuildIndex = async () => {
    if (!confirm("Rebuild the index from the current PDF?")) return;
    setBusy(true);
    try {
      const { data } = await axios.post("/index", { rebuild: true });
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: `Index rebuilt with ${data.chunks} chunks.`
        }
      ]);
    } catch (err) {
      const errMsg = err.response?.data?.detail ?? err.message;
      setMessages((prev) => [
        ...prev,
        { id: crypto.randomUUID(), role: "assistant", content: `Rebuild failed: ${errMsg}` }
      ]);
    } finally {
      setBusy(false);
      scrollToBottom();
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!draft.trim() || busy) return;
    askBackend(draft.trim());
  };

  const statusLabel = useMemo(() => (busy ? "Online · thinking..." : "Online"), [busy]);

  return (
  <div className="app-shell">
      <header className="hero">
        <div>
          <p className="hero-kicker">Commissioned by the Office of the Prime Minister – Hashemite Kingdom of Jordan</p>
          <h1>Jordan Vision 2033 Advisory Agent</h1>
          <p className="subhead">
            Citizen & Investor Assistant. Ask anything about the national modernization roadmap, and
            I will respond with context pulled directly from the official PDF.
          </p>
        </div>
        <div className="status-dot">
          <span className="dot" />
          {statusLabel}
        </div>
      </header>

      <section className="topics">
        {TOPIC_CARDS.map((card) => (
          <button
            key={card.title}
            className="topic-card"
            onClick={() => !busy && askBackend(card.prompt)}
          >
            <h3>{card.title}</h3>
            <p>{card.description}</p>
          </button>
        ))}
      </section>

      <section className="chat-panel">
        <div className="chat-feed" ref={listRef}>
          {messages.map((msg) => (
            <div key={msg.id} className={`bubble ${msg.role}`}>
              <p>{msg.content}</p>
            </div>
          ))}
        </div>

        <form className="composer" onSubmit={handleSubmit}>
          <input
            type="text"
            placeholder="Ask about Jordan Vision 2033..."
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            disabled={busy}
          />
          <button type="submit" disabled={busy}>
            {busy ? "..." : "Send"}
          </button>
          <button type="button" className="outline" onClick={rebuildIndex} disabled={busy}>
            Rebuild Index
          </button>
        </form>
      </section>
    </div>
  );
}
