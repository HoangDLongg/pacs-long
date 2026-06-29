import subprocess
import sys
import os

os.chdir(r"E:\HoangDucLong_javisai\pacs_rag_system\backend-v2")
result = subprocess.run(
    [r".\venv\Scripts\python.exe", "-m", "pytest", "tests\\test_chat_accuracy.py", "-v", "--tb=short"],
    capture_output=True, text=True, encoding="utf-8", errors="replace"
)
with open("test_output.txt", "w", encoding="utf-8") as f:
    f.write(result.stdout)
    if result.stderr:
        f.write("\nSTDERR:\n" + result.stderr)
    f.write(f"\nExit code: {result.returncode}\n")
print("Done! Check test_output.txt")
