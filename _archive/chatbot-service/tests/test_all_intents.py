"""
Test queries cho PACS Chatbot - 10 intent x 10 câu = 100 queries.
Chạy: python tests/test_all_intents.py
"""
import sys, time, json
sys.stdout.reconfigure(encoding='utf-8')

import httpx

BASE = "http://localhost:8001"

TESTS = {
    "SEARCH": [
        "Nguyễn Văn Tuấn nguy cơ bị gì",
        "bệnh nhân nào bị viêm phổi",
        "ca chụp ngực bất thường",
        "kết luận của bệnh nhân Lê Minh Hồng Việt",
        "tìm bệnh nhân Trần Thị Hoa",
        "ca MRI não gần đây",
        "bệnh nhân bị gãy xương",
        "ai bị ung thư phổi",
        "xem báo cáo của Ngô Văn Mạnh Dung",
        "danh sách ca CT ngực",
    ],
    "STATISTICS": [
        "thống kê các ca trong tháng 11",
        "bao nhiêu ca chụp trong hệ thống",
        "số lượng bệnh nhân",
        "thống kê bệnh trong hệ thống",
        "tổng số ca chụp",
        "thống kê tháng 5 năm 2025",
        "bao nhiêu ca MRI",
        "thống kê theo modality",
        "số ca chụp trong năm 2025",
        "thống kê tháng 12",
    ],
    "UNREAD": [
        "các ca chưa đọc",
        "ca chưa có báo cáo",
        "ca chưa xem",
        "chưa có kết luận",
        "ca nào chưa được đọc",
        "danh sách ca pending",
        "ca chưa báo cáo",
        "những ca chưa có kết quả",
        "ca nào chưa đọc",
        "chưa đọc bao gồm những ca nào",
    ],
    "RECENT": [
        "5 ca chụp gần đây",
        "ca gần đây nhất",
        "10 ca mới nhất",
        "ca chụp gần đây",
        "danh sách ca mới",
        "3 ca chụp gần nhất",
        "ca chụp hôm nay",
        "ca mới nhất hệ thống",
        "xem ca gần đây",
        "ca chụp tuần này",
    ],
    "COMPARE": [
        "so sánh Nguyễn Văn A và Trần Thị B",
        "đối chiếu 2 bệnh nhân Long và Hoa",
        "so sánh kết luận của Lê Minh và Ngô Văn",
        "2 bệnh nhân này khác nhau thế nào",
        "so sánh ca CT và MRI của bệnh nhân A",
        "đối chiếu kết quả của bệnh nhân IDC0001 và IDC0002",
        "so sánh phim chụp của 2 ca gần đây",
        "khác nhau giữa ca chụp ngực và bụng",
        "so sánh bệnh nhân nam và nữ",
        "đối chiếu 2 ca ung thư phổi",
    ],
    "TIMELINE": [
        "lịch sử khám của Nguyễn Văn Tuấn",
        "timeline bệnh nhân Lê Minh Hồng Việt",
        "tiến trình bệnh của Ngô Văn Mạnh Dung",
        "lần khám của bệnh nhân Trần Thị Hoa",
        "theo thời gian bệnh nhân IDC0012",
        "lịch sử chụp CT của bệnh nhân A",
        "tiến triển bệnh qua các lần khám",
        "xem lại lịch sử bệnh nhân Long",
        "các lần khám của bệnh nhân này",
        "timeline ca chụp gần đây",
    ],
    "SIMILAR": [
        "ca tương tự với bệnh nhân ung thư phổi",
        "tìm ca giống viêm phổi",
        "bệnh nhân nào giống Nguyễn Văn A",
        "ca tương tự với gãy xương",
        "tìm ca giống nhau",
        "ca nào tương tự với ca CT ngực",
        "bệnh nhân có kết luận giống nhau",
        "ca tương tự với bệnh nhân IDC0001",
        "tìm ca MRI não tương tự",
        "ca nào giống ca chụp gần đây",
    ],
    "EXPLAIN": [
        "giải thích kết luận của Nguyễn Văn Tuấn",
        "cho tôi biết kết luận này có nghĩa gì",
        "kết luận của bệnh nhân Long có ý nghĩa gì",
        "đọc kết quả CT ngực cho tôi",
        "giải thích findings của bệnh nhân Hoa",
        "kết luận phim X-quang có nghĩa là gì",
        "cho tôi biết kết luận MRI não",
        "giải thích kết luận chụp CT phổi",
        "kết quả siêu âm có ý nghĩa gì",
        "đọc báo cáo cho tôi hiểu",
    ],
    "GENERAL": [
        "PACS là gì",
        "CT và MRI khác nhau thế nào",
        "chụp X-quang là gì",
        "siêu âm bụng làm gì",
        "CT ngực có ý nghĩa gì",
        "MRI não phát hiện bệnh gì",
        "chỉ định chụp CT khi nào",
        "phim chụp X-quang đọc như nào",
        "khi nào cần chụp MRI",
        "siêu âm có hại không",
    ],
}


