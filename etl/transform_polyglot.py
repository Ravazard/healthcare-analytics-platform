# ================================================
# TRANSFORM — enriches data from both sources
# ================================================

from datetime import date, datetime
from collections import defaultdict

def to_date(val):
    if val is None: return None
    if isinstance(val, date) and not isinstance(val, datetime): return val
    if isinstance(val, datetime): return val.date()
    if isinstance(val, str): return datetime.strptime(val, "%Y-%m-%d").date()
    return val

def calculate_age(dob):
    if not dob: return None
    dob = to_date(dob)
    today = date.today()
    age = today.year - dob.year
    if (today.month, today.day) < (dob.month, dob.day):
        age -= 1
    return age

def days_since(d):
    if not d: return None
    d = to_date(d)
    return (date.today() - d).days

def risk_level(total_visits, avg_cost, max_cost, max_gap):
    score = 0
    if int(total_visits or 0) > 2:                              score += 1
    if float(avg_cost or 0) > 0 and \
       float(max_cost or 0) > float(avg_cost or 0) * 1.50:     score += 1
    if int(max_gap or 0) > 60:                                  score += 1
    return "HIGH" if score >= 2 else "MEDIUM" if score == 1 else "LOW"

def get_highest_severity(patient_id, notes):
    """get highest severity from clinical notes for this patient"""
    severity_rank = {"high": 3, "moderate": 2, "low": 1}
    patient_notes = [n for n in notes if n.get("patient_id") == patient_id]
    if not patient_notes:
        return "unknown"
    highest = max(patient_notes,
                  key=lambda n: severity_rank.get(n.get("severity","low"), 0))
    return highest.get("severity", "unknown")

def get_abnormal_labs(patient_id, labs):
    """count abnormal lab results for this patient"""
    patient_labs = [l for l in labs if l.get("patient_id") == patient_id]
    abnormal = 0
    for lab in patient_labs:
        for test in lab.get("tests", []):
            if test.get("flag") in ("HIGH", "ABNORMAL"):
                abnormal += 1
    return abnormal

def transform(data):
    print("\n[TRANSFORM PHASE]")

    patients = {p["patient_id"]: p for p in data["patients"]}
    visits   = data["visits"]
    notes    = data["clinical_notes"]
    labs     = data["lab_results"]

    # clean visits
    before = len(visits)
    visits = [v for v in visits
              if v.get("patient_id") and v.get("cost") is not None
              and float(v["cost"]) >= 0]
    print(f"  [TRANSFORM] cleaned: {before - len(visits)} bad rows removed")

    # group by patient
    by_patient = defaultdict(list)
    for v in visits:
        by_patient[v["patient_id"]].append(v)

    analytics = []
    for pid, pvists in by_patient.items():
        pvists = sorted(pvists, key=lambda x: str(x["visit_date"]))
        costs  = [float(v["cost"]) for v in pvists]
        dates  = [v["visit_date"] for v in pvists]

        total  = len(pvists)
        spend  = round(sum(costs), 2)
        avg    = round(spend / total, 2)
        maxc   = round(max(costs), 2)
        minc   = round(min(costs), 2)

        gaps = []
        for i in range(1, len(dates)):
            d1 = to_date(dates[i])
            d2 = to_date(dates[i-1])
            if d1 and d2:
                gaps.append(abs((d1 - d2).days))
        max_gap = max(gaps) if gaps else 0

        dept_counts = defaultdict(int)
        for v in pvists:
            dept_counts[v["department"]] += 1
        most_dept = max(dept_counts, key=dept_counts.get)

        patient = patients.get(pid, {})

        # enrich with MongoDB data
        clinical_severity = get_highest_severity(pid, notes)
        abnormal_labs     = get_abnormal_labs(pid, labs)

        # adjust risk level if clinical notes show high severity
        base_risk = risk_level(total, avg, maxc, max_gap)
        if clinical_severity == "high" and base_risk == "LOW":
            final_risk = "MEDIUM"
        elif clinical_severity == "high" and base_risk == "MEDIUM":
            final_risk = "HIGH"
        else:
            final_risk = base_risk

        analytics.append({
            "patient_id":            pid,
            "patient_name":          patient.get("patient_name", "Unknown"),
            "age":                   calculate_age(patient.get("date_of_birth")),
            "total_visits":          total,
            "lifetime_spend":        spend,
            "avg_cost_per_visit":    avg,
            "max_cost":              maxc,
            "min_cost":              minc,
            "first_visit_date":      to_date(dates[0]),
            "last_visit_date":       to_date(dates[-1]),
            "days_since_last_visit": days_since(dates[-1]),
            "most_visited_dept":     most_dept,
            "risk_level":            final_risk,
            "clinical_severity":     clinical_severity,
            "abnormal_lab_count":    abnormal_labs
        })

    risk_counts = defaultdict(int)
    for a in analytics:
        risk_counts[a["risk_level"]] += 1

    print(f"  [TRANSFORM] {len(analytics)} patient records transformed")
    print(f"  [TRANSFORM] risk distribution: {dict(risk_counts)}")
    print(f"  [TRANSFORM] completed successfully")
    return analytics

def transform_dept_summary(visits):
    """build department summary from visit data"""
    by_dept = defaultdict(list)
    for v in visits:
        by_dept[v["department"]].append(v)

    all_costs = [float(v["cost"]) for v in visits if v.get("cost")]
    hosp_avg  = sum(all_costs) / len(all_costs) if all_costs else 0

    summaries = []
    for dept, dvists in by_dept.items():
        costs    = [float(v["cost"]) for v in dvists]
        patients = len(set(v["patient_id"] for v in dvists))
        avg      = sum(costs) / len(costs)

        if avg > hosp_avg * 1.10:   flag = "ABOVE AVERAGE"
        elif avg < hosp_avg * 0.90: flag = "BELOW AVERAGE"
        else:                        flag = "AVERAGE"

        summaries.append({
            "department":       dept,
            "total_visits":     len(dvists),
            "unique_patients":  patients,
            "total_revenue":    round(sum(costs), 2),
            "avg_cost":         round(avg, 2),
            "performance_flag": flag
        })

    return summaries
