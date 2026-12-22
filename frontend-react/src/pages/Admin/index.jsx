/* ================================================
   src/pages/Admin/index.jsx
   Admin Panel — Quản lý users + RAG Pipeline Dashboard + PDF Import
   Route: /admin — role=admin only
   ================================================ */

import { useState, useEffect, useCallback } from 'react'

const TOKEN_KEY = 'pacs_token'
const RAG_SERVICE_URL = import.meta.env.VITE_RAG_SERVICE_URL ?? "/rag"

function authHeaders() {
  const token = localStorage.getItem(TOKEN_KEY)
  return { Authorization: `Bearer ${token}` }
}

const ROLE_MAP = {
  admin:       { label: 'Admin',       cls: 'badge badge--danger' },
  doctor:      { label: 'Bác sĩ',     cls: 'badge badge--info' },
  technician:  { label: 'Kỹ thuật',   cls: 'badge badge--warning' },
  patient:     { label: 'Bệnh nhân',  cls: 'badge badge--success' },
}

const HEALTH_STATUS = {
  healthy:  { label: 'Khỏe mạnh', cls: 'badge badge--success' },
  degraded: { label: 'Giảm hiệu suất', cls: 'badge badge--warning' },
  warning:  { label: 'Cảnh báo', cls: 'badge badge--danger' },
}

function PasswordCell({ value }) {
  const [show, setShow] = useState(false)
  return (
    <span className="password-cell">
      <code className="mono-data">{show ? value : '······'}</code>
      <button
        type="button"
        className="password-toggle"
        onClick={() => setShow(s => !s)}
        title={show ? 'Ẩn' : 'Hiện'}
      >
        {show ? 'Hide' : 'Show'}
      </button>
    </span>
  )
}

// ── Pipeline Step Component ────────────────────────────────────────
function PipelineStep({ icon, label, count, total, color }) {
  const pct = total > 0 ? Math.round((count / total) * 100) : 0
  return (
    <div className="pipeline-step">
      <div className="pipeline-step__icon">{icon}</div>
      <div className="pipeline-step__info">
        <div className="pipeline-step__label">{label}</div>
        <div className="pipeline-step__count">{count} / {total}</div>
        <div className="pipeline-step__bar">
          <div
            className="pipeline-step__bar-fill"
            style={{ width: `${pct}%`, background: color }}
          />
        </div>
        <div className="pipeline-step__pct">{pct}%</div>
      </div>
    </div>
  )
}

// ── Intent Chart (simple bar) ──────────────────────────────────────
function IntentChart({ data }) {
  if (!data?.length) return null
  const max = Math.max(...data.map(d => d.count))
  return (
    <div className="intent-chart">
      {data.map((item, idx) => (
        <div key={idx} className="intent-chart__row">
          <span className="intent-chart__label">{item.intent}</span>
          <div className="intent-chart__bar">
            <div
              className="intent-chart__bar-fill"
              style={{ width: `${(item.count / max) * 100}%` }}
            />
          </div>
          <span className="intent-chart__count">{item.count}</span>
        </div>
      ))}
    </div>
  )
}

