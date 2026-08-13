# ================================================
# LOAD — writes to PostgreSQL analytics warehouse
# ================================================

import psycopg2
import psycopg2.extras
from datetime import datetime
from config import POSTGRES_CONFIG

def get_postgres():
    return psycopg2.connect(
        host=POSTGRES_CONFIG["host"],
        port=POSTGRES_CONFIG["port"],
        user=POSTGRES_CONFIG["user"],
        password=POSTGRES_CONFIG["password"],
        dbname=POSTGRES_CONFIG["database"]
    )

def upsert_patient_analytics(records):
    if not records:
        print("  [LOAD] no records to load")
        return 0

    sql = """
        INSERT INTO patient_analytics (
            patient_id, patient_name, age,
            total_visits, lifetime_spend, avg_cost_per_visit,
            max_cost, min_cost, first_visit_date, last_visit_date,
            days_since_last_visit, most_visited_dept,
            risk_level, last_updated
        ) VALUES (
            %(patient_id)s, %(patient_name)s, %(age)s,
            %(total_visits)s, %(lifetime_spend)s, %(avg_cost_per_visit)s,
            %(max_cost)s, %(min_cost)s, %(first_visit_date)s,
            %(last_visit_date)s, %(days_since_last_visit)s,
            %(most_visited_dept)s, %(risk_level)s, NOW()
        )
        ON CONFLICT (patient_id) DO UPDATE SET
            patient_name          = EXCLUDED.patient_name,
            age                   = EXCLUDED.age,
            total_visits          = EXCLUDED.total_visits,
            lifetime_spend        = EXCLUDED.lifetime_spend,
            avg_cost_per_visit    = EXCLUDED.avg_cost_per_visit,
            max_cost              = EXCLUDED.max_cost,
            min_cost              = EXCLUDED.min_cost,
            first_visit_date      = EXCLUDED.first_visit_date,
            last_visit_date       = EXCLUDED.last_visit_date,
            days_since_last_visit = EXCLUDED.days_since_last_visit,
            most_visited_dept     = EXCLUDED.most_visited_dept,
            risk_level            = EXCLUDED.risk_level,
            last_updated          = NOW()
    """
    loaded = 0
    conn = get_postgres()
    try:
        with conn.cursor() as cur:
            for row in records:
                try:
                    cur.execute(sql, row)
                    loaded += 1
                except Exception as e:
                    print(f"  [LOAD] failed {row['patient_id']}: {e}")
        conn.commit()
    finally:
        conn.close()

    print(f"  [LOAD] {loaded} patient records upserted to PostgreSQL")
    return loaded

def upsert_dept_summary(summaries):
    if not summaries:
        return 0

    sql = """
        INSERT INTO dept_summary (
            department, total_visits, unique_patients,
            total_revenue, avg_cost, performance_flag, report_date
        ) VALUES (
            %(department)s, %(total_visits)s, %(unique_patients)s,
            %(total_revenue)s, %(avg_cost)s, %(performance_flag)s,
            CURRENT_DATE
        )
        ON CONFLICT (department, report_date) DO UPDATE SET
            total_visits     = EXCLUDED.total_visits,
            unique_patients  = EXCLUDED.unique_patients,
            total_revenue    = EXCLUDED.total_revenue,
            avg_cost         = EXCLUDED.avg_cost,
            performance_flag = EXCLUDED.performance_flag
    """
    loaded = 0
    conn = get_postgres()
    try:
        with conn.cursor() as cur:
            for row in summaries:
                try:
                    cur.execute(sql, row)
                    loaded += 1
                except Exception as e:
                    print(f"  [LOAD] dept failed {row['department']}: {e}")
        conn.commit()
    finally:
        conn.close()

    print(f"  [LOAD] {loaded} department summaries upserted to PostgreSQL")
    return loaded

def start_etl_run():
    sql = """INSERT INTO etl_run_log (run_started_at, status, source_db)
             VALUES (NOW(), 'RUNNING', 'mariadb+mongodb')
             RETURNING run_id"""
    conn = get_postgres()
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            run_id = cur.fetchone()[0]
            conn.commit()
            return run_id
    finally:
        conn.close()

def log_etl_run(run_id, status, rows_extracted=0,
                rows_transformed=0, rows_loaded=0, error_message=None):
    sql = """UPDATE etl_run_log SET
                status           = %s,
                rows_extracted   = %s,
                rows_transformed = %s,
                rows_loaded      = %s,
                error_message    = %s,
                run_finished_at  = NOW()
             WHERE run_id = %s"""
    conn = get_postgres()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, (status, rows_extracted, rows_transformed,
                              rows_loaded, error_message, run_id))
            conn.commit()
    finally:
        conn.close()

def load(records, dept_summaries, run_id,
         rows_extracted=0, rows_transformed=0):
    try:
        r1 = upsert_patient_analytics(records)
        r2 = upsert_dept_summary(dept_summaries)
        rows_loaded = r1 + r2
        log_etl_run(run_id=run_id, status="SUCCESS",
                    rows_extracted=rows_extracted,
                    rows_transformed=rows_transformed,
                    rows_loaded=rows_loaded)
        print(f"  [LOAD] run #{run_id} logged as SUCCESS")
        return rows_loaded
    except Exception as e:
        log_etl_run(run_id=run_id, status="FAILED", error_message=str(e))
        print(f"  [LOAD] FAILED: {e}")
        raise
