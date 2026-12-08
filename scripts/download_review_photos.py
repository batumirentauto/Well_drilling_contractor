#!/usr/bin/env python3
"""
Downloads and optimizes strictly review-linked customer photos for all 178 Well Drilling
companies from data/well_drilling.db into site_data/photos/<slug>/*.jpg.

Outputs:
  - site_data/photos/<slug>/*.jpg   (verified JPEG, max 1200px wide, no avatars/broken imgs)
  - site_data/photos_manifest.json  (maps company_id -> review_id/author -> list of /photos/... paths)
"""

import asyncio
import hashlib
import io
import json
import re
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Tuple

import aiohttp
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "well_drilling.db"
INPUT_178 = ROOT / "data" / "gm1_input_178.json"
OUT_PHOTOS = ROOT / "site_data" / "photos"
MANIFEST_PATH = ROOT / "site_data" / "photos_manifest.json"

MAX_PHOTOS_PER_REVIEW = 3
MAX_PHOTOS_PER_COMPANY = 6
CONCURRENCY = 18


def normalize_photo_url(url: str) -> Tuple[str, str]:
    """Return (dedup_base_key, high_res_download_url)."""
    u = (url or "").strip()
    if not u:
        return "", ""
    # Skip user profile avatars (/a-/ or /a/ with w36-h36)
    if "/a-/" in u or "/a/ACg" in u or "=w36-h36" in u or "=s36-" in u:
        return "", ""
    base = re.sub(r"=w\d+-h\d+[^&]*$", "", u)
    base = re.sub(r"=s\d+[^&]*$", "", base)
    hi_res = f"{base}=w1200-h900-k-no" if "googleusercontent.com" in base else u
    return base, hi_res


async def fetch_and_save(
    sem: asyncio.Semaphore,
    session: aiohttp.ClientSession,
    url: str,
    dest: Path,
) -> bool:
    if dest.exists() and dest.stat().st_size > 4000:
        return True
    async with sem:
        for attempt in range(2):
            try:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    if resp.status != 200:
                        continue
                    data = await resp.read()
                    if len(data) < 3500:
                        return False
                    img = Image.open(io.BytesIO(data))
                    img = ImageOps.exif_transpose(img)
                    w, h = img.size
                    if w < 220 or h < 180:
                        return False
                    if img.mode not in ("RGB", "L"):
                        img = img.convert("RGB")
                    elif img.mode == "L":
                        img = img.convert("RGB")
                    if max(w, h) > 1200:
                        img.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    img.save(dest, format="JPEG", quality=82, optimize=True)
                    return True
            except Exception:
                await asyncio.sleep(0.3)
    return False


async def main_async():
    inp = json.loads(INPUT_178.read_text(encoding="utf-8"))
    id_to_slug = {int(x["id"]): x["slug"] for x in inp}
    ids = list(id_to_slug.keys())

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    placeholders = ",".join("?" * len(ids))
    # Load reviews map (company_id, review_id) -> author_name, rating, text
    rev_rows = cur.execute(
        f"SELECT company_id, review_id, author_name, rating, review_text FROM reviews WHERE company_id IN ({placeholders})",
        ids,
    ).fetchall()
    rev_meta: Dict[Tuple[int, str], Dict[str, Any]] = {}
    for r in rev_rows:
        if r["review_id"]:
            rev_meta[(int(r["company_id"]), str(r["review_id"]))] = {
                "author": (r["author_name"] or "").strip(),
                "rating": float(r["rating"]) if r["rating"] is not None else 5.0,
                "text": (r["review_text"] or "").strip(),
            }

    # Load review-linked photos
    photo_rows = cur.execute(
        f"SELECT company_id, review_id, photo_url FROM photos WHERE company_id IN ({placeholders}) AND review_id IS NOT NULL AND review_id != ''",
        ids,
    ).fetchall()
    conn.close()

    # Deduplicate and cap per review & per company
    tasks_spec: List[Tuple[int, str, str, str, str, Path, str]] = []
    seen_per_comp: Dict[int, set] = {}
    cnt_per_comp: Dict[int, int] = {}
    cnt_per_rev: Dict[Tuple[int, str], int] = {}

    for row in photo_rows:
        cid = int(row["company_id"])
        rid = str(row["review_id"])
        meta = rev_meta.get((cid, rid))
        if not meta or meta["rating"] < 4.0:
            continue
        base, hi_url = normalize_photo_url(row["photo_url"])
        if not base or not hi_url:
            continue
        seen_set = seen_per_comp.setdefault(cid, set())
        if base in seen_set:
            continue
        if cnt_per_comp.get(cid, 0) >= MAX_PHOTOS_PER_COMPANY:
            continue
        if cnt_per_rev.get((cid, rid), 0) >= MAX_PHOTOS_PER_REVIEW:
            continue

        seen_set.add(base)
        cnt_per_comp[cid] = cnt_per_comp.get(cid, 0) + 1
        cnt_per_rev[(cid, rid)] = cnt_per_rev.get((cid, rid), 0) + 1

        slug = id_to_slug[cid]
        h = hashlib.md5(base.encode("utf-8")).hexdigest()[:10]
        fname = f"rev_{cnt_per_comp[cid]}_{h}.jpg"
        dest = OUT_PHOTOS / slug / fname
        web_path = f"/photos/{slug}/{fname}"
        tasks_spec.append((cid, slug, rid, meta["author"], hi_url, dest, web_path))

    print(f"Queued {len(tasks_spec)} unique review-linked photos across {len(cnt_per_comp)} companies...")

    sem = asyncio.Semaphore(CONCURRENCY)
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    }
    manifest: Dict[str, Dict[str, Any]] = {}
    ok_count = 0

    async with aiohttp.ClientSession(headers=headers) as session:
        results = await asyncio.gather(
            *[fetch_and_save(sem, session, spec[4], spec[5]) for spec in tasks_spec]
        )

    for spec, ok in zip(tasks_spec, results):
        if not ok:
            continue
        ok_count += 1
        cid, slug, rid, author, _, _, web_path = spec
        comp_entry = manifest.setdefault(slug, {"company_id": cid, "by_review_id": {}, "by_author": {}})
        comp_entry["by_review_id"].setdefault(rid, []).append(web_path)
        if author:
            comp_entry["by_author"].setdefault(author.lower(), []).append(web_path)

    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SUCCESS: Downloaded & optimized {ok_count}/{len(tasks_spec)} review photos across {len(manifest)} companies -> {MANIFEST_PATH}")


if __name__ == "__main__":
    asyncio.run(main_async())