def test_query(question: str) -> dict:
    r = httpx.post(f"{BASE}/api/chat/sessions", json={"title": "Test"}, timeout=10)
    sid = r.json()["id"]

    start = time.time()
    chunks = []
    metadata = None

    with httpx.stream("POST", f"{BASE}/api/chat/sessions/{sid}/messages",
                       json={"message": question}, timeout=120.0) as resp:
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

    return {
        "time": elapsed,
        "answer_len": len(answer),
        "answer_preview": answer[:120].replace("\n", " "),
        "studies": len(metadata.get("studies", [])) if metadata else 0,
        "patients": len(metadata.get("patients", [])) if metadata else 0,
    }


def main():
    total_time = 0
    total_ok = 0
    total_fail = 0
    results_by_intent = {}

    for intent, queries in TESTS.items():
        print(f"\n{'='*70}")
        print(f"  {intent} ({len(queries)} queries)")
        print(f"{'='*70}")

        intent_ok = 0
        intent_time = 0

        for i, q in enumerate(queries, 1):
            try:
                r = test_query(q)
                total_time += r["time"]
                intent_time += r["time"]
                status = "OK" if r["answer_len"] > 20 else "SHORT"
                if status == "OK":
                    intent_ok += 1
                    total_ok += 1
                else:
                    total_fail += 1

                print(f"  {i:2d}. [{status}] {r['time']:5.1f}s | "
                      f"WL:{r['studies']}s/{r['patients']}p | "
                      f"{r['answer_len']:4d}ch | {q}")
                print(f"      → {r['answer_preview'][:100]}...")

            except Exception as e:
                total_fail += 1
                print(f"  {i:2d}. [FAIL] {q}")
                print(f"      → {str(e)[:80]}")

        results_by_intent[intent] = {
            "ok": intent_ok, "total": len(queries),
            "time": intent_time, "avg": intent_time / max(len(queries), 1)
        }

    # Summary
    total = total_ok + total_fail
    print(f"\n{'='*70}")
    print(f"  SUMMARY")
    print(f"{'='*70}")
    print(f"  {'Intent':<15s} {'OK':>4s}  {'Total':>5s} {'Avg':>8s}")
    print(f"  {'-'*35}")
    for intent, stats in results_by_intent.items():
        print(f"  {intent:<15s} {stats['ok']:>4d}  {stats['total']:>5d} {stats['avg']:>8.1f}s")
    print(f"  {'-'*35}")
    print(f"  {'TOTAL':<15s} {total_ok:>4d}  {total:>5d} {total_time/max(total,1):>8.1f}s")
    print(f"  Time: {total_time:.1f}s | Queries: {len(TESTS)} x 10 = {len(TESTS)*10}")


if __name__ == "__main__":
    main()
