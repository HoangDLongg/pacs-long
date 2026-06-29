"""Quick test - 3 queries per intent."""
import sys, time, json
sys.stdout.reconfigure(encoding='utf-8')
import httpx

BASE = "http://localhost:8001"

TESTS = {
    "SEARCH": [
        "Nguyen Van Tuan nguy co bi gi",
        "benh nhan nao bi viem phoi",
        "ca chụp ngực bất thường",
    ],
    "STATISTICS": [
        "thống kê tháng 11",
        "bao nhiêu ca chụp",
        "thống kê bệnh",
    ],
    "UNREAD": [
        "các ca chưa đọc",
        "ca chưa có báo cáo",
        "ca nào chưa được đọc",
    ],
    "RECENT": [
        "5 ca gần đây",
        "ca mới nhất",
        "3 ca gần nhất",
    ],
    "COMPARE": [
        "so sánh Nguyễn Văn A và Trần Thị B",
    ],
    "TIMELINE": [
        "lịch sử khám của Nguyễn Văn Tuấn",
    ],
    "SIMILAR": [
        "ca tương tự viêm phổi",
    ],
    "EXPLAIN": [
        "giải thích kết luận của Nguyễn Văn Tuấn",
    ],
    "GENERAL": [
        "PACS là gì",
        "CT và MRI khác nhau thế nào",
    ],
}

def test_query(q):
    r = httpx.post(f"{BASE}/api/chat/sessions", json={"title": "Test"}, timeout=10)
    sid = r.json()["id"]
    start = time.time()
    chunks, metadata = [], None
    with httpx.stream("POST", f"{BASE}/api/chat/sessions/{sid}/messages",
                       json={"message": q}, timeout=120.0) as resp:
        for line in resp.iter_lines():
            if not line or not line.startswith("data: "): continue
            data = json.loads(line[6:])
            if data.get("type") == "metadata": metadata = data
            elif data.get("type") == "chunk": chunks.append(data["content"])
    elapsed = time.time() - start
    answer = "".join(chunks)
    return elapsed, len(answer), len(metadata.get("studies", [])) if metadata else 0

def main():
    total_time, total_ok = 0, 0
    for intent, queries in TESTS.items():
        print(f"\n--- {intent} ---")
        for q in queries:
            try:
                t, chars, studs = test_query(q)
                total_time += t
                total_ok += 1
                print(f"  OK {t:5.1f}s {chars:4d}ch WL:{studs} | {q}")
            except Exception as e:
                print(f"  FAIL | {q} -> {str(e)[:60]}")
    total = sum(len(v) for v in TESTS.values())
    print(f"\nTotal: {total_ok}/{total} | Time: {total_time:.0f}s | Avg: {total_time/max(total_ok,1):.1f}s")

if __name__ == "__main__":
    main()
