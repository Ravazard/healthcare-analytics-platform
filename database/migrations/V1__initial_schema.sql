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
