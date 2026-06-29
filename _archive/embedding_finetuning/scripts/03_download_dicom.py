# %% [markdown]
# # Download DICOM da dang cho PACS++

# %%
import os, random, zipfile
random.seed(42)

# %%
def collect_fast(base_path, limit=200):
    """Tim nhanh — dung scandir, DUNG NGAY khi du."""
    result = []
    try:
        # Thu scandir truoc (nhanh nhat cho flat folder)
        with os.scandir(base_path) as it:
            for entry in it:
                if entry.is_file() and entry.name.endswith('.dcm'):
                    result.append(entry.path)
                    if len(result) >= limit:
                        return result
    except:
        pass
    
    # Neu khong du, walk vao subfolder (cho nested datasets)
    if len(result) < limit:
        for root, dirs, files in os.walk(base_path):
            dirs[:] = dirs[:20]
            for f in files:
                if f.endswith('.dcm'):
                    result.append(os.path.join(root, f))
                    if len(result) >= limit:
                        return result
    return result

def make_zip(files, out_path, label):
    selected = random.sample(files, min(200, len(files)))
    with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for i, f in enumerate(selected):
            zf.write(f, f"{i:04d}_{os.path.basename(f)}")
    size_mb = os.path.getsize(out_path) / (1024*1024)
    print(f"  -> {label}: {len(selected)} files, {size_mb:.0f} MB")

# %%
# 1. X-RAY
xray_zip = "/kaggle/working/xray_chest_200.zip"
if os.path.exists(xray_zip):
    print("XRAY: da co, SKIP")
else:
    files = collect_fast("/kaggle/input/competitions/siim-acr-pneumothorax-segmentation/stage_2_images", 200)
    make_zip(files, xray_zip, "X-ray")

# %%
# 2. CT BRAIN
print("\nCT BRAIN...")
ct_brain_zip = "/kaggle/working/ct_brain_200.zip"
if os.path.exists(ct_brain_zip):
    print("da co, SKIP")
else:
    files = collect_fast("/kaggle/input/competitions/rsna-intracranial-hemorrhage-detection/rsna-intracranial-hemorrhage-detection/stage_2_train", 200)
    print(f"  Found: {len(files)}")
    if files:
        make_zip(files, ct_brain_zip, "CT Brain")

# %%
# 3. CT ABDOMEN
print("\nCT ABDOMEN...")
ct_abd_zip = "/kaggle/working/ct_abdomen_200.zip"
if os.path.exists(ct_abd_zip):
    print("da co, SKIP")
else:
    files = collect_fast("/kaggle/input/competitions/rsna-2023-abdominal-trauma-detection/train_images", 200)
    print(f"  Found: {len(files)}")
    if files:
        make_zip(files, ct_abd_zip, "CT Abdomen")

# %%
print(f"\nTONG KET:")
for f in sorted(os.listdir("/kaggle/working")):
    if f.endswith('.zip'):
        s = os.path.getsize(f"/kaggle/working/{f}") / (1024*1024)
        print(f"  {f} — {s:.0f} MB")
