import { useMemo, useRef, useState, useEffect } from "react";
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

const TEXT = {
  en: {
    kicker: "Commissioned by the Office of the Prime Minister – Hashemite Kingdom of Jordan",
    heroTitle: "Jordan Vision 2033 Advisory Agent",
    heroSub: "Citizen & Investor Assistant. Ask anything about the national modernization roadmap.",
    placeholder: "Ask about Jordan Vision 2033...",
    ask: "Send",
    rebuild: "Rebuild Index",
    adminToggle: "Admin Console",
    hideAdmin: "Hide Console",
    refresh: "Refresh",
    emptyTickets: "No tickets pending review.",
    ticketPlaceholder: "Enter human-reviewed answer…",
    resolve: "Resolve Ticket"
  },
  ar: {
    kicker: "بتكليف من رئاسة الوزراء – المملكة الأردنية الهاشمية",
    heroTitle: "مستشار رؤية الأردن 2033",
    heroSub: "مساعد للمواطنين والمستثمرين. اسأل عن خارطة التحديث الوطنية.",
    placeholder: "اسأل عن رؤية الأردن 2033...",
    ask: "إرسال",
    rebuild: "إعادة بناء الفهرس",
    adminToggle: "لوحة المراجعة",
    hideAdmin: "إخفاء اللوحة",
    refresh: "تحديث",
    emptyTickets: "لا توجد تذاكر قيد المراجعة.",
    ticketPlaceholder: "أدخل الإجابة البشرية هنا...",
    resolve: "اعتماد الإجابة"
  }
};

export default function App() {
  const [messages, setMessages] = useState(initialMessages);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [tickets, setTickets] = useState([]);
  const [showAdmin, setShowAdmin] = useState(false);
  const [resolutionDrafts, setResolutionDrafts] = useState({});
  const [uiLang, setUiLang] = useState("en");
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
      const citationBlock = (data.citations || [])
        .map((cite) => `• ${cite.source_title} (p.${cite.page}) - ${cite.snippet}`)
        .join("\n");
      let answerText = data.answer;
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

  useEffect(() => {
    if (showAdmin) {
      refreshTickets();
    }
  }, [showAdmin]);

  const refreshTickets = async () => {
    try {
      const { data } = await axios.get("/tickets");
      setTickets(data);
    } catch (err) {
      console.error("Failed to load tickets", err);
    }
  };

  const resolveTicket = async (id) => {
    const text = resolutionDrafts[id]?.trim();
    if (!text) {
      alert("Enter a human answer before resolving.");
      return;
    }
    try {
      await axios.post(`/tickets/${id}/resolve`, { human_answer: text });
      setResolutionDrafts((prev) => ({ ...prev, [id]: "" }));
      refreshTickets();
    } catch (err) {
      alert(err.response?.data?.detail ?? err.message);
    }
  };

  return (
    <div className="app-shell">
      <header className="hero">
        <div>
          <p className="hero-kicker">{TEXT[uiLang].kicker}</p>
          <h1>{TEXT[uiLang].heroTitle}</h1>
          <p className="subhead">{TEXT[uiLang].heroSub}</p>
        </div>
        <div className="status-dot">
          <span className="dot" />
          {statusLabel}
          <button
            type="button"
            className="outline small"
            onClick={() => setShowAdmin((prev) => !prev)}
          >
            {showAdmin ? TEXT[uiLang].hideAdmin : TEXT[uiLang].adminToggle}
          </button>
          <button
            type="button"
            className="outline small"
            onClick={() => setUiLang((prev) => (prev === "en" ? "ar" : "en"))}
          >
            {uiLang === "en" ? "عربي" : "English"}
          </button>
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
            placeholder={TEXT[uiLang].placeholder}
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            disabled={busy}
          />
          <button type="submit" disabled={busy}>
            {busy ? "..." : TEXT[uiLang].ask}
          </button>
          <button type="button" className="outline" onClick={rebuildIndex} disabled={busy}>
            {TEXT[uiLang].rebuild}
          </button>
        </form>
      </section>

      {showAdmin && (
        <section className="admin-panel">
          <div className="admin-header">
            <h2>{TEXT[uiLang].adminToggle}</h2>
            <button type="button" onClick={refreshTickets}>
              {TEXT[uiLang].refresh}
            </button>
          </div>
          {tickets.length === 0 && <p className="muted">{TEXT[uiLang].emptyTickets}</p>}
          <div className="tickets">
            {tickets.map((ticket) => (
              <div key={ticket.id} className="ticket-card">
                <div className="ticket-meta">
                  <span className="badge">{ticket.status}</span>
                  <span>#{ticket.id}</span>
                  <span>{ticket.lang?.toUpperCase() ?? "—"}</span>
                </div>
                <p className="ticket-question">{ticket.question}</p>
                <textarea
                  rows={3}
                  placeholder={TEXT[uiLang].ticketPlaceholder}
                  value={resolutionDrafts[ticket.id] ?? ""}
                  onChange={(e) =>
                    setResolutionDrafts((prev) => ({ ...prev, [ticket.id]: e.target.value }))
                  }
                />
                <button type="button" onClick={() => resolveTicket(ticket.id)}>
                  {TEXT[uiLang].resolve}
                </button>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
