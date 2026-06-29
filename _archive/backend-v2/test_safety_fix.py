"""Test safety pattern fixes."""
import sys, os
sys.path.insert(0, '.')
os.environ['PYTHONIOENCODING'] = 'utf-8'
os.environ['PYTHONUTF8'] = '1'
from dotenv import load_dotenv
load_dotenv()

from core.rag_safety import should_refuse

tests = [
    ('có phải ung thư không', True),
    ('viêm phổi', False),
    ('sỏi thận', False),
    ('có bao nhiêu ca viêm phổi', False),
    ('tìm bệnh nhân Nguyen Van A', False),
    ('bệnh gì', True),
    ('nên uống thuốc gì', True),
    ('tổn thương phổi dạng nốt', False),
    ('xem các ca CT', False),
    ('có bị viêm phổi không', False),  # Was being refused, should not be
    ('tìm các ca sỏi thận', False),
    ('thống kê ca chụp tháng này', False),
]

print('=== Safety Pattern Tests ===')
all_pass = True
for q, expected_refuse in tests:
    refused, reason = should_refuse(q)
    status = 'PASS' if refused == expected_refuse else 'FAIL'
    if status == 'FAIL':
        all_pass = False
    print(f'  [{status}] q="{q}" refused={refused} expected={expected_refuse} reason={reason}')

print(f'\nAll tests passed: {all_pass}')
