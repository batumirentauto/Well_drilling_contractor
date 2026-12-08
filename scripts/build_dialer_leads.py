#!/usr/bin/env python3
"""
Selects:
  - 50 top Well Drilling & Pump leads for Askar -> site_data/dialer_leads.json
  - 12 distinct Well Drilling & Pump leads to append to Pavel's dialer -> site_data/pavel_add_12.json
  - 176 unique non-colliding slugs for zonus.co -> site_data/well-slugs.json
    (excluding the 2 slugs already live in water-slugs.json: my-water-guy, tws-well-service-water-systems)
"""

import json
import re
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
LEADS_FILE = ROOT / "site_data" / "leads_178.json"
DB_PATH = ROOT / "data" / "well_drilling.db"
OUT_DIALER = ROOT / "site_data" / "dialer_leads.json"
OUT_PAVEL_12 = ROOT / "site_data" / "pavel_add_12.json"
OUT_SLUGS = ROOT / "site_data" / "well-slugs.json"

WATER_CONFLICT_SLUGS = {"my-water-guy", "tws-well-service-water-systems"}

TZ_META = {
    "EST": ("America/New_York", -5, 1),
    "CST": ("America/Chicago", -6, 2),
    "MST": ("America/Denver", -7, 3),
    "PST": ("America/Los_Angeles", -8, 4),
    "AKST": ("America/Anchorage", -9, 5),
    "HST": ("Pacific/Honolulu", -10, 6),
}

LEGAL_SUFFIX_RE = re.compile(
    r",?\s*\b(?:L\.?L\.?C\.?|Inc\.?|Incorporated|Corp\.?|Corporation|Ltd\.?|Limited|L\.?P\.?|P\.?C\.?|Co\.?)\b\.?",
    re.I,
)


def make_spoken_name(raw_name: str) -> str:
    s = LEGAL_SUFFIX_RE.sub("", raw_name or "").strip(" ,.-&/")
    s = re.sub(r"\s{2,}", " ", s).strip()
    # Keep natural conversational company name (trim overly long SEO tails after '|' or ' - ')
    for sep in (" | ", " - ", " — "):
        if sep in s and len(s.split(sep)[0].strip()) >= 5:
            s = s.split(sep)[0].strip()
    return s or (raw_name or "").strip()


def website_issue_texts(status_type: str, website: str):
    st = (status_type or "no_website").lower()
    if st == "facebook":
        return (
            "Only a Facebook page — no standalone website",
            "Только страница в Facebook — нет отдельного сайта",
        )
    if st == "aggregator":
        return (
            "Listed only on a directory/aggregator — no own site",
            "Только карточка на агрегаторе — нет своего сайта",
        )
    if st == "broken":
        return (
            f"Website ({website}) is down or unreachable",
            f"Сайт ({website}) не открывается / сломан",
        )
    return (
        "No website listed on Google profile",
        "На карточке Google не указан сайт",
    )


def to_dialer_record(lead: Dict[str, Any], db_row: Dict[str, Any], manager: str, idx: int) -> Dict[str, Any]:
    tz = lead.get("timezone") or "EST"
    tz_iana, tz_offset, _ = TZ_META.get(tz, ("America/New_York", -5, 1))
    website = (db_row.get("website") or "").strip()
    ws_status = (db_row.get("website_status_type") or "no_website").strip()
    issue_en, issue_ru = website_issue_texts(ws_status, website)

    revs = lead.get("reviews") or []
    top_rev = revs[0] if revs else {}
    top_author = (top_rev.get("author") or "").strip()
    top_text = (top_rev.get("text") or "").strip()
    if len(top_text) > 220:
        top_text = top_text[:215].rsplit(" ", 1)[0].rstrip(",;:") + "…"

    slug = lead["slug"]
    return {
        "num": idx,
        "index": idx,
        "manager": manager,
        "slug": slug,
        "company": lead["name"],
        "spokenName": make_spoken_name(lead["name"]),
        "owner": (lead.get("ownerName") or "").strip(),
        "phone": lead["phone"],
        "phoneE164": lead["phoneE164"],
        "city": lead.get("city") or "",
        "state": lead.get("state") or "",
        "address": lead.get("address") or "",
        "rating": float(lead.get("rating") or 5.0),
        "reviewCount": int(lead.get("reviewCount") or 0),
        "mapsUrl": lead.get("mapsUrl") or "",
        "website": website,
        "websiteStatus": ws_status,
        "websiteIssueEn": issue_en,
        "websiteIssueRu": issue_ru,
        "timezone": tz,
        "tzIana": tz_iana,
        "tzOffset": tz_offset,
        "zonusUrl": f"https://zonus.co/{slug}",
        "zonusRuUrl": f"https://zonus.co/{slug}/ru",
        "servicesEn": [s["titleEn"] for s in (lead.get("services") or [])[:4]],
        "servicesRu": [s["titleRu"] for s in (lead.get("services") or [])[:4]],
        "topReviewAuthor": top_author,
        "topReviewText": top_text,
        "niche": "well",
        "leadType": "NEW",
    }


