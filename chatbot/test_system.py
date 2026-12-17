import os
import sys
import asyncio
import logging

# Ensure proper paths
sys.path.insert(0, os.path.dirname(__file__))
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend-v2"))

from utils.database import init_db
from utils.models import get_embedding_model, get_knowledge_graph
from hybrid.retriever import hybrid_search
from hybrid.context_cases import build_context
from hybrid.llm_stream import ask_groq_stream, ask_gemini_stream, SYSTEM_PROMPT

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger("Test")

async def test_hybrid_retriever():
    print("\n" + "="*50)
    print("🧪 TEST 1: HYBRID RETRIEVER (Dense + Sparse + RRF)")
    print("="*50)
    
    test_queries = [
        "tổn thương phổi kẽ",       # Ngữ nghĩa y khoa
        "BN-001234",                # Cụm từ chính xác (ID bệnh nhân nếu có)
        "bất thường cột sống"       # Semantic + Keyword
    ]
    
    for q in test_queries:
        print(f"\n🔍 Query: '{q}'")
        results = hybrid_search(q, top_k=3)
        if not results:
            print("  ❌ Không tìm thấy kết quả.")
        for i, r in enumerate(results, 1):
            print(f"  {i}. [Score: {r['score']:.4f}] BN: {r['patient_name']} | Nguồn: {r.get('method', 'RRF')}")
            if r.get('conclusion'):
                print(f"     => {r['conclusion'][:150]}...")


async def test_build_context():
    print("\n" + "="*50)
    print("🧪 TEST 2: ROUTER & CONTEXT BUILDER")
    print("="*50)
    
    test_queries = [
        "liệt kê các ca chụp gần đây",
        "có bệnh nhân nguyễn văn nào chụp mri không"
    ]
    
    for q in test_queries:
        print(f"\n🔍 Query: '{q}'")
        context, patients, studies = build_context(q)
        print(f"  ✅ Context dài {len(context)} ký tự.")
        print(f"  ✅ Trích xuất được {len(patients)} bệnh nhân và {len(studies)} ca chụp.")
        if context:
            print("  [Mẩu Context Đầu Tiên]:")
            print("  " + "\n  ".join(context.split('\n')[:5]))


async def test_llms():
    print("\n" + "="*50)
    print("🧪 TEST 3: LLM GENERATION (Groq & Gemini)")
    print("="*50)
    
    # Giả lập context RAG
    mock_context = """
    CA CHỤP BẤT THƯỜNG (2 ca):
    - [2024-05-12] Nguyễn Văn A (BN-123) - X-Quang Phổi
      Kết luận: Hình ảnh mờ đỉnh phổi phải, nghi ngờ tổn thương lao. Đề nghị chụp thêm CT.
    - [2024-05-15] Trần Thị B (BN-456) - MRI Sọ Não
      Kết luận: Thoái hóa não nhẹ rải rác, không thấy khối u hay xuất huyết.
    """
    
    question = "Hãy tóm tắt ngắn gọn tình trạng bất thường của bệnh nhân Nguyễn Văn A và gợi ý hướng xử lý."
    user_msg = f"=== DỮ LIỆU PACS ===\n{mock_context}\n===\n\nCâu hỏi: {question}"
    
    # 3.1 Test Groq
    print("\n🤖 [Groq - qwen/qwen3-32b]")
    print(f"Hỏi: {question}\nĐáp: ", end="", flush=True)
    try:
        async for chunk in ask_groq_stream(user_msg):
            print(chunk, end="", flush=True)
        print("\n  ✅ Groq OK.")
    except Exception as e:
        print(f"\n  ❌ Lỗi Groq: {e}")

    # 3.2 Test Gemini
    print("\n🤖 [Gemini - gemini-2.5-flash]")
    print(f"Hỏi: {question}\nĐáp: ", end="", flush=True)
    try:
        async for chunk in ask_gemini_stream(question, mock_context):
            print(chunk, end="", flush=True)
        print("\n  ✅ Gemini OK.")
    except Exception as e:
        print(f"\n  ❌ Lỗi Gemini: {e}")


async def main():
    print("Khởi tạo hệ thống...")
    init_db()
    get_embedding_model()
    get_knowledge_graph()
    
    await test_hybrid_retriever()
    await test_build_context()
    await test_llms()

if __name__ == "__main__":
    asyncio.run(main())
