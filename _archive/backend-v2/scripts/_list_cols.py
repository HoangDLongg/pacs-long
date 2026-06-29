"""Tim collections co nhieu patients"""
from idc_index import IDCClient
client = IDCClient()

q = """
    SELECT collection_id, Modality, COUNT(DISTINCT PatientID) as patients
    FROM index
    WHERE Modality IN ('MR', 'CT', 'CR', 'DX')
    GROUP BY collection_id, Modality
    HAVING COUNT(DISTINCT PatientID) >= 5
    ORDER BY patients DESC
    LIMIT 40
"""
r = client.sql_query(q)
print(f"{'Collection':<35} {'Mod':<4} {'Patients':>8}")
print("-" * 50)
for _, row in r.iterrows():
    print(f"{row['collection_id']:<35} {row['Modality']:<4} {row['patients']:>8}")
