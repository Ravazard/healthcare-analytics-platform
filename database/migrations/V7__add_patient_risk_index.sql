-- V7: Add composite index for risk level dashboard queries
-- Speeds up: WHERE risk_level = 'HIGH' ORDER BY lifetime_spend DESC
ALTER TABLE patient_analytics
    ADD INDEX IF NOT EXISTS idx_analytics_risk (risk_level);
