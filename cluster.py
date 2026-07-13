import argparse, json, torch, open_clip, exifread
from PIL import Image
from datetime import datetime
import numpy as np
from sklearn.cluster import DBSCAN
from tqdm import tqdm

INPUT = "data/stage1_survivors.json"
OUTPUT = "data/stage2_clusters.json"

def get_timestamp(path):
    try:
        with open(path, 'rb') as f:
            tags = exifread.process_file(f, details=False)
            dt = tags.get('EXIF DateTimeOriginal')
            if dt:
                return datetime.strptime(str(dt), "%Y:%m:%d %H:%M:%S")
    except Exception:
        pass
    return None

def assign_themes(model, tokenizer, embeddings, themes):
    text_tokens = tokenizer([f"a photo of {t}" for t in themes])
    with torch.no_grad():
        text_features = model.encode_text(text_tokens).numpy()
    text_features = text_features / np.linalg.norm(text_features, axis=1, keepdims=True)

    similarities = embeddings @ text_features.T
    best = similarities.argmax(axis=1)
    return [themes[i] for i in best]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--themes", required=True,
        help="Comma-separated list of themes to tag photos with, "
             "e.g. 'city,nature,family photos,wildlife'"
    )
    args = parser.parse_args()
    themes = [t.strip() for t in args.themes.split(",") if t.strip()]

    with open(INPUT) as f:
        survivors = json.load(f)

    model, _, preprocess = open_clip.create_model_and_transforms(
        'ViT-B-32', pretrained='openai'
    )
    tokenizer = open_clip.get_tokenizer('ViT-B-32')
    model.eval()

    embeddings = []
    for item in tqdm(survivors, desc="Stage 2: embedding"):
        img = preprocess(Image.open(item["path"]).convert("RGB")).unsqueeze(0)
        with torch.no_grad():
            emb = model.encode_image(img).numpy().flatten()
        embeddings.append(emb)
        item["timestamp"] = str(get_timestamp(item["path"]))

    embeddings = np.array(embeddings)
    embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)

    photo_themes = assign_themes(model, tokenizer, embeddings, themes)
    for item, theme in zip(survivors, photo_themes):
        item["theme"] = theme

    # DBSCAN clusters by visual similarity; eps controls how tight a cluster is
    clustering = DBSCAN(eps=0.15, min_samples=2, metric="cosine").fit(embeddings)

    clusters = {}
    for item, label in zip(survivors, clustering.labels_):
        label = int(label)
        clusters.setdefault(label, []).append(item)

    with open(OUTPUT, "w") as f:
        json.dump(clusters, f, indent=2)

    print(f"\n{len(survivors)} photos -> {len(clusters)} clusters "
          f"(label -1 = unclustered singles)")
    print(f"Tagged with themes: {', '.join(themes)}")

if __name__ == "__main__":
    main()
