import pymysql
import pymysql.cursors
from datetime import datetime
from config import DB_CONFIG

def get_connection():
    return pymysql.connect(
        host=DB_CONFIG["host"],
        port=int(DB_CONFIG["port"]),
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
        database=DB_CONFIG["database"],
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor
    )

def upsert_patient_analytics(records):
    print("\n[LOAD PHASE]")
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
        ON DUPLICATE KEY UPDATE
            patient_name          = VALUES(patient_name),
            age                   = VALUES(age),
            total_visits          = VALUES(total_visits),
            lifetime_spend        = VALUES(lifetime_spend),
            avg_cost_per_visit    = VALUES(avg_cost_per_visit),
            max_cost              = VALUES(max_cost),
            min_cost              = VALUES(min_cost),
            first_visit_date      = VALUES(first_visit_date),
            last_visit_date       = VALUES(last_visit_date),
            days_since_last_visit = VALUES(days_since_last_visit),
            most_visited_dept     = VALUES(most_visited_dept),
            risk_level            = VALUES(risk_level),
            last_updated          = NOW()
    """
    loaded = 0
    with get_connection() as conn:
        with conn.cursor() as cur:
            for row in records:
                try:
                    # convert dates for pymysql
                    for col in ["first_visit_date", "last_visit_date"]:
                        val = row[col]
                        if hasattr(val, "date"):
                            row[col] = val.date()
                        elif isinstance(val, str):
                            from datetime import datetime
                            row[col] = datetime.strptime(
                                val, "%Y-%m-%d").date()
                    cur.execute(sql, row)
                    loaded += 1
                except Exception as e:
                    print(f"  [LOAD] failed {row['patient_id']}: {e}")
        conn.commit()

    print(f"  [LOAD] {loaded} patient records upserted")
    return loaded

def start_etl_run():
    sql = """INSERT INTO etl_run_log (run_started_at, status)
             VALUES (NOW(), 'RUNNING')"""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            conn.commit()
            return cur.lastrowid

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
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (status, rows_extracted, rows_transformed,
                              rows_loaded, error_message, run_id))
            conn.commit()

def load(records, run_id, rows_extracted=0, rows_transformed=0):
    try:
        rows_loaded = upsert_patient_analytics(records)
        log_etl_run(run_id=run_id, status="SUCCESS",
                    rows_extracted=rows_extracted,
                    rows_transformed=rows_transformed,
                    rows_loaded=rows_loaded)
        print(f"  [LOAD] run #{run_id} logged as SUCCESS")
        return rows_loaded
    except Exception as e:
        log_etl_run(run_id=run_id, status="FAILED", error_message=str(e))
        print(f"  [LOAD] run #{run_id} FAILED: {e}")
        raise
