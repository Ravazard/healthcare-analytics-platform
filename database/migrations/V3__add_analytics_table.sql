CREATE TABLE IF NOT EXISTS patient_analytics (
    analytics_id          INT           PRIMARY KEY AUTO_INCREMENT,
    patient_id            VARCHAR(5)    NOT NULL,
    patient_name          VARCHAR(50),
    age                   INT,
    total_visits          INT,
    lifetime_spend        DECIMAL(10,2),
    avg_cost_per_visit    DECIMAL(10,2),
    max_cost              DECIMAL(10,2),
    min_cost              DECIMAL(10,2),
    first_visit_date      DATE,
    last_visit_date       DATE,
    days_since_last_visit INT,
    most_visited_dept     VARCHAR(50),
    risk_level            VARCHAR(10),
    last_updated          DATETIME      DEFAULT NOW(),
    UNIQUE KEY uq_patient (patient_id)
);
