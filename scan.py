import os, json, cv2, imagehash
from PIL import Image
from pathlib import Path
from tqdm import tqdm

PHOTO_DIR = "test_photos"          # change to your real library path later
OUTPUT = "data/stage1_survivors.json"

BLUR_THRESHOLD = 100.0             # lower = blurrier; tune after inspecting your data
DUPLICATE_HASH_DISTANCE = 5        # how similar counts as "near-duplicate"

def blur_score(path):
    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return None
    return cv2.Laplacian(img, cv2.CV_64F).var()

def exposure_ok(path):
    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return False
    hist = cv2.calcHist([img], [0], None, [256], [0, 256]).flatten()
    total = hist.sum()
    # reject if >40% of pixels are near-black or near-white (blown out / crushed)
    dark = hist[:15].sum() / total
    bright = hist[240:].sum() / total
    return dark < 0.4 and bright < 0.4

def main():
    files = [str(p) for p in Path(PHOTO_DIR).rglob("*")
             if p.suffix.lower() in [".jpg", ".jpeg", ".png", ".heic"]]

    results = []
    seen_hashes = []

    for path in tqdm(files, desc="Stage 1: filtering"):
        try:
            score = blur_score(path)
            if score is None or score < BLUR_THRESHOLD:
                continue
            if not exposure_ok(path):
                continue

            img_hash = imagehash.phash(Image.open(path))
            is_dup = any(img_hash - h <= DUPLICATE_HASH_DISTANCE for h in seen_hashes)
            if is_dup:
                continue
            seen_hashes.append(img_hash)

            results.append({"path": path, "blur_score": score})
        except Exception as e:
            print(f"Skipping {path}: {e}")

    os.makedirs("data", exist_ok=True)
    with open(OUTPUT, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\n{len(files)} photos scanned -> {len(results)} survived Stage 1")

if __name__ == "__main__":
    main()
