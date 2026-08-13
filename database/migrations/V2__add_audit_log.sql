CREATE TABLE IF NOT EXISTS visit_audit_log (
    log_id        INT           PRIMARY KEY AUTO_INCREMENT,
    action_type   VARCHAR(10)   NOT NULL,
    visit_id      INT           NOT NULL,
    patient_id    VARCHAR(5),
    changed_at    DATETIME      DEFAULT NOW(),
    old_cost      DECIMAL(10,2) DEFAULT NULL,
    new_cost      DECIMAL(10,2) DEFAULT NULL,
    old_diagnosis VARCHAR(100)  DEFAULT NULL,
    new_diagnosis VARCHAR(100)  DEFAULT NULL,
    changed_by    VARCHAR(50)   DEFAULT USER()
);
