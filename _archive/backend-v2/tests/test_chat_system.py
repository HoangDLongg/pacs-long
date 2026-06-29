"""
Comprehensive test for the PACS chat system.
Tests: Intent Classification, Backend Imports, PDF Fonts, Database Tables.
"""
import sys
import os

# Add backend-v2 to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PASS = "PASS"
FAIL = "FAIL"
results = []

def record(test_name, status, detail=""):
    results.append((test_name, status, detail))
    marker = "[OK]" if status == PASS else "[FAIL]"
    print(f"  {marker} {test_name}" + (f" — {detail}" if detail else ""))

# ═══════════════════════════════════════════════════════════════════════════════
# 1. Intent Classification
# ═══════════════════════════════════════════════════════════════════════════════
print("\n=== 1. Intent Classification ===")

try:
    from api.chat import classify_intent
    record("Import classify_intent", PASS)
except Exception as e:
    record("Import classify_intent", FAIL, str(e))
    classify_intent = None

if classify_intent:
    intent_tests = [
        ("Nguyen Van A", "PATIENT_LOOKUP"),
        ("Thang 5 co bao nhieu ca chup?", "STATISTICAL"),
        ("cho toi xem 10 ca chup trong thang 5", "LIST_STUDIES"),
        ("tim benh nhan bi viem phoi", "SEMANTIC"),
        ("xin chao", "GENERAL"),
    ]
    for query, expected in intent_tests:
        try:
            actual = classify_intent(query)
            if actual == expected:
                record(f"classify_intent('{query}')", PASS, f"got {actual}")
            else:
                record(f"classify_intent('{query}')", FAIL, f"expected {expected}, got {actual}")
        except Exception as e:
            record(f"classify_intent('{query}')", FAIL, str(e))

# ═══════════════════════════════════════════════════════════════════════════════
# 2. Backend Imports
# ═══════════════════════════════════════════════════════════════════════════════
print("\n=== 2. Backend Imports ===")

import_tests = [
    ("api.chat", ["router", "classify_intent"]),
    ("core.pdf_extractor", ["extract_text_from_bytes"]),
    ("core.nl2sql_chat", ["get_nl2sql_engine"]),
    ("core.pdf_fonts", ["register_reportlab_fonts"]),
    ("core.document_ingestion", ["ingest_document", "search_document_chunks"]),
    ("core.dicom_ocr", ["extract_text_from_dicom"]),
    ("core.rag_engine", ["hybrid_search", "search_uploaded_documents"]),
]

for module_path, expected_attrs in import_tests:
    try:
        mod = __import__(module_path, fromlist=expected_attrs)
        missing = [a for a in expected_attrs if not hasattr(mod, a)]
        if missing:
            record(f"Import {module_path}", FAIL, f"missing attrs: {missing}")
        else:
            record(f"Import {module_path}", PASS, f"has {expected_attrs}")
    except Exception as e:
        record(f"Import {module_path}", FAIL, str(e))

# ═══════════════════════════════════════════════════════════════════════════════
# 3. PDF Fonts
# ═══════════════════════════════════════════════════════════════════════════════
print("\n=== 3. PDF Fonts ===")

backend_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fonts = {
    "DejaVuSans.ttf": os.path.join(backend_root, "fonts", "DejaVuSans.ttf"),
    "DejaVuSans-Bold.ttf": os.path.join(backend_root, "fonts", "DejaVuSans-Bold.ttf"),
}

for name, path in fonts.items():
    if os.path.isfile(path):
        size_kb = os.path.getsize(path) / 1024
        record(f"Font {name}", PASS, f"{size_kb:.0f} KB")
    else:
        record(f"Font {name}", FAIL, f"not found at {path}")

# ═══════════════════════════════════════════════════════════════════════════════
# 4. Database Tables
# ═══════════════════════════════════════════════════════════════════════════════
print("\n=== 4. Database Tables ===")

required_tables = [
    "rag_sessions",
    "rag_turns",
    "rag_documents",
    "rag_document_chunks",
    "diagnostic_reports",
]

try:
    from database.connection import get_connection, release_connection
    conn = get_connection()
    cursor = conn.cursor()

    for table in required_tables:
        try:
            cursor.execute(
                "SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = %s)",
                (table,),
            )
            exists = cursor.fetchone()[0]
            if exists:
                # Get row count
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count = cursor.fetchone()[0]
                record(f"Table '{table}'", PASS, f"exists ({count} rows)")
            else:
                record(f"Table '{table}'", FAIL, "does not exist")
        except Exception as e:
            record(f"Table '{table}'", FAIL, str(e))

    cursor.close()
    release_connection(conn)
except Exception as e:
    for table in required_tables:
        record(f"Table '{table}'", FAIL, f"DB connection failed: {e}")

# ═══════════════════════════════════════════════════════════════════════════════
# Summary
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
passed = sum(1 for _, s, _ in results if s == PASS)
failed = sum(1 for _, s, _ in results if s == FAIL)
print(f"RESULTS: {passed} passed, {failed} failed, {len(results)} total")
print("=" * 60)

if failed:
    print("\nFailed tests:")
    for name, status, detail in results:
        if status == FAIL:
            print(f"  - {name}: {detail}")
    sys.exit(1)
else:
    print("\nAll tests passed!")
    sys.exit(0)
