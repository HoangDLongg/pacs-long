/**
 * pages/Chat/index.jsx — PACS++ AI Chat
 *
 * Minimalist Linear-style. Clean typography, restrained spacing.
 * Dials: VARIANCE=5, MOTION=3, DENSITY=3
 */

import { useState, useEffect, useRef, useCallback, memo } from "react";
import { useNavigate } from "react-router-dom";
import AppIcon from "@/components/ui/AppIcon";
import StatusBadge from "@/components/shared/StatusBadge";
import {
  createSession,
  listSessions,
  getSession,
  deleteSession,
  sendMessage,
  uploadPDF,
} from "../../api/chat";
import "./chat.css";

// ── Helpers ────────────────────────────────────────────────────────

function formatDate(dateStr) {
  if (!dateStr) return "—";
  try {
    return new Date(dateStr).toLocaleDateString("vi-VN");
  } catch {
    return dateStr;
  }
}

function renderMarkdown(text, isStreaming = false) {
  if (!text) return "";
  // Escape HTML to prevent XSS
  let escaped = text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");

  escaped = escaped
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/__(.*?)__/g, "<strong>$1</strong>");

  if (isStreaming) {
    // Prevent raw "**" flicker while bold text is still streaming
    escaped = escaped
      .replace(/\*\*([^\n*]+)\*?$/, "<strong>$1</strong>")
      .replace(/\*{1,2}$/, "");
  }

  return escaped
    .replace(/\*(.*?)\*/g, "<em>$1</em>")
    .replace(/_(.*?)_/g, "<em>$1</em>")
    .replace(/`(.*?)`/g, "<code>$1</code>")
    .replace(/\n/g, "<br/>");
}

// ── Quick Actions ──────────────────────────────────────────────────

const QUICK_ACTIONS = [
  { label: "Hồ sơ + AI (A000801)", query: "Nguyen Van Tuan bi benh gi va ket qua AI la gi?" },
  { label: "BN bị viêm phổi", query: "Những bệnh nhân bị viêm phổi" },
  { label: "Ca chụp gần đây", query: "Cho tôi xem 10 ca chụp gần đây" },
  { label: "Thống kê hệ thống", query: "Thống kê tổng số ca chụp theo modality" },
];

// ── Sub-components ─────────────────────────────────────────────────

function ChatTraceChip({ trace }) {
  const [open, setOpen] = useState(false);
  if (!trace || !trace.trace_id) return null;

  const tools = Array.isArray(trace.tools_called) ? trace.tools_called : [];
  const timings = trace.timings_ms || {};
  const retMs = timings.retrieval_ms;
  const ttftMs = timings.llm_ttft_ms;
  const score = typeof trace.validation_score === "number" ? trace.validation_score : null;

  return (
    <div className="chat-trace">
      <button
        type="button"
        className="chat-trace__toggle"
        onClick={() => setOpen((v) => !v)}
        title="Xem chi tiết Agent Harness Trace"
      >
        <span className="chat-trace__id">{trace.trace_id}</span>
        {tools.length > 0 && <span>· {tools.join(", ")}</span>}
        {trace.memory_used && <span className="chat-trace__tag">memory</span>}
        {trace.retries > 0 && <span className="chat-trace__tag">retry×{trace.retries}</span>}
        {retMs !== undefined && <span>· {retMs}ms</span>}
        {score !== null && (
          <span className={score >= 0.8 ? "chat-trace__ok" : "chat-trace__warn"}>
            · {score >= 0.8 ? "✓" : "!"} {score.toFixed(1)}
          </span>
        )}
      </button>
      {open && (
        <div className="chat-trace__details">
          <div><strong>Route:</strong> {trace.route || "—"} | <strong>Grade:</strong> {trace.context_grade || "—"}</div>
          <div><strong>Model:</strong> {trace.model || "—"}</div>
          <div>
            <strong>Timings:</strong>{" "}
            {Object.entries(timings).map(([k, v]) => `${k}=${v}ms`).join(" · ") || "—"}
            {ttftMs !== undefined ? "" : ""}
          </div>
        </div>
      )}
    </div>
  );
}

