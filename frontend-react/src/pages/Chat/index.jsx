/**
 * pages/Chat/index.jsx — PACS++ AI Chat
 *
 * Minimalist Linear-style. Clean typography, restrained spacing.
 * Dials: VARIANCE=5, MOTION=3, DENSITY=3
 */

import { useState, useEffect, useRef, useCallback } from "react";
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

function renderMarkdown(text) {
  if (!text) return "";
  // Escape HTML to prevent XSS
  const escaped = text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
  return escaped
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/__(.*?)__/g, "<strong>$1</strong>")
    .replace(/\*(.*?)\*/g, "<em>$1</em>")
    .replace(/_(.*?)_/g, "<em>$1</em>")
    .replace(/`(.*?)`/g, "<code>$1</code>")
    .replace(/\n/g, "<br/>");
}

// ── Quick Actions ──────────────────────────────────────────────────

const QUICK_ACTIONS = [
  { label: "Tìm bệnh nhân", query: "Tìm bệnh nhân Nguyễn Văn A" },
  { label: "Thống kê tháng này", query: "Tháng này có bao nhiêu ca chụp?" },
  { label: "Ca chụp gần đây", query: "Cho tôi xem 10 ca chụp gần đây" },
  { label: "CT não tháng 5", query: "Tìm ca CT não trong tháng 5" },
];

// ── Sub-components ─────────────────────────────────────────────────

function ChatMessage({ message, isUser, isSystem }) {
  const avatarLabel = isUser ? "U" : "AI";
  const msgClass = isUser ? "user" : isSystem ? "system" : "assistant";

  return (
    <div className={`chat-message ${msgClass}`}>
      {!isSystem && <div className="chat-avatar">{avatarLabel}</div>}
      <div className="chat-bubble">
        {message.isLoading ? (
          <div className="chat-loading">
            <div className="dot" />
            <div className="dot" />
            <div className="dot" />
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

function ChatWorklist({ studies, navigate }) {
  if (!studies?.length) return null;

  const MAX_DISPLAY = 6;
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


function ChatPdfDocs({ documents }) {
  if (!documents?.length) return null;

  return (
    <div className="chat-pdf-docs">
      <div className="worklist-header">
        <span className="worklist-title">Tài liệu PDF / TXT</span>
        <span className="worklist-count">{documents.length} file</span>
      </div>
      <div className="pdf-docs-list">
        {documents.map((doc, idx) => {
          const excerpt = doc.excerpt || "";
          const short = excerpt.length > 200 ? excerpt.substring(0, 200) + "..." : excerpt;
          const fileType = doc.file_type || (doc.filename?.toLowerCase().endsWith(".txt") ? "TXT" : "PDF");
          return (
            <div key={doc.filename || idx} className="pdf-doc-card">
              <div className="pdf-doc-card__top">
                <span className="pdf-doc-card__filename">{doc.filename || "Tài liệu"}</span>
                <span className="pdf-doc-card__type">{fileType}</span>
                {doc.section && (
                  <span className="pdf-doc-card__section">{doc.section}</span>
                )}
              </div>
              {doc.patient_name && (
                <div className="pdf-doc-card__patient">{doc.patient_name}</div>
              )}
              {short && (
                <div className="pdf-doc-card__excerpt" title={excerpt}>
                  {short}
                </div>
              )}
            </div>
          );
        })}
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
  const [pdfDocuments, setPdfDocuments] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    loadSessions();
  }, []);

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
      // Restore worklist from last assistant turn metadata
      const lastTurn = data.turns?.[data.turns.length - 1];
      const savedStudies = lastTurn?.metadata?.studies;
      if (Array.isArray(savedStudies) && savedStudies.length) {
        setStudies(savedStudies);
      } else {
        setStudies([]);
      }
      const savedPdfs = lastTurn?.metadata?.pdf_documents;
      setPdfDocuments(Array.isArray(savedPdfs) ? savedPdfs : []);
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
      setPdfDocuments([]);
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
        setPdfDocuments([]);
      }
    } catch (err) {
      console.error("Failed to delete session:", err);
    }
  };

  const handleSendMessage = useCallback(async (message) => {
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

    const userMsg = {
      id: `user-${Date.now()}`,
      content: message,
      isUser: true,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);

    const assistantMsgId = `assistant-${Date.now()}`;
    const assistantMsg = {
      id: assistantMsgId,
      content: "",
      isUser: false,
      isLoading: true,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, assistantMsg]);
    setIsLoading(true);
    setStudies([]);
    setPdfDocuments([]);

    let fullContent = "";

    await sendMessage(sessionId, message, null, {
      onMetadata: (data) => {
        if (data.studies?.length) setStudies(data.studies);
        if (data.pdf_documents?.length) setPdfDocuments(data.pdf_documents);
      },
      onChunk: (chunk) => {
        fullContent += chunk;
        setMessages((prev) => {
          const updated = [...prev];
          const lastIdx = updated.length - 1;
          if (lastIdx >= 0 && !updated[lastIdx].isUser) {
            // Clone the message object to trigger React re-render
            updated[lastIdx] = { ...updated[lastIdx], content: fullContent };
          }
          return updated;
        });
      },
      onDone: () => {
        setMessages((prev) => {
          const updated = [...prev];
          const lastIdx = updated.length - 1;
          if (lastIdx >= 0 && !updated[lastIdx].isUser) {
            const finalContent = fullContent || "Không có phản hồi từ hệ thống. Vui lòng thử lại.";
            updated[lastIdx] = { ...updated[lastIdx], content: finalContent, isLoading: false };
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
          const lastIdx = updated.length - 1;
          if (lastIdx >= 0 && !updated[lastIdx].isUser) {
            updated[lastIdx] = {
              ...updated[lastIdx],
              content: `Lỗi: ${err.message}`,
              isLoading: false,
            };
          }
          return updated;
        });
        setIsLoading(false);
      },
    });
  }, [activeSession]);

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
      <div className="chat-sidebar">
        <SessionList
          sessions={sessions}
          activeSession={activeSession}
          onSelect={loadSession}
          onDelete={handleDeleteSession}
          onNew={handleNewSession}
        />
      </div>

      <div className="chat-main">
        <div className="chat-header">
          <h2>PACS++ AI</h2>
          {activeSession && (
            <span>#{activeSession}</span>
          )}
        </div>

        <div className="chat-messages">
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
        <ChatPdfDocs documents={pdfDocuments} />

        <ChatInput
          onSend={handleSendMessage}
          onUploadPDF={handleUploadPDF}
          isLoading={isLoading}
        />
      </div>
    </div>
  );
}
