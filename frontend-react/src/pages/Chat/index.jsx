/**
 * pages/Chat/index.jsx — Chat page rebuild với markdown rendering + quick actions
 */

import { useState, useEffect, useRef } from "react";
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

// ── Helpers ────────────────────────────────────────────────────────────────
function formatDate(dateStr) {
  if (!dateStr) return "—";
  try {
    return new Date(dateStr).toLocaleDateString("vi-VN");
  } catch {
    return dateStr;
  }
}

function formatTime(dateStr) {
  if (!dateStr) return "";
  try {
    return new Date(dateStr).toLocaleTimeString("vi-VN", {
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}

// Simple markdown → HTML (bold, italic, code, lists)
function renderMarkdown(text) {
  if (!text) return "";
  let html = text
    // Bold: **text** hoặc __text__
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/__(.*?)__/g, "<strong>$1</strong>")
    // Italic: *text* hoặc _text_
    .replace(/\*(.*?)\*/g, "<em>$1</em>")
    .replace(/_(.*?)_/g, "<em>$1</em>")
    // Inline code: `code`
    .replace(/`(.*?)`/g, "<code>$1</code>")
    // Line breaks
    .replace(/\n/g, "<br/>");

  return html;
}

// ── ChatMessage Component ──────────────────────────────────────────────────
function ChatMessage({ message, isUser, isSystem }) {
  const avatarLabel = isUser ? "U" : "AI";
  const msgClass = isUser ? "user" : isSystem ? "system" : "assistant";

  return (
    <div className={`chat-message ${msgClass}`}>
      {!isSystem && <div className="chat-avatar">{avatarLabel}</div>}
      <div className="chat-bubble">
        {message.isLoading ? (
          <div className="chat-loading">
            <div className="dot"></div>
            <div className="dot"></div>
            <div className="dot"></div>
          </div>
        ) : (
          <div
            className="chat-text"
            dangerouslySetInnerHTML={{ __html: renderMarkdown(message.content) }}
          />
        )}
        {message.intent && (
          <div className="chat-intent">
            <span className="intent-badge">{message.intent}</span>
          </div>
        )}
      </div>
    </div>
  );
}

// ── ChatWorklist — dùng data-table giống Worklist page ─────────────────────
function ChatWorklist({ studies, navigate }) {
  if (!studies || studies.length === 0) return null;

  return (
    <div className="chat-worklist">
      <h4>Ca chụp liên quan ({studies.length})</h4>
      <table className="data-table">
        <thead>
          <tr>
            <th>#</th>
            <th>Tên bệnh nhân</th>
            <th>Ngày chụp</th>
            <th>Modality</th>
            <th>Trạng thái</th>
            <th>Hành động</th>
          </tr>
        </thead>
        <tbody>
          {studies.map((study, idx) => (
            <tr key={study.id || study.study_id || idx}>
              <td>{idx + 1}</td>
              <td>{study.patient_name || "—"}</td>
              <td>{formatDate(study.study_date)}</td>
              <td>{study.modality || "—"}</td>
              <td>
                <StatusBadge status={study.status} />
              </td>
              <td>
                <div className="data-table__actions">
                  <button
                    className="data-table__btn data-table__btn--primary"
                    onClick={() =>
                      navigate(`/viewer/${study.id || study.study_id}`)
                    }
                  >
                    <AppIcon name="view" size={14} />
                    Xem
                  </button>
                  <button
                    className="data-table__btn"
                    onClick={() =>
                      navigate(`/report/${study.id || study.study_id}`)
                    }
                  >
                    <AppIcon name="report" size={14} />
                    Báo cáo
                  </button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ── Quick Actions ──────────────────────────────────────────────────────────
const QUICK_ACTIONS = [
  { label: "Tìm bệnh nhân", query: "Tìm bệnh nhân Nguyễn Văn A" },
  { label: "Thống kê tháng này", query: "Tháng này có bao nhiêu ca chụp?" },
  { label: "Xem ca chụp gần đây", query: "Cho tôi xem 10 ca chụp gần đây" },
  { label: "Ca CT não", query: "Tìm ca CT não trong tháng 5" },
];

function QuickActions({ onSelect }) {
  return (
    <div className="quick-actions">
      {QUICK_ACTIONS.map((action, idx) => (
        <button
          key={idx}
          className="quick-action-btn"
          onClick={() => onSelect(action.query)}
        >
          {action.label}
        </button>
      ))}
    </div>
  );
}

// ── ChatInput Component ────────────────────────────────────────────────────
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
      if (
        name.endsWith(".pdf") ||
        name.endsWith(".dcm") ||
        name.endsWith(".txt")
      ) {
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
          title="Upload PDF/DICOM/TXT"
        >
          <AppIcon name="upload" size={18} />
        </button>
        <input
          type="file"
          ref={fileInputRef}
          onChange={handleFileChange}
          accept=".pdf,.dcm,.txt"
          style={{ display: "none" }}
        />
        <input
          type="text"
          className="chat-input"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Nhập câu hỏi về bệnh nhân, thống kê, hoặc tìm kiếm..."
          disabled={isLoading}
        />
        <button
          type="submit"
          className="btn-send"
          disabled={!message.trim() || isLoading}
        >
          <AppIcon name="send" size={18} />
        </button>
      </div>
    </form>
  );
}

// ── SessionList Component ──────────────────────────────────────────────────
function SessionList({ sessions, activeSession, onSelect, onDelete, onNew }) {
  return (
    <div className="session-list">
      <div className="session-header">
        <h3>Hội thoại</h3>
        <button className="btn-new-chat" onClick={onNew}>
          + Mới
        </button>
      </div>
      <div className="session-items">
        {sessions.map((session) => (
          <div
            key={session.id}
            className={`session-item ${
              activeSession === session.id ? "active" : ""
            }`}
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
                <AppIcon name="delete" size={14} />
              </button>
            </div>
          </div>
        ))}
        {sessions.length === 0 && (
          <div className="session-empty">Chưa có hội thoại nào</div>
        )}
      </div>
    </div>
  );
}

// ── Main Chat Page ─────────────────────────────────────────────────────────
export default function ChatPage() {
  const navigate = useNavigate();
  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [studies, setStudies] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

  // Load sessions
  useEffect(() => {
    loadSessions();
  }, []);

  // Auto scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const loadSessions = async () => {
    try {
      const data = await listSessions();
      setSessions(data);
    } catch (err) {
      console.error("Failed to load sessions:", err);
    }
  };

  const loadSession = async (sessionId) => {
    try {
      const data = await getSession(sessionId);
      setActiveSession(sessionId);

      // Convert turns to messages format
      const msgs = [];
      for (const turn of data.turns) {
        msgs.push({
          id: `user-${turn.id}`,
          content: turn.question,
          isUser: true,
          intent: turn.intent,
          timestamp: turn.created_at,
        });
        msgs.push({
          id: `assistant-${turn.id}`,
          content: turn.answer,
          isUser: false,
          intent: turn.intent,
          timestamp: turn.created_at,
        });
      }
      setMessages(msgs);
      setStudies([]);
    } catch (err) {
      console.error("Failed to load session:", err);
    }
  };

  const handleNewSession = async () => {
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
        setActiveSession(null);
        setMessages([]);
        setStudies([]);
      }
    } catch (err) {
      console.error("Failed to delete session:", err);
    }
  };

  const handleSendMessage = async (message) => {
    // Tạo session nếu chưa có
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
            content: `Lỗi tạo session: ${err.message}. Hãy đăng nhập lại.`,
            isUser: false,
            isSystem: true,
          },
        ]);
        return;
      }
    }

    // Thêm user message
    const userMsg = {
      id: `user-${Date.now()}`,
      content: message,
      isUser: true,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);

    // Thêm placeholder cho assistant
    const assistantMsg = {
      id: `assistant-${Date.now()}`,
      content: "",
      isUser: false,
      isLoading: true,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, assistantMsg]);
    setIsLoading(true);

    // Gửi message qua SSE
    let fullContent = "";

    await sendMessage(sessionId, message, null, {
      onMetadata: (data) => {
        if (data.studies) {
          setStudies(data.studies);
        }
      },
      onChunk: (chunk) => {
        fullContent += chunk;
        setMessages((prev) => {
          const updated = [...prev];
          const last = updated[updated.length - 1];
          if (last && !last.isUser) {
            last.content = fullContent;
          }
          return updated;
        });
      },
      onDone: () => {
        setMessages((prev) => {
          const updated = [...prev];
          const last = updated[updated.length - 1];
          if (last && !last.isUser) {
            last.isLoading = false;
          }
          return updated;
        });
        setIsLoading(false);
        loadSessions();
      },
      onError: (err) => {
        console.error("Send message failed:", err);
        setMessages((prev) => {
          const updated = [...prev];
          const last = updated[updated.length - 1];
          if (last && !last.isUser) {
            last.content = `Lỗi: ${err.message}`;
            last.isLoading = false;
          }
          return updated;
        });
        setIsLoading(false);
      },
    });
  };

  const handleUploadPDF = async (file) => {
    let sessionId = activeSession;
    if (!sessionId) {
      const session = await createSession();
      sessionId = session.id;
      setActiveSession(sessionId);
      setSessions((prev) => [session, ...prev]);
    }

    setIsLoading(true);
    try {
      const result = await uploadPDF(sessionId, file);

      // Thông báo ingest thành công
      const isDicom = file.name.toLowerCase().endsWith(".dcm");
      const fileType = isDicom
        ? "DICOM"
        : file.name.toLowerCase().endsWith(".txt")
        ? "TXT"
        : "PDF";
      const chunkInfo = result.total_chunks
        ? ` (${result.total_chunks} chunks)`
        : "";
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
          content: `Lỗi upload file: ${err.message}`,
          isUser: false,
          isSystem: true,
          timestamp: new Date().toISOString(),
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleQuickAction = (query) => {
    handleSendMessage(query);
  };

  return (
    <div className="chat-page">
      {/* Sidebar - Session List */}
      <div className="chat-sidebar">
        <SessionList
          sessions={sessions}
          activeSession={activeSession}
          onSelect={loadSession}
          onDelete={handleDeleteSession}
          onNew={handleNewSession}
        />
      </div>

      {/* Main Chat Area */}
      <div className="chat-main">
        {/* Chat Header */}
        <div className="chat-header">
          <h2>PACS++ AI Assistant</h2>
          {activeSession && (
            <span style={{ fontSize: "12px", color: "var(--text-secondary)" }}>
              Session #{activeSession}
            </span>
          )}
        </div>

        {/* Messages */}
        <div className="chat-messages">
          {messages.length === 0 && (
            <div className="chat-welcome">
              <h3>Chào mừng đến PACS++ AI Assistant</h3>
              <p>Tôi có thể giúp bạn:</p>
              <ul>
                <li>Tìm thông tin bệnh nhân</li>
                <li>Thống kê số lượng ca chụp</li>
                <li>Tìm kiếm báo cáo theo nội dung</li>
                <li>Phân tích file PDF / DICOM / TXT</li>
              </ul>
              <QuickActions onSelect={handleQuickAction} />
              <p className="hint">
                Nhập câu hỏi hoặc upload PDF/DICOM/TXT để bắt đầu
              </p>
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

        {/* Worklist */}
        <ChatWorklist studies={studies} navigate={navigate} />

        {/* Input */}
        <ChatInput
          onSend={handleSendMessage}
          onUploadPDF={handleUploadPDF}
          isLoading={isLoading}
        />
      </div>
    </div>
  );
}