const ChatMessage = memo(function ChatMessage({ message, isUser, isSystem }) {
  const avatarLabel = isUser ? "U" : "AI";
  const msgClass = isUser ? "user" : isSystem ? "system" : "assistant";

  return (
    <div className={`chat-message ${msgClass}`}>
      {!isSystem && <div className="chat-avatar">{avatarLabel}</div>}
      <div className="chat-bubble">
        {message.isLoading && !message.content ? (
          <div className="chat-loading">
            <div className="dot" />
            <div className="dot" />
            <div className="dot" />
          </div>
        ) : (
          <div
            className="chat-text"
            dangerouslySetInnerHTML={{
              __html:
                renderMarkdown(message.content, Boolean(message.isLoading)) +
                (message.isLoading
                  ? '<span class="stream-cursor" aria-hidden="true"></span>'
                  : ""),
            }}
          />
        )}
        {message.intent && (
          <div className="chat-intent">
            <span className="intent-badge">{message.intent}</span>
          </div>
        )}
        {!isUser && !isSystem && !message.isLoading && message.trace && (
          <ChatTraceChip trace={message.trace} />
        )}
      </div>
    </div>
  );
});

function ChatWorklist({ studies, navigate }) {
  if (!studies?.length) return null;

  const MAX_DISPLAY = 4;
  const displayed = studies.slice(0, MAX_DISPLAY);
  const hasMore = studies.length > MAX_DISPLAY;

  return (
    <div className="chat-worklist">
      <div className="worklist-header">
        <span className="worklist-title">Ca chụp liên quan</span>
        <span className="worklist-count">{studies.length} ca</span>
      </div>
      <div className="worklist-cards">
        {displayed.map((study, idx) => {
          const sid = study.id || study.study_id;
          const conclusion = study.conclusion || "";
          const shortConclusion = conclusion.length > 80 ? conclusion.substring(0, 80) + "..." : conclusion;

          return (
            <div key={sid || idx} className="worklist-card">
              <div className="worklist-card__top">
                <span className="worklist-card__patient">{study.patient_name || "—"}</span>
                <span className="worklist-card__date">{formatDate(study.study_date)}</span>
              </div>
              <div className="worklist-card__info">
                <span className="worklist-card__modality">{study.modality || "—"}</span>
                {study.body_part && <span className="worklist-card__bodypart">{study.body_part}</span>}
                <StatusBadge status={study.status} />
              </div>
              {shortConclusion && (
                <div className="worklist-card__conclusion" title={conclusion}>
                  {shortConclusion}
                </div>
              )}
              <div className="worklist-card__actions">
                <button
                  className="worklist-card__btn"
                  onClick={() => navigate(`/viewer/${sid}`)}
                >
                  <AppIcon name="view" size={12} /> Xem
                </button>
                <button
                  className="worklist-card__btn"
                  onClick={() => navigate(`/report/${sid}`)}
                >
                  <AppIcon name="report" size={12} /> Báo cáo
                </button>
              </div>
            </div>
          );
        })}
      </div>
      {hasMore && (
        <div className="worklist-more">
          +{studies.length - MAX_DISPLAY} ca khác — <button className="worklist-more__btn" onClick={() => navigate("/worklist")}>Xem tất cả</button>
        </div>
      )}
    </div>
  );
}

function SessionList({ sessions, activeSession, onSelect, onDelete, onNew }) {
  return (
    <div className="session-list">
      <div className="session-header">
        <h3>Hội thoại</h3>
        <button className="btn-new-chat" onClick={onNew}>
          <AppIcon name="plus" size={14} />
          Mới
        </button>
      </div>
      <div className="session-items">
        {sessions.map((session) => (
          <div
            key={session.id}
            className={`session-item ${activeSession === session.id ? "active" : ""}`}
            onClick={() => onSelect(session.id)}
          >
            <div className="session-title">
              {session.title || "Hội thoại mới"}
            </div>
            <div className="session-meta">
              <span>{session.turn_count || 0} tin nhắn</span>
              <button
                className="btn-delete-session"
                onClick={(e) => {
                  e.stopPropagation();
                  onDelete(session.id);
                }}
              >
                <AppIcon name="delete" size={12} />
              </button>
            </div>
          </div>
        ))}
        {sessions.length === 0 && (
          <div className="session-empty">Chưa có hội thoại</div>
        )}
      </div>
    </div>
  );
}

