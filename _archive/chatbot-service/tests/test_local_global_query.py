"""
Test local_query và global_query từ graph/queries.py.
Chạy: python tests/test_local_global_query.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.stdout.reconfigure(encoding='utf-8')

import networkx as nx
from graph.entities import QueryEntities
from graph.queries import local_query, global_query, _find_patient_by_name, _get_modality_stats

# ── Build a small test graph ──────────────────────────────

def build_test_graph():
    G = nx.MultiDiGraph()
    
    # Patients
    G.add_node("patient:1", node_type='patient', db_id=1, patient_id='P001', name='Nguyễn Văn A', gender='Nam')
    G.add_node("patient:2", node_type='patient', db_id=2, patient_id='P002', name='Trần Thị B', gender='Nữ')
    G.add_node("patient:3", node_type='patient', db_id=3, patient_id='P003', name='Lê Văn C', gender='Nam')
    
    # Studies
    G.add_node("study:10", node_type='study', db_id=10, modality='CT', study_date='2024-05-15', body_part='CHEST', status='REPORTED')
    G.add_node("study:11", node_type='study', db_id=11, modality='MRI', study_date='2024-06-01', body_part='HEAD', status='REPORTED')
    G.add_node("study:12", node_type='study', db_id=12, modality='CT', study_date='2024-05-20', body_part='CHEST', status='REPORTED')
    
    # Reports
    G.add_node("report:100", node_type='report', db_id=100, findings='Khối u phổi phải 3cm', conclusion='Ung thư phổi giai đoạn II', recommendation='Sinh thiết')
    G.add_node("report:101", node_type='report', db_id=101, findings='Não bình thường', conclusion='Không phát hiện bất thường', recommendation='Không')
    G.add_node("report:102", node_type='report', db_id=102, findings='Thâm nhiễm phổi trái', conclusion='Viêm phổi', recommendation='Kháng sinh')
    
    # Diseases
    G.add_node("disease:Ung thư", node_type='disease', name='Ung thư', category='Ung bướu')
    G.add_node("disease:Viêm phổi", node_type='disease', name='Viêm phổi', category='Nhiễm trùng')
    
    # Edges
    G.add_edge("patient:1", "study:10", relation='HAS_STUDY')
    G.add_edge("patient:2", "study:11", relation='HAS_STUDY')
    G.add_edge("patient:3", "study:12", relation='HAS_STUDY')
    G.add_edge("study:10", "report:100", relation='HAS_REPORT')
    G.add_edge("study:11", "report:101", relation='HAS_REPORT')
    G.add_edge("study:12", "report:102", relation='HAS_REPORT')
    G.add_edge("report:100", "disease:Ung thư", relation='MENTIONS_DISEASE')
    G.add_edge("report:102", "disease:Viêm phổi", relation='MENTIONS_DISEASE')
    G.add_edge("patient:1", "disease:Ung thư", relation='HAS_DISEASE')
    G.add_edge("patient:3", "disease:Viêm phổi", relation='HAS_DISEASE')
    
    return G


def test_local_query_disease():
    """Test local_query with disease entities."""
    G = build_test_graph()
    entities = QueryEntities(diseases=['Ung thư'])
    
    result = local_query(G, entities, "bệnh nhân nào bị ung thư?")
    
    assert result['mode'] == 'local', f"Expected mode='local', got '{result['mode']}'"
    assert 'Ung thư' in result['context'], "Context should mention disease"
    assert 'Nguyễn Văn A' in result['context'], "Context should mention patient name"
    assert len(result['studies']) > 0, "Should have studies in worklist"
    print("  [PASS] local_query with disease")


def test_local_query_patient():
    """Test local_query with patient name entities."""
    G = build_test_graph()
    entities = QueryEntities(patient_names=['Nguyễn Văn A'])
    
    result = local_query(G, entities, "kết luận của bệnh nhân Nguyễn Văn A")
    
    assert result['mode'] == 'local'
    assert 'Nguyễn Văn A' in result['context']
    assert len(result['studies']) > 0, "Should have studies"
    assert len(result['patients']) > 0, "Should have patient data"
    print("  [PASS] local_query with patient name")


def test_local_query_body_part():
    """Test local_query with body part entities."""
    G = build_test_graph()
    entities = QueryEntities(body_parts=['CHEST'])
    
    result = local_query(G, entities, "ca chụp ngực")
    
    assert result['mode'] == 'local'
    assert 'CHEST' in result['context']
    print("  [PASS] local_query with body part")


def test_global_query():
    """Test global_query with statistics."""
    G = build_test_graph()
    
    result = global_query(G, "thống kê bệnh trong hệ thống")
    
    assert result['mode'] == 'global'
    assert 'THỐNG KÊ' in result['context']
    assert 'Ung thư' in result['context']
    assert 'Viêm phổi' in result['context']
    print("  [PASS] global_query statistics")


def test_global_query_with_db_stats():
    """Test global_query with DB stats function."""
    G = build_test_graph()
    
    def mock_db_stats(q):
        return {'patients': 100, 'studies': 500, 'reports': 450, 'by_modality': {'CT': 200, 'MRI': 150}}
    
    result = global_query(G, "thống kê hệ thống", db_stats_fn=mock_db_stats)
    
    assert result['mode'] == 'global'
    assert '100' in result['context']
    assert 'CT' in result['context']
    print("  [PASS] global_query with DB stats")


def test_find_patient_by_name():
    """Test _find_patient_by_name helper."""
    G = build_test_graph()
    
    results = _find_patient_by_name(G, "Nguyễn")
    assert len(results) == 1, f"Expected 1 match, got {len(results)}"
    assert results[0][1]['name'] == 'Nguyễn Văn A'
    
    results = _find_patient_by_name(G, "Thị")
    assert len(results) == 1
    assert results[0][1]['name'] == 'Trần Thị B'
    
    results = _find_patient_by_name(G, "Không Tồn Tại")
    assert len(results) == 0
    print("  [PASS] _find_patient_by_name")


def test_modality_stats():
    """Test _get_modality_stats helper."""
    G = build_test_graph()
    
    stats = _get_modality_stats(G)
    assert stats['CT'] == 2, f"Expected CT=2, got {stats.get('CT')}"
    assert stats['MRI'] == 1, f"Expected MRI=1, got {stats.get('MRI')}"
    print("  [PASS] _get_modality_stats")


def test_empty_graph():
    """Test queries with empty graph."""
    G = nx.MultiDiGraph()
    entities = QueryEntities(diseases=['Ung thư'])
    
    result = local_query(G, entities, "test")
    assert result['mode'] == 'local'
    assert result['context'] == '' or 'Không tìm thấy' in result['context']
    
    result = global_query(G, "thống kê")
    assert result['mode'] == 'global'
    print("  [PASS] empty graph handling")


if __name__ == "__main__":
    print("=" * 60)
    print("TEST: local_query & global_query")
    print("=" * 60)
    
    tests = [
        ("Local query - disease", test_local_query_disease),
        ("Local query - patient", test_local_query_patient),
        ("Local query - body part", test_local_query_body_part),
        ("Global query - statistics", test_global_query),
        ("Global query - with DB stats", test_global_query_with_db_stats),
        ("Helper - find patient by name", test_find_patient_by_name),
        ("Helper - modality stats", test_modality_stats),
        ("Edge case - empty graph", test_empty_graph),
    ]
    
    passed = 0
    failed = 0
    for name, test_fn in tests:
        try:
            test_fn()
            passed += 1
        except Exception as e:
            print(f"  [FAIL] {name}: {e}")
            failed += 1
    
    print("=" * 60)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("=" * 60)
