import os
import sys
import asyncio

sys.path.insert(0, os.path.dirname(__file__))
from hybrid.context_cases import build_context
from hybrid.llm_stream import ask_groq_stream

async def test_intents():
    print("="*50)
    print("🧪 TEST 4: INTENT 'EXPLAIN' (Giải thích)")
    print("="*50)
    
    query_explain = "giải thích kết quả khám của bệnh nhân Trần Thị B"
    print(f"\n🔍 Query: '{query_explain}'")
    ctx_exp, _, _ = build_context(query_explain)
    print("  ✅ Context Rút trích:")
    for line in ctx_exp.split('\n')[:8]:
        print("    " + line)
    
    print("\n🤖 [Groq] Đang giải thích...")
    user_msg_exp = f"=== DỮ LIỆU PACS ===\n{ctx_exp}\n===\n\nCâu hỏi: {query_explain}"
    async for chunk in ask_groq_stream(user_msg_exp):
        print(chunk, end="", flush=True)


    print("\n\n" + "="*50)
    print("🧪 TEST 5: INTENT 'COMPARE' (So sánh)")
    print("="*50)
    
    query_compare = "so sánh kết quả chụp của bệnh nhân Nguyễn Văn A và Trần Thị B"
    print(f"\n🔍 Query: '{query_compare}'")
    ctx_comp, _, _ = build_context(query_compare)
    print("  ✅ Context Rút trích:")
    for line in ctx_comp.split('\n')[:15]:
        print("    " + line)
        
    print("\n🤖 [Groq] Đang so sánh...")
    user_msg_comp = f"=== DỮ LIỆU PACS ===\n{ctx_comp}\n===\n\nCâu hỏi: {query_compare}"
    async for chunk in ask_groq_stream(user_msg_comp):
        print(chunk, end="", flush=True)
    print()

if __name__ == "__main__":
    asyncio.run(test_intents())
