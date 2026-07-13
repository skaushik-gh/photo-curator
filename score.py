import json, base64, os
from anthropic import Anthropic
from PIL import Image
import io

INPUT = "data/stage2_clusters.json"
OUTPUT = "data/stage3_albums.json"
MAX_DIMENSION = 1000   # resize before sending — keeps token cost down

client = Anthropic()

def resize_and_encode(path):
    img = Image.open(path).convert("RGB")
    img.thumbnail((MAX_DIMENSION, MAX_DIMENSION))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode()

def build_request(cluster_id, photos):
    content = []
    for i, p in enumerate(photos):
        content.append({
            "type": "image",
            "source": {"type": "base64", "media_type": "image/jpeg",
                       "data": resize_and_encode(p["path"])}
        })
        content.append({"type": "text", "text": f"Photo {i}"})

    content.append({
        "type": "text",
        "text": (
            "These photos are from the same event/theme. Rank them on "
            "composition, clarity, and how well they capture the moment. "
            "Respond ONLY with JSON: "
            '{"best_indices": [list of top 1-3 photo numbers], '
            '"album_title": "short evocative title", '
            '"reasoning": "one sentence"}'
        )
    })

    return {
        "custom_id": f"cluster-{cluster_id}",
        "params": {
            "model": "claude-haiku-4-5-20251001",
            "max_tokens": 300,
            "messages": [{"role": "user", "content": content}]
        }
    }

def main():
    with open(INPUT) as f:
        clusters = json.load(f)

    requests = [
        build_request(cid, photos)
        for cid, photos in clusters.items()
        if cid != "-1" and len(photos) >= 2   # skip unclustered singles for now
    ]

    print(f"Submitting {len(requests)} cluster batches to Claude...")
    batch = client.messages.batches.create(requests=requests)
    print(f"Batch ID: {batch.id} — check status with batch.id, "
          f"results available within 24h (usually much faster)")

    with open("data/batch_id.txt", "w") as f:
        f.write(batch.id)

if __name__ == "__main__":
    main()
