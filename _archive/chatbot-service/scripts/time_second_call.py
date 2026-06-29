"""Time the SECOND call (model already loaded)."""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend-v2"))
sys.stdout.reconfigure(encoding='utf-8')

import asyncio, json, httpx

async def main():
    query = "kết luận của bệnh nhân Long"
    
    # Warm up embedding model
    print("=== Warming up embedding model ===")
    from core.embeddings import EmbeddingModel
    t0 = time.time()
    EmbeddingModel.encode_query("test")
    print(f"  First encode: {(time.time()-t0)*1000:.0f}ms (includes model load)")
    
    # Second encode
    print("\n=== Second encode (cached) ===")
    t0 = time.time()
    vec = EmbeddingModel.encode_query(query)
    print(f"  Encode: {(time.time()-t0)*1000:.0f}ms")
    
    # Build context
    print("\n=== Build context ===")
    from main_simple import build_context
    t0 = time.time()
    context, patients, studies = build_context(query)
    print(f"  Context: {(time.time()-t0)*1000:.0f}ms ({len(context)} chars)")
    
    # LLM (model already loaded from warmup)
    print("\n=== Ollama LLM (cached) ===")
    ctx = context[:3000]
    messages = [
        {"role": "system", "content": "Trả lời ngắn gọn."},
        {"role": "user", "content": f"{ctx}\n\nCâu hỏi: {query}"}
    ]
    full = ""
    t0 = time.time()
    first_token = None
    async with httpx.AsyncClient(timeout=60.0) as client:
        async with client.stream("POST", "http://localhost:11434/api/chat",
                                 json={"model": "qwen2.5-coder:7b", "messages": messages, "stream": True}) as resp:
            async for line in resp.aiter_lines():
                if line.strip():
                    try:
                        data = json.loads(line)
                        if "message" in data and "content" in data["message"]:
                            chunk = data["message"]["content"]
                            if first_token is None:
                                first_token = time.time()
                            full += chunk
                    except json.JSONDecodeError:
                        continue
    
    total = (time.time()-t0)*1000
    ft = (first_token - t0)*1000 if first_token else 0
    tokens = len(full)//4
    
    print(f"  First token: {ft:.0f}ms")
    print(f"  Total: {total:.0f}ms")
    print(f"  Tokens: ~{tokens}")
    print(f"  Speed: {tokens/(total/1000):.0f} tok/s")
    
    print("\n=== TOTAL (second call) ===")
    print(f"  Embedding: ~{(time.time()-t0)*1000:.0f}ms (cached)")

asyncio.run(main())
