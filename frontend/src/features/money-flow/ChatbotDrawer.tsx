"use client";

import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { apiUrl } from "./api";

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export type ChatTabKey = "intake" | "vouchers" | "graph" | "alerts" | "transfers";

const TAB_CHAT_CONFIG: Record<ChatTabKey, { label: string; subtitle: string; prompts: string[] }> = {
  alerts: {
    label: "4. Cảnh báo & STR",
    subtitle: "Hỏi về 7 tiêu chí gian lận, liên đới đường dây hoặc soạn dự thảo STR:",
    prompts: [
      "Phân tích chi tiết các tiêu chí Positive của tài khoản cảnh báo đang xem",
      "Giải thích dấu hiệu liên đới móc nối giữa các tài khoản trong cụm đường dây",
      "Đối chiếu Điều 25, 26, 27 Luật PCRT 2022 cho các cảnh báo hiện tại",
      "Soạn dự thảo Báo cáo Giao dịch Đáng ngờ (STR) theo Thông tư 09/2023",
    ],
  },
  graph: {
    label: "3. Sơ đồ Dòng tiền",
    subtitle: "Hỏi về nút tài khoản, luồng tiền trên sơ đồ hoặc đối chiếu Luật PCRT 2022:",
    prompts: [
      "Tóm tắt toàn bộ hồ sơ và các điểm nghi vấn chính",
      "Phân tích dòng tiền qua tài khoản Nguyễn Hải Minh Châu theo Luật PCRT",
      "Thống kê tỷ trọng chứng từ theo 4 ngân hàng Big 4",
      "Soạn dự thảo Báo cáo Giao dịch Đáng ngờ (STR)",
    ],
  },
  vouchers: {
    label: "2. Kho Chứng từ PDF",
    subtitle: "Hỏi về 132 Ủy nhiệm chi Big 4, đối chiếu 3 lớp PDF/Text/JSON:",
    prompts: [
      "Thống kê tỷ trọng 132 chứng từ theo 4 ngân hàng Big 4",
      "Liệt kê các Ủy nhiệm chi có giá trị lớn từ 400 triệu đồng trở lên",
      "Kiểm tra các chứng từ chi cho đầu mút chưa xác định số tài khoản",
      "Giải thích quy trình đối chiếu 3 lớp PDF gốc - Text - JSON",
    ],
  },
  intake: {
    label: "1. Tiếp nhận & Nhập PDF",
    subtitle: "Hỏi về chuẩn bóc tách PDF Ủy nhiệm chi Big 4 và nạp hồ sơ:",
    prompts: [
      "Hệ thống hỗ trợ nhận diện những mẫu Ủy nhiệm chi ngân hàng nào?",
      "Cách đối chiếu 3 lớp PDF gốc - Raw Text - JSON khi nhập chứng từ mới",
      "Tóm tắt hồ sơ 132 chứng từ Big 4 hiện có",
    ],
  },
  transfers: {
    label: "5. Tra cứu Giao dịch",
    subtitle: "Hỏi về chi tiết từng giao dịch đối soát và dòng tiền liên ngân hàng:",
    prompts: [
      "Liệt kê các giao dịch có giá trị lớn nhất trong hồ sơ",
      "Tìm các giao dịch chuyển tiếp nhanh giữa nhiều ngân hàng",
      "Soạn bảng kê giao dịch phục vụ báo cáo STR",
    ],
  },
};

function renderInline(text: string): ReactNode[] {
  const tokens = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return tokens.map((tok, i) => {
    if (tok.startsWith("**") && tok.endsWith("**") && tok.length > 4) {
      return <strong key={i}>{tok.slice(2, -2)}</strong>;
    }
    if (tok.startsWith("`") && tok.endsWith("`") && tok.length > 2) {
      return <code key={i}>{tok.slice(1, -1)}</code>;
    }
    return tok;
  });
}

