import psycopg2
import numpy as np
import hashlib

POSTGRES_CONFIG = {
    "host":     "172.18.0.5",
    "port":     5432,
    "user":     "root",
    "password": "adminpwd",
    "dbname":   "healthcare_analytics"
}

def generate_embedding(text, dimensions=384):
    """
    Deterministic embedding with strong keyword clustering.
    Similar medical topics get similar vectors.
    """
    # start with zeros not random -- makes keyword clustering dominate
    vec = np.zeros(dimensions)

    # add small random noise seeded by text
    seed = int(hashlib.md5(text.encode()).hexdigest(), 16) % (2**32)
    rng  = np.random.RandomState(seed)
    vec += rng.randn(dimensions) * 0.1

    text_lower = text.lower()

    # cardiac cluster -- dimensions 0-49
    cardiac_terms = ['cardiac','heart','chest','blood pressure',
                     'ecg','arrhythmia','palpitation','lisinopril',
                     'hypertension','tightness','st change']
    for term in cardiac_terms:
        if term in text_lower:
            vec[0:50] += 3.0

    # neurology cluster -- dimensions 50-99
    neuro_terms = ['migraine','headache','aura','neurology',
                   'sumatriptan','mri brain','neurological']
    for term in neuro_terms:
        if term in text_lower:
            vec[50:100] += 3.0

    # orthopedic cluster -- dimensions 100-149
    ortho_terms = ['knee','joint','orthopedic','physiotherapy',
                   'osteoarthritis','x-ray','surgery','swelling']
    for term in ortho_terms:
        if term in text_lower:
            vec[100:150] += 3.0

    # general/fever cluster -- dimensions 150-199
    general_terms = ['fever','viral','paracetamol','fatigue',
                     'temperature','rest','body pain']
    for term in general_terms:
        if term in text_lower:
            vec[150:200] += 3.0

    # normalise to unit vector
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec = vec / norm
    return vec.tolist()

def main():
    conn = psycopg2.connect(**POSTGRES_CONFIG)

    # clear and reinsert with better embeddings
    with conn.cursor() as cur:
        cur.execute("DELETE FROM clinical_note_embeddings")
        conn.commit()

    notes = [
        ('P01','2024-01-05','Cardiology','moderate',
         'Patient presents with elevated blood pressure BP 150/90. Cardiac monitoring. Lisinopril prescribed.'),
        ('P01','2024-04-18','Cardiology','high',
         'Chest tightness and heart palpitations. ECG shows ST changes. Blood pressure elevated. Cardiac referral.'),
        ('P02','2024-01-20','Neurology','high',
         'Severe migraine with aura. Neurology referral. Sumatriptan prescribed. MRI brain recommended.'),
        ('P03','2024-02-08','Cardiology','moderate',
         'Irregular heartbeat. Cardiac arrhythmia. ECG abnormal. Holter monitor. Blood pressure checked.'),
        ('P04','2024-01-15','Orthopedics','low',
         'Right knee pain and swelling. Osteoarthritis. X-ray done. Physiotherapy recommended.'),
        ('P05','2024-02-20','General','low',
         'Viral fever temperature 101F. Body pain and fatigue. Paracetamol and rest advised.'),
        ('P04','2024-03-10','Orthopedics','moderate',
         'Follow up knee pain worsening. Joint space narrowing on X-ray. Orthopedic surgery considered.'),
        ('P02','2024-03-15','Neurology','high',
         'Recurring migraine headache attacks. Neurology follow up. MRI brain results pending.'),
    ]

    print("Inserting notes with improved embeddings...\n")
    with conn.cursor() as cur:
        for patient_id, visit_date, dept, severity, note in notes:
            embedding = generate_embedding(note)
            embedding_str = '[' + ','.join(f'{x:.6f}' for x in embedding) + ']'
            cur.execute("""
                INSERT INTO clinical_note_embeddings
                    (patient_id, visit_date, department, note_text, severity, embedding)
                VALUES (%s, %s, %s, %s, %s, %s::vector)
            """, (patient_id, visit_date, dept, note, severity, embedding_str))
        conn.commit()
    print(f"Inserted {len(notes)} notes\n")

    # test 3 different queries
    queries = [
        "chest pain elevated blood pressure cardiac",
        "migraine headache neurology",
        "knee pain joint orthopedic surgery",
    ]

    for query_note in queries:
        query_embedding = generate_embedding(query_note)
        query_str = '[' + ','.join(f'{x:.6f}' for x in query_embedding) + ']'

        print(f"Query: '{query_note}'")
        print("-" * 70)

        with conn.cursor() as cur:
            cur.execute("""
                SELECT patient_id, department, severity,
                       LEFT(note_text, 55) AS note_snippet,
                       ROUND((embedding <=> %s::vector)::numeric, 4) AS distance
                FROM clinical_note_embeddings
                ORDER BY embedding <=> %s::vector
                LIMIT 4
            """, (query_str, query_str))
            rows = cur.fetchall()

        print(f"{'Rank':<6}{'Patient':<10}{'Dept':<15}{'Distance':<10} Note")
        print("-" * 75)
        for i, (patient, dept, severity, note, distance) in enumerate(rows, 1):
            marker = " ✓" if float(distance) < 0.3 else ""
            print(f"{i:<6}{patient:<10}{dept:<15}{str(distance):<10} {note[:45]}{marker}")
        print()

    conn.close()
    print("Done -- similar medical topics cluster together")
    print("In production: replace generate_embedding() with a real language model")

if __name__ == "__main__":
    main()
