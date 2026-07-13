# Photo Curation Agent — Complete Build Guide

An end-to-end pipeline that scans your laptop's photo library, filters out technically poor shots, clusters the rest into thematic albums, and uses Claude to pick the best photos and write album titles — cost-effectively, by only sending survivors to the API.

**Architecture recap:**
1. Local technical filtering (free) — blur, exposure, duplicates
2. Local thematic clustering (free) — CLIP embeddings + EXIF metadata
3. Claude vision scoring (cheap, ~$10-15 for a whole library) — composition/quality judgment + album naming
4. Output — curated album folders + optional HTML gallery
5. (Optional) Mobile companion app to browse results

Build and test each stage on a **small test folder (50-100 photos)** before running your full library. Every stage below tells you what to check before moving on.

---

## Prerequisites

```bash
mkdir photo-curator && cd photo-curator
python3 -m venv venv
source venv/bin/activate   # on Windows: venv\Scripts\activate

pip install opencv-python-headless pillow imagehash exifread numpy scikit-learn hdbscan open-clip-torch torch anthropic tqdm
```

You'll also need an Anthropic API key (from console.anthropic.com) for Stage 3:

```bash
export ANTHROPIC_API_KEY="your-key-here"
```

Create this folder structure:

```
photo-curator/
  scan.py          # Stage 1
  cluster.py       # Stage 2
  score.py         # Stage 3
  generate.py      # Stage 4
  data/            # intermediate JSON outputs go here
  test_photos/     # your 50-100 photo test set
```

---

## Stage 1: Local Technical Filtering

Goal: throw out blurry, badly exposed, and duplicate/near-duplicate shots — for free, on your laptop.

See `scan.py`. Tunable constants: `PHOTO_DIR`, `BLUR_THRESHOLD`, `DUPLICATE_HASH_DISTANCE`.

**Run it:**
```bash
python scan.py
```

**Check before moving on:** Open `data/stage1_survivors.json` and spot-check 10-15 of the survivors and 10-15 of the rejects (you can log rejects too if you want to tune thresholds). If good photos are getting cut, lower `BLUR_THRESHOLD`. If obvious duplicates are surviving, lower `DUPLICATE_HASH_DISTANCE`.

---

## Stage 2: Thematic Clustering

Goal: group survivors into "albums" using visual similarity (CLIP embeddings) plus timestamp — all local, no API cost. Also tags each photo with a theme from a list you provide.

See `cluster.py`. Run with a `--themes` flag:

```bash
python cluster.py --themes "city,nature,family photos,wildlife"
```

**Check before moving on:** Open `data/stage2_clusters.json` and eyeball a few clusters — do the grouped photos actually look like they're from the same event/theme? If clusters feel too broad, lower `eps` in the script. If too fragmented, raise `eps`. This is the parameter most worth tuning by hand.

---

## Stage 3: Claude Vision Scoring

Goal: for each cluster, ask Claude to pick the best 1-3 photos and suggest an album title — using the Batch API to keep cost low (~50% discount, 24hr turnaround).

See `score.py`.

**Run it:**
```bash
python score.py
```

**Check batch status / retrieve results** (run this after a few minutes — small batches often finish quickly):

```bash
python check_batch.py
```

**Cost check:** With Haiku 4.5 pricing and resized ~1000px images, expect roughly 1,300-1,500 input tokens per photo. A cluster of 10 photos with a short output costs a fraction of a cent. Your whole library should land in the $10-15 range total — check your Anthropic console usage page to confirm as you scale up from the test set.

---

## Stage 4: Output Generation

Goal: turn the JSON results into something you can actually look at — curated album folders and an HTML gallery, with best picks highlighted.

See `generate.py`. Optionally filter to a single theme:

```bash
python generate.py --theme "nature"
```

**Run it, then open `curated_albums/gallery.html`** in a browser to review the results end to end before running on your full library.

---

## Running on your full library

Once the pipeline checks out on your test folder:
1. Change `PHOTO_DIR` in `scan.py` to your real photo directory
2. Run `scan.py` → `cluster.py --themes "..."` → `score.py` → wait for batch → `check_batch.py` → `generate.py`
3. For very large libraries (20,000+ photos), consider running Stage 1 in chunks (by year or folder) so you're not holding everything in memory at once

---

## Stage 5 (Optional): Mobile Companion App

Once the pipeline works locally, wrap the *output* — not the processing — in a mobile app so you can browse curated albums on your phone. Processing stays on your laptop; the phone just displays results.

**5.1 — Scaffold the app**
```bash
npx create-expo-app photo-albums-app
cd photo-albums-app
npx expo install expo-image
```

**5.2 — Set up Supabase**
- Create a free project at supabase.com
- Create two tables: `albums` (id, title, created_at) and `photos` (id, album_id, image_url, is_best_pick)
- Enable Supabase Storage and create a bucket for the curated images

**5.3 — Upload script**
Extend `generate.py` to also push each curated album's photos to Supabase Storage and insert rows into `albums`/`photos` instead of (or in addition to) writing local folders. Use the `supabase-py` client:
```bash
pip install supabase
```

**5.4 — Build two screens**
- **Albums list**: query the `albums` table, show as a grid of cover photos
- **Album detail**: query `photos` where `album_id` matches, display in a scrollable gallery, with `is_best_pick` photos shown first/larger

**5.5 — Iterate**
Once this works, natural next additions: pull-to-refresh to re-sync after a new curation run, a "re-run curation" trigger, or push notifications when a new batch finishes processing.

---

## Summary of what you'll have learned
- Classical computer vision (blur/exposure detection) — Stage 1
- Embedding-based clustering — Stage 2
- Claude's vision API + Batch API for cost control — Stage 3
- A working local Python pipeline you fully understand — Stages 1-4
- React Native + Expo + Supabase, applied to a real dataset — Stage 5
