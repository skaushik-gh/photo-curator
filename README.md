# Photo Curator

A local-first pipeline that scans a photo library, throws out the technically bad shots (blurry, badly exposed, duplicates), clusters the rest into thematic albums, and uses Claude's vision API to pick the best photos per album and write a title — all for roughly $10-15 in API cost for an entire library.

Processing runs on your machine; only the survivors of local filtering are ever sent to the API, and they're sent in resized, batched form to keep cost down.

## How it works

| Stage | Script | What it does | Cost |
|---|---|---|---|
| 1 | `scan.py` | Rejects blurry, over/under-exposed, and near-duplicate photos (Laplacian variance, histogram check, perceptual hashing) | Free |
| 2 | `cluster.py` | Groups survivors into clusters by visual similarity (CLIP embeddings + DBSCAN) and EXIF timestamp, tags each with a theme you provide | Free |
| 3 | `score.py` / `check_batch.py` | Sends each cluster to Claude (Batch API) to pick the best 1-3 photos and suggest an album title | ~$10-15 for a full library |
| 4 | `generate.py` | Builds curated album folders and an HTML gallery, best picks highlighted | Free |
| 5 | *(optional)* | Mobile companion app (Expo + Supabase) to browse the results on your phone | — |

Full walkthrough, including how to tune each stage's thresholds: [`docs/build-guide.md`](docs/build-guide.md).

## Setup

```bash
git clone https://github.com/skaushik-gh/photo-curator.git
cd photo-curator
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY="your-key-here"   # needed for Stage 3
```

Put a small test set (50-100 photos) in `test_photos/` before pointing this at a real library.

## Usage

```bash
python scan.py                                   # Stage 1: filter
python cluster.py --themes "city,nature,family"  # Stage 2: cluster + tag
python score.py                                  # Stage 3: submit batch to Claude
python check_batch.py                            # Stage 3: poll/retrieve results (run after a few minutes)
python generate.py                               # Stage 4: build albums + gallery.html
```

Open `curated_albums/gallery.html` to review. Once the pipeline checks out on your test set, point `PHOTO_DIR` in `scan.py` at your real library and re-run.

For libraries of 20,000+ photos, run Stage 1 in chunks (by year or folder) rather than all at once.

## Project structure

```
photo-curator/
  scan.py              # Stage 1: technical filtering
  cluster.py            # Stage 2: clustering + theme tagging
  score.py               # Stage 3: submit Claude batch
  check_batch.py          # Stage 3: retrieve batch results
  generate.py              # Stage 4: build curated albums + gallery
  requirements.txt
  docs/
    build-guide.md       # full stage-by-stage build/tuning guide
  data/                  # intermediate JSON (gitignored)
  curated_albums/        # output (gitignored)
```

## Requirements

- Python 3.9+
- An [Anthropic API key](https://console.anthropic.com) for Stage 3

## License

MIT — see [LICENSE](LICENSE).
