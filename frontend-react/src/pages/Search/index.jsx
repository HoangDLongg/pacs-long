/* ================================================
   src/pages/Search/index.jsx
   Unified Smart Search — 1 ô search duy nhất
   Backend tự route: NL2SQL / RAG / Keyword
   Tách rõ: Keyword results (tên BN) vs RAG results
   ================================================ */

import { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { searchKeyword, askQuestion } from '@/api/search'
import AppIcon from '@/components/ui/AppIcon'
import './search.css'

const INTENT_LABELS = {
  PATIENT_LOOKUP: { icon: 'studies', label: 'Tìm bệnh nhân', color: 'hsl(140, 60%, 55%)' },
  STRUCTURED: { icon: 'keyword', label: 'Truy vấn SQL', color: 'var(--color-primary)' },
  SEMANTIC: { icon: 'rag', label: 'RAG', color: 'hsl(280, 70%, 60%)' },
  HYBRID: { icon: 'rag', label: 'Hybrid (SQL + RAG)', color: 'hsl(45, 90%, 55%)' },
}

export default function SearchPage() {
  const navigate = useNavigate()
  const [query, setQuery] = useState('')
  const [kwResults, setKwResults] = useState([])   // keyword results (exact match)
  const [ragResults, setRagResults] = useState([])  // RAG/semantic results
  const [loading, setLoading] = useState(false)
  const [loadingAsk, setLoadingAsk] = useState(false)
  const [loadingSummary, setLoadingSummary] = useState(false)
  const [error, setError] = useState(null)
  const [searched, setSearched] = useState(false)
  const [compareIds, setCompareIds] = useState([])
  const [askResult, setAskResult] = useState(null)
  const [askError, setAskError] = useState(null)
  const [detectedMethod, setDetectedMethod] = useState(null)

  // Unified search — gọi ask (auto-route) + keyword (tên bệnh nhân) song song
  const handleSearch = useCallback(async (e) => {
    e?.preventDefault()
    if (!query.trim()) return

    setLoading(true)
    setLoadingAsk(true)
    setError(null)
    setSearched(true)
    setCompareIds([])
    setAskResult(null)
    setAskError(null)
    setDetectedMethod(null)
    setKwResults([])
    setRagResults([])

    // Keyword — thường nhanh, hiện kết quả ngay
    searchKeyword(query)
      .then((kw) => {
        setKwResults(kw?.results || [])
        setLoading(false)
      })
      .catch((err) => {
        setError(err.message)
        setLoading(false)
      })

    // Ask nhanh — hybrid only, không Ollama (~2–10s sau khi model đã warm)
    askQuestion(query, { summarize: false, timeoutMs: 60000 })
      .then((ask) => {
        setAskResult(ask)
        setDetectedMethod(ask.intent)
        // Hiển thị đủ top_k báo cáo hybrid (tối đa 10) — không lọc trùng keyword
        setRagResults(ask?.rag_results || [])
      })
      .catch((err) => {
        setAskError(err.message || 'Không thể tìm kiếm semantic (Ask API).')
      })
      .finally(() => setLoadingAsk(false))
  }, [query])

  const handleAiSummary = useCallback(async () => {
    if (!query.trim() || loadingSummary) return
    setLoadingSummary(true)
    setAskError(null)
    try {
      const ask = await askQuestion(query, { summarize: true })
      setAskResult(ask)
      setDetectedMethod(ask.intent)
    } catch (err) {
      setAskError(err.message || 'Tóm tắt AI thất bại.')
    } finally {
      setLoadingSummary(false)
    }
  }, [query, loadingSummary])

  // Toggle compare selection (max 2)
  function toggleCompare(studyId) {
    setCompareIds(prev => {
      if (prev.includes(studyId)) return prev.filter(id => id !== studyId)
      if (prev.length >= 2) return [prev[1], studyId]
      return [...prev, studyId]
    })
  }

  // Navigate to compare page
  function goCompare() {
    if (compareIds.length === 2) {
      navigate(`/compare/${compareIds[0]}/${compareIds[1]}`)
    }
  }

  // Format date
  function formatDate(dateStr) {
    if (!dateStr) return '—'
    try {
      return new Date(dateStr).toLocaleDateString('vi-VN')
    } catch {
      return dateStr
    }
  }

  function formatPct(value) {
    if (value == null || Number.isNaN(value)) return '—'
    return `${Math.round(value * 1000) / 10}%`
  }

  function getScoreColor(score) {
    if (score >= 0.85) return 'var(--color-success)'
    if (score >= 0.70) return 'var(--color-warning)'
    return 'var(--color-danger)'
  }

  const intentInfo = INTENT_LABELS[detectedMethod]
  const hasAskTable = (askResult?.data?.length ?? 0) > 0
  const hasAskAnswer = Boolean(askResult?.answer?.trim())
  const showAskPanel = askResult && (hasAskTable || hasAskAnswer)

  function askPanelTitle() {
    if (!askResult) return 'RAG'
    if (askResult.refused) return 'RAG — từ chối'
    if (askResult.intent === 'STRUCTURED') return 'Kết quả thống kê'
    if (askResult.intent === 'PATIENT_LOOKUP') return 'Tìm bệnh nhân'
    if (askResult.rag_pipeline === 'retrieve_augment_generate') {
      return 'RAG — Retrieve + Generate (Ollama)'
    }
    if (askResult.fast_search) return 'RAG — Retrieve (hybrid search)'
    return 'RAG — tóm tắt báo cáo'
  }

  // Render a result card
  function renderCard(r, idx, globalIdx) {
    return (
      <div
        key={r.report_id || idx}
        className={`search-card ${compareIds.includes(r.study_id) ? 'search-card--selected' : ''}`}
      >
        {/* Rank badge */}
        <div className="search-card__rank">#{globalIdx + 1}</div>

        {/* Main content */}
        <div className="search-card__body">
          <div className="search-card__top">
            <h3 className="search-card__patient">{r.patient_name || 'N/A'}</h3>
            <span className="search-card__modality">{r.modality}</span>
            {r.method && (
              <span className={`search-card__method search-card__method--${r.method}`}>
                {r.method === 'keyword' ? 'KW' : r.method === 'dense' ? 'AI' : 'HB'} {r.method}
              </span>
            )}
            <span className="search-card__date">{formatDate(r.study_date)}</span>
          </div>

          {/* Score bar */}
          {r.score !== undefined && r.method !== 'keyword' && (
            <div className="search-card__score-section">
              <div className="search-card__score-bar">
                <div
                  className="search-card__score-fill"
                  style={{
                    width: `${Math.round(r.score * 100)}%`,
                    backgroundColor: getScoreColor(r.score),
                  }}
                />
              </div>
              <span className="search-card__score-text">
                {Math.round(r.score * 100)}%
              </span>
              {r.dense_score !== undefined && (
                <span className="search-card__score-detail">
                  (cosine: {formatPct(r.dense_score)}
                  · BM25: {formatPct(r.sparse_score || 0)})
                </span>
              )}
            </div>
          )}

          {/* Findings + Conclusion */}
          <div className="search-card__content">
            {r.findings && (
              <p className="search-card__findings">
                <strong>Mô tả:</strong> {r.findings.slice(0, 200)}{r.findings.length > 200 ? '...' : ''}
              </p>
            )}
            {r.conclusion && (
              <p className="search-card__conclusion">
                <strong>Kết luận:</strong> {r.conclusion.slice(0, 150)}{r.conclusion.length > 150 ? '...' : ''}
              </p>
            )}
          </div>
        </div>

        {/* Actions */}
        <div className="search-card__actions">
          <button
            className="btn btn--outline btn--sm btn--icon"
            onClick={() => navigate(`/viewer/${r.study_id}`)}
            title="Xem DICOM"
          >
            <AppIcon name="view" size={14} />
            Xem
          </button>
          <button
            className="btn btn--outline btn--sm btn--icon"
            onClick={() => navigate(`/report/${r.study_id}`)}
            title="Xem báo cáo"
          >
            <AppIcon name="report" size={14} />
            Báo cáo
          </button>
          <button
            className={`btn btn--sm btn--icon ${compareIds.includes(r.study_id) ? 'btn--primary' : 'btn--ghost'}`}
            onClick={() => toggleCompare(r.study_id)}
            title="Chọn để so sánh"
          >
            <AppIcon name="compare" size={14} />
            {compareIds.includes(r.study_id) ? 'Đã chọn' : 'So sánh'}
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="search-page">
      {/* Header */}
      <div className="page-header">
        <h2 className="page-header__title">Tìm kiếm thông minh</h2>
        <p className="page-header__subtitle">
          Tên bệnh nhân, mô tả bệnh lý (viêm phổi, u gan…) — hybrid search + tóm tắt AI
        </p>
      </div>

      {/* Search Form */}
      <form className="search-form" onSubmit={handleSearch}>
        <div className="search-input-group">
          <div className="search-input-wrapper">
            <span className="search-input-icon">
              <AppIcon name="search" size={20} />
            </span>
            <input
              id="search-query-input"
              type="text"
              className="search-input search-input--unified"
              placeholder='VD: "viêm phổi", "u gan", "Nguyễn Văn A", "sỏi thận"'
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              autoFocus
            />
          </div>
          <button
            type="submit"
            className="btn btn--primary search-btn"
            disabled={loading || !query.trim()}
          >
            {loading ? (
              <>
                <AppIcon name="loading" size={16} className="app-icon--spin" />
                Đang xử lý...
              </>
            ) : (
              <>
                <AppIcon name="search" size={16} />
                Tìm kiếm
              </>
            )}
          </button>
        </div>

        {/* Hint chips */}
        <div className="search-hints">
          <span className="search-hint" onClick={() => setQuery('viêm phổi')}>Viêm phổi</span>
          <span className="search-hint" onClick={() => setQuery('u gan')}>U gan</span>
          <span className="search-hint" onClick={() => setQuery('sỏi thận')}>Sỏi thận</span>
          <span className="search-hint" onClick={() => setQuery('tổn thương phổi dạng nốt')}>Nốt phổi</span>
          <span className="search-hint" onClick={() => setQuery('vôi hóa động mạch chủ')}>Vôi hóa ĐMC</span>
        </div>
      </form>

      {/* Compare bar */}
      {compareIds.length > 0 && (
        <div className="search-compare-bar">
          <span>Đã chọn {compareIds.length}/2 để so sánh</span>
          <button
            className="btn btn--primary btn--icon"
            onClick={goCompare}
            disabled={compareIds.length !== 2}
          >
            <AppIcon name="compare" size={16} />
            So sánh side-by-side
          </button>
          <button
            className="btn btn--ghost"
            onClick={() => setCompareIds([])}
          >
            Bỏ chọn
          </button>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="alert alert--error alert--icon">
          <AppIcon name="alert" size={18} />
          {error}
        </div>
      )}
      {askError && (
        <div className="alert alert--warning alert--icon">
          <AppIcon name="alert" size={18} />
          {askError} (vẫn có thể xem kết quả khớp từ khóa bên dưới)
        </div>
      )}

      {/* AI answer — semantic / refusal / patient lookup */}
      {showAskPanel && (
        <div className="ask-panel">
          <div className="ask-panel__header">
            <span className="ask-panel__intent">{askPanelTitle()}</span>
            {intentInfo && (
              <span className="ask-panel__source" style={{ color: intentInfo.color }}>
                {intentInfo.label}
                {askResult.confidence != null && ` · ${Math.round(askResult.confidence * 100)}%`}
              </span>
            )}
            {askResult.fast_search && (
              <button
                type="button"
                className="btn btn--outline btn--sm"
                disabled={loadingSummary}
                onClick={handleAiSummary}
              >
                {loadingSummary ? (
                  <>
                    <AppIcon name="loading" size={14} className="app-icon--spin" />
                    Đang tóm tắt...
                  </>
                ) : (
                  <>
                    <AppIcon name="rag" size={14} />
                    Tóm tắt 
                  </>
                )}
              </button>
            )}
          </div>

          {hasAskAnswer && (
            <div className="ask-panel__answer">{askResult.answer}</div>
          )}

          {askResult.warning && (
            <p className="ask-panel__warning">{askResult.warning}</p>
          )}

          {askResult.citations?.length > 0 && (
            <ul className="ask-panel__citations">
              {askResult.citations.map((c, i) => (
                <li key={i}>
                  #{c.report_id || c.id} — {c.snippet || c.text || 'Báo cáo liên quan'}
                </li>
              ))}
            </ul>
          )}

          {hasAskTable && (
            <div className="ask-panel__table-wrap">
              <table className="ask-panel__table">
                <thead>
                  <tr>
                    {Object.keys(askResult.data[0]).map(key => (
                      <th key={key}>{key}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {askResult.data.map((row, i) => (
                    <tr key={i}>
                      {Object.values(row).map((val, j) => (
                        <td key={j}>{val != null ? String(val) : '—'}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {(loading || loadingAsk) && (
        <div className="search-loading">
          <div className="search-loading__spinner" />
          <span>
            {loading
              ? 'Đang tìm khớp từ khóa...'
              : 'Đang tìm kiếm hybrid (embedding + BM25)...'}
          </span>
        </div>
      )}

      {loadingSummary && (
        <div className="search-loading">
          <div className="search-loading__spinner" />
          <span>Đang tóm tắt AI (~15–60s)...</span>
        </div>
      )}

      {/* ===== KEYWORD RESULTS SECTION (exact match — tên, mã BN, nội dung) ===== */}
      {searched && !loading && (
        <>
          {kwResults.length > 0 ? (
            <div className="search-section">
              <div className="search-section__header search-section__header--keyword">
                <span className="search-section__icon">
                  <AppIcon name="keyword" size={20} />
                </span>
                <span className="search-section__title">
                  Khớp chính xác — {kwResults.length} kết quả
                </span>
                <span className="search-section__desc">Tên bệnh nhân, mã BN, nội dung báo cáo</span>
              </div>
              <div className="search-results">
                {kwResults.map((r, idx) => renderCard(r, idx, idx))}
              </div>
            </div>
          ) : (
            <div className="search-no-exact">
              <span>Không tìm thấy kết quả khớp chính xác với "<strong>{query}</strong>"</span>
            </div>
          )}

          {/* ===== RAG RESULTS — báo cáo liên quan (hybrid, tối đa 10) ===== */}
          {ragResults.length > 0 && (
            <div className="search-section">
              <div className="search-section__header search-section__header--rag">
                <span className="search-section__icon">
                  <AppIcon name="rag" size={20} />
                </span>
                <span className="search-section__title">
                  Báo cáo liên quan — {ragResults.length} kết quả
                </span>
                <span className="search-section__desc">
                  RAG — bước Retrieve (dense + BM25)
                </span>
                {intentInfo && (
                  <span className="search-detected-badge" style={{ borderColor: intentInfo.color, color: intentInfo.color }}>
                    <AppIcon name={intentInfo.icon} size={14} />
                    {intentInfo.label}
                    {askResult?.confidence != null && ` (${Math.round(askResult.confidence * 100)}%)`}

                  </span>
                )}
              </div>
              <div className="search-results">
                {ragResults.map((r, idx) => renderCard(r, idx, kwResults.length + idx))}
              </div>
            </div>
          )}

          {/* No results at all */}
          {kwResults.length === 0 && ragResults.length === 0 && !showAskPanel && (
            <div className="search-empty">
              <div className="search-empty__icon">
                <AppIcon name="search" size={48} />
              </div>
              <p>Không tìm thấy kết quả nào cho "<strong>{query}</strong>"</p>
              <p className="search-empty__hint">Thử tìm kiếm bằng từ khóa khác hoặc mô tả triệu chứng</p>
            </div>
          )}
        </>
      )}
    </div>
  )
}
