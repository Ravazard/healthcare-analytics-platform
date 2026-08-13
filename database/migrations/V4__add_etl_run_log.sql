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
