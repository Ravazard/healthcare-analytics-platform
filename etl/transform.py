from datetime import date, datetime
from collections import defaultdict

def calculate_age(dob):
    if not dob:
        return None
    if isinstance(dob, str):
        dob = datetime.strptime(dob, "%Y-%m-%d").date()
    today = date.today()
    age = today.year - dob.year
    if (today.month, today.day) < (dob.month, dob.day):
        age -= 1
    return age

def calculate_days_since(d):
    if not d:
        return None
    if isinstance(d, str):
        d = datetime.strptime(d, "%Y-%m-%d").date()
    if isinstance(d, datetime):
        d = d.date()
    return (date.today() - d).days

def date_diff_days(d1, d2):
    try:
        if isinstance(d1, str):
            d1 = datetime.strptime(d1, "%Y-%m-%d").date()
        if isinstance(d2, str):
            d2 = datetime.strptime(d2, "%Y-%m-%d").date()
        if isinstance(d1, datetime): d1 = d1.date()
        if isinstance(d2, datetime): d2 = d2.date()
        return abs((d1 - d2).days)
    except:
        return None

def calculate_risk_level(total_visits, avg_cost, max_cost, max_gap):
    score = 0
    total_visits = int(total_visits or 0)
    avg_cost     = float(avg_cost or 0)
    max_cost     = float(max_cost or 0)
    max_gap      = int(max_gap or 0)
    if total_visits > 2:                        score += 1
    if avg_cost > 0 and max_cost > avg_cost * 1.50: score += 1
    if max_gap > 60:                            score += 1
    if score >= 2:   return "HIGH"
    elif score == 1: return "MEDIUM"
    else:            return "LOW"

def transform(data):
    print("\n[TRANSFORM PHASE]")
    patients = {p["patient_id"]: p for p in data["patients"]}
    visits   = data["visits"]

    before = len(visits)
    visits = [v for v in visits
              if v.get("patient_id") and v.get("cost") is not None
              and float(v["cost"]) >= 0]
    print(f"  [TRANSFORM] cleaned: {before - len(visits)} bad rows removed")

    by_patient = defaultdict(list)
    for v in visits:
        by_patient[v["patient_id"]].append(v)

    analytics = []
    for pid, pvists in by_patient.items():
        pvists_sorted = sorted(pvists, key=lambda x: str(x["visit_date"]))
        costs  = [float(v["cost"]) for v in pvists_sorted]
        dates  = [v["visit_date"] for v in pvists_sorted]

        total_visits   = len(pvists_sorted)
        lifetime_spend = round(sum(costs), 2)
        avg_cost       = round(sum(costs) / total_visits, 2)
        max_cost       = round(max(costs), 2)
        min_cost       = round(min(costs), 2)
        first_visit    = dates[0]
        last_visit     = dates[-1]

        gaps = [date_diff_days(dates[i], dates[i-1])
                for i in range(1, len(dates))
                if date_diff_days(dates[i], dates[i-1]) is not None]
        max_gap = max(gaps) if gaps else 0

        dept_counts = defaultdict(int)
        for v in pvists_sorted:
            dept_counts[v["department"]] += 1
        most_visited = max(dept_counts, key=dept_counts.get)

        patient = patients.get(pid, {})
        analytics.append({
            "patient_id":            pid,
            "patient_name":          patient.get("patient_name", "Unknown"),
            "age":                   calculate_age(patient.get("date_of_birth")),
            "total_visits":          total_visits,
            "lifetime_spend":        lifetime_spend,
            "avg_cost_per_visit":    avg_cost,
            "max_cost":              max_cost,
            "min_cost":              min_cost,
            "first_visit_date":      first_visit,
            "last_visit_date":       last_visit,
            "days_since_last_visit": calculate_days_since(last_visit),
            "most_visited_dept":     most_visited,
            "risk_level":            calculate_risk_level(
                                        total_visits, avg_cost,
                                        max_cost, max_gap)
        })

    risk_counts = defaultdict(int)
    for a in analytics:
        risk_counts[a["risk_level"]] += 1

    print(f"  [TRANSFORM] {len(analytics)} patient records transformed")
    print(f"  [TRANSFORM] risk distribution: {dict(risk_counts)}")
    print(f"  [TRANSFORM] completed successfully")
    return analytics
