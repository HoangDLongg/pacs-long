"""Compare Ollama model speeds."""
import sys, os, time, json, asyncio
sys.stdout.reconfigure(encoding='utf-8')
import httpx

OLLAMA_URL = "http://localhost:11434"
MODELS = ["qwen2.5-coder:7b", "gemma4:e4b"]
PROMPT = "Tóm tắt: Bệnh nhân Nguyễn Văn A, CT ngực phát hiện u phổi phải 3cm. Kết luận: Ung thư phổi giai đoạn II."

async def bench(model: str):
    messages = [
        {"role": "system", "content": "Trả lời ngắn gọn bằng tiếng Việt."},
        {"role": "user", "content": PROMPT}
    ]
    full = ""
    t0 = time.time()
    first_token = None
    async with httpx.AsyncClient(timeout=120.0) as client:
        async with client.stream("POST", f"{OLLAMA_URL}/api/chat",
                                 json={"model": model, "messages": messages, "stream": True,
                                       "options": {"num_predict": 200}}) as resp:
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
    
    total = (time.time() - t0) * 1000
    ft = ((first_token - t0) * 1000) if first_token else 0
    tokens = len(full) // 4
    speed = tokens / (total / 1000) if total > 0 else 0
    
    print(f"\n=== {model} ===")
    print(f"  First token: {ft:.0f}ms")
    print(f"  Total: {total:.0f}ms")
    print(f"  Tokens: ~{tokens}")
    print(f"  Speed: {speed:.1f} tok/s")
    print(f"  Output: {full[:100]}...")

async def main():
    for model in MODELS:
        print(f"\nBenchmarking {model}...")
        await bench(model)

asyncio.run(main())
