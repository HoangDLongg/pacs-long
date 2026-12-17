/**
 * api/gateway.js — Gateway API functions cho microservices
 * 
 * Gateway (port 8000) orchestrates:
 * - RAG Service (port 8001)
 * - Graph Service (port 8002)
 * - AI Service (port 8003)
 * - LLM Service (port 8004)
 */

import { refreshTokenApi } from "./auth";

const GATEWAY_URL = import.meta.env.VITE_GATEWAY_URL ?? "";
const RAG_SERVICE_URL = import.meta.env.VITE_RAG_SERVICE_URL ?? "/rag";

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
 * Health check - kiểm tra tất cả services
 */
export async function checkHealth() {
  const res = await fetch(`${GATEWAY_URL}/health`);
  if (!res.ok) throw new Error(`Health check failed: ${res.status}`);
  return res.json();
}

/**
 * Chat với Gateway (non-streaming)
 */
export async function chat(query, { sessionId, patientId, studyId } = {}) {
  const token = await getValidToken();
  
  const res = await fetch(`${GATEWAY_URL}/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      query,
      session_id: sessionId,
      patient_id: patientId,
      study_id: studyId,
    }),
  });

  if (!res.ok) {
    throw new Error(`Chat failed: ${res.status}`);
  }

  return res.json();
}

/**
 * Chat streaming với Gateway (SSE)
 */
export async function chatStream(
  query,
  { sessionId, patientId, studyId } = {},
  { onChunk, onMetadata, onDone, onError }
) {
  let doneSignalled = false;
  try {
    const token = await getValidToken();

    const res = await fetch(`${GATEWAY_URL}/chat/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({
        query,
        session_id: sessionId,
        patient_id: patientId,
        study_id: studyId,
      }),
    });

    if (!res.ok) {
      throw new Error(`Chat stream failed: ${res.status}`);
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
            } else if (data.type === "done" && onDone && !doneSignalled) {
              doneSignalled = true;
              onDone();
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

/**
 * Upload single PDF via RAG Service
 */
export async function uploadPDF(file) {
  const token = await getValidToken();
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${RAG_SERVICE_URL}/upload/pdf`, {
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
 * Upload multiple PDFs via RAG Service
 */
export async function uploadPDFBatch(files) {
  const token = await getValidToken();
  const formData = new FormData();
  for (const file of files) {
    formData.append("files", file);
  }

  const res = await fetch(`${RAG_SERVICE_URL}/upload/pdf/batch`, {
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
 * Tìm kiếm RAG (Vector + BM25 + Hybrid)
 */
export async function searchRAG(query, { topK = 5, minScore = 0.3, patientId, studyId } = {}) {
  const token = await getValidToken();
  const res = await fetch(`${RAG_SERVICE_URL}/search/hybrid`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      query,
      top_k: topK,
      min_score: minScore,
      patient_id: patientId,
      study_id: studyId,
    }),
  });

  if (!res.ok) throw new Error(`Search failed: ${res.status}`);
  return res.json();
}

/**
 * Lấy kết quả AI analysis
 */
export async function getAIResults(studyId) {
  const token = await getValidToken();
  
  const res = await fetch(`${GATEWAY_URL}/ai/results/${studyId}`, {
    headers: { Authorization: `Bearer ${token}` },
  });

  if (!res.ok) throw new Error(`Get AI results failed: ${res.status}`);
  return res.json();
}

/**
 * Chạy AI analysis cho study
 */
export async function runAIAnalysis(studyId, patientId) {
  const token = await getValidToken();
  
  const res = await fetch(`${GATEWAY_URL}/ai/analyze`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      study_id: studyId,
      patient_id: patientId,
    }),
  });

  if (!res.ok) throw new Error(`AI analysis failed: ${res.status}`);
  return res.json();
}

/**
 * Extract entities từ text
 */
export async function extractEntities(text) {
  const token = await getValidToken();
  
  const res = await fetch(`${GATEWAY_URL}/graph/entities/extract`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ text }),
  });

  if (!res.ok) throw new Error(`Entity extraction failed: ${res.status}`);
  return res.json();
}

/**
 * Lấy bệnh của bệnh nhân từ graph
 */
export async function getPatientDiseases(patientId) {
  const token = await getValidToken();
  
  const res = await fetch(`${GATEWAY_URL}/graph/patients/${patientId}/diseases`, {
    headers: { Authorization: `Bearer ${token}` },
  });

  if (!res.ok) throw new Error(`Get patient diseases failed: ${res.status}`);
  return res.json();
}

/**
 * RAG Service Health Check
 */
export async function checkRAGHealth() {
  const res = await fetch(`${RAG_SERVICE_URL}/health`);
  if (!res.ok) throw new Error(`RAG health check failed: ${res.status}`);
  return res.json();
}
