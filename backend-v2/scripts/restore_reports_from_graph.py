"""Restore patients / studies / diagnostic reports from the chatbot knowledge-graph cache
(chatbot/graph/cache/medical_graph.pkl) into a fresh database.

- Patients that already exist (imported from DICOM) are matched by patient code.
- Each cached study is matched to an existing DB study by (patient, study_date, modality)
  that has no report yet; otherwise a placeholder study (no images) is created.
- Each report is inserted into diagnostic_reports, embedded (report-level vector) and
  section-chunked into chatbot_embeddings (source='report') - same as POST /api/report.

Usage (from backend-v2):  .\\venv\\Scripts\\python.exe scripts\\restore_reports_from_graph.py
Safe to re-run: studies that already have a report are skipped.
"""
import os
import pickle
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bcrypt
import psycopg2

from config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASS

GRAPH = os.path.join(ROOT, "..", "chatbot", "graph", "cache", "medical_graph.pkl")
ALLOWED_MODALITIES = ("CR", "CT", "MR", "US", "DX", "MG")


def main():
    g = pickle.load(open(GRAPH, "rb"))
    nt = lambda n: g.nodes[n].get("node_type")

    conn = psycopg2.connect(host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS)
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE role='admin' ORDER BY id LIMIT 1")
    admin_id = cur.fetchone()[0]

    from core.embeddings import EmbeddingModel
    from core.document_ingestion import ingest_report_text

    stats = dict(patients_new=0, studies_matched=0, studies_new=0, reports=0, skipped=0, chunks=0)

    for p in [n for n in g.nodes if nt(n) == "patient"]:
        pd = g.nodes[p]
        code = pd.get("patient_id")
        if not code:
            continue
        cur.execute(
            """INSERT INTO patients (patient_id, full_name, gender, birth_date)
               VALUES (%s,%s,%s,%s) ON CONFLICT (patient_id) DO NOTHING RETURNING id""",
            (code, (pd.get("name") or code)[:100],
             pd.get("gender") if pd.get("gender") in ("M", "F") else None,
             pd.get("birth_date") or None))
        r = cur.fetchone()
        if r:
            pid = r[0]
            stats["patients_new"] += 1
            cur.execute("SELECT 1 FROM users WHERE username=%s", (code,))
            if not cur.fetchone():
                pw = bcrypt.hashpw((code + "@").encode(), bcrypt.gensalt()).decode()
                cur.execute(
                    """INSERT INTO users (username, password_hash, full_name, role,
                                          linked_patient_id, must_change_password)
                       VALUES (%s,%s,%s,'patient',%s,TRUE)""",
                    (code, pw, (pd.get("name") or code)[:100], pid))
        else:
            cur.execute("SELECT id FROM patients WHERE patient_id=%s", (code,))
            pid = cur.fetchone()[0]

        for s in [v for v in g.successors(p) if nt(v) == "study"]:
            sd = g.nodes[s]
            reports = [v for v in g.successors(s) if nt(v) == "report"]
            if not reports:
                continue  # only restore studies that carried a report
            rd = g.nodes[reports[0]]
            modality = sd.get("modality") if sd.get("modality") in ALLOWED_MODALITIES else None

            # match an existing (DICOM-imported) study without report
            cur.execute(
                """SELECT s.id FROM studies s
                   LEFT JOIN diagnostic_reports r ON r.study_id = s.id
                   WHERE s.patient_id=%s AND s.study_date=%s AND r.id IS NULL
                     AND (s.modality IS NULL OR %s IS NULL OR s.modality = %s)
                   ORDER BY (s.modality IS NOT DISTINCT FROM %s) DESC, s.num_instances DESC, s.id
                   LIMIT 1""",
                (pid, sd.get("study_date"), modality, modality, modality))
            row = cur.fetchone()
            if row:
                study_id = row[0]
                stats["studies_matched"] += 1
            else:
                uid = f"restored.{sd.get('db_id')}"
                cur.execute("SELECT s.id, r.id FROM studies s LEFT JOIN diagnostic_reports r "
                            "ON r.study_id=s.id WHERE s.study_uid=%s", (uid,))
                ex = cur.fetchone()
                if ex and ex[1]:
                    stats["skipped"] += 1
                    continue
                if ex:
                    study_id = ex[0]
                else:
                    cur.execute(
                        """INSERT INTO studies (study_uid, patient_id, study_date, modality,
                                                body_part, description, technician_id, num_instances)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,0) RETURNING id""",
                        (uid, pid, sd.get("study_date"), modality,
                         (sd.get("body_part") or None) and sd["body_part"][:50],
                         sd.get("description") or None, admin_id))
                    study_id = cur.fetchone()[0]
                    stats["studies_new"] += 1

            findings = rd.get("findings") or ""
            conclusion = rd.get("conclusion") or ""
            recommendation = rd.get("recommendation") or None
            cur.execute(
                """INSERT INTO diagnostic_reports (study_id, doctor_id, findings, conclusion,
                                                   recommendation, report_date)
                   VALUES (%s,%s,%s,%s,%s,COALESCE(%s::timestamp, NOW())) RETURNING id""",
                (study_id, admin_id, findings, conclusion, recommendation, rd.get("report_date")))
            report_id = cur.fetchone()[0]
            cur.execute("UPDATE studies SET status='REPORTED' WHERE id=%s", (study_id,))

            vec = EmbeddingModel.encode(EmbeddingModel.make_report_text(findings, conclusion))
            cur.execute("UPDATE diagnostic_reports SET embedding=%s::vector WHERE id=%s",
                        (str(list(vec)), report_id))
            conn.commit()

            full = f"{findings}\n\n{conclusion}" + (f"\n\n{recommendation}" if recommendation else "")
            res = ingest_report_text(report_id=report_id, study_id=study_id, text=full, doctor_id=admin_id)
            stats["chunks"] += res.get("total_chunks", 0) or 0
            stats["reports"] += 1
            print(f"  report {report_id}: {code} study {study_id} ({sd.get('study_date')} {modality})", flush=True)

    conn.commit()
    cur.close()
    conn.close()
    print("[RESTORE] DONE", stats)


if __name__ == "__main__":
    main()