function ChatInput({ onSend, onUploadPDF, isLoading }) {
  const [message, setMessage] = useState("");
  const fileInputRef = useRef(null);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (message.trim() && !isLoading) {
      onSend(message.trim());
      setMessage("");
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      const name = file.name.toLowerCase();
      if (name.endsWith(".pdf") || name.endsWith(".txt")) {
        onUploadPDF(file);
        e.target.value = "";
      }
    }
  };

  return (
    <form className="chat-input-form" onSubmit={handleSubmit}>
      <div className="chat-input-wrapper">
        <button
          type="button"
          className="btn-upload-pdf"
          onClick={() => fileInputRef.current?.click()}
          disabled={isLoading}
          title="Upload PDF / DICOM / TXT"
        >
          <AppIcon name="upload" size={16} />
        </button>
        <input
          type="file"
          ref={fileInputRef}
          onChange={handleFileChange}
          accept=".pdf,.txt"
          style={{ display: "none" }}
        />
        <input
          type="text"
          className="chat-input"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Hỏi về bệnh nhân, thống kê, tìm kiếm..."
          disabled={isLoading}
        />
        <button
          type="submit"
          className="btn-send"
          disabled={!message.trim() || isLoading}
        >
          <AppIcon name="send" size={16} />
        </button>
      </div>
    </form>
  );
}

// ── Main Page ──────────────────────────────────────────────────────

