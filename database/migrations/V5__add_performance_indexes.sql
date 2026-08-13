ALTER TABLE visits
    ADD INDEX IF NOT EXISTS idx_visits_department (department);
ALTER TABLE visits
    ADD INDEX IF NOT EXISTS idx_visits_date (visit_date);
ALTER TABLE visit_audit_log
    ADD INDEX IF NOT EXISTS idx_audit_patient (patient_id);
ALTER TABLE etl_run_log
    ADD INDEX IF NOT EXISTS idx_etl_status (status);
