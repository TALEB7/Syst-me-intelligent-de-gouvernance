-- ==========================================
-- TABLE: FILES
-- Stockage des métadonnées des fichiers
-- ==========================================
CREATE TABLE IF NOT EXISTS files (
    id VARCHAR(36) PRIMARY KEY,
    bucket VARCHAR(255) NOT NULL,
    file_key VARCHAR(512) NOT NULL UNIQUE,
    file_size INTEGER,
    current_bucket VARCHAR(255) DEFAULT 'staging',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_files_bucket ON files(bucket);
CREATE INDEX idx_files_created_at ON files(created_at);
CREATE INDEX idx_files_file_key ON files(file_key);

-- ==========================================
-- TABLE: CLASSIFICATIONS
-- Résultats de classification des fichiers
-- ==========================================
CREATE TABLE IF NOT EXISTS classifications (
    id VARCHAR(36) PRIMARY KEY,
    file_id VARCHAR(36) NOT NULL REFERENCES files(id) ON DELETE CASCADE,
    sensitivity_level VARCHAR(50) NOT NULL,
    risk_score INTEGER NOT NULL,
    contains_pii BOOLEAN DEFAULT FALSE,
    categories TEXT[],
    llm_response JSONB,
    model_version VARCHAR(50) DEFAULT 'mistral-7b',
    processing_time_ms INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_classifications_file_id ON classifications(file_id);
CREATE INDEX idx_classifications_sensitivity ON classifications(sensitivity_level);
CREATE INDEX idx_classifications_risk_score ON classifications(risk_score);
CREATE INDEX idx_classifications_pii ON classifications(contains_pii);

-- ==========================================
-- TABLE: APPLIED_POLICIES
-- Politiques appliquées aux fichiers
-- ==========================================
CREATE TABLE IF NOT EXISTS applied_policies (
    id VARCHAR(36) PRIMARY KEY,
    file_id VARCHAR(36) NOT NULL REFERENCES files(id) ON DELETE CASCADE,
    classification_id VARCHAR(36) REFERENCES classifications(id),
    actions TEXT[],
    retention_days INTEGER,
    requires_review BOOLEAN DEFAULT FALSE,
    executed BOOLEAN DEFAULT FALSE,
    executed_at TIMESTAMP,
    policy_details JSONB,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_policies_file_id ON applied_policies(file_id);
CREATE INDEX idx_policies_requires_review ON applied_policies(requires_review);

-- ==========================================
-- TABLE: AUDIT_LOGS
-- Journalisation de toutes les opérations
-- ==========================================
CREATE TABLE IF NOT EXISTS audit_logs (
    id VARCHAR(36) PRIMARY KEY,
    event_type VARCHAR(50) NOT NULL,
    file_id VARCHAR(36) REFERENCES files(id) ON DELETE SET NULL,
    user_id VARCHAR(255) DEFAULT 'system',
    action VARCHAR(50),
    status VARCHAR(20) DEFAULT 'success',
    details JSONB,
    error_message TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_logs_file_id ON audit_logs(file_id);
CREATE INDEX idx_audit_logs_event_type ON audit_logs(event_type);
CREATE INDEX idx_audit_logs_timestamp ON audit_logs(timestamp);
CREATE INDEX idx_audit_logs_status ON audit_logs(status);

-- ==========================================
-- TABLE: PROCESSING_ERRORS
-- Erreurs de traitement des fichiers
-- ==========================================
CREATE TABLE IF NOT EXISTS processing_errors (
    id VARCHAR(36) PRIMARY KEY,
    file_key VARCHAR(512) NOT NULL,
    bucket VARCHAR(255),
    error_type VARCHAR(100),
    error_message TEXT NOT NULL,
    stack_trace TEXT,
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    resolved BOOLEAN DEFAULT FALSE,
    resolved_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_errors_file_key ON processing_errors(file_key);
CREATE INDEX idx_errors_resolved ON processing_errors(resolved);
CREATE INDEX idx_errors_created_at ON processing_errors(created_at);

-- ==========================================
-- TABLES ADDITIONNELLES (Pour futurs sprints)
-- ==========================================

-- Note: Les tables suivantes sont préparées pour les sprints futurs
-- et ne sont pas encore utilisées dans le code actuel

-- ==========================================
-- FUNCTIONS: Triggers pour updated_at
-- ==========================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Appliquer le trigger sur les tables nécessaires
CREATE TRIGGER update_files_updated_at
    BEFORE UPDATE ON files
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ==========================================
-- VIEWS: Vues utiles
-- ==========================================

-- Vue: Fichiers avec classification et politique
CREATE OR REPLACE VIEW files_overview AS
SELECT 
    f.id,
    f.file_key,
    f.bucket,
    f.current_bucket,
    f.file_size,
    f.created_at,
    c.sensitivity_level,
    c.risk_score,
    c.contains_pii,
    ap.actions,
    ap.retention_days,
    ap.requires_review
FROM files f
LEFT JOIN classifications c ON f.id = c.file_id
LEFT JOIN applied_policies ap ON f.id = ap.file_id;

-- ==========================================
-- GRANTS: Permissions (optionnel)
-- ==========================================
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO admin;

-- ==========================================
-- COMMENTAIRES
-- ==========================================
COMMENT ON TABLE files IS 'Métadonnées des fichiers stockés';
COMMENT ON TABLE classifications IS 'Résultats de classification par IA';
COMMENT ON TABLE applied_policies IS 'Politiques de gouvernance appliquées';
COMMENT ON TABLE audit_logs IS 'Journal d''audit de toutes les opérations';
COMMENT ON TABLE compliance_violations IS 'Violations de conformité détectées';

-- FIN DU SCRIPT