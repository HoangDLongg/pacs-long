"""
Test queries cho chatbot PACS - 10 chức năng khác nhau.
Chạy: python tests/test_queries.py
"""

import sys, os, time, json
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')

import httpx

BASE = "http://localhost:8001"

QUERIES = [
    # 1. Kiến thức chung (không có trong DB)
    ("Kiến thức chung", "PACS là gì?"),

    # 2. Tìm bệnh nhân theo tên
    ("Tìm bệnh nhân", "Nguyễn Văn Tuấn nguy cơ bị gì"),

    # 3. Thống kê theo tháng
    ("Thống kê tháng", "thống kê các ca trong tháng 11"),

    # 4. Ca chưa đọc/chưa có báo cáo
    ("Ca chưa đọc", "các ca chưa có báo cáo"),

    # 5. Ca gần đây
    ("Ca gần đây", "5 ca chụp gần đây nhất"),

    # 6. Tìm theo bệnh
    ("Tìm theo bệnh", "bệnh nhân nào bị viêm phổi"),

    # 7. Tìm theo bộ phận cơ thể
    ("Tìm theo bộ phận", "ca chụp ngực bất thường"),

    # 8. Tìm theo modality
    ("Tìm theo modality", "danh sách ca MRI"),

    # 9. Thống kê chung (global)
    ("Thống kê chung", "bao nhiêu ca chụp trong hệ thống"),

    # 10. So sánh/đa bệnh nhân
    ("So sánh bệnh nhân", "so sánh kết luận của Nguyễn Văn A và Trần Thị B"),
]


def test_query(label: str, question: str):
    print(f"\n{'='*60}")
    print(f"[{label}] {question}")
    print(f"{'='*60}")

    # Create session
    r = httpx.post(f"{BASE}/api/chat/sessions", json={"title": f"Test: {label}"})
    sid = r.json()["id"]

    # Send message
    start = time.time()
    chunks = []
    metadata = None

    with httpx.stream("POST", f"{BASE}/api/chat/sessions/{sid}/messages",
                       json={"message": question},
                       timeout=120.0) as resp:
        for line in resp.iter_lines():
            if not line or not line.startswith("data: "):
                continue
            data = json.loads(line[6:])
            if data.get("type") == "metadata":
                metadata = data
            elif data.get("type") == "chunk":
                chunks.append(data["content"])

    elapsed = time.time() - start
    answer = "".join(chunks)

    # Print results
    print(f"Time: {elapsed:.1f}s")
    print(f"Answer ({len(answer)} chars): {answer[:200]}...")

    if metadata:
        studies = metadata.get("studies", [])
        patients = metadata.get("patients", [])
        print(f"Worklist: {len(studies)} studies, {len(patients)} patients")
        for s in studies[:2]:
            print(f"  - {s.get('patient_name', '?')} | {s.get('modality', '?')} | {s.get('study_date', '?')}")
    else:
        print("Worklist: (none)")

    return elapsed


def main():
    total_time = 0
    results = []

    for label, question in QUERIES:
        try:
            elapsed = test_query(label, question)
            results.append((label, "OK", elapsed))
            total_time += elapsed
        except Exception as e:
            results.append((label, f"FAIL: {e}", 0))
            print(f"ERROR: {e}")

    # Summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    for label, status, elapsed in results:
        print(f"  {label:25s} {status:8s} {elapsed:.1f}s")
    print(f"\nTotal: {total_time:.1f}s | Avg: {total_time/len(QUERIES):.1f}s")


if __name__ == "__main__":
    main()
