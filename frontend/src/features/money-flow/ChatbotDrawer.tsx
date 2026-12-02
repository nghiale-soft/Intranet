"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { apiUrl } from "./api";

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

const QUICK_PROMPTS = [
  "Tóm tắt toàn bộ hồ sơ và các điểm nghi vấn chính",
  "Phân tích dòng tiền qua tài khoản Nguyễn Hải Minh Châu theo Luật PCRT",
  "Thống kê tỷ trọng chứng từ theo 4 ngân hàng Big 4",
  "Soạn dự thảo Báo cáo Giao dịch Đáng ngờ (STR)",
];

export function ChatbotDrawer({
  caseId,
  focusContext,
}: {
  caseId: string;
  focusContext: Record<string, string> | null;
}) {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [chatError, setChatError] = useState("");
  const bodyRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (bodyRef.current) {
      bodyRef.current.scrollTop = bodyRef.current.scrollHeight;
    }
  }, [messages, open]);

  async function sendMessage(text: string) {
    const trimmed = text.trim();
    if (!trimmed || streaming || !caseId) return;

    const nextHistory: ChatMessage[] = [...messages, { role: "user", content: trimmed }];
    setMessages([...nextHistory, { role: "assistant", content: "" }]);
    setInput("");
    setChatError("");
    setStreaming(true);

    try {
      const res = await fetch(apiUrl(`/cases/${caseId}/chat`), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: nextHistory.slice(-20),
          focusContext,
        }),
      });

      if (!res.ok) {
        const errPayload = await res.json().catch(() => null);
        throw new Error(errPayload?.error ?? `Không gọi được trợ lý AI (HTTP ${res.status}).`);
      }

      if (!res.body) throw new Error("Trình duyệt không hỗ trợ luồng phản hồi.");

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let assistantText = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() ?? "";

        for (const rawEvent of events) {
          let eventType = "message";
          const dataLines: string[] = [];
          for (const line of rawEvent.split("\n")) {
            if (line.startsWith("event:")) eventType = line.slice(6).trim();
            else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
          }
          if (!dataLines.length) continue;
          const payload = JSON.parse(dataLines.join("\n")) as { text?: string; error?: string };
          if (eventType === "delta" && payload.text) {
            assistantText += payload.text;
            setMessages((prev) => {
              const copy = [...prev];
              copy[copy.length - 1] = { role: "assistant", content: assistantText };
              return copy;
            });
          } else if (eventType === "error") {
            throw new Error(payload.error ?? "Dịch vụ AI gặp lỗi.");
          }
        }
      }

      if (!assistantText) {
        setMessages((prev) => {
          const copy = [...prev];
          copy[copy.length - 1] = {
            role: "assistant",
            content: "Chưa nhận được nội dung phản hồi từ mô hình AI.",
          };
          return copy;
        });
      }
    } catch (e) {
      setChatError(e instanceof Error ? e.message : "Không kết nối được trợ lý AI.");
      setMessages((prev) => prev.filter((m, idx) => !(idx === prev.length - 1 && m.role === "assistant" && !m.content)));
    } finally {
      setStreaming(false);
    }
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    void sendMessage(input);
  }

  if (!caseId) return null;

  return (
    <>
      <button
        type="button"
        className="chatbot-fab"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-label="Mở Trợ lý AI QLTT"
      >
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
        </svg>
        <span>Trợ lý AI QLTT</span>
      </button>

      {open && (
        <section className="chatbot-drawer" aria-label="Trợ lý AI Phân tích Dòng tiền">
          <div className="chatbot-head">
            <div>
              <strong>Trợ lý AI QLTT</strong>
              <span className="chatbot-badge">pgvector · Big 4</span>
            </div>
            <div className="chatbot-head-actions">
              {messages.length > 0 && (
                <button
                  type="button"
                  className="link"
                  disabled={streaming}
                  onClick={() => {
                    setMessages([]);
                    setChatError("");
                  }}
                >
                  Xóa
                </button>
              )}
              <button type="button" className="link" onClick={() => setOpen(false)}>
                Đóng
              </button>
            </div>
          </div>

          {focusContext && (
            <div className="chatbot-focus-pill">
              Đang soi: <strong>{focusContext["Đối tượng"] ?? focusContext["Tài khoản"] ?? "Mục đang chọn"}</strong>
            </div>
          )}

          <div className="chatbot-body" ref={bodyRef}>
            {messages.length === 0 ? (
              <div className="chatbot-empty">
                <p>Hỏi tự do về dòng tiền, 132 Ủy nhiệm chi Big 4 hoặc đối chiếu Luật PCRT 2022 / Thông tư 09:</p>
                <div className="chatbot-chips">
                  {QUICK_PROMPTS.map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      className="chatbot-chip"
                      disabled={streaming}
                      onClick={() => void sendMessage(prompt)}
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m, idx) => (
                <div key={idx} className={`chatbot-msg chatbot-msg-${m.role}`}>
                  <div className="chatbot-bubble">
                    {m.content || (streaming && idx === messages.length - 1 ? "Đang phân tích dữ liệu..." : "")}
                  </div>
                </div>
              ))
            )}
            {chatError && <p className="chatbot-err">{chatError}</p>}
          </div>

          <form className="chatbot-form" onSubmit={handleSubmit}>
            <input
              type="text"
              placeholder="Hỏi bất kỳ về dòng tiền, chứng từ, luật PCRT..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={streaming}
            />
            <button type="submit" disabled={streaming || !input.trim()}>
              {streaming ? "..." : "Gửi"}
            </button>
          </form>
        </section>
      )}
    </>
  );
}