export default function ChatPage() {
  const navigate = useNavigate();
  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [studies, setStudies] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [showMobileSessions, setShowMobileSessions] = useState(false);
  const messagesContainerRef = useRef(null);
  const messagesEndRef = useRef(null);
  const isNearBottomRef = useRef(true);
  const streamRafRef = useRef(null);
  const streamTokenRef = useRef(0);

  const cancelActiveStream = useCallback(() => {
    streamTokenRef.current += 1;
    if (streamRafRef.current !== null) {
      cancelAnimationFrame(streamRafRef.current);
      streamRafRef.current = null;
    }
  }, []);

  const scrollToBottom = useCallback(() => {
    const el = messagesContainerRef.current;
    if (!el) return;
    el.scrollTop = el.scrollHeight;
  }, []);

  const handleMessagesScroll = useCallback(() => {
    const el = messagesContainerRef.current;
    if (!el) return;
    const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    isNearBottomRef.current = distanceFromBottom < 100;
  }, []);

  useEffect(() => {
    loadSessions();
    return () => cancelActiveStream();
  }, [cancelActiveStream]);

  useEffect(() => {
    if (isNearBottomRef.current) {
      scrollToBottom();
    }
  }, [messages, studies, scrollToBottom]);

  const loadSessions = async () => {
    try {
      const data = await listSessions();
      setSessions(data);
    } catch (err) {
      console.error("Failed to load sessions:", err);
    }
  };

  const loadSession = async (sessionId) => {
    cancelActiveStream();
    setIsLoading(false);
    isNearBottomRef.current = true;
    try {
      const data = await getSession(sessionId);
      setActiveSession(sessionId);

      const msgs = [];
      for (const turn of data.turns) {
        msgs.push({
          id: `user-${turn.id}`,
          content: turn.question,
          isUser: true,
          intent: turn.intent,
          timestamp: turn.created_at,
        });
        const turnMeta = turn.metadata && typeof turn.metadata === "object" ? turn.metadata : null;
        msgs.push({
          id: `assistant-${turn.id}`,
          content: turn.answer,
          isUser: false,
          intent: turn.intent,
          trace: turnMeta?.trace_id ? turnMeta : null,
          timestamp: turn.created_at,
        });
      }
      setMessages(msgs);
      // Restore worklist from last assistant turn metadata
      const lastTurn = data.turns?.[data.turns.length - 1];
      const savedStudies = lastTurn?.metadata?.studies;
      if (Array.isArray(savedStudies) && savedStudies.length) {
        setStudies(savedStudies);
      } else {
        setStudies([]);
      }
    } catch (err) {
      console.error("Failed to load session:", err);
    }
  };

  const handleNewSession = async () => {
    cancelActiveStream();
    setIsLoading(false);
    isNearBottomRef.current = true;
    try {
      const session = await createSession();
      setSessions((prev) => [session, ...prev]);
      setActiveSession(session.id);
      setMessages([]);
      setStudies([]);
    } catch (err) {
      console.error("Failed to create session:", err);
    }
  };

  const handleDeleteSession = async (sessionId) => {
    if (!window.confirm("Xóa hội thoại này?")) return;
    try {
      await deleteSession(sessionId);
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      if (activeSession === sessionId) {
        cancelActiveStream();
        setIsLoading(false);
        setActiveSession(null);
        setMessages([]);
        setStudies([]);
      }
    } catch (err) {
      console.error("Failed to delete session:", err);
    }
  };

  const handleSendMessage = useCallback(async (message) => {
    cancelActiveStream();
    const myStreamToken = streamTokenRef.current;

    let sessionId = activeSession;

    if (!sessionId) {
      try {
        const session = await createSession();
        sessionId = session.id;
        setActiveSession(sessionId);
        setSessions((prev) => [session, ...prev]);
      } catch (err) {
        console.error("Failed to create session:", err);
        setMessages((prev) => [
          ...prev,
          {
            id: `error-${Date.now()}`,
            content: `Lỗi tạo session: ${err.message}`,
            isUser: false,
            isSystem: true,
          },
        ]);
        return;
      }
    }

    isNearBottomRef.current = true;

    const nowTs = Date.now();
    const userMsg = {
      id: `user-${nowTs}`,
      content: message,
      isUser: true,
      timestamp: new Date().toISOString(),
    };

    const assistantMsgId = `assistant-${nowTs + 1}`;
    const assistantMsg = {
      id: assistantMsgId,
      content: "",
      isUser: false,
      isLoading: true,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg, assistantMsg]);
    setIsLoading(true);

    // 60fps typewriter smoother: turns bursty SSE packets into steady frame-by-frame flow
    let rawContent = "";
    let displayedLen = 0;
    let streamDone = false;
    let lastFrameTime = 0;
    let carry = 1; // Paint first token immediately on next frame
    let latestTrace = null;

    const commitDisplayed = (content, stillLoading, traceObj = null) => {
      setMessages((prev) => {
        const idx = prev.findIndex((m) => m.id === assistantMsgId);
        if (idx === -1) return prev;
        const curr = prev[idx];
        if (
          curr.content === content &&
          curr.isLoading === stillLoading &&
          (!traceObj || curr.trace === traceObj)
        ) {
          return prev;
        }
        const updated = [...prev];
        updated[idx] = {
          ...curr,
          content,
          isLoading: stillLoading,
          ...(traceObj ? { trace: traceObj } : {}),
        };
        return updated;
      });
    };

    const finishStream = () => {
      if (streamRafRef.current !== null) {
        cancelAnimationFrame(streamRafRef.current);
        streamRafRef.current = null;
      }
      if (streamTokenRef.current !== myStreamToken) return;
      const finalContent =
        rawContent || "Không có phản hồi từ hệ thống. Vui lòng thử lại.";
      displayedLen = finalContent.length;
      commitDisplayed(finalContent, false, latestTrace);
      setIsLoading(false);
      loadSessions();
    };

    const tick = (now) => {
      if (streamTokenRef.current !== myStreamToken) {
        streamRafRef.current = null;
        return;
      }

      const dt = lastFrameTime ? Math.min(now - lastFrameTime, 50) : 16.67;
      lastFrameTime = now;

      const backlog = rawContent.length - displayedLen;
      if (backlog > 0) {
        const drainWindowMs = streamDone ? 85 : 180;
        const minCharsPerMs = streamDone ? 0.18 : 0.08;
        const charsPerMs = Math.max(minCharsPerMs, backlog / drainWindowMs);

        carry += charsPerMs * dt;
        const step = Math.floor(carry);
        if (step > 0) {
          carry -= step;
          let nextLen = Math.min(rawContent.length, displayedLen + step);
          // Avoid splitting UTF-16 surrogate pairs (e.g. emoji)
          if (
            nextLen < rawContent.length &&
            rawContent.charCodeAt(nextLen - 1) >= 0xd800 &&
            rawContent.charCodeAt(nextLen - 1) <= 0xdbff
          ) {
            nextLen += 1;
          }
          displayedLen = nextLen;
          commitDisplayed(rawContent.slice(0, displayedLen), true);
        }
      }

      if (displayedLen < rawContent.length) {
        streamRafRef.current = requestAnimationFrame(tick);
      } else if (streamDone) {
        finishStream();
      } else {
        streamRafRef.current = null;
        lastFrameTime = 0;
      }
    };

    const ensureLoop = () => {
      if (streamTokenRef.current !== myStreamToken) return;
      if (streamRafRef.current === null) {
        lastFrameTime = 0;
        streamRafRef.current = requestAnimationFrame(tick);
      }
    };

    await sendMessage(sessionId, message, null, {
      onMetadata: (data) => {
        if (streamTokenRef.current !== myStreamToken) return;
        setStudies(data.studies?.length ? data.studies : []);
        if (data.trace_id) {
          latestTrace = { ...(latestTrace || {}), ...data };
        }
      },
      onChunk: (chunk) => {
        if (streamTokenRef.current !== myStreamToken || !chunk) return;
        rawContent += chunk;
        ensureLoop();
      },
      onDone: (doneData) => {
        if (streamTokenRef.current !== myStreamToken) return;
        if (doneData && doneData.trace_id) {
          latestTrace = { ...(latestTrace || {}), ...doneData };
        }
        streamDone = true;
        if (document.hidden || displayedLen >= rawContent.length) {
          finishStream();
        } else {
          ensureLoop();
        }
      },
      onError: (err) => {
        if (streamTokenRef.current !== myStreamToken) return;
        console.error("Send message failed:", err);
        if (streamRafRef.current !== null) {
          cancelAnimationFrame(streamRafRef.current);
          streamRafRef.current = null;
        }
        commitDisplayed(`Lỗi: ${err.message}`, false);
        setIsLoading(false);
      },
    });
  }, [activeSession, cancelActiveStream]);

  const handleUploadPDF = async (file) => {
    let sessionId = activeSession;
    if (!sessionId) {
      try {
        const session = await createSession();
        sessionId = session.id;
        setActiveSession(sessionId);
        setSessions((prev) => [session, ...prev]);
      } catch (err) {
        console.error("Failed to create session:", err);
        return;
      }
    }

    setIsLoading(true);
    try {
      const result = await uploadPDF(sessionId, file);
      const isDicom = file.name.toLowerCase().endsWith(".dcm");
      const fileType = isDicom ? "DICOM" : file.name.toLowerCase().endsWith(".txt") ? "TXT" : "PDF";
      const chunkInfo = result.total_chunks ? ` (${result.total_chunks} chunks)` : "";

      setMessages((prev) => [
        ...prev,
        {
          id: `system-${Date.now()}`,
          content: `Đã ingest ${fileType}: ${file.name}${chunkInfo}. ${result.message}`,
          isUser: false,
          isSystem: true,
          timestamp: new Date().toISOString(),
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `error-${Date.now()}`,
          content: `Lỗi upload: ${err.message}`,
          isUser: false,
          isSystem: true,
          timestamp: new Date().toISOString(),
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="chat-page">
      {showMobileSessions && (
        <div
          className="chat-sidebar-backdrop"
          onClick={() => setShowMobileSessions(false)}
          aria-hidden="true"
        />
      )}
      <div className={`chat-sidebar${showMobileSessions ? " chat-sidebar--open" : ""}`}>
        <SessionList
          sessions={sessions}
          activeSession={activeSession}
          onSelect={(sid) => { loadSession(sid); setShowMobileSessions(false); }}
          onDelete={handleDeleteSession}
          onNew={() => { handleNewSession(); setShowMobileSessions(false); }}
        />
      </div>

      <div className="chat-main">
        <div className="chat-header">
          <div className="chat-header__left">
            <button
              type="button"
              className="chat-mobile-btn"
              onClick={() => setShowMobileSessions((v) => !v)}
              aria-label="Lịch sử hội thoại"
            >
              <AppIcon name="menu" size={16} />
              <span>Lịch sử</span>
            </button>
            <h2>PACS++ AI</h2>
            {activeSession && (
              <span className="chat-header__sid">#{String(activeSession).slice(0, 8)}</span>
            )}
          </div>
          <button
            type="button"
            className="chat-mobile-btn chat-mobile-btn--primary"
            onClick={handleNewSession}
          >
            <AppIcon name="plus" size={15} />
            <span>Mới</span>
          </button>
        </div>

        <div
          className="chat-messages"
          ref={messagesContainerRef}
          onScroll={handleMessagesScroll}
        >
          {messages.length === 0 && (
            <div className="chat-welcome">
              <h3>PACS++ AI Assistant</h3>
              <p>Hỗ trợ truy vấn bệnh nhân, thống kê và tìm kiếm y khoa</p>
              <ul>
                <li>Tìm thông tin bệnh nhân</li>
                <li>Thống kê số lượng ca chụp</li>
                <li>Tìm kiếm báo cáo theo nội dung</li>
                <li>Phân tích file PDF / DICOM</li>
              </ul>
              <div className="quick-actions">
                {QUICK_ACTIONS.map((action, idx) => (
                  <button
                    key={idx}
                    className="quick-action-btn"
                    onClick={() => handleSendMessage(action.query)}
                  >
                    {action.label}
                  </button>
                ))}
              </div>
              <p className="hint">Nhập câu hỏi hoặc upload file để bắt đầu</p>
            </div>
          )}

          {messages.map((msg) => (
            <ChatMessage
              key={msg.id}
              message={msg}
              isUser={msg.isUser}
              isSystem={msg.isSystem}
            />
          ))}

          <div ref={messagesEndRef} />
        </div>

        <ChatWorklist studies={studies} navigate={navigate} />

        <ChatInput
          onSend={handleSendMessage}
          onUploadPDF={handleUploadPDF}
          isLoading={isLoading}
        />
      </div>
    </div>
  );
}
