"""
test_patient_name.py - Test patient name extraction

Su dung:
  python tests/test_patient_name.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.handlers.patient_handler import _extract_patient_name

def test_patient_name_extraction():
    test_cases = [
        # (input, expected_output)
        ("bạn biết bệnh nhân Vo Xuan Nhat Bao Long", "Vo Xuan Nhat Bao Long"),
        ("tìm bệnh nhân Nguyễn Văn A", "Nguyễn Văn A"),
        ("cho tôi biết bệnh nhân Tran Thi Mai", "Tran Thi Mai"),
        ("xem thông tin bệnh nhân Pham Thi Lan", "Pham Thi Lan"),
        ("bệnh nhân A000801", "A000801"),
        ("bn Nguyen Van Tuan", "Nguyen Van Tuan"),
        ("patient LIDC-IDRI-0072", "LIDC-IDRI-0072"),
        ("Vo Xuan Nhat Bao Long", "Vo Xuan Nhat Bao Long"),
    ]
    
    print("Testing patient name extraction...")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for input_msg, expected in test_cases:
        actual = _extract_patient_name(input_msg)
        
        if actual == expected:
            status = "PASS"
            passed += 1
        else:
            status = "FAIL"
            failed += 1
        
        print(f"{status}: '{input_msg}'")
        print(f"  Expected: '{expected}'")
        print(f"  Actual:   '{actual}'")
        print()
    
    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print(f"Accuracy: {passed/(passed+failed)*100:.1f}%")
    
    return failed == 0

if __name__ == "__main__":
    success = test_patient_name_extraction()
    sys.exit(0 if success else 1)
