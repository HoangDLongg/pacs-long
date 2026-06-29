import httpx, json, asyncio

OLLAMA_URL = "http://localhost:11434"

async def check():
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(f"{OLLAMA_URL}/api/tags")
        data = resp.json()
        print("=== OLLAMA MODELS ===")
        for m in data.get("models", []):
            size_gb = m.get("size", 0) / (1024**3)
            print(f"  {m['name']} - {size_gb:.1f}GB")
        
        resp = await client.get(f"{OLLAMA_URL}/api/ps")
        data = resp.json()
        print("\n=== LOADED MODELS ===")
        models = data.get("models", [])
        if not models:
            print("  (none loaded)")
        for m in models:
            vram = m.get("size_vram", 0) / (1024**3)
            total = m.get("size", 0) / (1024**3)
            print(f"  {m['name']} - VRAM: {vram:.1f}GB / {total:.1f}GB")

asyncio.run(check())
