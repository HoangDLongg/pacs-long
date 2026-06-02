"""Phan tich reports_data.json"""
import json

data = json.load(open("scripts/reports_data.json", "r", encoding="utf-8"))
print(f"Total reports: {len(data)}")
print(f"Keys: {list(data[0].keys())}")

names = set(r.get("patient_name", "") for r in data)
print(f"Unique patients: {len(names)}")

mods = {}
for r in data:
    m = r.get("modality", "?")
    mods[m] = mods.get(m, 0) + 1
print(f"Modalities: {mods}")

bodies = {}
for r in data:
    b = r.get("body_part", "?")
    bodies[b] = bodies.get(b, 0) + 1
print(f"Body parts: {bodies}")

print(f"\nSample report:")
for k, v in data[0].items():
    val = str(v)[:80]
    print(f"  {k}: {val}")
