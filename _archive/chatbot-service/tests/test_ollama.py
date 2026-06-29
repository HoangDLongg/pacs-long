import httpx, time, json
start = time.time()
r = httpx.post('http://localhost:11434/api/chat', json={
    'model': 'qwen2.5-coder:7b',
    'messages': [{'role': 'user', 'content': 'Xin chao'}],
    'stream': False,
    'options': {'num_predict': 50}
}, timeout=120.0)
elapsed = time.time() - start
resp = r.json()
print(f'Time: {elapsed:.1f}s')
print(f'Response: {resp["message"]["content"][:200]}')
