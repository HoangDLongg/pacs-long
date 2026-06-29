"""
reingest_reports.py - Re-ingest tat ca reports vao RAG pipeline

Su dung:
  python scripts/reingest_reports.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import get_connection, release_connection
from psycopg2.extras import RealDictCursor


def main():
    print("\nRe-ingest all reports into RAG pipeline...")
    
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    # Get all reports
    cur.execute("""
        SELECT r.id as report_id, r.study_id, r.findings, r.conclusion, r.recommendation,
               s.doctor_id
        FROM diagnostic_reports r
        JOIN studies s ON r.study_id = s.id
        ORDER BY r.id
    """)
    
    reports = cur.fetchall()
    print(f"Found {len(reports)} reports\n")
    
    success = 0
    failed = 0
    
    from core.document_ingestion import ingest_report_text
    
    for i, report in enumerate(reports, 1):
        report_id = report['report_id']
        study_id = report['study_id']
        findings = report['findings'] or ''
        conclusion = report['conclusion'] or ''
        recommendation = report['recommendation'] or ''
        doctor_id = report['doctor_id']
        
        # Build full text
        full_text = f"{findings}\n\n{conclusion}"
        if recommendation:
            full_text += f"\n\n{recommendation}"
        
        if len(full_text.strip()) < 50:
            print(f"  [{i}] Report #{report_id}: SKIP (too short)")
            failed += 1
            continue
        
        try:
            result = ingest_report_text(
                report_id=report_id,
                study_id=study_id,
                text=full_text,
                doctor_id=doctor_id,
            )
            
            if result.get('success'):
                print(f"  [{i}] Report #{report_id}: OK ({result.get('total_chunks', 0)} chunks)")
                success += 1
            else:
                print(f"  [{i}] Report #{report_id}: FAIL - {result.get('message')}")
                failed += 1
                
        except Exception as e:
            print(f"  [{i}] Report #{report_id}: ERROR - {e}")
            failed += 1
    
    release_connection(conn)
    
    print(f"\n{'='*50}")
    print(f"  DONE: {success} success, {failed} failed")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
