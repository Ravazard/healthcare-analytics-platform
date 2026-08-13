from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.empty import EmptyOperator
from datetime import datetime, timedelta
import pymysql
import pymysql.cursors
from collections import defaultdict

MARIADB_CONFIG = {
    "host":     "mariadb",
    "port":     3306,
    "user":     "root",
    "password": "adminpwd",
    "database": "healthcare_db",
    "charset":  "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor
}

def get_connection():
    return pymysql.connect(**MARIADB_CONFIG)

def to_date(val):
    from datetime import date, datetime as dt
    if val is None: return None
    if isinstance(val, date) and not isinstance(val, dt): return val
    if isinstance(val, dt): return val.date()
    if isinstance(val, str): return dt.strptime(val, "%Y-%m-%d").date()
    return val

def calculate_age(dob):
    from datetime import date
    if not dob: return None
    dob = to_date(dob)
    today = date.today()
    age = today.year - dob.year
    if (today.month, today.day) < (dob.month, dob.day):
        age -= 1
    return age

def days_since(d):
    from datetime import date
    if not d: return None
    d = to_date(d)
    return (date.today() - d).days

def extract_data(**context):
    print("[EXTRACT] Starting extraction from MariaDB")
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT patient_id, patient_name, date_of_birth, blood_type, phone FROM patients")
            patients = cur.fetchall()
            cur.execute("SELECT visit_id, patient_id, visit_date, department, diagnosis, cost, doctor_name FROM visits ORDER BY patient_id, visit_date")
            visits = cur.fetchall()
    print(f"[EXTRACT] patients: {len(patients)} rows, visits: {len(visits)} rows")
    context['ti'].xcom_push(key='patients', value=[
        {k: str(v) if hasattr(v, 'isoformat') else v for k, v in p.items()} for p in patients
    ])
    context['ti'].xcom_push(key='visits', value=[
        {k: str(v) if hasattr(v, 'isoformat') else v for k, v in v.items()} for v in visits
    ])
    context['ti'].xcom_push(key='rows_extracted', value=len(visits))

def transform_data(**context):
    print("[TRANSFORM] Starting transformation")
    ti = context['ti']
    patients = ti.xcom_pull(key='patients', task_ids='extract')
    visits   = ti.xcom_pull(key='visits',   task_ids='extract')
    patient_map = {p['patient_id']: p for p in patients}
    visits = [v for v in visits if v.get('patient_id') and v.get('cost') is not None and float(v['cost']) >= 0]
    by_patient = defaultdict(list)
    for v in visits:
        by_patient[v['patient_id']].append(v)
    analytics = []
    for pid, pvists in by_patient.items():
        pvists = sorted(pvists, key=lambda x: x['visit_date'])
        costs  = [float(v['cost']) for v in pvists]
        dates  = [v['visit_date'] for v in pvists]
        total  = len(pvists)
        spend  = round(sum(costs), 2)
        avg    = round(spend / total, 2)
        maxc   = round(max(costs), 2)
        minc   = round(min(costs), 2)
        gaps = []
        for i in range(1, len(dates)):
            from datetime import datetime as dt
            d1 = dt.strptime(dates[i], "%Y-%m-%d").date() if isinstance(dates[i], str) else to_date(dates[i])
            d2 = dt.strptime(dates[i-1], "%Y-%m-%d").date() if isinstance(dates[i-1], str) else to_date(dates[i-1])
            if d1 and d2: gaps.append(abs((d1 - d2).days))
        max_gap = max(gaps) if gaps else 0
        dept_counts = defaultdict(int)
        for v in pvists:
            dept_counts[v['department']] += 1
        most_dept = max(dept_counts, key=dept_counts.get)
        patient = patient_map.get(pid, {})
        score = 0
        if total > 2:                     score += 1
        if avg > 0 and maxc > avg * 1.50: score += 1
        if max_gap > 60:                  score += 1
        risk = "HIGH" if score >= 2 else "MEDIUM" if score == 1 else "LOW"
        analytics.append({
            "patient_id":            pid,
            "patient_name":          patient.get("patient_name", "Unknown"),
            "age":                   calculate_age(patient.get("date_of_birth")),
            "total_visits":          total,
            "lifetime_spend":        spend,
            "avg_cost_per_visit":    avg,
            "max_cost":              maxc,
            "min_cost":              minc,
            "first_visit_date":      dates[0],
            "last_visit_date":       dates[-1],
            "days_since_last_visit": days_since(dates[-1]),
            "most_visited_dept":     most_dept,
            "risk_level":            risk
        })
    risk_dist = defaultdict(int)
    for a in analytics: risk_dist[a['risk_level']] += 1
    print(f"[TRANSFORM] {len(analytics)} records, risk: {dict(risk_dist)}")
    ti.xcom_push(key='analytics', value=analytics)
    ti.xcom_push(key='rows_transformed', value=len(analytics))

