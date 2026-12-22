/**
 * api/chat.js — Chat API functions với SSE streaming + auto token refresh
 * 
 * Chat endpoints use CHATBOT_URL (port 8001) for AI features
 * Other endpoints use API_BASE (port 8000) for auth/data
 */

import { refreshTokenApi } from "./auth";

const API_BASE = import.meta.env.VITE_API_URL ?? "";
const CHATBOT_URL = import.meta.env.VITE_CHATBOT_URL ?? "/rag";

/**
 * Lấy token, tự refresh nếu hết hạn
 */
async function getValidToken() {
  let token = localStorage.getItem("pacs_token");
  if (!token) throw new Error("Chưa đăng nhập. Hãy đăng nhập lại.");

  try {
    const payload = JSON.parse(atob(token.split(".")[1]));
    if (payload.exp * 1000 < Date.now() + 60_000) {
      const result = await refreshTokenApi();
      token = result.token || result.access_token;
      if (token) localStorage.setItem("pacs_token", token);
    }
  } catch {
    // ignore parse errors, use existing token
  }

  return token;
}

/**
 * Tạo chat session mới
 */
export async function createSession(title = null) {
  const token = await getValidToken();
  const res = await fetch(`${CHATBOT_URL}/api/chat/sessions`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ title }),
  });

  if (!res.ok) {
    throw new Error(`Tạo session thất bại: ${res.status}`);
  }

  return res.json();
}

/**
 * Liệt kê chat sessions
 */
export async function listSessions() {
  const token = await getValidToken();
  const res = await fetch(`${CHATBOT_URL}/api/chat/sessions`, {
    headers: { Authorization: `Bearer ${token}` },
  });

  if (!res.ok) {
    throw new Error(`Lấy sessions thất bại: ${res.status}`);
  }

  return res.json();
}

/**
 * Lấy session chi tiết với turns
 */
export async function getSession(sessionId) {
  const token = await getValidToken();
  const res = await fetch(`${CHATBOT_URL}/api/chat/sessions/${sessionId}`, {
    headers: { Authorization: `Bearer ${token}` },
  });

  if (!res.ok) {
    throw new Error(`Lấy session thất bại: ${res.status}`);
  }

  return res.json();
}

/**
 * Xóa session
 */
export async function deleteSession(sessionId) {
  const token = await getValidToken();
  const res = await fetch(`${CHATBOT_URL}/api/chat/sessions/${sessionId}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${token}` },
  });

  if (!res.ok) {
    throw new Error(`Xóa session thất bại: ${res.status}`);
  }

  return res.json();
}

/**
 * Upload PDF to session
 */
export async function uploadPDF(sessionId, file) {
  const token = await getValidToken();
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${CHATBOT_URL}/api/chat/sessions/${sessionId}/upload`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: formData,
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Upload thất bại" }));
    throw new Error(error.detail || `Upload thất bại: ${res.status}`);
  }

  return res.json();
}

/**
 * Gửi message và nhận SSE stream response
 */
export async function sendMessage(
  sessionId,
  message,
  pdfText = null,
  { onChunk, onMetadata, onDone, onError }
) {
  let doneSignalled = false;
  try {
    const token = await getValidToken();

    const res = await fetch(
      `${CHATBOT_URL}/api/chat/sessions/${sessionId}/messages`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          message,
          pdf_text: pdfText,
        }),
      }
    );

    if (!res.ok) {
      throw new Error(`Gửi tin nhắn thất bại: ${res.status}`);
    }

    // Đọc SSE stream
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();

      if (done) {
        break;
      }

      buffer += decoder.decode(value, { stream: true });

      // Parse SSE events
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        if (line.startsWith("data: ")) {
          try {
            const data = JSON.parse(line.slice(6));

            if (data.type === "metadata" && onMetadata) {
              onMetadata(data);
            } else if (data.type === "chunk" && onChunk) {
              onChunk(data.content);
            } else if (data.type === "error" && onError && !doneSignalled) {
              doneSignalled = true;
              onError(new Error(data.message || "Lỗi xử lý từ server"));
            } else if (data.type === "done" && onDone && !doneSignalled) {
              doneSignalled = true;
              onDone(data);
            }
          } catch (e) {
            console.warn("Failed to parse SSE data:", line, e);
          }
        }
      }
    }

    // Fallback: if server closed stream without sending 'done' event
    if (onDone && !doneSignalled) {
      onDone();
    }
  } catch (error) {
    if (onError) {
      onError(error);
    } else {
      throw error;
    }
  }
}
