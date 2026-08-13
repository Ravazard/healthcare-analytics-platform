USE healthcare_db;

CREATE TABLE IF NOT EXISTS patients (
    patient_id    VARCHAR(5)    PRIMARY KEY,
    patient_name  VARCHAR(50)   NOT NULL,
    date_of_birth DATE,
    blood_type    VARCHAR(3),
    phone         VARCHAR(15)
);

CREATE TABLE IF NOT EXISTS hospital_staff (
    staff_id    INT          PRIMARY KEY AUTO_INCREMENT,
    name        VARCHAR(50)  NOT NULL,
    role        VARCHAR(50),
    department  VARCHAR(50),
    manager_id  INT,
    FOREIGN KEY (manager_id) REFERENCES hospital_staff(staff_id)
);

CREATE TABLE IF NOT EXISTS visits (
    visit_id     INT           PRIMARY KEY AUTO_INCREMENT,
    patient_id   VARCHAR(5)    NOT NULL,
    visit_date   DATE          NOT NULL,
    department   VARCHAR(50),
    diagnosis    VARCHAR(100),
    cost         DECIMAL(10,2),
    doctor_name  VARCHAR(50),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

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

CREATE TABLE IF NOT EXISTS etl_run_log (
    run_id           INT           PRIMARY KEY AUTO_INCREMENT,
    run_started_at   DATETIME      NOT NULL,
    run_finished_at  DATETIME,
    status           VARCHAR(20),
    rows_extracted   INT           DEFAULT 0,
    rows_transformed INT           DEFAULT 0,
    rows_loaded      INT           DEFAULT 0,
    error_message    TEXT          DEFAULT NULL
);

INSERT IGNORE INTO patients VALUES
('P01','Arun Kumar',  '1985-06-15','A+', '9841001001'),
('P02','Priya Nair',  '1990-03-22','B+', '9841002002'),
('P03','Ravi Sharma', '1978-11-08','O-', '9841003003'),
('P04','Meena Iyer',  '1995-07-30','AB+','9841004004'),
('P05','Karan Mehta', '2000-01-12','A-', '9841005005');

INSERT IGNORE INTO hospital_staff (name, role, department, manager_id) VALUES
('Dr. Mehta',   'Chief Medical Officer',NULL,         NULL),
('Dr. Rao',     'Head of Cardiology',  'Cardiology',  1),
('Dr. Pillai',  'Head of Neurology',   'Neurology',   1),
('Dr. Menon',   'Head of Orthopedics', 'Orthopedics', 1),
('Dr. Singh',   'Head of General',     'General',     1),
('Dr. Iyer',    'Cardiologist',        'Cardiology',  2),
('Dr. Nair',    'Neurologist',         'Neurology',   3),
('Dr. Thomas',  'Orthopedic Surgeon',  'Orthopedics', 4),
('Dr. Krishnan','General Physician',   'General',     5),
('Nurse Meena', 'Cardiac Nurse',       'Cardiology',  6),
('Nurse Priya', 'Neuro Nurse',         'Neurology',   7);

INSERT IGNORE INTO visits
    (patient_id,visit_date,department,diagnosis,cost,doctor_name) VALUES
('P01','2024-01-05','Cardiology', 'Hypertension',        1200.00,'Dr. Rao'),
('P01','2024-02-10','Cardiology', 'Hypertension',         850.00,'Dr. Rao'),
('P01','2024-04-18','Cardiology', 'Chest Pain',          1500.00,'Dr. Rao'),
('P02','2024-01-20','Neurology',  'Migraine',            2200.00,'Dr. Pillai'),
('P02','2024-03-15','Neurology',  'Migraine',            1800.00,'Dr. Pillai'),
('P03','2024-02-08','Cardiology', 'Arrhythmia',           950.00,'Dr. Rao'),
('P03','2024-03-22','Cardiology', 'Arrhythmia',          1100.00,'Dr. Rao'),
('P04','2024-01-15','Orthopedics','Knee Pain',           1750.00,'Dr. Menon'),
('P04','2024-03-10','Orthopedics','Knee Pain',           2100.00,'Dr. Menon'),
('P05','2024-02-20','General',    'Fever',                300.00,'Dr. Singh'),
('P05','2024-04-05','General',    'Fever',                275.00,'Dr. Singh'),
('P03','2024-05-10','Cardiology', 'Arrhythmia Follow-up',1250.00,'Dr. Rao');