// ── Database Overview Component ──────────────────────────────────────
function DatabaseOverviewTab() {
  const [overview, setOverview] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [selectedTable, setSelectedTable] = useState(null)
  const [tableData, setTableData] = useState(null)
  const [tableLoading, setTableLoading] = useState(false)
  const [vectorDetail, setVectorDetail] = useState(null)
  const [vectorLoading, setVectorLoading] = useState(false)

  useEffect(() => {
    fetchOverview()
  }, [])

  const fetchOverview = async () => {
    setLoading(true)
    try {
      const res = await fetch('/api/admin/db-overview', { headers: authHeaders() })
      if (!res.ok) throw new Error('Failed to fetch')
      const data = await res.json()
      setOverview(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const fetchTable = async (tableName) => {
    setSelectedTable(tableName)
    setTableLoading(true)
    try {
      const res = await fetch(`/api/admin/table/${tableName}?limit=20`, { headers: authHeaders() })
      if (!res.ok) throw new Error('Failed to fetch')
      const data = await res.json()
      setTableData(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setTableLoading(false)
    }
  }

  const fetchVector = async (tableName, rowId) => {
    setVectorLoading(true)
    setVectorDetail(null)
    try {
      const res = await fetch(`/api/admin/vector/${tableName}/${rowId}`, { headers: authHeaders() })
      if (!res.ok) throw new Error('Failed to fetch vector')
      const data = await res.json()
      setVectorDetail(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setVectorLoading(false)
    }
  }

  if (loading) return <div className="loading">Loading database overview...</div>
  if (error) return <div className="error">Error: {error}</div>
  if (!overview) return null

  const counts = overview.counts || {}

  return (
    <div className="database-overview">
      {/* Summary Cards */}
      <div className="stat-grid" style={{marginBottom: '1.5rem'}}>
        <div className="stat-card">
          <div className="stat-card__value mono-data">{counts.patients || 0}</div>
          <div className="stat-card__label">Bệnh nhân</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__value mono-data">{counts.studies || 0}</div>
          <div className="stat-card__label">Ca chụp</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__value mono-data">{counts.diagnostic_reports || 0}</div>
          <div className="stat-card__label">Báo cáo</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__value mono-data">{counts.reports_with_embedding || 0}</div>
          <div className="stat-card__label">Có Embedding</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__value mono-data">{counts.chatbot_embeddings || 0}</div>
          <div className="stat-card__label">RAG Chunks</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__value mono-data">{counts.ai_analysis || 0}</div>
          <div className="stat-card__label">AI Analyses</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__value mono-data">{counts.chat_sessions || 0}</div>
          <div className="stat-card__label">Chat Sessions</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__value mono-data">{counts.chat_messages || 0}</div>
          <div className="stat-card__label">Chat Messages</div>
        </div>
      </div>

      {/* Table Browser */}
      <div style={{display: 'flex', gap: '1rem', marginBottom: '1.5rem'}}>
        <div style={{minWidth: '200px'}}>
          <h3>Browse Tables</h3>
          <div style={{display: 'flex', flexDirection: 'column', gap: '0.5rem'}}>
            {['patients', 'studies', 'diagnostic_reports', 'chatbot_embeddings', 'ai_analysis', 'chatbot_conversations', 'chatbot_messages'].map(table => (
              <button
                key={table}
                className={`tab-btn ${selectedTable === table ? 'active' : ''}`}
                onClick={() => fetchTable(table)}
                style={{textAlign: 'left', fontSize: '0.85rem'}}
              >
                {table} ({counts[table === 'diagnostic_reports' ? 'diagnostic_reports' : table] || 0})
              </button>
            ))}
          </div>
        </div>

        {/* Table Data */}
        <div style={{flex: 1, overflow: 'auto'}}>
          {tableLoading && <div className="loading">Loading...</div>}
          
          {tableData && !tableLoading && (
            <div>
              <h3>{tableData.table} ({tableData.total} rows)</h3>
              <div style={{overflowX: 'auto'}}>
                <table className="data-table">
                  <thead>
                    <tr>
                      {tableData.columns.map(col => (
                        <th key={col.name}>{col.name}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {tableData.rows.map((row, idx) => (
                      <tr key={idx}>
                        {tableData.columns.map(col => (
                          <td key={col.name} style={{maxWidth: '200px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap'}}>
                            {row[col.name] !== null && row[col.name] !== undefined 
                              ? String(row[col.name]).substring(0, 100)
                              : '-'}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {tableData.total > 20 && (
                <p style={{marginTop: '0.5rem', opacity: 0.7}}>
                  Showing 20 of {tableData.total} rows
                </p>
              )}
            </div>
          )}
        </div>
      </div>

      {/* ── Vector Explorer ── */}
      <div style={{
        marginBottom: '1.5rem',
        padding: '1rem',
        background: 'rgba(0,0,0,0.2)',
        borderRadius: '8px',
        border: '1px solid rgba(255,255,255,0.1)'
      }}>
        <h3 style={{margin: '0 0 1rem 0'}}>Vector Explorer</h3>
        <div style={{display: 'flex', gap: '0.5rem', marginBottom: '1rem', flexWrap: 'wrap'}}>
          <select 
            className="tab-btn"
            value={selectedTable || ''}
            onChange={(e) => {
              setSelectedTable(e.target.value)
              setTableData(null)
              setVectorDetail(null)
            }}
            style={{minWidth: '180px'}}
          >
            <option value="">-- Chọn bảng --</option>
            <option value="chatbot_embeddings">chatbot_embeddings (text chunks, không có vector)</option>
            <option value="diagnostic_reports">diagnostic_reports (vector 1024d)</option>
          </select>
          <button 
            className="tab-btn"
            disabled={!selectedTable}
            onClick={() => {
              if (selectedTable) fetchTable(selectedTable)
            }}
          >
            Load Rows
          </button>
          <button 
            className="tab-btn"
            disabled={!selectedTable || !tableData}
            onClick={() => {
              if (tableData?.rows?.length > 0) {
                const firstId = tableData.rows[0].id
                if (firstId) fetchVector(selectedTable, firstId)
              }
            }}
          >
            View First Vector
          </button>
        </div>

        {/* Vector rows list */}
        {tableData && (
          <div style={{maxHeight: '300px', overflowY: 'auto', marginBottom: '1rem'}}>
            <table className="data-table" style={{fontSize: '0.85rem'}}>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Patient</th>
                  <th>Content Preview</th>
                  <th>Section</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {tableData.rows.map((row, idx) => (
                  <tr key={idx} style={vectorDetail?.row_id === row.id ? {background: 'rgba(100,150,255,0.15)'} : {}}>
                    <td>{row.id}</td>
                    <td>{row.patient_name || row.patient_id || '-'}</td>
                    <td style={{maxWidth: '300px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap'}}>
                      {row.content ? String(row.content).substring(0, 80) : '-'}
                    </td>
                    <td>{(() => {
                      try {
                        const meta = typeof row.metadata === 'string' ? JSON.parse(row.metadata) : row.metadata
                        return meta?.section || '-'
                      } catch { return '-' }
                    })()}</td>
                    <td>
                      <button 
                        className="tab-btn"
                        style={{fontSize: '0.75rem', padding: '2px 8px'}}
                        onClick={() => fetchVector(selectedTable, row.id)}
                      >
                        {selectedTable === 'chatbot_embeddings' ? 'View Chunk' : 'View Vector'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Vector Detail */}
        {vectorLoading && <div className="loading">Loading vector...</div>}
        {vectorDetail && (
          <div style={{
            padding: '1rem',
            background: 'rgba(0,0,0,0.3)',
            borderRadius: '6px',
            border: '1px solid rgba(100,150,255,0.3)'
          }}>
            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem'}}>
              <strong>
                {vectorDetail.has_vector === false ? 'Chunk Detail' : 'Vector Detail'} — Row #{vectorDetail.row_id} ({vectorDetail.table})
              </strong>
              <button className="tab-btn" onClick={() => setVectorDetail(null)} style={{fontSize: '0.8rem', padding: '2px 10px'}}>×</button>
            </div>
            {vectorDetail.has_vector === false ? (
              <>
                <p style={{opacity: 0.85, marginBottom: '0.75rem'}}>{vectorDetail.message}</p>
                <div style={{display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.5rem', marginBottom: '0.75rem'}}>
                  <div className="stat-card">
                    <div className="stat-card__value mono-data">{vectorDetail.content_length || 0}</div>
                    <div className="stat-card__label">Ký tự</div>
                  </div>
                  <div className="stat-card">
                    <div className="stat-card__value mono-data">{vectorDetail.source || '-'}</div>
                    <div className="stat-card__label">Source</div>
                  </div>
                  <div className="stat-card">
                    <div className="stat-card__value mono-data">{vectorDetail.chunk_index ?? '-'}</div>
                    <div className="stat-card__label">Chunk index</div>
                  </div>
                </div>
                <div>
                  <strong>Nội dung:</strong>
                  <pre style={{
                    background: 'rgba(0,0,0,0.4)',
                    padding: '0.5rem',
                    borderRadius: '4px',
                    fontSize: '0.8rem',
                    overflow: 'auto',
                    marginTop: '0.25rem',
                    whiteSpace: 'pre-wrap'
                  }}>
                    {vectorDetail.content_preview}
                  </pre>
                </div>
              </>
            ) : (
              <>
            <div style={{display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.5rem', marginBottom: '0.75rem'}}>
              <div className="stat-card">
                <div className="stat-card__value mono-data">{vectorDetail.dimensions}</div>
                <div className="stat-card__label">Dimensions</div>
              </div>
              <div className="stat-card">
                <div className="stat-card__value mono-data">{vectorDetail.column}</div>
                <div className="stat-card__label">Column</div>
              </div>
              <div className="stat-card">
                <div className="stat-card__value mono-data">{vectorDetail.first_10?.length || 0} values</div>
                <div className="stat-card__label">Preview</div>
              </div>
            </div>
            <div style={{marginBottom: '0.5rem'}}>
              <strong>First 10 values:</strong>
              <pre style={{
                background: 'rgba(0,0,0,0.4)',
                padding: '0.5rem',
                borderRadius: '4px',
                fontSize: '0.8rem',
                overflow: 'auto',
                marginTop: '0.25rem'
              }}>
                [{vectorDetail.first_10?.map(v => v.toFixed(6)).join(', ')}]
              </pre>
            </div>
            {vectorDetail.last_5?.length > 0 && (
              <div>
                <strong>Last 5 values:</strong>
                <pre style={{
                  background: 'rgba(0,0,0,0.4)',
                  padding: '0.5rem',
                  borderRadius: '4px',
                  fontSize: '0.8rem',
                  overflow: 'auto',
                  marginTop: '0.25rem'
                }}>
                  [{vectorDetail.last_5?.map(v => v.toFixed(6)).join(', ')}]
                </pre>
              </div>
            )}
              </>
            )}
          </div>
        )}
      </div>

      {/* AI Analysis by Modality */}
      {overview.ai_by_modality && overview.ai_by_modality.length > 0 && (
        <div style={{marginBottom: '1.5rem'}}>
          <h3>AI Analysis by Modality</h3>
          <div style={{display: 'flex', gap: '1rem', flexWrap: 'wrap'}}>
            {overview.ai_by_modality.map((item, idx) => (
              <div key={idx} className="stat-card">
                <div className="stat-card__value mono-data">{item.count}</div>
                <div className="stat-card__label">{item.modality || 'Unknown'}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Embedding Sources */}
      {overview.embedding_sources && overview.embedding_sources.length > 0 && (
        <div style={{marginBottom: '1.5rem'}}>
          <h3>Embedding Sources</h3>
          <div style={{display: 'flex', gap: '1rem', flexWrap: 'wrap'}}>
            {overview.embedding_sources.map((item, idx) => (
              <div key={idx} className="stat-card">
                <div className="stat-card__value mono-data">{item.count}</div>
                <div className="stat-card__label">{item.source}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Sample Embeddings */}
      {overview.sample_embeddings && overview.sample_embeddings.length > 0 && (
        <div style={{marginBottom: '1.5rem'}}>
          <h3>Recent RAG Chunks</h3>
          <table className="data-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Source</th>
                <th>Patient</th>
                <th>Section</th>
                <th>Content Preview</th>
              </tr>
            </thead>
            <tbody>
              {overview.sample_embeddings.map((row, idx) => (
                <tr key={idx}>
                  <td>{row.id}</td>
                  <td>{row.source}</td>
                  <td>{row.patient_name || '-'}</td>
                  <td>{row.section || '-'}</td>
                  <td style={{maxWidth: '300px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap'}}>
                    {row.content_preview}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Sample AI Results */}
      {overview.sample_ai_results && overview.sample_ai_results.length > 0 && (
        <div>
          <h3>Recent AI Analysis Results</h3>
          <table className="data-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Patient</th>
                <th>Study</th>
                <th>Modality</th>
                <th>Confidence</th>
                <th>Model</th>
                <th>Analyzed At</th>
              </tr>
            </thead>
            <tbody>
              {overview.sample_ai_results.map((row, idx) => (
                <tr key={idx}>
                  <td>{row.id}</td>
                  <td>{row.full_name}</td>
                  <td>{row.study_id}</td>
                  <td>{row.modality}</td>
                  <td>{row.confidence ? `${(row.confidence * 100).toFixed(1)}%` : '-'}</td>
                  <td>{row.model_version || '-'}</td>
                  <td>{row.analyzed_at ? new Date(row.analyzed_at).toLocaleString() : '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

// ── PDF Import Component ──────────────────────────────────────────
function PdfImportTab() {
  const [files, setFiles] = useState([])
  const [uploading, setUploading] = useState(false)
  const [results, setResults] = useState([])
  const [stats, setStats] = useState(null)
  const [ragHealth, setRagHealth] = useState(null)
  const [chunkPreview, setChunkPreview] = useState(null)
  const [chunkLoading, setChunkLoading] = useState(false)
  const [expandedChunk, setExpandedChunk] = useState(null)

  // Check RAG service health
  useEffect(() => {
    fetch(`${RAG_SERVICE_URL}/health`)
      .then(r => r.json())
      .then(data => setRagHealth(data))
      .catch(() => setRagHealth({ status: 'error', error: 'RAG service not available' }))
  }, [])

  const onDrop = useCallback((e) => {
    e.preventDefault()
    const droppedFiles = Array.from(e.dataTransfer.files).filter(
      f => f.type === 'application/pdf'
    )
    setFiles(prev => [...prev, ...droppedFiles])
  }, [])

  const onFileSelect = (e) => {
    const selectedFiles = Array.from(e.target.files).filter(
      f => f.type === 'application/pdf'
    )
    setFiles(prev => [...prev, ...selectedFiles])
  }

  const removeFile = (index) => {
    setFiles(prev => prev.filter((_, i) => i !== index))
  }

  const uploadSingle = async (file) => {
    const formData = new FormData()
    formData.append("file", file)

    const token = localStorage.getItem("pacs_token")
    const res = await fetch(`${RAG_SERVICE_URL}/upload/pdf`, {
      method: "POST",
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    })

    if (!res.ok) {
      const error = await res.json().catch(() => ({ detail: "Upload failed" }))
      throw new Error(error.detail || `Upload failed: ${res.status}`)
    }

    return res.json()
  }

  const handleUpload = async () => {
    if (files.length === 0) return

    setUploading(true)
    setResults([])
    setStats(null)

    const startTime = Date.now()
    const uploadResults = []

    for (let i = 0; i < files.length; i++) {
      const file = files[i]
      try {
        const result = await uploadSingle(file)
        uploadResults.push({
          filename: file.name,
          status: "success",
          ...result,
        })
      } catch (error) {
        uploadResults.push({
          filename: file.name,
          status: "error",
          error: error.message,
        })
      }
    }

    const duration = ((Date.now() - startTime) / 1000).toFixed(1)
    const successCount = uploadResults.filter((r) => r.status === "success").length
    const totalChunks = uploadResults.reduce(
      (sum, r) => sum + (r.total_chunks || 0),
      0
    )
    const embeddedChunks = uploadResults.reduce(
      (sum, r) => sum + (r.embedded_chunks || 0),
      0
    )

    setResults(uploadResults)
    setStats({
      total: files.length,
      success: successCount,
      failed: files.length - successCount,
      duration,
      totalChunks,
      embeddedChunks,
    })
    setUploading(false)
  }

  const handleClear = () => {
    setFiles([])
    setResults([])
    setStats(null)
    setChunkPreview(null)
    setExpandedChunk(null)
  }

  const viewChunks = async (filename) => {
    setChunkLoading(true)
    setChunkPreview(null)
    setExpandedChunk(null)
    try {
      const token = localStorage.getItem("pacs_token")
      const res = await fetch(
        `${RAG_SERVICE_URL}/upload/pdf/chunks?filename=${encodeURIComponent(filename)}`,
        { headers: token ? { Authorization: `Bearer ${token}` } : {} }
      )
      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.detail || `HTTP ${res.status}`)
      }
      const data = await res.json()
      setChunkPreview(data)
      if (data.chunks?.length > 0) {
        setExpandedChunk(0)
      }
    } catch (e) {
      alert(`Không tải được chunks: ${e.message}`)
    } finally {
      setChunkLoading(false)
    }
  }

  return (
    <div className="pdf-import-section">
      {/* RAG Service Status */}
      <div className="rag-status">
        <h3>RAG Service Status</h3>
        {ragHealth ? (
          <div className={`status-indicator ${ragHealth.status === 'ok' ? 'online' : 'offline'}`}>
            <span className="status-dot"></span>
            <span>{ragHealth.status === 'ok' ? 'Online' : 'Offline'}</span>
          </div>
        ) : (
          <div className="status-indicator offline">
            <span className="status-dot"></span>
            <span>Checking...</span>
          </div>
        )}
      </div>

      {/* Dropzone */}
      <div
        className="dropzone"
        onDrop={onDrop}
        onDragOver={(e) => e.preventDefault()}
      >
        <input
          type="file"
          id="pdf-input"
          multiple
          accept=".pdf"
          onChange={onFileSelect}
          style={{ display: 'none' }}
        />
        <label htmlFor="pdf-input" className="dropzone-label">
          <div className="dropzone-icon">📄</div>
          <p>Kéo thả PDF vào đây hoặc click để chọn</p>
          <p className="hint">Hỗ trợ nhiều file PDF cùng lúc</p>
        </label>
      </div>

      {/* File list */}
      {files.length > 0 && (
        <div className="file-list">
          <h3>Selected Files ({files.length})</h3>
          <div className="files">
            {files.map((file, index) => (
              <div key={index} className="file-item">
                <span className="filename">{file.name}</span>
                <span className="filesize">
                  {(file.size / 1024).toFixed(1)} KB
                </span>
                <button
                  className="btn-remove"
                  onClick={() => removeFile(index)}
                  disabled={uploading}
                >
                  ×
                </button>
              </div>
            ))}
          </div>

          <div className="actions">
            <button
              className="btn-upload"
              onClick={handleUpload}
              disabled={uploading || ragHealth?.status !== 'ok'}
            >
              {uploading
                ? "Uploading..."
                : `Upload ${files.length} PDF${files.length > 1 ? "s" : ""}`}
            </button>
            <button
              className="btn-clear"
              onClick={handleClear}
              disabled={uploading}
            >
              Clear All
            </button>
          </div>
        </div>
      )}

      {/* Stats */}
      {stats && (
        <div className="stats">
          <h3>Import Summary</h3>
          <div className="stats-grid">
            <div className="stat">
              <span className="stat-value">{stats.total}</span>
              <span className="stat-label">Total</span>
            </div>
            <div className="stat success">
              <span className="stat-value">{stats.success}</span>
              <span className="stat-label">Success</span>
            </div>
            <div className="stat failed">
              <span className="stat-value">{stats.failed}</span>
              <span className="stat-label">Failed</span>
            </div>
            <div className="stat">
              <span className="stat-value">{stats.duration}s</span>
              <span className="stat-label">Duration</span>
            </div>
            {stats.totalChunks > 0 && (
              <div className="stat success">
                <span className="stat-value">{stats.totalChunks}</span>
                <span className="stat-label">Chunks</span>
              </div>
            )}
            {stats.embeddedChunks > 0 && (
              <div className="stat success">
                <span className="stat-value">{stats.embeddedChunks}</span>
                <span className="stat-label">Embedded</span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Results */}
      {results.length > 0 && (
        <div className="results">
          <h3>Import Results</h3>
          <table>
            <thead>
              <tr>
                <th>Filename</th>
                <th>Chunks</th>
                <th>Embedded</th>
                <th>Trích xuất</th>
                <th>Vector</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {results.map((result, index) => (
                <tr key={index} className={result.status}>
                  <td>{result.filename}</td>
                  <td>
                    {result.total_chunks != null
                      ? result.total_chunks
                      : "-"}
                  </td>
                  <td>
                    {result.embedded_chunks != null
                      ? `${result.embedded_chunks}/${result.total_chunks ?? "?"}`
                      : "-"}
                  </td>
                  <td>{result.extraction_method || "-"}</td>
                  <td>
                    {result.embedding_dim
                      ? `${result.embedding_dim}d`
                      : "-"}
                  </td>
                  <td>
                    <span className={`status-badge ${result.status}`}>
                      {result.status === "success" ? "✓ OK" : "✗ Error"}
                    </span>
                    {result.message && result.status === "success" && (
                      <span className="hint" style={{ display: "block", marginTop: 4 }}>
                        {result.message}
                      </span>
                    )}
                    {result.error && (
                      <span className="error-msg">{result.error}</span>
                    )}
                  </td>
                  <td>
                    {result.status === "success" && result.filename && (
                      <button
                        type="button"
                        className="tab-btn"
                        style={{ fontSize: "0.75rem", padding: "4px 10px" }}
                        onClick={() => viewChunks(result.filename)}
                      >
                        Xem chunks
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {chunkLoading && (
        <div className="loading" style={{ marginTop: "1rem" }}>
          Đang tải các đoạn chunk…
        </div>
      )}

      {chunkPreview && (
        <div
          className="chunk-preview"
          style={{
            marginTop: "1.5rem",
            padding: "1rem",
            background: "rgba(0,0,0,0.25)",
            borderRadius: "8px",
            border: "1px solid rgba(255,255,255,0.1)",
          }}
        >
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              marginBottom: "0.75rem",
            }}
          >
            <h3 style={{ margin: 0 }}>
              Các đoạn chunk — {chunkPreview.filename} ({chunkPreview.total})
            </h3>
            <button
              type="button"
              className="tab-btn"
              onClick={() => {
                setChunkPreview(null)
                setExpandedChunk(null)
              }}
            >
              Đóng
            </button>
          </div>
          <p className="hint" style={{ marginTop: 0, marginBottom: "1rem" }}>
            PDF được chia theo section y khoa (patient_info, findings, conclusion…)
            hoặc theo đoạn văn nếu không nhận diện được tiêu đề.
          </p>
          {chunkPreview.chunks?.map((chunk, idx) => (
            <div
              key={chunk.id ?? idx}
              style={{
                marginBottom: "0.5rem",
                border: "1px solid rgba(255,255,255,0.08)",
                borderRadius: "6px",
                overflow: "hidden",
              }}
            >
              <button
                type="button"
                onClick={() =>
                  setExpandedChunk(expandedChunk === idx ? null : idx)
                }
                style={{
                  width: "100%",
                  textAlign: "left",
                  padding: "0.6rem 0.75rem",
                  background:
                    expandedChunk === idx
                      ? "rgba(100,150,255,0.15)"
                      : "rgba(0,0,0,0.2)",
                  border: "none",
                  color: "inherit",
                  cursor: "pointer",
                  display: "flex",
                  gap: "0.75rem",
                  flexWrap: "wrap",
                  alignItems: "center",
                }}
              >
                <strong>#{chunk.chunk_index}</strong>
                <span
                  style={{
                    background: "rgba(100,150,255,0.25)",
                    padding: "2px 8px",
                    borderRadius: "4px",
                    fontSize: "0.8rem",
                  }}
                >
                  {chunk.section}
                </span>
                <span style={{ opacity: 0.7, fontSize: "0.85rem" }}>
                  {chunk.char_count} ký tự
                  {chunk.has_embedding ? " · có vector" : " · chưa embed"}
                </span>
                <span
                  style={{
                    flex: 1,
                    opacity: 0.65,
                    fontSize: "0.8rem",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                  }}
                >
                  {chunk.preview}
                </span>
              </button>
              {expandedChunk === idx && (
                <pre
                  style={{
                    margin: 0,
                    padding: "0.75rem",
                    background: "rgba(0,0,0,0.35)",
                    fontSize: "0.8rem",
                    whiteSpace: "pre-wrap",
                    wordBreak: "break-word",
                    maxHeight: "320px",
                    overflow: "auto",
                  }}
                >
                  {chunk.content}
                </pre>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// ── Main Admin Page ────────────────────────────────────────────────
export default function AdminPage() {
  const [users, setUsers]       = useState([])
  const [system, setSystem]     = useState(null)
  const [pipeline, setPipeline] = useState(null)
  const [logs, setLogs]         = useState([])
  const [logStats, setLogStats] = useState(null)
  const [loading, setLoading]   = useState(true)
  const [error, setError]       = useState(null)
  const [tab, setTab]           = useState('database')  // 'database' | 'harness' | 'users' | 'logs' | 'import'
  const [migrating, setMigrating] = useState(false)
  const [ocrEngine, setOcrEngine] = useState(null)
  const [ocrResult, setOcrResult] = useState(null)
  const [ocrLoading, setOcrLoading] = useState(false)
  const [harness, setHarness]   = useState(null)

  useEffect(() => {
    Promise.all([
      fetch('/api/admin/users', { headers: authHeaders() }).then(r => r.json()),
      fetch('/api/admin/system', { headers: authHeaders() }).then(r => r.json()),
      fetch('/api/admin/rag-pipeline', { headers: authHeaders() }).then(r => r.json()),
      fetch('/api/admin/pipeline-logs?limit=100', { headers: authHeaders() }).then(r => r.json()),
      fetch('/api/admin/ocr-engine', { headers: authHeaders() }).then(r => r.json()),
      fetch('/api/admin/harness-status', { headers: authHeaders() }).then(r => r.json()).catch(() => null),
    ])
      .then(([userData, sysData, pipeData, logData, ocrData, harnessData]) => {
        setUsers(userData.users || [])
        setSystem(sysData)
        setPipeline(pipeData)
        setLogs(logData.logs || [])
        setLogStats(logData.stats || {})
        setOcrEngine(ocrData)
        setHarness(harnessData)
      })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return (
      <div className="viewer-state">
        <div className="spinner" />
        <p>Đang tải...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="alert alert--error">
        <span>{error}</span>
      </div>
    )
  }

  const p = pipeline?.pipeline
  const health = pipeline?.health

  return (
    <div className="page-content">

      {/* ---- Header ---- */}
      <div className="page-header">
        <div>
          <h1 className="page-header__title">Quản trị hệ thống</h1>
          <p className="page-header__subtitle">Quản lý tài khoản, giám sát RAG Pipeline và Import PDF</p>
        </div>
      </div>

      {/* ---- System Stats ---- */}
      {system && (
        <div className="stat-grid">
          <div className="stat-card">
            <div className="stat-card__value mono-data">{system.users}</div>
            <div className="stat-card__label">Tài khoản</div>
          </div>
          <div className="stat-card">
            <div className="stat-card__value mono-data">{system.patients}</div>
            <div className="stat-card__label">Bệnh nhân</div>
          </div>
          <div className="stat-card">
            <div className="stat-card__value mono-data">{system.studies}</div>
            <div className="stat-card__label">Ca chụp</div>
          </div>
          <div className="stat-card">
            <div className="stat-card__value mono-data">{system.reports}</div>
            <div className="stat-card__label">Báo cáo</div>
          </div>
        </div>
      )}

      {/* ---- Tab Switcher ---- */}
      <div className="tab-bar">
        <button
          className={`tab-btn ${tab === 'import' ? 'active' : ''}`}
          onClick={() => setTab('import')}
        >
          Import PDF
        </button>
        <button
          className={`tab-btn ${tab === 'harness' ? 'active' : ''}`}
          onClick={() => setTab('harness')}
        >
          AI Harness
        </button>
        <button
          className={`tab-btn ${tab === 'logs' ? 'active' : ''}`}
          onClick={() => setTab('logs')}
        >
          Logs & OCR
        </button>
        <button
          className={`tab-btn ${tab === 'users' ? 'active' : ''}`}
          onClick={() => setTab('users')}
        >
          Tài khoản
        </button>
        <button
          className={`tab-btn ${tab === 'database' ? 'active' : ''}`}
          onClick={() => setTab('database')}
        >
          Database
        </button>
        <button
          className="tab-btn"
          style={{marginLeft: 'auto', opacity: migrating ? 0.5 : 1}}
          disabled={migrating}
          onClick={async () => {
            if (!confirm('Re-embed all reports? This may take a while.')) return
            setMigrating(true)
            try {
              const res = await fetch('/api/admin/reembed', {
                method: 'POST',
                headers: authHeaders()
              })
              const data = await res.json()
              alert(`Done! ${data.updated || 0} reports re-embedded.`)
              // Reload pipeline data
              const pipeRes = await fetch('/api/admin/rag-pipeline', { headers: authHeaders() })
              setPipeline(await pipeRes.json())
            } catch (err) {
              alert('Error: ' + err.message)
            } finally {
              setMigrating(false)
            }
          }}
        >
          {migrating ? '⏳ Re-embedding...' : '🔄 Re-embed All'}
        </button>
      </div>

      {/* ---- Tab Content ---- */}
      <div className="tab-content">

        {/* Tab: AI Harness Observability */}
        {tab === 'harness' && (
          <>
            <div className="section">
              <h3>7-Pillar Medical Agentic RAG Harness</h3>
              <div className="log-stats" style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 8 }}>
                <span className="badge badge--success">1. Prompt & Guardrails</span>
                <span className="badge badge--success">2. Session Memory</span>
                <span className="badge badge--success">3. {(harness?.tools_registered || []).length || 6} Tools + MCP</span>
                <span className="badge badge--success">4. Read-Only & gRPC Sandbox</span>
                <span className="badge badge--success">5. Parallel Orchestrator</span>
                <span className="badge badge--success">6. Grader/Retry + 156 Gate</span>
                <span className="badge badge--success">7. Trace & Circuit Breaker</span>
              </div>
              {harness?.harness_stats && (
                <div className="stat-grid" style={{ marginTop: 14 }}>
                  <div className="stat-card">
                    <div className="stat-card__value mono-data">{harness.harness_stats.rag_turns || 0}</div>
                    <div className="stat-card__label">RAG Turns (7d)</div>
                  </div>
                  <div className="stat-card">
                    <div className="stat-card__value mono-data">{harness.harness_stats.avg_retrieval_ms || 0}ms</div>
                    <div className="stat-card__label">Avg Retrieval</div>
                  </div>
                  <div className="stat-card">
                    <div className="stat-card__value mono-data">{harness.harness_stats.avg_ttft_ms || 0}ms</div>
                    <div className="stat-card__label">Avg LLM TTFT</div>
                  </div>
                  <div className="stat-card">
                    <div className="stat-card__value mono-data">{harness.harness_stats.refused_count || 0}</div>
                    <div className="stat-card__label">Safety Refusals</div>
                  </div>
                </div>
              )}
            </div>

            <div className="section">
              <h3>Registered Read-Only Tools (MCP JSON-RPC 2.0)</h3>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 8 }}>
                {(harness?.tools_registered || []).map((t) => (
                  <span key={t} className="badge mono-data">{t}</span>
                ))}
                {!(harness?.tools_registered || []).length && (
                  <span style={{ color: 'var(--text-muted)' }}>Chatbot service unreachable</span>
                )}
              </div>
            </div>

            <div className="section">
              <h3>LLM Circuit Breaker Status</h3>
              <table>
                <thead>
                  <tr>
                    <th>Provider / Model</th>
                    <th>State</th>
                    <th>Success</th>
                    <th>Failures</th>
                    <th>Skipped</th>
                    <th>Cooldown</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(harness?.circuit_breaker || {}).map(([key, st]) => (
                    <tr key={key}>
                      <td className="mono-data">{key}</td>
                      <td>
                        <span className={`badge badge--${st.state === 'closed' ? 'success' : 'danger'}`}>
                          {String(st.state || 'closed').toUpperCase()}
                        </span>
                      </td>
                      <td className="mono-data">{st.total_successes}</td>
                      <td className="mono-data">{st.total_failures}</td>
                      <td className="mono-data">{st.total_skipped}</td>
                      <td className="mono-data">{st.cooldown_remaining_s ? `${st.cooldown_remaining_s}s` : '—'}</td>
                    </tr>
                  ))}
                  {Object.keys(harness?.circuit_breaker || {}).length === 0 && (
                    <tr><td colSpan={6} style={{ color: 'var(--text-muted)' }}>Chưa có dữ liệu Circuit Breaker (tất cả model ở trạng thái CLOSED)</td></tr>
                  )}
                </tbody>
              </table>
            </div>

            <div className="section">
              <h3>Recent Agentic Traces</h3>
              <table>
                <thead>
                  <tr>
                    <th>Time</th>
                    <th>Trace ID</th>
                    <th>Route</th>
                    <th>Query</th>
                    <th>Tools / Grade</th>
                    <th>Duration</th>
                    <th>Model</th>
                  </tr>
                </thead>
                <tbody>
                  {(harness?.recent_traces || []).map((tr, i) => {
                    const d = tr.details || {}
                    const toolsStr = Array.isArray(d.tools_called) ? d.tools_called.join(', ') : (d.intent || '—')
                    return (
                      <tr key={tr.id || i}>
                        <td>{tr.created_at ? new Date(tr.created_at).toLocaleString() : '-'}</td>
                        <td className="mono-data">{d.trace_id || '-'}</td>
                        <td className="mono-data">{tr.file_type || d.route || '-'}</td>
                        <td>{tr.filename || '-'}</td>
                        <td className="mono-data">
                          {toolsStr}
                          {d.retries ? ` (retry×${d.retries})` : ''}
                          {d.memory_used ? ' [mem]' : ''}
                        </td>
                        <td className="mono-data">{tr.duration_ms != null ? `${tr.duration_ms}ms` : '-'}</td>
                        <td className="mono-data">{d.model || (d.refused ? 'refusal_guard' : '-')}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </>
        )}

        {/* Tab: Import PDF */}
        {tab === 'import' && <PdfImportTab />}

        {/* Tab: Logs & OCR */}
        {tab === 'logs' && (
          <>
            {/* OCR Engine Info */}
            {ocrEngine && (
              <div className="section">
                <h3>OCR Engine</h3>
                <div className="ocr-info">
                  <span>Engine: {ocrEngine.engine || 'PaddleOCR'}</span>
                  <span>Version: {ocrEngine.version || 'N/A'}</span>
                  <span>Status: {ocrEngine.status || 'Unknown'}</span>
                </div>
                <button
                  className="btn btn--small"
                  disabled={ocrLoading}
                  onClick={async () => {
                    setOcrLoading(true)
                    try {
                      const res = await fetch('/api/admin/test-ocr', {
                        method: 'POST',
                        headers: authHeaders()
                      })
                      setOcrResult(await res.json())
                    } catch (err) {
                      setOcrResult({ error: err.message })
                    } finally {
                      setOcrLoading(false)
                    }
                  }}
                >
                  {ocrLoading ? 'Testing...' : 'Test OCR'}
                </button>
                {ocrResult && (
                  <pre className="ocr-result">
                    {JSON.stringify(ocrResult, null, 2)}
                  </pre>
                )}
              </div>
            )}

            {/* Log Stats */}
            {logStats && (
              <div className="section">
                <h3>Pipeline Logs ({logStats.total || 0} total)</h3>
                <div className="log-stats">
                  <span className="badge badge--success">Success: {logStats.success || 0}</span>
                  <span className="badge badge--danger">Error: {logStats.error || 0}</span>
                </div>
              </div>
            )}

            {/* Log Table */}
            <div className="section">
              <h3>Recent Logs</h3>
              <table>
                <thead>
                  <tr>
                    <th>Time</th>
                    <th>Action</th>
                    <th>File</th>
                    <th>Status</th>
                    <th>Duration</th>
                    <th>Details</th>
                  </tr>
                </thead>
                <tbody>
                  {logs.map((log, i) => (
                    <tr key={i}>
                      <td>{new Date(log.created_at).toLocaleString()}</td>
                      <td>{log.action}</td>
                      <td>{log.filename || '-'}</td>
                      <td>
                        <span className={`badge badge--${log.status === 'success' ? 'success' : 'danger'}`}>
                          {log.status}
                        </span>
                      </td>
                      <td>{log.duration_ms != null ? `${log.duration_ms}ms` : '-'}</td>
                      <td className="mono-data">
                        {log.error_message ||
                          (log.details?.trace_id
                            ? `${log.details.trace_id} | ${log.file_type || ''} | ${log.details.model || ''}`
                            : '-')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}

        {/* Tab: Users */}
        {tab === 'users' && (
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Username</th>
                <th>Full Name</th>
                <th>Role</th>
                <th>Email</th>
                <th>Password</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              {users.map(u => (
                <tr key={u.id}>
                  <td>{u.id}</td>
                  <td className="mono-data">{u.username}</td>
                  <td>{u.full_name}</td>
                  <td>
                    <span className={ROLE_MAP[u.role]?.cls || 'badge'}>
                      {ROLE_MAP[u.role]?.label || u.role}
                    </span>
                  </td>
                  <td>{u.email || '-'}</td>
                  <td><PasswordCell value={u.password_plain || '***'} /></td>
                  <td>{new Date(u.created_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {/* ---- Database Overview Tab ---- */}
        {tab === 'database' && <DatabaseOverviewTab />}
      </div>
    </div>
  )
}
