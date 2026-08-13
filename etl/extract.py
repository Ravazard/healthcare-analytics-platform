import pymysql
import pymysql.cursors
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

def extract_patients():
    sql = """SELECT patient_id, patient_name, date_of_birth,
                    blood_type, phone FROM patients"""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
    print(f"  [EXTRACT] patients      -> {len(rows)} rows")
    return rows

def extract_visits():
    sql = """
        SELECT visit_id, patient_id, visit_date, department,
               diagnosis, cost, doctor_name
        FROM visits
        ORDER BY patient_id, visit_date
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
    print(f"  [EXTRACT] visits        -> {len(rows)} rows")
    return rows

def extract_audit_log():
    sql = """
        SELECT log_id, action_type, visit_id, patient_id,
               changed_at, old_cost, new_cost,
               old_diagnosis, new_diagnosis, changed_by
        FROM visit_audit_log
        ORDER BY changed_at DESC LIMIT 100
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
    print(f"  [EXTRACT] audit_log     -> {len(rows)} rows")
    return rows

def extract_all():
    print("\n[EXTRACT PHASE]")
    try:
        data = {
            "patients":  extract_patients(),
            "visits":    extract_visits(),
            "audit_log": extract_audit_log()
        }
        print(f"  [EXTRACT] completed successfully")
        return data
    except Exception as e:
        print(f"  [EXTRACT] FAILED: {e}")
        raise
