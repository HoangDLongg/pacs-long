import os
import sys
import asyncio

# Setup path
sys.path.insert(0, os.path.dirname(__file__))
from utils.database import init_db
from utils.models import get_knowledge_graph
from graph.query_processor import process_query
from graph.entities import QueryEntities
from graph.queries import local_query
from hybrid.context_cases import build_context

async def test_graph_vs_hybrid():
    init_db()
    G = get_knowledge_graph()
    
    query = "thống kê số ca thoái hóa cột sống thắt lưng"
    print(f"\n[QUERY]: {query}")
    
    # 1. Thuần Graph (Giống main_simple)
    pq = process_query(query)
    entities = QueryEntities(diseases=pq.diseases, body_parts=pq.body_parts,
                             patient_names=pq.patient_names, modalities=pq.modalities,
                             month=pq.month, year=pq.year)
    graph_res = local_query(G, entities, query, search_fn=None)
    print("\n--- KẾT QUẢ THUẦN GRAPH (Graph RAG) ---")
    print(graph_res.get('context', 'Không có'))
    
    # 2. Hybrid Toàn diện (Graph + PDF + Hybrid Vector/BM25)
    context, patients, studies = build_context(query)
    print("\n--- KẾT QUẢ TÍCH HỢP MỚI (build_context) ---")
    print("Độ dài context:", len(context))
    print("Mẩu context:")
    print("\n".join(context.split('\n')[:15]))
    
if __name__ == "__main__":
    asyncio.run(test_graph_vs_hybrid())
