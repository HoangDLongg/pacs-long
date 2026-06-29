import httpx, json
r = httpx.get('http://localhost:11434/api/ps', timeout=5)
data = r.json()
for m in data.get('models', []):
    name = m.get('name', '?')
    size = m.get('size', 0) / 1e9
    vram = m.get('size_vram', 0) / 1e9
    print(f'Model: {name} | Size: {size:.1f}GB | VRAM: {vram:.1f}GB')
