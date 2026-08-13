# ================================================
# EXTRACT — pulls from MariaDB AND MongoDB
# ================================================

import pymysql
import pymysql.cursors
from pymongo import MongoClient
from config import MARIADB_CONFIG, MONGO_CONFIG

def get_mariadb():
    return pymysql.connect(
        host=MARIADB_CONFIG["host"],
        port=MARIADB_CONFIG["port"],
        user=MARIADB_CONFIG["user"],
        password=MARIADB_CONFIG["password"],
        database=MARIADB_CONFIG["database"],
        charset=MARIADB_CONFIG["charset"],
        cursorclass=pymysql.cursors.DictCursor
    )

def get_mongo():
    uri = (f"mongodb://{MONGO_CONFIG['user']}:{MONGO_CONFIG['password']}"
           f"@{MONGO_CONFIG['host']}:{MONGO_CONFIG['port']}/"
           f"?authSource=admin")
    return MongoClient(uri)

def extract_patients():
    sql = """SELECT patient_id, patient_name,
                    date_of_birth, blood_type, phone
             FROM patients"""
    with get_mariadb() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
    print(f"  [EXTRACT] patients        -> {len(rows)} rows")
    return rows

def extract_visits():
    sql = """
        SELECT visit_id, patient_id, visit_date,
               department, diagnosis, cost, doctor_name
        FROM visits
        ORDER BY patient_id, visit_date
    """
    with get_mariadb() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
    print(f"  [EXTRACT] visits          -> {len(rows)} rows")
    return rows

def extract_clinical_notes():
    client = get_mongo()
    db = client[MONGO_CONFIG["database"]]
    notes = list(db.clinical_notes.find(
        {}, {"_id": 0}
    ).sort("visit_date", -1))
    client.close()
    print(f"  [EXTRACT] clinical_notes  -> {len(notes)} documents")
    return notes

def extract_lab_results():
    client = get_mongo()
    db = client[MONGO_CONFIG["database"]]
    labs = list(db.lab_results.find(
        {}, {"_id": 0}
    ).sort("test_date", -1))
    client.close()
    print(f"  [EXTRACT] lab_results     -> {len(labs)} documents")
    return labs

def extract_all():
    print("\n[EXTRACT PHASE]")
    try:
        data = {
            "patients":       extract_patients(),
            "visits":         extract_visits(),
            "clinical_notes": extract_clinical_notes(),
            "lab_results":    extract_lab_results()
        }
        print(f"  [EXTRACT] completed successfully")
        return data
    except Exception as e:
        print(f"  [EXTRACT] FAILED: {e}")
        raise
