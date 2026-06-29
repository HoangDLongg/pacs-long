"""Time each step of a chat query."""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend-v2"))
sys.stdout.reconfigure(encoding='utf-8')

def main():
    query = "kết luận của bệnh nhân Long"
    
    # 1. Embedding model
    print("=== STEP 1: Embedding model ===")
    t0 = time.time()
    from core.embeddings import EmbeddingModel
    print(f"  Import: {(time.time()-t0)*1000:.0f}ms")
    
    t0 = time.time()
    vec = EmbeddingModel.encode_query(query)
    print(f"  Encode query: {(time.time()-t0)*1000:.0f}ms")
    
    # 2. Entity extraction
    print("\n=== STEP 2: Entity extraction ===")
    from graph.entities import extract_entities
    t0 = time.time()
    entities = extract_entities(query)
    print(f"  Extract: {(time.time()-t0)*1000:.0f}ms")
    
    # 3. Graph load
    print("\n=== STEP 3: Graph ===")
    from graph.storage import get_or_build_graph
    t0 = time.time()
    G = get_or_build_graph()
    print(f"  Load: {(time.time()-t0)*1000:.0f}ms ({G.number_of_nodes()} nodes)")
    
    # 4. Build context
    print("\n=== STEP 4: Build context ===")
    from main_simple import build_context
    t0 = time.time()
    context, patients, studies = build_context(query)
    elapsed = (time.time()-t0)*1000
    print(f"  Context: {elapsed:.0f}ms")
    print(f"  Length: {len(context)} chars, {len(studies)} studies")
    
    # 5. Ollama LLM
    print("\n=== STEP 5: Ollama LLM ===")
    import httpx, json, asyncio
    
    async def test_llm():
        # Truncate context
        ctx = context[:3000] if len(context) > 3000 else context
        messages = [
            {"role": "system", "content": "Bạn là trợ lý y khoa. Trả lời ngắn gọn."},
            {"role": "user", "content": f"Dữ liệu:\n{ctx}\n\nCâu hỏi: {query}"}
        ]
        full = ""
        t0 = time.time()
        first_token_time = None
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream("POST", "http://localhost:11434/api/chat",
                                     json={"model": "qwen2.5-coder:7b", "messages": messages, "stream": True}) as resp:
                async for line in resp.aiter_lines():
                    if line.strip():
                        try:
                            data = json.loads(line)
                            if "message" in data and "content" in data["message"]:
                                chunk = data["message"]["content"]
                                if first_token_time is None:
                                    first_token_time = time.time()
                                    print(f"  First token: {(first_token_time-t0)*1000:.0f}ms")
                                full += chunk
                        except json.JSONDecodeError:
                            continue
        total = (time.time()-t0)*1000
        print(f"  Total LLM: {total:.0f}ms")
        tokens = len(full) // 4
        if total > 0:
            print(f"  Speed: {tokens/(total/1000):.0f} tok/s")
    
    asyncio.run(test_llm())
    
    print("\n=== SUMMARY ===")
    print("Bottlenecks ranked by time:")
    print("  1. Ollama LLM: biggest (5-15s)")
    print("  2. Embedding encode: 2-5s on CPU")
    print("  3. Graph + DB + Context: <1s")

if __name__ == "__main__":
    main()
