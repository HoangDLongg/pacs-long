#!/usr/bin/env python3
"""Download DejaVu Sans fonts for Vietnamese PDF support."""
import os
import sys
import urllib.request
import zipfile
import io

# Đường dẫn đến thư mục fonts
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FONTS_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), "fonts")

# URL tải font DejaVu
FONT_URL = "https://github.com/dejavu-fonts/dejavu-fonts/releases/download/version_2_37/dejavu-fonts-ttf-2.37.zip"

# Các font cần thiết
NEEDED_FONTS = ["DejaVuSans.ttf", "DejaVuSans-Bold.ttf"]


def download_fonts():
    """Tải và giải nén font DejaVu."""
    # Tạo thư mục fonts nếu chưa có
    os.makedirs(FONTS_DIR, exist_ok=True)
    
    # Kiểm tra font đã tồn tại chưa
    existing = os.listdir(FONTS_DIR)
    if all(f in existing for f in NEEDED_FONTS):
        print(f"✓ Fonts already exist in {FONTS_DIR}")
        for f in NEEDED_FONTS:
            print(f"  - {f}")
        return True
    
    print(f"Downloading DejaVu fonts from GitHub...")
    print(f"URL: {FONT_URL}")
    
    try:
        # Tải file zip
        response = urllib.request.urlopen(FONT_URL)
        zip_data = response.read()
        print(f"  Downloaded {len(zip_data)} bytes")
        
        # Giải nén
        with zipfile.ZipFile(io.BytesIO(zip_data)) as zf:
            for name in zf.namelist():
                basename = os.path.basename(name)
                if basename in NEEDED_FONTS:
                    print(f"  Extracting {basename}...")
                    with zf.open(name) as src:
                        font_path = os.path.join(FONTS_DIR, basename)
                        with open(font_path, "wb") as dst:
                            dst.write(src.read())
        
        # Kiểm tra kết quả
        final_fonts = os.listdir(FONTS_DIR)
        if all(f in final_fonts for f in NEEDED_FONTS):
            print(f"\n✓ Fonts installed successfully to {FONTS_DIR}")
            for f in NEEDED_FONTS:
                size = os.path.getsize(os.path.join(FONTS_DIR, f))
                print(f"  - {f} ({size:,} bytes)")
            return True
        else:
            print("\n✗ Some fonts are missing!")
            return False
            
    except Exception as e:
        print(f"\n✗ Error downloading fonts: {e}")
        print("\nManual installation:")
        print(f"  1. Download: {FONT_URL}")
        print(f"  2. Extract DejaVuSans.ttf and DejaVuSans-Bold.ttf to:")
        print(f"     {FONTS_DIR}")
        return False


if __name__ == "__main__":
    success = download_fonts()
    sys.exit(0 if success else 1)
