-- Migration: Thêm bảng rag_pipeline_logs để track pipeline activity
-- Chạy: psql -d pacs_db -f migrations/add_pipeline_logs.sql

CREATE TABLE IF NOT EXISTS rag_pipeline_logs (
    id SERIAL PRIMARY KEY,
    action VARCHAR(50) NOT NULL,           -- 'ingest', 'ocr', 'embed', 'report_ingest'
    filename VARCHAR(500),
    file_type VARCHAR(20),                 -- 'pdf', 'dicom', 'txt', 'report'
    status VARCHAR(20) NOT NULL,           -- 'success', 'failed', 'partial'
    user_id INTEGER REFERENCES users(id),
    details JSONB,                         -- { chunks, ocr_used, chars_extracted, ... }
    error_message TEXT,
    duration_ms INTEGER,                   -- thời gian xử lý (ms)
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_pipeline_logs_action ON rag_pipeline_logs(action);
CREATE INDEX IF NOT EXISTS idx_pipeline_logs_status ON rag_pipeline_logs(status);
CREATE INDEX IF NOT EXISTS idx_pipeline_logs_created ON rag_pipeline_logs(created_at DESC);

-- View: Pipeline activity 7 ngày gần đây
CREATE OR REPLACE VIEW v_pipeline_activity AS
SELECT
    action,
    status,
    COUNT(*) AS count,
    DATE(created_at) AS date
FROM rag_pipeline_logs
WHERE created_at >= NOW() - INTERVAL '7 days'
GROUP BY action, status, DATE(created_at)
ORDER BY date DESC, action;
