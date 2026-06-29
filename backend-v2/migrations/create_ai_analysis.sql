-- migrations/create_ai_analysis.sql
-- AI Analysis results table

CREATE TABLE IF NOT EXISTS ai_analysis (
    id SERIAL PRIMARY KEY,
    patient_id VARCHAR(100) NOT NULL,
    study_id INTEGER,
    findings JSONB NOT NULL DEFAULT '[]',
    predictions JSONB NOT NULL DEFAULT '{}',
    confidence FLOAT DEFAULT 0.0,
    model_version VARCHAR(100),
    analyzed_at TIMESTAMP DEFAULT NOW(),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_ai_analysis_patient ON ai_analysis(patient_id);
CREATE INDEX IF NOT EXISTS idx_ai_analysis_study ON ai_analysis(study_id);
CREATE INDEX IF NOT EXISTS idx_ai_analysis_date ON ai_analysis(analyzed_at DESC);

-- View for quick access
CREATE OR REPLACE VIEW v_ai_analysis_summary AS
SELECT 
    patient_id,
    COUNT(*) as total_analyses,
    MAX(confidence) as max_confidence,
    MAX(analyzed_at) as last_analyzed
FROM ai_analysis
GROUP BY patient_id;