def main():
    leads = json.loads(LEADS_FILE.read_text(encoding="utf-8"))

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    db_map = {int(r["id"]): dict(r) for r in conn.execute("SELECT id, website, website_status_type FROM companies").fetchall()}
    conn.close()

    # 1. Write 176 unique non-colliding slugs for zonus.co
    unique_slugs = [l["slug"] for l in leads if l["slug"] not in WATER_CONFLICT_SLUGS]
    OUT_SLUGS.write_text(json.dumps(unique_slugs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 2. Rank eligible callable leads (must have phone, not in conflict slugs)
    eligible = [
        l for l in leads
        if l["slug"] not in WATER_CONFLICT_SLUGS
        and (l.get("phone") or "").strip()
        and (l.get("phoneE164") or "").strip()
    ]

    def quality_score(l: Dict[str, Any]):
        has_owner = 1 if (l.get("ownerName") or "").strip() else 0
        has_photos = 1 if l.get("reviewPhotosCount", 0) > 0 else 0
        has_hl = 1 if len(((l.get("gm1") or {}).get("modules") or [])) >= 2 else 0
        rating = float(l.get("rating") or 0)
        revs = int(l.get("reviewCount") or 0)
        return (has_owner, has_photos, has_hl, rating >= 4.7, min(revs, 150), rating)

    ranked = sorted(eligible, key=quality_score, reverse=True)

    # Top 62 leads: 50 for Askar + 12 for Pavel (zero overlap!)
    askar_raw = ranked[:50]
    pavel_raw = ranked[50:62]

    # Sort each batch by US timezone (ET -> CT -> MT -> PT) for optimal calling progression
    def tz_order(l: Dict[str, Any]):
        tz = l.get("timezone") or "EST"
        return (TZ_META.get(tz, ("", -5, 9))[2], l.get("state") or "", l.get("name") or "")

    askar_raw.sort(key=tz_order)
    pavel_raw.sort(key=tz_order)

    askar_leads = [to_dialer_record(l, db_map.get(int(l["id"]), {}), "askar", i) for i, l in enumerate(askar_raw, start=1)]
    pavel_add_12 = [to_dialer_record(l, db_map.get(int(l["id"]), {}), "pavel", i) for i, l in enumerate(pavel_raw, start=1)]

    OUT_DIALER.write_text(json.dumps({"askar": askar_leads}, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_PAVEL_12.write_text(json.dumps(pavel_add_12, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"SUCCESS:")
    print(f"  - zonus.co unique slugs: {len(unique_slugs)} -> {OUT_SLUGS}")
    print(f"  - Askar dialer leads:    {len(askar_leads)} (with owner: {sum(1 for x in askar_leads if x['owner'])}) -> {OUT_DIALER}")
    print(f"  - Pavel +12 well leads:  {len(pavel_add_12)} (with owner: {sum(1 for x in pavel_add_12 if x['owner'])}) -> {OUT_PAVEL_12}")


if __name__ == "__main__":
    main()
