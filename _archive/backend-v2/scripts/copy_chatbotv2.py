"""
Copy RAGCHATBOTV2 backend to chatbot-service folder.
Run this script from PowerShell.
"""

import os
import shutil

SRC = r"E:\HoangDucLong_javisai\RAGCHATBOTV2\backend"
DST = r"E:\HoangDucLong_javisai\pacs_rag_system\chatbot-service"

# Remove old copy if exists
if os.path.exists(DST):
    shutil.rmtree(DST)

# Copy
shutil.copytree(SRC, DST)

# Count files
count = 0
for root, dirs, files in os.walk(DST):
    count += len(files)

print(f"Copied {count} files from {SRC} to {DST}")