def load_data(**context):
    print("[LOAD] Starting load")
    ti          = context['ti']
    analytics   = ti.xcom_pull(key='analytics',        task_ids='transform')
    extracted   = ti.xcom_pull(key='rows_extracted',   task_ids='extract')
    transformed = ti.xcom_pull(key='rows_transformed', task_ids='transform')
    sql = """
        INSERT INTO patient_analytics (
            patient_id, patient_name, age, total_visits, lifetime_spend,
            avg_cost_per_visit, max_cost, min_cost, first_visit_date,
            last_visit_date, days_since_last_visit, most_visited_dept,
            risk_level, last_updated
        ) VALUES (
            %(patient_id)s, %(patient_name)s, %(age)s, %(total_visits)s,
            %(lifetime_spend)s, %(avg_cost_per_visit)s, %(max_cost)s,
            %(min_cost)s, %(first_visit_date)s, %(last_visit_date)s,
            %(days_since_last_visit)s, %(most_visited_dept)s,
            %(risk_level)s, NOW()
        )
        ON DUPLICATE KEY UPDATE
            patient_name=VALUES(patient_name), age=VALUES(age),
            total_visits=VALUES(total_visits), lifetime_spend=VALUES(lifetime_spend),
            avg_cost_per_visit=VALUES(avg_cost_per_visit), max_cost=VALUES(max_cost),
            min_cost=VALUES(min_cost), first_visit_date=VALUES(first_visit_date),
            last_visit_date=VALUES(last_visit_date),
            days_since_last_visit=VALUES(days_since_last_visit),
            most_visited_dept=VALUES(most_visited_dept),
            risk_level=VALUES(risk_level), last_updated=NOW()
    """
    loaded = 0
    with get_connection() as conn:
        with conn.cursor() as cur:
            for row in analytics:
                try:
                    cur.execute(sql, row)
                    loaded += 1
                except Exception as e:
                    print(f"[LOAD] Failed {row['patient_id']}: {e}")
            conn.commit()
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO etl_run_log
                    (run_started_at, run_finished_at, status,
                     rows_extracted, rows_transformed, rows_loaded)
                VALUES (NOW(), NOW(), 'SUCCESS', %s, %s, %s)
            """, (extracted, transformed, loaded))
            conn.commit()
    print(f"[LOAD] {loaded} records upserted, run logged")

default_args = {
    'owner':            'healthcare-team',
    'retries':          2,
    'retry_delay':      timedelta(minutes=1),
    'email_on_failure': False,
}

with DAG(
    dag_id='healthcare_etl',
    description='Healthcare patient analytics ETL pipeline',
    default_args=default_args,
    schedule_interval='*/5 * * * *',
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=['healthcare', 'etl', 'mariadb'],
) as dag:

    start     = EmptyOperator(task_id='start')
    extract   = PythonOperator(task_id='extract',   python_callable=extract_data)
    transform = PythonOperator(task_id='transform', python_callable=transform_data)
    load      = PythonOperator(task_id='load',      python_callable=load_data)
    end       = EmptyOperator(task_id='end')

    start >> extract >> transform >> load >> end
