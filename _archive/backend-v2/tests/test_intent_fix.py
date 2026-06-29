"""
test_intent_fix.py - Test intent classification fixes

Su dung:
  python tests/test_intent_fix.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.intent_classifier import IntentClassifier, INTENT_LIST_STUDIES, INTENT_STATISTICAL, INTENT_GENERAL, INTENT_SEMANTIC

def test_intent_fixes():
    classifier = IntentClassifier()
    
    test_cases = [
        # LIST_STUDIES tests
        ("cho toi xem 10 ca chup trong thang 5", INTENT_LIST_STUDIES),
        ("cho xem 10 ca chụp", INTENT_LIST_STUDIES),
        ("liệt kê 5 ca chụp", INTENT_LIST_STUDIES),
        ("xem danh sách ca chụp", INTENT_LIST_STUDIES),
        
        # STATISTICAL tests
        ("tháng nào có nhiều ca chụp nhất", INTENT_STATISTICAL),
        ("tháng 5 có bao nhiêu ca chụp", INTENT_STATISTICAL),
        ("bao nhiêu ca chụp trong tháng 5", INTENT_STATISTICAL),
        
        # GENERAL tests
        ("PACS là gì?", INTENT_GENERAL),
        ("chào bạn", INTENT_GENERAL),
        ("hello", INTENT_GENERAL),
        ("bạn là ai", INTENT_GENERAL),
        
        # SEMANTIC tests (should remain SEMANTIC)
        ("tìm báo cáo về bệnh phổi", INTENT_SEMANTIC),
        ("viêm phổi có bao nhiêu ca", INTENT_STATISTICAL),  # This should be STATISTICAL
    ]
    
    print("Testing intent classification fixes...")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for message, expected_intent in test_cases:
        result = classifier.classify(message)
        actual_intent = result.intent
        
        if actual_intent == expected_intent:
            status = "PASS"
            passed += 1
        else:
            status = "FAIL"
            failed += 1
        
        print(f"{status}: '{message}'")
        print(f"  Expected: {expected_intent}")
        print(f"  Actual:   {actual_intent}")
        if actual_intent != expected_intent:
            print(f"  Debug:    {result.debug}")
        print()
    
    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print(f"Accuracy: {passed/(passed+failed)*100:.1f}%")
    
    return failed == 0

if __name__ == "__main__":
    success = test_intent_fixes()
    sys.exit(0 if success else 1)
