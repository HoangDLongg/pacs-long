/* ================================================
   src/api/search.js
   Search API wrappers — UC12, UC13, UC14
   Endpoints: GET /api/search/keyword, POST /api/search
   ================================================ */

const BASE_URL = '/api'
const TOKEN_KEY = 'pacs_token'

function authHeaders() {
  const token = localStorage.getItem(TOKEN_KEY)
  return {
    Authorization: `Bearer ${token}`,
    'Content-Type': 'application/json',
  }
}

/**
 * UC12: Keyword search
 * GET /api/search/keyword?q=...&limit=10
 */
export async function searchKeyword(query, limit = 10) {
  const params = new URLSearchParams({ q: query, limit })
  const response = await fetch(`${BASE_URL}/search/keyword?${params}`, {
    headers: authHeaders(),
  })
  if (!response.ok) throw new Error('Lỗi tìm kiếm từ khóa')
  return response.json()
}

/**
 * UC13 + UC14: Dense / Hybrid search
 * POST /api/search
 */
export async function searchReports(query, method = 'hybrid', topK = 10) {
  const response = await fetch(`${BASE_URL}/search`, {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({
      query,
      method,
      top_k: topK,
      dense_weight: 0.75,
      sparse_weight: 0.25,
    }),
  })
  if (!response.ok) throw new Error('Lỗi tìm kiếm')
  return response.json()
}

/** Timeout Ask (hybrid + Ollama) — tránh treo UI */
const ASK_TIMEOUT_MS = 120000
const ASK_SUMMARIZE_TIMEOUT_MS = 150000

/**
 * UC15: Hỏi đáp / semantic search + tóm tắt
 * POST /api/ask
 */
export async function askQuestion(
  question,
  { timeoutMs = ASK_TIMEOUT_MS, summarize = true } = {},
) {
  const effectiveTimeout = summarize ? ASK_SUMMARIZE_TIMEOUT_MS : timeoutMs
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), effectiveTimeout)

  try {
    const response = await fetch(`${BASE_URL}/ask`, {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({ question, summarize }),
      signal: controller.signal,
    })
    if (!response.ok) throw new Error('Lỗi hỏi đáp')
    return response.json()
  } catch (err) {
    if (err.name === 'AbortError') {
      throw new Error(
        summarize
          ? 'Hết thời gian chờ Ollama (150s). Chạy: ollama serve && ollama run gemma4:e4b'
          : 'Hết thời gian chờ tìm kiếm (120s).',
      )
    }
    throw err
  } finally {
    clearTimeout(timer)
  }
}
