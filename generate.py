import argparse, json, os, shutil

parser = argparse.ArgumentParser()
parser.add_argument(
    "--theme",
    help="Only include photos tagged with this theme (as assigned by cluster.py --themes)"
)
args = parser.parse_args()

with open("data/stage2_clusters.json") as f:
    clusters = json.load(f)
with open("data/stage3_albums.json") as f:
    albums = json.load(f)

OUTPUT_DIR = "curated_albums"
os.makedirs(OUTPUT_DIR, exist_ok=True)

html_rows = []

for entry in albums:
    cluster_id = entry["cluster_id"].replace("cluster-", "")
    raw = entry["result"].strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        continue

    title = result.get("album_title", f"Album {cluster_id}")
    best_indices = result.get("best_indices", [])
    photos = clusters.get(cluster_id, [])

    album_folder_name = title.replace(" ", "_")
    album_folder = os.path.join(OUTPUT_DIR, album_folder_name)

    best_thumbs, other_thumbs = [], []
    for idx, photo in enumerate(photos):
        if args.theme and photo.get("theme") != args.theme:
            continue
        src = photo["path"]
        os.makedirs(album_folder, exist_ok=True)
        dst = os.path.join(album_folder, os.path.basename(src))
        shutil.copy2(src, dst)
        rel_path = os.path.join(album_folder_name, os.path.basename(src))

        is_best = idx in best_indices
        width = 300 if is_best else 150
        badge = '<div>&#9733; best pick</div>' if is_best else ''
        thumb = (
            f'<a href="{rel_path}" target="_blank">'
            f'<div style="display:inline-block;text-align:center;margin:4px">'
            f'<img src="{rel_path}" width="{width}">{badge}</div></a>'
        )
        (best_thumbs if is_best else other_thumbs).append(thumb)

    thumbs = best_thumbs + other_thumbs
    if thumbs:
        html_rows.append(f'<h3>{title}</h3><div>{"".join(thumbs)}</div>')

with open(os.path.join(OUTPUT_DIR, "gallery.html"), "w") as f:
    f.write("<html><body>" + "".join(html_rows) + "</body></html>")

print(f"Curated albums written to {OUTPUT_DIR}/ — open gallery.html to review")