function FormattedMarkdown({ text }: { text: string }) {
  const lines = text.replace(/\r\n/g, "\n").split("\n");
  const blocks: ReactNode[] = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (!trimmed) {
      i++;
      continue;
    }

    // Markdown table
    if (trimmed.startsWith("|") && i + 1 < lines.length && /^\|?[\s:-]+\|/.test(lines[i + 1].trim())) {
      const parseRow = (row: string) =>
        row
          .trim()
          .replace(/^\|/, "")
          .replace(/\|$/, "")
          .split("|")
          .map((c) => c.trim());
      const headers = parseRow(trimmed);
      i += 2; // skip header + separator
      const rows: string[][] = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) {
        rows.push(parseRow(lines[i]));
        i++;
      }
      blocks.push(
        <div className="chat-table-wrap" key={blocks.length}>
          <table className="chat-table">
            <thead>
              <tr>
                {headers.map((h, idx) => (
                  <th key={idx}>{renderInline(h)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r, rIdx) => (
                <tr key={rIdx}>
                  {headers.map((_, cIdx) => (
                    <td key={cIdx}>{renderInline(r[cIdx] ?? "")}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>,
      );
      continue;
    }

    // Headings
    const headingMatch = trimmed.match(/^(#{1,4})\s+(.+)$/);
    if (headingMatch) {
      const level = headingMatch[1].length;
      blocks.push(
        <div key={blocks.length} className={`chat-h chat-h${level}`}>
          {renderInline(headingMatch[2])}
        </div>,
      );
      i++;
      continue;
    }

    // Blockquote
    if (trimmed.startsWith(">")) {
      const quoteLines: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith(">")) {
        quoteLines.push(lines[i].trim().replace(/^>\s?/, ""));
        i++;
      }
      blocks.push(
        <blockquote key={blocks.length} className="chat-quote">
          {renderInline(quoteLines.join(" "))}
        </blockquote>,
      );
      continue;
    }

    // Bullet list
    if (/^[-*•]\s+/.test(trimmed)) {
      const items: string[] = [];
      while (i < lines.length && /^[-*•]\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^[-*•]\s+/, ""));
        i++;
      }
      blocks.push(
        <ul key={blocks.length} className="chat-list">
          {items.map((item, idx) => (
            <li key={idx}>{renderInline(item)}</li>
          ))}
        </ul>,
      );
      continue;
    }

    // Numbered list
    if (/^\d+\.\s+/.test(trimmed)) {
      const items: string[] = [];
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^\d+\.\s+/, ""));
        i++;
      }
      blocks.push(
        <ol key={blocks.length} className="chat-list">
          {items.map((item, idx) => (
            <li key={idx}>{renderInline(item)}</li>
          ))}
        </ol>,
      );
      continue;
    }

    // Paragraph
    const paraLines: string[] = [];
    while (
      i < lines.length &&
      lines[i].trim() &&
      !/^(#{1,4}\s+|>\s?|[-*•]\s+|\d+\.\s+|\|)/.test(lines[i].trim())
    ) {
      paraLines.push(lines[i].trim());
      i++;
    }
    blocks.push(
      <p key={blocks.length} className="chat-p">
        {renderInline(paraLines.join(" "))}
      </p>,
    );
  }

  return <div className="chat-md">{blocks}</div>;
}

export function ChatbotDrawer({
  caseId,
  activeTab = "graph",
  focusContext,
}: {
  caseId: string;
  activeTab?: ChatTabKey;
  focusContext: Record<string, string> | null;
}) {
  const tabCfg = TAB_CHAT_CONFIG[activeTab] ?? TAB_CHAT_CONFIG.graph;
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
          messages: nextHistory.slice(-8),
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

          <div className="chatbot-focus-pill">
            {activeTab === "alerts" && focusContext?.["Cảnh báo đang xem"] ? (
              <>
                Cảnh báo đang xem: <strong>{focusContext["Cảnh báo đang xem"]}</strong>
              </>
            ) : activeTab === "graph" && (focusContext?.["Đối tượng"] || focusContext?.["Tài khoản"]) ? (
              <>
                Đang kiểm tra: <strong>{focusContext["Đối tượng"] ?? focusContext["Tài khoản"]}</strong>
              </>
            ) : (
              <>
                Ngữ cảnh: <strong>{tabCfg.label}</strong>
              </>
            )}
          </div>

          <div className="chatbot-body" ref={bodyRef}>
            {messages.length === 0 ? (
              <div className="chatbot-empty">
                <p>{tabCfg.subtitle}</p>
                <div className="chatbot-chips">
                  {tabCfg.prompts.map((prompt) => (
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
                    {m.role === "assistant" ? (
                      m.content ? (
                        <FormattedMarkdown text={m.content} />
                      ) : streaming && idx === messages.length - 1 ? (
                        <span className="chat-typing">Đang phân tích dữ liệu...</span>
                      ) : null
                    ) : (
                      m.content
                    )}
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
