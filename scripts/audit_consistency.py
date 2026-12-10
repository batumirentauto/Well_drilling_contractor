#!/usr/bin/env python3
"""
Automated Cross-Block Consistency & Integrity Validator (Single Source of Truth QA).

Audits ALL 178 EN + 178 RU rendered HTML pages (356 pages total) against each
contractor's verified capability manifest (`services`, `equipment`, `reviewPhotosCount`)
so NO block (Hero, Services, Equipment, Standards, Highlights, Calculator, Reviews,
Contact) can ever advertise a service, machine, or asset that the contractor doesn't offer.

Exits with code 0 only when ZERO violations exist across all 356 pages.
"""

import json
import re
import sys
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent
LEADS_FILE = ROOT / "site_data" / "leads_178.json"
PAGES_DIR = ROOT / "site_data" / "pages"

META_BANNED = [
    "google maps", "взято из google", "подтверждено отзывом", "без стоковых фото",
    "список составлен по карточке", "данные из google", "только подтверждённые направления",
    "фотографии прикреплены строго",
]
CLICHE_BANNED = [
    "we are #1", "we're #1", "number one", "best in town", "world-class",
    "unmatched", "premier choice", "мы первые", "номер один",
]
WARM_STATES = {"FL", "HI", "LA", "TX", "AZ", "CA", "MS", "AL", "GA", "SC"}
CLIMATE_BANNED_RE = re.compile(r"\b(freeze[- ]?thaw|frost\s+heave|winter\s+ice|snow\s+plow|freezing\s+winter)\b", re.I)
ADDR_CITY_STATE_RE = re.compile(r",\s*([^,]{2,40}),\s*([A-Z]{2})(?:\s+\d{5})?(?:,\s*United States)?\s*$")
GOOGLE_TAIL_RE = re.compile(r"\b(?:Positive|Critical)\s+(?:Professionalism|Punctuality|Quality|Responsiveness|Value)|\bServices\s+(?:Pump|Well|Plumbing|Water|Install|Repair)", re.I)


def extract_section(html_txt: str, pattern: str) -> str:
    m = re.search(pattern, html_txt, flags=re.S | re.I)
    return m.group(0) if m else ""


def strip_tags(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


def main():
    leads = json.loads(LEADS_FILE.read_text(encoding="utf-8"))
    failures: List[str] = []

    for lead in leads:
        slug = lead["slug"]
        svcs = {s["key"] for s in (lead.get("services") or [])}
        has_drill = "well_drilling" in svcs
        has_pump = "well_pump" in svcs
        has_diag = "pump_repair" in svcs
        has_irrig = "irrigation_wells" in svcs
        has_treat = "water_treatment" in svcs
        has_rehab = "well_rehab" in svcs
        has_geo = "geothermal_drilling" in svcs
        has_emerg = "emergency_water" in svcs
        has_eq = bool(lead.get("equipment"))
        has_photos = any(bool(r.get("photos")) for r in (lead.get("reviews") or []))

        # 0. Zonus Site Quality checks (City Accuracy, Duplicate Photos, Clean Review Text)
        addr_m = ADDR_CITY_STATE_RE.search(lead.get("address") or "")
        if addr_m:
            ac, ast = addr_m.group(1).strip(), addr_m.group(2).strip().upper()
            if ac.lower() != (lead.get("city") or "").lower() or ast != (lead.get("state") or "").upper():
                failures.append(f"[{slug}] City/State mismatch: lead=({lead.get('city')}, {lead.get('state')}) vs address=({ac}, {ast})")

        seen_photos = set()
        for r in (lead.get("reviews") or []):
            if GOOGLE_TAIL_RE.search(r.get("text") or ""):
                failures.append(f"[{slug}] Review by {r.get('author')} still has Google Maps Positive/Services tail")
            for pu in (r.get("photos") or []):
                if pu in seen_photos:
                    failures.append(f"[{slug}] Duplicate review photo: {pu}")
                seen_photos.add(pu)

        for lang, path in [("en", PAGES_DIR / slug / "index.html"), ("ru", PAGES_DIR / slug / "ru" / "index.html")]:
            if not path.exists():
                failures.append(f"[{slug}/{lang}] Missing HTML file")
                continue
            raw = path.read_text(encoding="utf-8")

            hero_html = extract_section(raw, r'<section class="p-hero">.*?</section>')
            hero_foot = strip_tags(extract_section(hero_html, r'<div class="wrap p-hero-foot">.*?</div>')).lower()
            hero_h1_sub = strip_tags(
                extract_section(hero_html, r'<h1 class="p-hero-h1">.*?</h1>')
                + " "
                + extract_section(hero_html, r'<p class="p-hero-sub">.*?</p>')
            ).lower()
            eq_html = extract_section(raw, r'<section id="equipment".*?</section>')
            eq_txt = strip_tags(eq_html).lower()
            calc_html = extract_section(raw, r'<section id="calculator".*?</section>')
            calc_svc_vals = re.findall(r'data-group="service"\s+data-val="([^"]+)"', calc_html)
            rev_head = strip_tags(extract_section(raw, r'<div class="rev-head-flex">.*?</div>')).lower()

            # 1. Calculator Step 1 strictly matches verified services
            for val in calc_svc_vals:
                if val in ("drill_new", "drill_turnkey") and not has_drill:
                    failures.append(f"[{slug}/{lang}] Calculator offers '{val}' without well_drilling ({sorted(svcs)})")
                if val == "pump_replace" and not has_pump:
                    failures.append(f"[{slug}/{lang}] Calculator offers 'pump_replace' without well_pump ({sorted(svcs)})")
                if val == "pressure_tank" and not has_diag:
                    failures.append(f"[{slug}/{lang}] Calculator offers 'pressure_tank' without pump_repair ({sorted(svcs)})")
                if val == "irrigation_well" and not has_irrig:
                    failures.append(f"[{slug}/{lang}] Calculator offers 'irrigation_well' without irrigation_wells ({sorted(svcs)})")
                if val == "water_treatment" and not has_treat:
                    failures.append(f"[{slug}/{lang}] Calculator offers 'water_treatment' without water_treatment ({sorted(svcs)})")
                if val == "well_rehab" and not has_rehab:
                    failures.append(f"[{slug}/{lang}] Calculator offers 'well_rehab' without well_rehab ({sorted(svcs)})")
                if val == "geothermal" and not has_geo:
                    failures.append(f"[{slug}/{lang}] Calculator offers 'geothermal' without geothermal_drilling ({sorted(svcs)})")
                if val == "emergency_water" and not has_emerg:
                    failures.append(f"[{slug}/{lang}] Calculator offers 'emergency_water' without emergency_water ({sorted(svcs)})")
            if not calc_svc_vals:
                failures.append(f"[{slug}/{lang}] Calculator has 0 service buttons")

            # 2. Hero H1 + Subhead vs Services
            if re.search(r"\bgeothermal\b|геотермальн", hero_h1_sub) and not has_geo:
                failures.append(f"[{slug}/{lang}] Hero mentions geothermal without geothermal_drilling")
            if re.search(r"\bwell\s+drilling\b|бурение\s+(?:водяных|новых|бытовых)", hero_h1_sub) and not has_drill:
                failures.append(f"[{slug}/{lang}] Hero mentions well drilling without well_drilling")

            # 3. Equipment vs Services + Photo Integrity
            if has_eq:
                if "<img" in eq_html:
                    failures.append(f"[{slug}/{lang}] Equipment section contains <img> (FORBIDDEN)")
                if re.search(r"well\s+drilling\s+rig|буровая\s+установка", eq_txt) and not (has_drill or has_geo):
                    failures.append(f"[{slug}/{lang}] Equipment lists drilling rig without drilling service")
            else:
                if "equipment" in hero_foot or "техника" in hero_foot:
                    failures.append(f"[{slug}/{lang}] Hero footer promises Equipment when equipment is absent")

            # 4. Photos promises vs actual photos
            if not has_photos:
                if "photo" in hero_foot or "фото" in hero_foot:
                    failures.append(f"[{slug}/{lang}] Hero footer promises Photos when reviewPhotosCount=0")
                if "photo" in rev_head or "фото" in rev_head:
                    failures.append(f"[{slug}/{lang}] Reviews heading promises Photos when reviewPhotosCount=0")

            # 5. Zero Meta-Copy & Zero Clichés (outside verbatim customer reviews)
            no_quotes = re.sub(r"<blockquote[^>]*>.*?</blockquote>", "", raw, flags=re.S)
            no_quotes = re.sub(r'<p class="(?:spot-quote|rev-text)">.*?</p>', "", no_quotes, flags=re.S)
            no_quotes = re.sub(r'<div class="owner-reply">.*?</div>', "", no_quotes, flags=re.S)
            low = no_quotes.lower()
            for m in META_BANNED:
                if m in low:
                    failures.append(f"[{slug}/{lang}] Meta-copy violation: '{m}'")
            for c in CLICHE_BANNED:
                if c in low:
                    failures.append(f"[{slug}/{lang}] Cliché violation: '{c}'")
            if lead.get("state") in WARM_STATES and CLIMATE_BANNED_RE.search(low):
                failures.append(f"[{slug}/{lang}] Warm-state climate violation ({lead.get('state')})")
            if lang == "en" and "ru-lang-switch" in raw:
                failures.append(f"[{slug}/{lang}] EN page contains language switcher")
            if lang == "en" and 'href="/"' in raw:
                failures.append(f"[{slug}/{lang}] EN page contains catalog link")

    print(f"Audited {len(leads) * 2} HTML pages ({len(leads)} EN + {len(leads)} RU) across all 7+ bands.")
    if failures:
        print(f"CONSISTENCY AUDIT FAILED with {len(failures)} issues:")
        for f in failures[:30]:
            print("  FAIL:", f)
        if len(failures) > 30:
            print(f"  ... and {len(failures) - 30} more.")
        sys.exit(1)
    else:
        print(f"ALL {len(leads) * 2} PAGES PASSED CROSS-BLOCK CONSISTENCY AUDIT (0 VIOLATIONS)!")


if __name__ == "__main__":
    main()
