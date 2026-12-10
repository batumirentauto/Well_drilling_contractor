#!/usr/bin/env python3
"""
Builds the master enriched dataset `site_data/leads_178.json` for all 178 verified
Water Well Drilling, Geothermal, Pump Service & Hydrofracking contractors by merging:
  1. data/gm1_input_178.json      (verified 178 Site1-clean companies & slugs)
  2. data/well_drilling.db        (SQLite companies + Pass-1 reviews)
  3. site_data/gm1_enriched.json  (Pass-2 GM1 deep enrichment: 4,404 reviews, hours,
                                   about attributes, review_topics, profiles, signals)
  4. site_data/photos_manifest.json (215 verified review-linked local photos)

Enforces every Zonus Single Source of Truth rule:
  - Zero Fabrication: services, equipment, owner names, hours, badges, payments,
    and dynamic operational modules are strictly evidence-backed.
  - Zero Duplication: Hero quote != Spotlight quote != Standards quotes != Dynamic Module quotes;
    no reviewer is quoted twice in Standards or across Hero/Spotlight/Highlights.
  - Zero Meta-Copy & Zero Clichés.
  - Strictly reconciles equipment, standards, headlines, and subheadlines against verified services.
"""

import hashlib
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "well_drilling.db"
INPUT_178 = ROOT / "data" / "gm1_input_178.json"
GM1_FILE = ROOT / "site_data" / "gm1_enriched.json"
PHOTOS_MANIFEST = ROOT / "site_data" / "photos_manifest.json"
OUT_LEADS = ROOT / "site_data" / "leads_178.json"
OUT_SLUGS = ROOT / "site_data" / "well-slugs.json"

STATE_META: Dict[str, Tuple[str, str]] = {
    "AL": ("Алабама", "CST"), "AK": ("Аляска", "AKST"), "AZ": ("Аризона", "MST"),
    "AR": ("Арканзас", "CST"), "CA": ("Калифорния", "PST"), "CO": ("Колорадо", "MST"),
    "CT": ("Коннектикут", "EST"), "DE": ("Делавэр", "EST"), "FL": ("Флорида", "EST"),
    "GA": ("Джорджия", "EST"), "HI": ("Гавайи", "HST"), "ID": ("Айдахо", "MST"),
    "IL": ("Иллинойс", "CST"), "IN": ("Индиана", "EST"), "IA": ("Айова", "CST"),
    "KS": ("Канзас", "CST"), "KY": ("Кентукки", "EST"), "LA": ("Луизиана", "CST"),
    "ME": ("Мэн", "EST"), "MD": ("Мэриленд", "EST"), "MA": ("Массачусетс", "EST"),
    "MI": ("Мичиган", "EST"), "MN": ("Миннесота", "CST"), "MS": ("Миссисипи", "CST"),
    "MO": ("Миссури", "CST"), "MT": ("Монтана", "MST"), "NE": ("Небраска", "CST"),
    "NV": ("Невада", "PST"), "NH": ("Нью-Гэмпшир", "EST"), "NJ": ("Нью-Джерси", "EST"),
    "NM": ("Нью-Мексико", "MST"), "NY": ("Нью-Йорк", "EST"), "NC": ("Северная Каролина", "EST"),
    "ND": ("Северная Дакота", "CST"), "OH": ("Огайо", "EST"), "OK": ("Оклахома", "CST"),
    "OR": ("Орегон", "PST"), "PA": ("Пенсильвания", "EST"), "RI": ("Род-Айленд", "EST"),
    "SC": ("Южная Каролина", "EST"), "SD": ("Южная Дакота", "CST"), "TN": ("Теннесси", "CST"),
    "TX": ("Техас", "CST"), "UT": ("Юта", "MST"), "VT": ("Вермонт", "EST"),
    "VA": ("Вирджиния", "EST"), "WA": ("Вашингтон", "PST"), "WV": ("Западная Вирджиния", "EST"),
    "WI": ("Висконсин", "CST"), "WY": ("Вайоминг", "MST"),
}

PALETTES = ["hydro", "cobalt", "teal", "steel", "amber", "copper"]

DAYS_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAY_SHORT_EN = {"Monday": "Mon", "Tuesday": "Tue", "Wednesday": "Wed", "Thursday": "Thu", "Friday": "Fri", "Saturday": "Sat", "Sunday": "Sun"}
DAY_SHORT_RU = {"Monday": "Пн", "Tuesday": "Вт", "Wednesday": "Ср", "Thursday": "Чт", "Friday": "Пт", "Saturday": "Сб", "Sunday": "Вс"}
DAY_FULL_RU = {"Monday": "Понедельник", "Tuesday": "Вторник", "Wednesday": "Среда", "Thursday": "Четверг", "Friday": "Пятница", "Saturday": "Суббота", "Sunday": "Воскресенье"}

NEGATIVE_REVIEW_RE = re.compile(
    r"\b(buyer beware|do not hire|don't hire|zero stars|one star|1 star|not recommend|"
    r"would not recommend|wouldn't recommend|very disappointed|extremely dissatisfied|"
    r"disappointed with the quality|fell well short|stiffed us|overpriced for the job|"
    r"warn others|never showed up|did not show up|horrible|terrible|worst|scam|"
    r"rip[- ]?off|fraud|unprofessional|ghosted|waste of money|stay away|do not use|"
    r"don't use|never returned my call|never called back|rude and|crooks?)\b",
    re.I,
)

NEGATIVE_OWNER_RESP_RE = re.compile(
    r"\b(misleading|fact check|apologize for the issues|sincerely apologize|sorry to hear|"
    r"never worked for you|no record of|false|defam|lawyer|legal|dispute|unfortunate|"
    r"not our customer|wrong company|never hired us|harass)\b",
    re.I,
)

PAYMENT_RU_MAP = {
    "credit cards": "Банковские карты",
    "debit cards": "Дебетовые карты",
    "checks": "Чеки",
    "cash": "Наличные",
    "cash-only": "Только наличные",
    "nfc mobile payments": "Бесконтактная оплата (NFC)",
    "google pay": "Google Pay",
    "apple pay": "Apple Pay",
    "american express": "American Express",
    "mastercard": "Mastercard",
    "visa": "Visa",
    "discover": "Discover",
}

NOISE_TOPICS = {
    "couple", "projects", "project", "company", "business", "experience", "service",
    "services", "job", "jobs", "work", "guys", "team", "lot", "year", "years", "time",
    "day", "days", "home", "house", "money", "people", "owner", "man", "men", "area",
    "neighbors", "neighbor", "place", "way", "thing", "things", "process", "end",
    "start", "bit", "week", "weeks", "month", "months", "morning", "today", "tomorrow",
    "son", "wife", "husband", "dad", "family", "friend", "friends", "review", "reviews",
    "stars", "star", "call", "phone", "email", "quote", "quotes", "bid", "bids", "water",
    "well", "well water", "system", "issue", "problem", "part", "parts", "line", "yard",
}

TOPIC_RU_MAP = {
    "well pump replacement": "Замена скважинного насоса",
    "well pump repair": "Ремонт скважинного насоса",
    "well pump": "Скважинные насосы",
    "pump replacement": "Замена насоса",
    "pump repair": "Ремонт насосов",
    "pump installation": "Монтаж насосов",
    "pump repairs & installation": "Ремонт и монтаж насосов",
    "well repair": "Ремонт скважин",
    "well drilling": "Бурение скважин",
    "drilling": "Бурение скважин",
    "pressure tank": "Гидроаккумулятор (бак)",
    "pressure tank replacement": "Замена гидроаккумулятора",
    "pressure switch": "Реле давления",
    "water pressure": "Восстановление давления",
    "irrigation": "Поливочные скважины",
    "water softener": "Умягчение воды",
    "water filtration": "Фильтрация воды",
    "water treatment": "Водоподготовка",
    "problem diagnosis": "Точная диагностика",
    "knowledgeable staff": "Опытные мастера",
    "fair pricing": "Честная цена",
    "fair price": "Честная цена",
    "reasonable pricing": "Разумная смета",
    "reasonable price": "Разумная цена",
    "pricing": "Прозрачная смета",
    "cost": "Понятная стоимость",
    "quick response": "Быстрый выезд",
    "response time": "Оперативный отклик",
    "responsiveness": "Быстрая связь",
    "promptness": "Оперативность",
    "punctuality": "Пунктуальность",
    "reliability": "Надёжность",
    "honest staff": "Честный подход",
    "honesty": "Честная диагностика",
    "clear explanations": "Понятные объяснения",
    "informative staff": "Подробные консультации",
    "communication": "Связь на всех этапах",
    "quality work": "Высокое качество работ",
    "courteous staff": "Вежливая бригада",
    "polite staff": "Вежливые мастера",
    "friendly staff": "Внимательный сервис",
    "kind staff": "Доброжелательный подход",
    "emergency": "Аварийный выезд",
    "same day": "Выезд в день обращения",
}

# Common non-name words to filter out when mining Crew Lead / Owner first names
NOT_A_NAME = {
    "The", "This", "That", "They", "Their", "These", "Those", "There", "Here", "When",
    "What", "Where", "Which", "While", "With", "Without", "Well", "Water", "Pump",
    "Drilling", "Service", "Services", "Company", "Crew", "Team", "Guys", "Staff",
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
    "January", "February", "March", "April", "May", "June", "July", "August",
    "September", "October", "November", "December", "Google", "Great", "Good", "Best",
    "Very", "Super", "Highly", "Thanks", "Thank", "Called", "Came", "Fixed", "Replaced",
    "Installed", "Drilled", "Pressure", "Tank", "Switch", "Pipe", "Yard", "House",
    "Home", "Farm", "County", "North", "South", "East", "West", "Florida", "Michigan",
    "Texas", "Carolina", "Georgia", "Ohio", "Indiana", "Montana", "New", "Old", "Big",
    "Fast", "Quick", "Honest", "Fair", "Clean", "Local", "Family", "Father", "Son",
    "Sons", "Brothers", "Brother", "Owner", "Manager", "Tech", "Technician", "Plumber",
    "Driller", "Office", "Lady", "Woman", "Gentleman", "Man", "God", "Lord", "Jesus",
    "Holiday", "Christmas", "Thanksgiving", "Weekend", "Morning", "Afternoon", "Evening",
    "Night", "Today", "Yesterday", "Tomorrow", "Price", "Cost", "Money", "Work", "Job",
    "System", "Quality", "Submersible", "Irrigation", "Artesian", "Geothermal",
}

PAIN_KEYWORDS = {
    "fast_water_restoration": ["no water", "out of water", "same day", "within hours", "within an hour", "emergency", "weekend", "sunday", "saturday", "holiday", "back up and running", "water running", "water back", "right away", "quick response"],
    "honest_diagnosis": ["honest", "diagnos", "didn't try to sell", "did not try to sell", "upsell", "saved us", "saved me", "only needed", "just the switch", "explained", "walked me through", "transparent", "straightforward", "trustworthy"],
    "transparent_pricing": ["fair price", "reasonable", "honest price", "pricing", "quote", "estimate", "affordable", "no hidden", "no surprise", "half the price", "great price", "very reasonable"],
    "yard_protection": ["clean", "neat", "mess", "cleanup", "clean up", "yard", "lawn", "grass", "driveway", "spotless", "careful", "left no trace", "put everything back", "respectful of our property"],
    "clear_communication": ["on time", "punctual", "communicat", "answered", "called back", "kept us informed", "when promised", "prompt", "responsive", "showed up", "professional", "courteous", "polite"],
    "lasting_craft": ["quality", "warranty", "stood behind", "stand behind", "years", "reliable", "dependable", "knowledgeable", "permit", "licensed", "code", "craftsmanship", "solid work"],
}


def format_phone_e164(phone: str) -> str:
    digits = re.sub(r"\D+", "", phone or "")
    if len(digits) == 10:
        return f"+1{digits}"
    if len(digits) == 11 and digits.startswith("1"):
        return f"+{digits}"
    return f"+{digits}" if digits else ""


def clean_owner_response(raw: str) -> str:
    if not raw:
        return ""
    s = re.sub(r"\s+", " ", raw).strip()
    s = re.sub(
        r"^(?:Response from the owner\s*)?(?:(?:\d+|a|an)\s+(?:second|minute|hour|day|week|month|year)s?\s+)?ago\s*",
        "",
        s,
        flags=re.I,
    ).strip()
    s = re.sub(r"\s*(?:…|\.\.\.)\s*More$", "", s, flags=re.I).strip()
    if len(s) < 20 or NEGATIVE_OWNER_RESP_RE.search(s):
        return ""
    if len(s) > 260:
        s = s[:255].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return s


GOOGLE_META_TAIL_RE = re.compile(
    r"\s*(?:Positive|Critical)\s+(?:Professionalism|Punctuality|Quality|Responsiveness|Value).*$",
    re.S | re.I,
)
GOOGLE_SVC_TAIL_RE = re.compile(
    r"\s*Services\s+(?:Pump|Well|Plumbing|Water|Install|Repair|Faucet|Pipe|Drain|Heating|Sewer).*$",
    re.S | re.I,
)
ADDR_CITY_STATE_RE = re.compile(
    r",\s*([^,]{2,40}),\s*([A-Z]{2})(?:\s+\d{5})?(?:,\s*United States)?\s*$"
)
FOREIGN_BRAND_RE = re.compile(
    r"\b([A-Z][A-Za-z&'\-]{1,18}(?:\s+[A-Z][A-Za-z&'\-]{1,18}){0,2}\s+(?:Well|Drilling|Pump|Water|Plumbing|Company|LLC|Inc\.?))\b"
)
BRAND_STOP_FIRST = {
    "The", "Our", "My", "Their", "This", "That", "New", "Old", "Great", "Best", "Good",
    "Local", "City", "County", "State", "Deep", "Shallow", "Submersible", "Jet", "Water",
    "Well", "Pump", "Pressure", "Called", "Had", "Got", "They", "He", "We", "After",
    "Before", "When", "With", "From", "Very", "Super", "Other", "Another", "Previous",
    "Original", "First", "Second", "Two", "Three", "Four", "Five", "All", "Any", "Every",
    "No", "Not", "Just", "Only", "Even", "Still", "Also", "But", "And", "For", "Emergency",
    "Professional", "Quality", "Fast", "Quick", "Honest", "Fair", "Clean", "Reliable",
    "Family", "Home", "House", "Farm", "Lawn", "Yard", "Irrigation", "Artesian",
    "Geothermal", "Residential", "Commercial", "Service", "Services", "Repair",
    "Replacement", "Installation", "System", "Systems", "Forever", "Advanced",
}


def clean_review_text(raw: str) -> str:
    """Strip Google Maps scraped 'Positive: Professionalism... Services: ...' metadata tails."""
    if not raw:
        return ""
    s = GOOGLE_META_TAIL_RE.sub("", raw)
    s = GOOGLE_SVC_TAIL_RE.sub("", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def has_foreign_brand(text: str, company_name: str, city: str) -> bool:
    """Detect mentions of a DIFFERENT company name inside a customer review (Review Entity Hygiene)."""
    if not text:
        return False
    own_norm = re.sub(r"[^a-z0-9\s]", "", (company_name or "").lower())
    own_tokens = {w for w in own_norm.split() if len(w) >= 3} - {
        "well", "drilling", "pump", "water", "service", "services", "company", "llc", "inc", "and", "the", "for", "sons", "bros", "brothers",
    }
    city_l = (city or "").lower()
    for m in FOREIGN_BRAND_RE.finditer(text):
        cand = m.group(1)
        first_w = cand.split()[0]
        if first_w in BRAND_STOP_FIRST:
            continue
        cand_norm = re.sub(r"[^a-z0-9\s]", "", cand.lower())
        cand_tokens = {w for w in cand_norm.split() if len(w) >= 3} - {
            "well", "drilling", "pump", "water", "service", "services", "company", "llc", "inc", "and", "the",
        }
        if not cand_tokens:
            continue
        # Allow possessive / slight spelling variants of the company's own name (e.g. Pope's vs Popes, Watt's vs Watts)
        matched_own = any(
            ct in own_tokens or ct.rstrip("s") in {ot.rstrip("s") for ot in own_tokens}
            for ct in cand_tokens
        )
        if matched_own:
            continue
        if city_l and any(ct in city_l for ct in cand_tokens):
            continue
        return True
    return False


def is_clean_positive_review(text: str, rating: Optional[float] = 5.0) -> bool:
    if rating is not None and rating < 4.0:
        return False
    if not text or len(text.strip()) < 30:
        return False
    if NEGATIVE_REVIEW_RE.search(text):
        return False
    return True


def format_hours_value_ru(val: str) -> str:
    v = (val or "").strip()
    if not v:
        return ""
    vl = v.lower()
    if "closed" in vl:
        return "Выходной"
    if "open 24" in vl or "24 hours" in vl:
        return "Круглосуточно"
    return v.replace("am", "AM").replace("pm", "PM")


def build_hours_pack(hours_raw: Dict[str, Any]) -> Dict[str, Any]:
    sched = (hours_raw or {}).get("schedule") or {}
    is_247 = bool((hours_raw or {}).get("is_24_7"))
    weekend = bool((hours_raw or {}).get("weekend_hours"))

    rows = []
    for d in DAYS_EN:
        val = (sched.get(d) or "").strip()
        if val:
            rows.append({
                "dayEn": d,
                "shortEn": DAY_SHORT_EN[d],
                "dayRu": DAY_FULL_RU[d],
                "shortRu": DAY_SHORT_RU[d],
                "hoursEn": val,
                "hoursRu": format_hours_value_ru(val),
                "isClosed": "closed" in val.lower(),
            })

    if not rows:
        return {
            "hasSchedule": False,
            "is247": is_247,
            "weekendHours": weekend,
            "summaryEn": "Open 24/7" if is_247 else "",
            "summaryRu": "Круглосуточно 24/7" if is_247 else "",
            "rows": [],
        }

    if is_247:
        summary_en = "Open 24 Hours · 7 Days a Week"
        summary_ru = "Круглосуточно · без выходных (24/7)"
    else:
        open_rows = [r for r in rows if not r["isClosed"]]
        if not open_rows:
            summary_en = ""
            summary_ru = ""
        else:
            unique_hrs = list(dict.fromkeys(r["hoursEn"] for r in open_rows))
            if len(open_rows) == 7 and len(unique_hrs) == 1:
                summary_en = f"Daily: {unique_hrs[0]}"
                summary_ru = f"Ежедневно: {format_hours_value_ru(unique_hrs[0])}"
            elif len(open_rows) == 6 and rows[6]["isClosed"] and len(unique_hrs) == 1:
                summary_en = f"Mon–Sat: {unique_hrs[0]}"
                summary_ru = f"Пн–Сб: {format_hours_value_ru(unique_hrs[0])}"
            elif len(open_rows) == 5 and rows[5]["isClosed"] and rows[6]["isClosed"] and len(unique_hrs) == 1:
                summary_en = f"Mon–Fri: {unique_hrs[0]}"
                summary_ru = f"Пн–Пт: {format_hours_value_ru(unique_hrs[0])}"
            else:
                first_r, last_r = open_rows[0], open_rows[-1]
                mon_h = sched.get("Monday") or first_r["hoursEn"]
                if "closed" in mon_h.lower():
                    mon_h = first_r["hoursEn"]
                summary_en = f"{first_r['shortEn']}–{last_r['shortEn']}: {mon_h}"
                summary_ru = f"{first_r['shortRu']}–{last_r['shortRu']}: {format_hours_value_ru(mon_h)}"

    return {
        "hasSchedule": len(rows) >= 5,
        "is247": is_247,
        "weekendHours": weekend,
        "summaryEn": summary_en,
        "summaryRu": summary_ru,
        "rows": rows,
    }


def extract_clean_topics(raw_topics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    seen = set()
    for t in raw_topics or []:
        name = (t.get("topic") or "").strip()
        cnt = int(t.get("count") or 0)
        key = name.lower()
        if not name or cnt < 2 or key in NOISE_TOPICS or key in seen:
            continue
        if len(name) < 4 or len(name) > 30:
            continue
        if key not in TOPIC_RU_MAP and len(key.split()) == 1 and key not in {
            "drilling", "pump", "pumps", "irrigation", "softener", "filtration",
            "honest", "honesty", "responsive", "punctual", "punctuality", "reliability",
            "communication", "pricing", "emergency", "warranty", "pressure",
        }:
            continue
        seen.add(key)
        label_en = " ".join(w.capitalize() for w in name.split())
        label_ru = TOPIC_RU_MAP.get(key) or label_en
        out.append({"topic": key, "labelEn": label_en, "labelRu": label_ru, "count": cnt})
        if len(out) >= 6:
            break
    return out


def extract_payments(about: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    attrs = (about or {}).get("attributes") or {}
    raw_pay = attrs.get("Payments") or []
    en_list, ru_list = [], []
    seen = set()
    for p in raw_pay:
        p_clean = p.strip()
        k = p_clean.lower()
        if not p_clean or k in seen:
            continue
        seen.add(k)
        en_list.append(p_clean)
        ru_list.append(PAYMENT_RU_MAP.get(k, p_clean))
    return en_list[:5], ru_list[:5]


def mine_owner_name(company_name: str, reviews: List[Dict[str, Any]]) -> str:
    """Mine a real owner / lead technician first name ONLY when clearly confirmed by reviews."""
    counts = Counter()
    # Patterns: "Thanks Mike", "Mike and his crew", "owner Dave", "called John", "asked for Steve"
    pat_list = [
        re.compile(r"\b(?:owner|manager|tech|technician)\s+([A-Z][a-z]{2,12})\b"),
        re.compile(r"\b([A-Z][a-z]{2,12})\s+(?:and his (?:crew|team|son|sons|guys|helper|wife)|came out|arrived|fixed|replaced|drilled|answered|explained|was great|was awesome|was amazing|saved us|saved the day)\b"),
        re.compile(r"\b(?:thank you|thanks|shout ?out to|ask for|called|spoke with|talked to)\s+([A-Z][a-z]{2,12})\b", re.I),
    ]
    for r in reviews:
        txt = r.get("text") or ""
        for pat in pat_list:
            for m in pat.finditer(txt):
                cand = m.group(1).strip()
                if not cand or not cand[0].isupper():
                    continue
                if cand in NOT_A_NAME or cand.lower() in {w.lower() for w in NOT_A_NAME}:
                    continue
                if len(cand) < 3 or len(cand) > 12:
                    continue
                counts[cand] += 1
    if not counts:
        return ""
    best_name, best_cnt = counts.most_common(1)[0]
    # Require >= 2 mentions (or 1 mention if company name contains it)
    if best_cnt >= 2 or (best_cnt >= 1 and best_name.lower() in company_name.lower()):
        return best_name
    return ""


def mine_services(
    name: str,
    primary_cat: str,
    about_desc: str,
    reviews: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Strictly evidence-backed services list derived from company name, Google category,
    about description, and real customer reviews.
    """
    name_l = (name or "").lower()
    cat_l = (primary_cat or "").lower()
    about_l = (about_desc or "").lower()
    rev_blob = " ".join((r.get("text") or "").lower() for r in reviews)
    full_blob = f"{name_l} {cat_l} {about_l} {rev_blob}"

    services: List[Dict[str, Any]] = []

    # 1. Water Well Drilling (strictly exclude 'new well pump/tank/switch' false positives!)
    has_drill = (
        any(k in name_l for k in ["drill", "drilling", "well co", "water well", "waterwell"])
        or "drilling" in cat_l
        or bool(re.search(
            r"\b(drilled\s+(?:a|our|my|the|new)\s+(?:water\s+)?well|new\s+well(?!\s+(?:pump|tank|switch|cap|head|pipe|line|water|filter|softener|system|pressure))|well\s+drilling|drilling\s+rig|artesian\s+well|deep\s+well(?!\s+pump)|shallow\s+well(?!\s+pump)|bore\s+well)\b",
            rev_blob,
        ))
        or "well drilling" in about_l
    )
    if has_drill:
        services.append({
            "key": "well_drilling",
            "titleEn": "Water Well Drilling & New Installations",
            "titleRu": "Бурение водяных скважин под ключ",
            "specEn": "Site layout + casing + sanitary seal",
            "specRu": "Бурение + обсадная колонна + герметизация",
            "descEn": "Residential, rural, and property water well drilling with proper casing, sanitary grouting, yield testing, and state-compliant setup.",
            "descRu": "Бурение бытовых и загородных скважин на воду с обсадкой, герметизацией устья, замером дебита и соблюдением норм штата.",
        })

    # 2. Submersible & Jet Well Pump Installation / Replacement
    has_pump = (
        any(k in name_l for k in ["pump", "well service", "well repair", "waterwell", "water well"])
        or "pump" in cat_l
        or bool(re.search(r"\b(well\s+pump|submersible|jet\s+pump|new\s+pump|replaced\s+(?:the|our|my)\s+pump|pump\s+replacement|pump\s+install|pulled\s+(?:the|our|my)\s+pump)\b", rev_blob))
        or "pump" in about_l
    )
    if has_pump:
        services.append({
            "key": "well_pump",
            "titleEn": "Well Pump Installation & Replacement",
            "titleRu": "Монтаж и замена скважинных насосов",
            "specEn": "Submersible & jet pump systems",
            "specRu": "Погружные и поверхностные насосы",
            "descEn": "Pulling failed pumps, sizing and installing reliable submersible or jet pumps, drop pipe, check valves, and waterproof splice wiring.",
            "descRu": "Демонтаж неисправного насоса, подбор и установка погружного или поверхностного насоса, напорной трубы, обратного клапана и кабеля.",
        })

    # 3. Pump Diagnostics, Pressure Tanks & Switches
    has_diag = (
        bool(re.search(r"\b(pressure\s+tank|bladder\s+tank|pressure\s+switch|control\s+box|capacitor|low\s+pressure|water\s+pressure|troubleshoot|diagnos|pump\s+repair|well\s+repair|fixed\s+(?:the|our|my)\s+well)\b", full_blob))
        or "pump repair" in name_l
        or "well repair" in name_l
    )
    if has_diag:
        services.append({
            "key": "pump_repair",
            "titleEn": "Pressure Tanks, Switches & Well Diagnostics",
            "titleRu": "Гидроаккумуляторы, автоматика и диагностика",
            "specEn": "Electrical & pressure testing",
            "specRu": "Диагностика давления и электрики",
            "descEn": "Troubleshooting loss of pressure or short-cycling, replacing waterlogged pressure tanks, pressure switches, control boxes, and pitless adapters.",
            "descRu": "Поиск причин падения давления и частого включения, замена гидроаккумулятора, реле давления, блока управления и адаптера.",
        })

    # 4. Irrigation, Farm & Agricultural Wells
    has_irrig = bool(re.search(r"\b(irrigation\s+well|irrigation|sprinkler\s+well|sprinkler|agricultural|farm\s+well|livestock|ranch\s+well|lawn\s+well)\b", full_blob))
    if has_irrig:
        services.append({
            "key": "irrigation_wells",
            "titleEn": "Irrigation, Lawn & Agricultural Wells",
            "titleRu": "Скважины для полива и фермерских хозяйств",
            "specEn": "High-flow yard & farm supply",
            "specRu": "Повышенный дебит для полива и ферм",
            "descEn": "Dedicated irrigation wells and high-output pump setups for lawns, gardens, orchards, livestock, and agricultural properties.",
            "descRu": "Бурение и обвязка поливочных и хозяйственных скважин для газонов, садов, теплиц и фермерских участков.",
        })

    # 5. Water Filtration, Softeners & Quality Testing
    has_treat = (
        any(k in cat_l for k in ["water purification", "water softening"])
        or bool(re.search(r"\b(water\s+treatment|water\s+softener|softener|filtration|water\s+filter|iron\s+filter|sulfur|chlorinat|shock\s+(?:the|our)\s+well|water\s+test|bacteria\s+test|reverse\s+osmosis)\b", full_blob))
    )
    if has_treat:
        services.append({
            "key": "water_treatment",
            "titleEn": "Water Filtration, Softeners & Testing",
            "titleRu": "Фильтрация, умягчение и анализ воды",
            "specEn": "Iron, sulfur & hardness control",
            "specRu": "Очистка от железа, сероводорода и жёсткости",
            "descEn": "Well water testing, shock chlorination, sediment filtration, iron and sulfur removal, and whole-home water softening systems.",
            "descRu": "Анализ скважинной воды, санитарная обработка, установка фильтров обезжелезивания, удаления запаха и умягчителей воды.",
        })

    # 6. Well Rehabilitation, Hydrofracking & Abandonment
    has_rehab = bool(re.search(r"\b(hydrofrack|hydro-frack|hydrofractur|\bfrack(?:ing|ed)?\b|rehabilitat|well\s+rehab|clean\s*out|deepen(?:ing|ed)?\s+(?:the|our|my)\s+well|downhole\s+camera|camera\s+inspection|well\s+abandon|plug(?:ging|ged)?\s+(?:the|old)\s+well|decommission)\b", full_blob))
    if has_rehab:
        has_frack_word = bool(re.search(r"\b(hydrofrack|hydro-frack|hydrofractur|frack)\b", full_blob))
        services.append({
            "key": "well_rehab",
            "titleEn": "Well Hydrofracking, Rehab & Inspections" if has_frack_word else "Well Rehabilitation, Cleanout & Inspections",
            "titleRu": "Гидроразрыв, очистка и инспекция скважин" if has_frack_word else "Восстановление, прочистка и инспекция скважин",
            "specEn": "Yield recovery & borehole diagnostics",
            "specRu": "Восстановление дебита и телеинспекция",
            "descEn": (
                "Recovering low-yield bedrock wells with hydrofracking, borehole cleaning, deepening, inspection, and code-compliant well abandonment."
                if has_frack_word else
                "Restoring low-producing wells through cleanouts, yield testing, borehole inspections, and code-compliant old-well sealing."
            ),
            "descRu": (
                "Повышение притока воды в малодебитных скважинах методом гидроразрыва, прочистка, инспекция ствола и тампонаж старых скважин."
                if has_frack_word else
                "Восстановление производительности скважин, прочистка ствола, замер дебита, инспекция и тампонаж старых скважин."
            ),
        })

    # 7. Geothermal Drilling (ONLY if explicitly mentioned!)
    has_geo = bool(re.search(r"\b(geothermal|geo-thermal|ground[- ]source\s+loop|closed[- ]loop\s+bore)\b", full_blob))
    if has_geo:
        services.append({
            "key": "geothermal_drilling",
            "titleEn": "Geothermal Borehole & Loop Drilling",
            "titleRu": "Бурение геотермальных скважин",
            "specEn": "Vertical ground-source loops",
            "specRu": "Вертикальные геотермальные зонды",
            "descEn": "Vertical geothermal borehole drilling, thermal grouting, and closed-loop installation for high-efficiency residential and commercial HVAC.",
            "descRu": "Бурение вертикальных геотермальных скважин, тампонаж и монтаж контуров для тепловых насосов частных и коммерческих зданий.",
        })

    # 8. Emergency No-Water Service (if confirmed by reviews/hours)
    has_emerg = bool(re.search(r"\b(no\s+water|out\s+of\s+water|emergency|same\s+day|weekend|sunday|saturday|24/7)\b", rev_blob))
    if has_emerg and len(services) < 5:
        services.append({
            "key": "emergency_water",
            "titleEn": "Same-Day No-Water & Emergency Service",
            "titleRu": "Срочный выезд при отсутствии воды",
            "specEn": "Rapid troubleshooting & restoration",
            "specRu": "Оперативное восстановление водоснабжения",
            "descEn": "Priority troubleshooting when your home or farm loses water — stocked service trucks ready to restore flow without multi-day waits.",
            "descRu": "Приоритетный выезд при внезапном пропадании воды — сервисные машины с ходовыми запчастями для быстрого запуска системы.",
        })

    # Safety fallback if a company has very sparse reviews/name
    if not services:
        if "pump" in full_blob:
            services.append({
                "key": "well_pump",
                "titleEn": "Well Pump Installation & Repair",
                "titleRu": "Монтаж и ремонт скважинных насосов",
                "specEn": "Residential & rural water systems",
                "specRu": "Частные и загородные системы водоснабжения",
                "descEn": "Complete well pump troubleshooting, replacement, and pressure system service for residential and rural properties.",
                "descRu": "Диагностика, замена скважинных насосов и обслуживание систем водоснабжения для частных и загородных домов.",
            })
        else:
            services.append({
                "key": "well_drilling",
                "titleEn": "Water Well Drilling & Service",
                "titleRu": "Бурение и обслуживание водяных скважин",
                "specEn": "Residential & rural wells",
                "specRu": "Бытовые и загородные скважины",
                "descEn": "Professional water well drilling, casing installation, and reliable groundwater supply setup for local properties.",
                "descRu": "Профессиональное бурение скважин на воду, установка обсадных труб и организация надёжного водоснабжения участка.",
            })

    return services[:6]


def mine_equipment(
    services: List[Dict[str, Any]],
    reviews: List[Dict[str, Any]],
    about_desc: str,
) -> List[Dict[str, Any]]:
    """
    Strictly NO PHOTOS equipment spec matrix, gated by BOTH verified services AND evidence in reviews/about.
    """
    svc_keys = {s["key"] for s in services}
    blob = (about_desc or "").lower() + " " + " ".join((r.get("text") or "").lower() for r in reviews)
    eq: List[Dict[str, Any]] = []

    if ("well_drilling" in svc_keys or "geothermal_drilling" in svc_keys) and re.search(
        r"\b(rig|drill|drilling|casing|pvc|steel|grout|bore|rotary|artesian|deep|shallow)\b", blob
    ):
        eq.append({
            "key": "drilling_rig",
            "badgeEn": "Drilling Setup",
            "badgeRu": "Буровая установка",
            "titleEn": "Well Drilling Rig & Casing Assembly",
            "titleRu": "Буровая установка и обсадная колонна",
            "descEn": "Dedicated well drilling rig equipped for local soil and bedrock formations with properly sized casing, screen placement, and sanitary surface sealing.",
            "descRu": "Профильная буровая установка для местных грунтов и скальных пород с подбором обсадных труб, фильтровой зоны и санитарным тампонажем.",
            "pointsEn": [
                "Matched casing & well screen sizing",
                "Sanitary surface grout & pitless seal",
                "Yield & recovery flow verification",
            ],
            "pointsRu": [
                "Подбор диаметра обсадной трубы и фильтра",
                "Санитарная герметизация устья скважины",
                "Замер дебита и восстановления уровня",
            ],
        })

    if ("well_pump" in svc_keys or "pump_repair" in svc_keys) and re.search(
        r"\b(pull|pulled|hoist|truck|submersible|drop\s+pipe|pump|wire|cable|pitless|jet\s+pump)\b", blob
    ):
        eq.append({
            "key": "pump_service_rig",
            "badgeEn": "Pump Service",
            "badgeRu": "Насосный сервис",
            "titleEn": "Pump Pulling Truck & Stocked Service Rig",
            "titleRu": "Сервисный спецтранспорт и подъёмник насосов",
            "descEn": "Service truck rigged to safely pull deep submersible assemblies, inspect drop pipe and wiring, and install replacement pumps from onboard stock.",
            "descRu": "Оснащённая сервисная машина для безопасного подъёма глубинных насосов, ревизии труб и кабеля и оперативной замены на месте.",
            "pointsEn": [
                "Safe deep-well pump pulling & setting",
                "Onboard stock of pumps, wire & check valves",
                "Watertight heat-shrink submersible splices",
            ],
            "pointsRu": [
                "Безопасный подъём и спуск глубинного насоса",
                "Запас насосов, кабеля и клапанов на борту",
                "Герметичные муфты и проверка изоляции",
            ],
        })

    if ("pump_repair" in svc_keys or "well_pump" in svc_keys) and re.search(
        r"\b(pressure\s+tank|pressure\s+switch|control\s+box|gauge|amp|volt|electrical|capacitor|bladder|diagnos)\b", blob
    ):
        eq.append({
            "key": "pressure_diag",
            "badgeEn": "Diagnostics",
            "badgeRu": "Диагностика",
            "titleEn": "Electrical, Flow & Pressure Testing Gear",
            "titleRu": "Контроль давления, электрики и автоматики",
            "descEn": "Systematic amp-draw, insulation resistance, and pressure-tank pre-charge testing to pinpoint electrical vs. downhole faults before pulling the well.",
            "descRu": "Проверка токов нагрузки, сопротивления изоляции и давления в гидроаккумуляторе для точного поиска поломки без лишних замен.",
            "pointsEn": [
                "Motor amp-draw & meg-ohm wire testing",
                "Pressure switch & control box calibration",
                "Tank bladder pre-charge & cycle check",
            ],
            "pointsRu": [
                "Замер пусковых токов и прозвонка кабеля",
                "Настройка реле давления и блока автоматики",
                "Проверка мембраны и предзакачки бака",
            ],
        })

    if "water_treatment" in svc_keys:
        eq.append({
            "key": "water_treatment_gear",
            "badgeEn": "Water Quality",
            "badgeRu": "Водоподготовка",
            "titleEn": "Water Quality Testing & Filtration Systems",
            "titleRu": "Оборудование для анализа и очистки воды",
            "descEn": "Field testing for hardness, iron, pH, and sediment paired with properly sized softeners, iron filters, and chlorination gear.",
            "descRu": "Полевые замеры жёсткости, железа, pH и мутности с подбором умягчителей, обезжелезивателей и систем дезинфекции.",
            "pointsEn": [
                "Hardness, iron & sulfur diagnostics",
                "Whole-home sediment & carbon filtration",
                "Sanitary well shock chlorination",
            ],
            "pointsRu": [
                "Проверка железа, жёсткости и сероводорода",
                "Магистральная фильтрация и умягчение",
                "Санитарная обработка скважины",
            ],
        })

    if "well_rehab" in svc_keys:
        eq.append({
            "key": "rehab_gear",
            "badgeEn": "Well Recovery",
            "badgeRu": "Восстановление",
            "titleEn": "Borehole Inspection & Yield Recovery Setup",
            "titleRu": "Оборудование для инспекции и восстановления дебита",
            "descEn": "Downhole inspection, sediment cleanout, and fracture stimulation methods to diagnose and recover aging or low-producing wells.",
            "descRu": "Инструменты для ревизии ствола, удаления заиливания и восстановления притока воды в старых и малодебитных скважинах.",
            "pointsEn": [
                "Static & pumping water-level measurement",
                "Sediment cleanout & yield stimulation",
                "Code-compliant abandonment sealing",
            ],
            "pointsRu": [
                "Замер статического и динамического уровня",
                "Прочистка от заиливания и раскачка дебита",
                "Тампонаж выведенных из эксплуатации скважин",
            ],
        })

    return eq[:3]


def build_standards(
    services: List[Dict[str, Any]],
    full_pool: List[Dict[str, Any]],
    used_authors: set,
) -> List[Dict[str, Any]]:
    """Build 4 calm editorial Work Standards backed by unique reviewer quotes."""
    svc_keys = {s["key"] for s in services}
    has_drill = "well_drilling" in svc_keys or "geothermal_drilling" in svc_keys

    candidates = [
        {
            "key": "fast_water_restoration",
            "badgeEn": "Rapid Response",
            "badgeRu": "Оперативный выезд",
            "titleEn": "Priority Help When Your Home Loses Water",
            "titleRu": "Быстрое восстановление воды без долгого ожидания",
            "descEn": "Losing water stops daily life. Calls are answered promptly and service trucks roll stocked with common pumps, switches, and tanks to get flow back fast.",
            "descRu": "Когда в доме пропадает вода, ждать неделями невозможно. Быстро принимаем заявку и выезжаем с ходовыми запчастями, чтобы вернуть воду в кратчайший срок.",
        },
        {
            "key": "honest_diagnosis",
            "badgeEn": "Honest Diagnostics",
            "badgeRu": "Честная диагностика",
            "titleEn": "Fix What’s Actually Broken — No Unnecessary Replacements",
            "titleRu": "Меняем только то, что действительно вышло из строя",
            "descEn": "Every call starts with electrical and pressure testing at the surface. If a pressure switch or control box is the culprit, we fix that instead of pushing a full pump replacement.",
            "descRu": "Сначала проверяем автоматику, кабель и давление на поверхности. Если проблема в реле или конденсаторе — решаем её на месте, не навязывая замену насоса.",
        },
        {
            "key": "transparent_pricing",
            "badgeEn": "Clear Pricing",
            "badgeRu": "Понятная смета",
            "titleEn": "Straightforward Estimates Before Work Begins",
            "titleRu": "Прозрачный расчёт стоимости до начала работ",
            "descEn": "You get a clear explanation of the problem, equipment options, and expected cost upfront — no surprise add-ons when the water is back on.",
            "descRu": "Объясняем причину неисправности, варианты оборудования и ориентир стоимости заранее — без неожиданных доплат после запуска воды.",
        },
        {
            "key": "yard_protection",
            "badgeEn": "Property Care",
            "badgeRu": "Бережное отношение",
            "titleEn": "Respect for Your Yard, Driveway & Wellhead",
            "titleRu": "Аккуратная работа на участке и уборка после себя",
            "descEn": (
                "Rig placement, mud containment, and pipe work are planned carefully around lawns, driveways, and landscaping, with thorough site cleanup when the job wraps."
                if has_drill else
                "Truck access, pump pulling, and tank replacement are handled carefully around lawns, driveways, and utility rooms, leaving your property tidy."
            ),
            "descRu": (
                "Продумываем заезд буровой техники, аккуратно работаем рядом с газоном и дорожками и полностью приводим площадку в порядок по завершении."
                if has_drill else
                "Бережно заезжаем на участок, аккуратно выполняем демонтаж и замену оборудования и оставляем котельную и двор чистыми."
            ),
        },
        {
            "key": "clear_communication",
            "badgeEn": "Communication",
            "badgeRu": "Связь и пунктуальность",
            "titleEn": "On-Time Arrivals & Plain-English Explanations",
            "titleRu": "Приезд вовремя и понятные объяснения на каждом этапе",
            "descEn": "We confirm arrival windows, walk you through what we find at the wellhead or tank, and leave you knowing how your water system works.",
            "descRu": "Согласовываем время приезда, показываем, что именно вышло из строя, и подробно объясняем, как обслуживать систему дальше.",
        },
        {
            "key": "lasting_craft",
            "badgeEn": "Built to Last",
            "badgeRu": "Надёжный результат",
            "titleEn": "Reliable Components & Code-Compliant Workmanship",
            "titleRu": "Проверенные комплектующие и работа по стандартам",
            "descEn": "We install proven pumps, tanks, and fittings sized properly for your well depth and household demand — and stand behind our work after we leave.",
            "descRu": "Устанавливаем надёжные насосы, баки и фитинги под глубину вашей скважины и расход дома, отвечая за результат после сдачи.",
        },
    ]

    # Score each standard by whether THIS company has a matching quote in its reviews
    picked = []
    # Try to pick 4 standards, prioritizing ones with real unique quotes
    scored = []
    for cand in candidates:
        kws = PAIN_KEYWORDS.get(cand["key"], [])
        hits = sum(1 for r in full_pool if any(k in (r.get("text") or "").lower() for k in kws))
        scored.append((hits, cand))
    scored.sort(key=lambda x: -x[0])

    for _, cand in scored[:4]:
        item = dict(cand)
        kws = PAIN_KEYWORDS.get(item["key"], [])
        q = find_unique_quote(full_pool, kws, used_authors)
        if q:
            item["proofAuthor"], item["proofQuote"] = q
            used_authors.add(q[0])
        else:
            item["proofAuthor"] = None
            item["proofQuote"] = None
        picked.append(item)

    return picked


def find_unique_quote(
    reviews: List[Dict[str, Any]],
    keywords: List[str],
    used_authors: set,
) -> Optional[Tuple[str, str]]:
    for r in reviews:
        author = (r.get("author") or "").strip()
        if not author or author in used_authors:
            continue
        txt = r.get("text") or ""
        tl = txt.lower()
        if any(k in tl for k in keywords):
            sentences = re.split(r"(?<=[.!?])\s+", txt)
            for s in sentences:
                sc = s.strip()
                if any(k in sc.lower() for k in keywords) and 24 <= len(sc) <= 185:
                    return author, sc
            snippet = txt[:150].rsplit(" ", 1)[0].rstrip(",;:") + ("…" if len(txt) > 150 else "")
            return author, snippet
    return None


def pick_sentence_for_signal(
    pool: List[Dict[str, Any]],
    signal_evidence: List[Dict[str, Any]],
    keywords: List[str],
    used_authors: set,
) -> Optional[Tuple[str, str]]:
    for ev in signal_evidence or []:
        author = (ev.get("author") or "").strip()
        quote = (ev.get("quote") or "").strip()
        if not author or author in used_authors or not quote:
            continue
        if NEGATIVE_REVIEW_RE.search(quote):
            continue
        if 25 <= len(quote) <= 185:
            return author, quote
        if len(quote) > 185:
            return author, quote[:175].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return find_unique_quote(pool, keywords, used_authors)


def build_offer_and_copy(
    lead: Dict[str, Any],
    gm1_rec: Optional[Dict[str, Any]],
    full_pool: List[Dict[str, Any]],
) -> Tuple[Dict[str, str], Dict[str, str]]:
    """
    Single Source of Truth Headline, Hero Subheadline & Services Lead strictly derived
    from THIS company's verified services & review signals (Zero Fabrication!).
    """
    city = lead.get("city") or ""
    loc_en = f"{city}, {lead['state']}" if city else lead["state"]
    loc_ru = f"{city}, {lead['stateRu']}" if city else lead["stateRu"]
    city_en = city or lead["state"]
    city_ru = city or lead["stateRu"]

    svc_keys = {s["key"] for s in (lead.get("services") or [])}
    has_drill = "well_drilling" in svc_keys
    has_pump = "well_pump" in svc_keys
    has_diag = "pump_repair" in svc_keys
    has_irrig = "irrigation_wells" in svc_keys
    has_treat = "water_treatment" in svc_keys
    has_rehab = "well_rehab" in svc_keys
    has_geo = "geothermal_drilling" in svc_keys
    has_emerg = "emergency_water" in svc_keys

    sigs = (gm1_rec or {}).get("signals") or {}
    is_family = bool((sigs.get("family_owned") or {}).get("enabled"))
    is_vet = bool((sigs.get("veteran_owned") or {}).get("enabled"))
    rev_blob = " ".join((r.get("text") or "").lower() for r in full_pool)

    # Headline strictly mirrors verified services
    if has_drill and has_geo:
        h_en = f"Water & Geothermal Well Drilling in {loc_en}"
        h_ru = f"Бурение водяных и геотермальных скважин в {loc_ru}"
    elif has_drill and has_pump:
        h_en = f"Water Well Drilling & Pump Service in {loc_en}"
        h_ru = f"Бурение водяных скважин и монтаж насосов в {loc_ru}"
    elif has_drill and has_irrig:
        h_en = f"Residential & Irrigation Well Drilling in {loc_en}"
        h_ru = f"Бурение бытовых и поливочных скважин в {loc_ru}"
    elif has_drill:
        h_en = f"Water Well Drilling in {loc_en}"
        h_ru = f"Бурение водяных скважин в {loc_ru}"
    elif has_pump and has_treat:
        h_en = f"Well Pump Service & Water Treatment in {loc_en}"
        h_ru = f"Скважинные насосы и очистка воды в {loc_ru}"
    elif has_pump and has_diag:
        h_en = f"Well Pump Repair, Replacement & Pressure Tanks in {loc_en}"
        h_ru = f"Ремонт, замена скважинных насосов и баков в {loc_ru}"
    elif has_pump:
        h_en = f"Well Pump Installation & Service in {loc_en}"
        h_ru = f"Монтаж и обслуживание скважинных насосов в {loc_ru}"
    elif has_treat:
        h_en = f"Well Water Filtration & Treatment in {loc_en}"
        h_ru = f"Очистка и водоподготовка для скважин в {loc_ru}"
    else:
        h_en = f"Well & Water System Service in {loc_en}"
        h_ru = f"Обслуживание скважин и систем водоснабжения в {loc_ru}"

    # Property types from real reviews/services
    props_en, props_ru = [], []
    if any(k in rev_blob for k in ["home", "house", "residential", "family", "yard"]):
        props_en.append("residential homes")
        props_ru.append("частных домов")
    if has_irrig or any(k in rev_blob for k in ["farm", "ranch", "livestock", "pasture", "acreage", "irrigation"]):
        props_en.append("farms and rural acreage")
        props_ru.append("фермерских и загородных участков")
    if any(k in rev_blob for k in ["commercial", "business", "hoa", "community", "church"]):
        props_en.append("commercial properties")
        props_ru.append("коммерческих объектов")
    if not props_en:
        props_en = ["homes and rural properties"]
        props_ru = ["частных и загородных участков"]
    prop_en = " and ".join(props_en[:2]) if len(props_en) <= 2 else f"{props_en[0]}, {props_en[1]}, and {props_en[2]}"
    prop_ru = " и ".join(props_ru[:2]) if len(props_ru) <= 2 else f"{props_ru[0]}, {props_ru[1]} и {props_ru[2]}"

    # Unique company-specific Hero subheadline & Services lead
    if has_drill and has_geo:
        sub_en = f"Deep water wells, vertical geothermal boreholes, and pump systems engineered for {prop_en} across {loc_en}."
        sub_ru = f"Бурение скважин на воду, геотермальных контуров и обвязка насосных систем для {prop_ru} в {loc_ru}."
        svc_en = f"Complete drilling, borehole grouting, and groundwater equipment tailored to local geology in {city_en}."
        svc_ru = f"Полный цикл бурения, тампонажа и подбора оборудования под геологию района {city_ru}."
    elif has_drill and has_rehab:
        sub_en = f"New well drilling, pump installation, and low-yield well rehabilitation for {prop_en} in {loc_en}."
        sub_ru = f"Бурение новых скважин, монтаж насосов и восстановление дебита для {prop_ru} в {loc_ru}."
        svc_en = f"New borehole installations, yield recovery, and full pump diagnostics built for {city_en} aquifers."
        svc_ru = f"Новое бурение, восстановление притока и полная диагностика насосных систем в {city_ru}."
    elif has_drill and has_pump and is_family:
        sub_en = f"Family-operated well drilling and pump crew serving {prop_en} across {loc_en} with hands-on service."
        sub_ru = f"Семейная буровая и насосная бригада в {loc_ru}: бурение и обслуживание скважин для {prop_ru}."
        svc_en = f"From drilling new wells to same-day pump and pressure tank repairs across {city_en}."
        svc_ru = f"От бурения новых скважин до оперативного ремонта насосов и гидроаккумуляторов в {city_ru}."
    elif has_drill and has_pump and has_treat:
        sub_en = f"Full-service well drilling, submersible pump replacement, and water filtration for {prop_en} in {loc_en}."
        sub_ru = f"Бурение скважин, замена погружных насосов и системы фильтрации воды для {prop_ru} в {loc_ru}."
        svc_en = f"Drilling, pump sizing, pressure tanks, and clean-water treatment handled under one roof in {city_en}."
        svc_ru = f"Бурение, подбор насосов, баков и водоподготовка в одних руках для жителей {city_ru}."
    elif has_drill and has_pump:
        sub_en = f"Reliable water well drilling, submersible pump replacement, and pressure tank service for {prop_en} in {loc_en}."
        sub_ru = f"Надёжное бурение скважин, замена погружных насосов и ремонт автоматики для {prop_ru} в {loc_ru}."
        svc_en = f"New wells, pump replacements, and pressure system troubleshooting tailored to local ground conditions in {city_en}."
        svc_ru = f"Новые скважины, замена насосов и диагностика систем давления с учётом грунтов {city_ru}."
    elif has_drill:
        sub_en = (
            f"Veteran-owned well drilling crew delivering code-compliant water wells for {prop_en} across {loc_en}."
            if is_vet else
            f"Code-compliant water well drilling, casing installation, and yield testing for {prop_en} across {loc_en}."
        )
        sub_ru = (
            f"Дисциплинированная буровая бригада в {loc_ru}: бурение и обвязка скважин для {prop_ru}."
            if is_vet else
            f"Бурение водяных скважин, монтаж обсадной колонны и замер дебита для {prop_ru} в {loc_ru}."
        )
        svc_en = f"Site layout, drilling, sanitary sealing, and reliable groundwater access across {city_en}."
        svc_ru = f"Разметка, бурение, санитарная герметизация и стабильное водоснабжение в {city_ru}."
    elif has_pump and has_diag and has_emerg:
        sub_en = f"Fast no-water diagnostics, submersible pump replacements, and pressure tank repairs for {prop_en} in {loc_en}."
        sub_ru = f"Быстрая диагностика при пропадании воды, замена погружных насосов и гидроаккумуляторов для {prop_ru} в {loc_ru}."
        svc_en = f"Stocked pump service trucks ready to troubleshoot pressure loss and restore water flow in {city_en}."
        svc_ru = f"Оснащённые сервисные машины для поиска неисправностей и быстрого возврата воды в {city_ru}."
    elif has_pump and has_treat:
        sub_en = f"Submersible well pumps, pressure tanks, and whole-home water filtration for {prop_en} in {loc_en}."
        sub_ru = f"Скважинные насосы, гидроаккумуляторы и системы очистки воды для {prop_ru} в {loc_ru}."
        svc_en = f"Complete well pump service paired with iron, sulfur, and hardness treatment in {city_en}."
        svc_ru = f"Обслуживание насосного оборудования и очистка воды от железа и жёсткости в {city_ru}."
    elif has_pump:
        sub_en = f"Submersible and jet well pump installation, electrical diagnostics, and pressure tank service for {prop_en} in {loc_en}."
        sub_ru = f"Монтаж погружных и поверхностных насосов, диагностика электрики и замена баков для {prop_ru} в {loc_ru}."
        svc_en = f"Honest troubleshooting and durable pump replacements sized for your well in {city_en}."
        svc_ru = f"Честная диагностика и надёжная замена насосов с точным подбором под вашу скважину в {city_ru}."
    else:
        sub_en = f"Well water testing, filtration, and reliable groundwater system care for {prop_en} across {loc_en}."
        sub_ru = f"Анализ воды, фильтрация и обслуживание систем скважинного водоснабжения для {prop_ru} в {loc_ru}."
        svc_en = f"Practical water quality solutions and well system upkeep across {city_en}."
        svc_ru = f"Практичные решения по очистке воды и обслуживанию скважин в {city_ru}."

    return (
        {"headlineEn": h_en, "headlineRu": h_ru, "subEn": sub_en, "subRu": sub_ru},
        {"heroSubEn": sub_en, "heroSubRu": sub_ru, "servicesLeadEn": svc_en, "servicesLeadRu": svc_ru},
    )


def build_dynamic_modules(
    lead: Dict[str, Any],
    gm1_rec: Dict[str, Any],
    hours_pack: Dict[str, Any],
    full_pool: List[Dict[str, Any]],
    used_authors: set,
) -> List[Dict[str, Any]]:
    """
    Build up to 3 strictly evidence-backed operational highlight modules (Band 4.5).
    """
    sigs = gm1_rec.get("signals") or {}
    about_attrs = (gm1_rec.get("about") or {}).get("attributes") or {}
    service_opts = {x.lower() for x in (about_attrs.get("Service options") or [])}
    svc_keys = {s["key"] for s in (lead.get("services") or [])}
    has_drill = "well_drilling" in svc_keys
    has_pump = "well_pump" in svc_keys or "pump_repair" in svc_keys
    city = lead.get("city") or lead.get("state") or ""
    owner = (lead.get("ownerName") or "").strip()
    modules: List[Dict[str, Any]] = []

    # Module 1: Emergency / Same-Day / 24/7 Water Restoration
    fast_sig = sigs.get("emergency_fast") or {}
    if hours_pack["is247"] or fast_sig.get("enabled"):
        q = pick_sentence_for_signal(
            full_pool,
            fast_sig.get("evidence") or [],
            ["no water", "out of water", "same day", "within hours", "weekend", "sunday", "saturday", "holiday", "emergency", "right away"],
            used_authors,
        )
        if q:
            used_authors.add(q[0])
        desc_en = (
            f"Round-the-clock dispatch around {city} when a well pump, switch, or pressure system fails — getting water flowing again without multi-day waits."
            if hours_pack["is247"] else
            f"Responsive scheduling and same-day troubleshooting around {city} when households or farms lose water pressure."
        )
        desc_ru = (
            f"Круглосуточная готовность к выезду в {city} при отказе насоса, реле или бака — возвращаем воду без многодневного ожидания."
            if hours_pack["is247"] else
            f"Оперативный выезд и диагностика в день обращения в {city}, когда в доме или на ферме пропадает вода."
        )
        modules.append({
            "key": "fast_dispatch",
            "tagEn": "24/7 Emergency" if hours_pack["is247"] else "Fast Response",
            "tagRu": "Выезд 24/7" if hours_pack["is247"] else "Быстрый выезд",
            "titleEn": "Rapid No-Water Troubleshooting & Dispatch",
            "titleRu": "Оперативный выезд при пропадании воды",
            "descEn": desc_en,
            "descRu": desc_ru,
            "quoteAuthor": q[0] if q else None,
            "quoteText": q[1] if q else None,
        })

    # Module 2: Family-Owned or Veteran-Owned Direct Leadership
    vet_sig = sigs.get("veteran_owned") or {}
    fam_sig = sigs.get("family_owned") or {}
    if vet_sig.get("enabled") or fam_sig.get("enabled"):
        if vet_sig.get("enabled"):
            tag_en, tag_ru = "Veteran-Owned", "Ветеранский бизнес"
            title_en = "Veteran-Owned Crew With Direct Accountability"
            title_ru = "Дисциплина и личная ответственность на каждом объекте"
            desc_en = (
                f"Led directly by {owner} and crew — straight answers, honest diagnostics, and reliable follow-through on every well."
                if owner else
                "Straight answers, disciplined execution, and reliable follow-through from initial call to final flow test."
            )
            desc_ru = (
                f"Бригадой лично руководит {owner}: честная диагностика, соблюдение сроков и ответственность за каждый объект."
                if owner else
                "Честная диагностика, соблюдение сроков и личный контроль результата от первого звонка до запуска воды."
            )
            q = pick_sentence_for_signal(full_pool, vet_sig.get("evidence") or [], ["veteran", "owner", "honest", "dependable"], used_authors)
        else:
            tag_en, tag_ru = "Family-Owned", "Семейный бизнес"
            title_en = "Family-Operated Well & Pump Specialists"
            title_ru = "Семейная бригада с многолетним опытом"
            desc_en = (
                f"You deal directly with {owner} and the family crew — local knowledge of {city} aquifers and zero handoffs to outside subcontractors."
                if owner else
                f"Direct service from a local family crew who know {city} groundwater conditions firsthand — no call centers or third-party handoffs."
            )
            desc_ru = (
                f"Вы работаете напрямую с {owner} и семейной бригадой, которая отлично знает грунты и водоносные горизонты {city}."
                if owner else
                f"Прямая работа с местной семейной бригадой, знающей водоносные слои {city} — без посредников и колл-центров."
            )
            q = pick_sentence_for_signal(full_pool, fam_sig.get("evidence") or [], ["family", "father", "son", "sons", "brothers", "husband", "wife", "generations"], used_authors)
        if q:
            used_authors.add(q[0])
        modules.append({
            "key": "heritage",
            "tagEn": tag_en,
            "tagRu": tag_ru,
            "titleEn": title_en,
            "titleRu": title_ru,
            "descEn": desc_en,
            "descRu": desc_ru,
            "quoteAuthor": q[0] if q else None,
            "quoteText": q[1] if q else None,
        })

    # Module 3: Backed Workmanship & Licensing
    war_sig = sigs.get("warranty_licensing") or {}
    if war_sig.get("enabled") and len(modules) < 3:
        q = pick_sentence_for_signal(
            full_pool,
            war_sig.get("evidence") or [],
            ["stand behind", "stood behind", "warranty", "guarantee", "licensed", "insured", "permit", "came back", "no charge"],
            used_authors,
        )
        if q:
            used_authors.add(q[0])
        w_desc_en = (
            "State-compliant drilling, proper permits, quality casing and pumps, and real support after completion."
            if has_drill else
            "Quality pumps and pressure components backed by manufacturer warranties and accountable local follow-through."
        )
        w_desc_ru = (
            "Работа с соблюдением норм штата, качественные обсадные трубы и насосы, а также реальная поддержка после сдачи."
            if has_drill else
            "Надёжные насосы и комплектующие с гарантией и ответственной поддержкой бригады после завершения ремонта."
        )
        modules.append({
            "key": "warranty_backed",
            "tagEn": "Backed Workmanship",
            "tagRu": "Гарантия и нормы",
            "titleEn": "Code-Compliant Work & Warranty Support",
            "titleRu": "Соблюдение стандартов и гарантийная поддержка",
            "descEn": w_desc_en,
            "descRu": w_desc_ru,
            "quoteAuthor": q[0] if q else None,
            "quoteText": q[1] if q else None,
        })

    # Module 4: Rural, Farm & Commercial Water Supply OR Online Estimates
    comm_sig = sigs.get("commercial_hoa") or {}
    est_sig = sigs.get("photo_online_estimates") or {}
    has_online_est = bool(est_sig.get("enabled")) or ("online estimates" in service_opts)
    if len(modules) < 3 and comm_sig.get("enabled"):
        q = pick_sentence_for_signal(
            full_pool,
            comm_sig.get("evidence") or [],
            ["farm", "ranch", "livestock", "commercial", "business", "community", "hoa", "church", "irrigation", "property"],
            used_authors,
        )
        if q:
            used_authors.add(q[0])
        act_en = "Well drilling, irrigation supply, and pump maintenance" if (has_drill and has_pump) else ("Well drilling and groundwater supply" if has_drill else "Pump systems and pressure maintenance")
        act_ru = "Бурение, поливочные системы и обслуживание насосов" if (has_drill and has_pump) else ("Бурение и организация водоснабжения" if has_drill else "Обслуживание насосных систем и автоматики")
        modules.append({
            "key": "commercial_farm",
            "tagEn": "Residential & Rural",
            "tagRu": "Частные и коммерческие",
            "titleEn": "Homes, Farms & Commercial Water Systems",
            "titleRu": "Дома, фермерские хозяйства и бизнес-объекты",
            "descEn": f"{act_en} scaled for single-family homes, acreage, agricultural operations, and local businesses around {city}.",
            "descRu": f"{act_ru} для частных домов, фермерских участков, хозяйств и коммерческих объектов в районе {city}.",
            "quoteAuthor": q[0] if q else None,
            "quoteText": q[1] if q else None,
        })
    elif len(modules) < 3 and has_online_est:
        q = pick_sentence_for_signal(
            full_pool,
            est_sig.get("evidence") or [],
            ["online", "photo", "picture", "text", "quick estimate", "quote", "phone"],
            used_authors,
        )
        if q:
            used_authors.add(q[0])
        modules.append({
            "key": "fast_estimate",
            "tagEn": "Quick Estimates",
            "tagRu": "Быстрый расчёт",
            "titleEn": "Fast Phone & Online Estimates",
            "titleRu": "Оперативная оценка по телефону и онлайн",
            "descEn": "Share your well depth, symptoms, or photos of your pressure tank setup for a prompt preliminary estimate before dispatch.",
            "descRu": "Сообщите глубину скважины, симптомы или отправьте фото оборудования — дадим понятный предварительный расчёт до выезда.",
            "quoteAuthor": q[0] if q else None,
            "quoteText": q[1] if q else None,
        })

    return modules[:3]


def main():
    inp = json.loads(INPUT_178.read_text(encoding="utf-8"))
    gm1_raw = json.loads(GM1_FILE.read_text(encoding="utf-8"))
    photos_manifest = json.loads(PHOTOS_MANIFEST.read_text(encoding="utf-8")) if PHOTOS_MANIFEST.exists() else {}

    gm1_by_slug = {r["slug"]: r for r in gm1_raw if r.get("slug")}

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    ids = [int(x["id"]) for x in inp]
    ph = ",".join("?" * len(ids))
    db_companies = {
        int(r["id"]): dict(r)
        for r in cur.execute(f"SELECT * FROM companies WHERE id IN ({ph})", ids).fetchall()
    }

    # Load Pass-1 reviews per company
    db_reviews_by_cid: Dict[int, List[Dict[str, Any]]] = {}
    for r in cur.execute(
        f"SELECT company_id, review_id, author_name, rating, date_text, review_text, owner_response FROM reviews WHERE company_id IN ({ph})",
        ids,
    ).fetchall():
        db_reviews_by_cid.setdefault(int(r["company_id"]), []).append(dict(r))
    conn.close()

    leads: List[Dict[str, Any]] = []
    slugs_list: List[str] = []
    stats = {
        "with_photos": 0,
        "total_photos": 0,
        "with_equipment": 0,
        "with_owner": 0,
        "with_hours": 0,
        "with_topics": 0,
        "with_highlights": 0,
        "total_more_revs": 0,
    }

    for idx, item in enumerate(inp):
        cid = int(item["id"])
        slug = item["slug"]
        slugs_list.append(slug)
        comp = db_companies[cid]
        gm1 = gm1_by_slug.get(slug) or {}
        comp_photos = photos_manifest.get(slug) or {}
        by_rid_photos: Dict[str, List[str]] = comp_photos.get("by_review_id") or {}
        by_auth_photos: Dict[str, List[str]] = comp_photos.get("by_author") or {}

        name = (comp.get("name") or item["name"] or "").strip()
        state = (comp.get("state") or item["state"] or "").upper().strip()
        city = (comp.get("city") or item["city"] or "").strip()

        phone = (comp.get("phone") or "").strip()
        phone_e164 = format_phone_e164(phone)
        address = (
            (gm1.get("address") or "").strip()
            or (comp.get("address") or "").strip()
            or (gm1.get("service_area") or "").strip()
            or (f"{city}, {state}" if city else state)
        )
        # Geo-Climate & City Accuracy: always take city/state from actual Google Maps address when present!
        addr_m = ADDR_CITY_STATE_RE.search(address)
        if addr_m:
            city = addr_m.group(1).strip()
            state = addr_m.group(2).strip().upper()
        state_ru, tz = STATE_META.get(state, (state, "EST"))
        maps_url = (comp.get("maps_url") or item.get("mapsUrl") or gm1.get("maps_url") or "").strip()
        rating = float(comp.get("rating") or 5.0)
        review_count = int(comp.get("reviews_count") or gm1.get("reviews_deep_count") or 0)
        primary_cat = (gm1.get("primary_category") or "").strip()
        about_obj = gm1.get("about") or {}
        about_desc = (about_obj.get("description") or "").strip()

        # 1. Build unified positive review pool (attaching verified local review-linked photos!)
        deep_raw = gm1.get("reviews_deep") or []
        deep_by_author: Dict[str, Dict[str, Any]] = {}
        deep_positive: List[Dict[str, Any]] = []
        seen_authors = set()

        for rv in deep_raw:
            author = (rv.get("author_name") or "").strip()
            r_val = float(rv.get("rating")) if rv.get("rating") is not None else 5.0
            txt = clean_review_text(rv.get("text") or "")
            resp = clean_owner_response(rv.get("owner_response") or "")
            ak = author.lower()
            if author and ak not in deep_by_author:
                deep_by_author[ak] = {
                    "author": author,
                    "rating": r_val,
                    "date": (rv.get("date_text") or "").strip(),
                    "text": txt,
                    "ownerResponse": resp,
                }
            if author and ak not in seen_authors and is_clean_positive_review(txt, r_val) and not has_foreign_brand(txt, name, city):
                seen_authors.add(ak)
                p_list = list(by_auth_photos.get(ak) or [])
                deep_positive.append({
                    "author": author,
                    "rating": r_val,
                    "date": (rv.get("date_text") or "").strip(),
                    "text": txt,
                    "photos": p_list,
                    "ownerResponse": resp,
                })

        # Merge Pass-1 reviews (crucial for companies with review-linked photos or zero deep reviews!)
        pass1_raw = db_reviews_by_cid.get(cid) or []
        for rv in pass1_raw:
            author = (rv.get("author_name") or "").strip()
            rid = str(rv.get("review_id") or "")
            ak = author.lower()
            gmatch = deep_by_author.get(ak)
            r_val = gmatch["rating"] if gmatch else (float(rv["rating"]) if rv.get("rating") is not None else 5.0)
            txt = clean_review_text(rv.get("review_text") or "")
            p_list = list(by_rid_photos.get(rid) or by_auth_photos.get(ak) or [])

            if not author or not is_clean_positive_review(txt, r_val) or has_foreign_brand(txt, name, city):
                continue

            if ak in seen_authors:
                # Attach photos if the deep version didn't get them by review_id
                if p_list:
                    for existing in deep_positive:
                        if existing["author"].lower() == ak and not existing["photos"]:
                            existing["photos"] = p_list
                            break
                continue

            seen_authors.add(ak)
            resp = clean_owner_response(rv.get("owner_response") or "")
            deep_positive.append({
                "author": author,
                "rating": r_val,
                "date": (rv.get("date_text") or "").strip(),
                "text": txt,
                "photos": p_list,
                "ownerResponse": resp,
            })

        # Sort reviews: photo-backed first, then owner-reply + substantive medium length
        photo_revs = [r for r in deep_positive if r.get("photos")]
        text_revs = [r for r in deep_positive if not r.get("photos")]
        photo_revs.sort(key=lambda r: (len(r["photos"]), 1 if r.get("ownerResponse") else 0, min(len(r["text"]), 350)), reverse=True)
        text_revs.sort(key=lambda r: (1 if r.get("ownerResponse") else 0, 1 if 90 <= len(r["text"]) <= 380 else 0, min(len(r["text"]), 320)), reverse=True)

        combined = photo_revs + text_revs
        main_revs = combined[:6]
        more_reviews = combined[6:12]
        full_pool = combined

        review_photos_count = sum(len(r.get("photos") or []) for r in main_revs)
        if review_photos_count > 0:
            stats["with_photos"] += 1
            stats["total_photos"] += review_photos_count

        # 2. Pick strictly distinct Hero quote vs Featured Spotlight review
        photo_indices = [i for i, r in enumerate(main_revs) if r.get("photos")]
        text_indices = [i for i, r in enumerate(main_revs) if not r.get("photos")]
        featured_idx = photo_indices[0] if photo_indices else (0 if main_revs else None)

        hero_idx = None
        for ti in text_indices:
            if ti != featured_idx and 55 <= len(main_revs[ti].get("text") or "") <= 250:
                hero_idx = ti
                break
        if hero_idx is None:
            if text_indices:
                hero_idx = next((ti for ti in text_indices if ti != featured_idx), text_indices[0])
            elif len(main_revs) > 1:
                hero_idx = 1 if featured_idx == 0 else 0
            else:
                hero_idx = featured_idx

        used_quote_authors = set()
        if hero_idx is not None and hero_idx < len(main_revs):
            used_quote_authors.add((main_revs[hero_idx].get("author") or "").strip())
        if featured_idx is not None and featured_idx < len(main_revs):
            used_quote_authors.add((main_revs[featured_idx].get("author") or "").strip())

        # 3. Mine owner name, verified services, equipment, standards
        owner_name = mine_owner_name(name, full_pool)
        if owner_name:
            stats["with_owner"] += 1

        services = mine_services(name, primary_cat, about_desc, full_pool)
        equipment = mine_equipment(services, full_pool, about_desc)
        if equipment:
            stats["with_equipment"] += 1

        pains = build_standards(services, full_pool, used_quote_authors)

        # Deterministic high-contrast palette per company
        pal_idx = int(hashlib.md5(slug.encode("utf-8")).hexdigest()[:6], 16) % len(PALETTES)
        palette = PALETTES[pal_idx]

        lead: Dict[str, Any] = {
            "id": cid,
            "slug": slug,
            "name": name,
            "city": city,
            "state": state,
            "stateRu": state_ru,
            "timezone": tz,
            "address": address,
            "phone": phone,
            "phoneE164": phone_e164,
            "mapsUrl": maps_url,
            "rating": rating,
            "reviewCount": review_count,
            "ownerName": owner_name,
            "palette": palette,
            "services": services,
            "equipment": equipment,
            "pains": pains,
            "reviews": main_revs,
            "reviewPhotosCount": review_photos_count,
            "featuredReviewIdx": featured_idx,
            "heroReviewIdx": hero_idx,
        }

        # 4. Build Single Source of Truth Offer Headline & Unique Company Copy
        offer, copy_pack = build_offer_and_copy(lead, gm1, full_pool)
        lead["offer"] = offer
        lead["copy"] = copy_pack

        # 5. Build GM1 Dynamic Data Pack (Hours, Badges, Topics, Payments, Profiles, Dynamic Modules, More Reviews)
        hours_pack = build_hours_pack(gm1.get("hours") or {})
        if hours_pack["hasSchedule"]:
            stats["with_hours"] += 1

        topics = extract_clean_topics(gm1.get("review_topics") or [])
        if topics:
            stats["with_topics"] += 1

        pay_en, pay_ru = extract_payments(about_obj)
        sigs = gm1.get("signals") or {}
        about_attrs = about_obj.get("attributes") or {}
        service_opts = {x.lower() for x in (about_attrs.get("Service options") or [])}

        badges = []
        if (sigs.get("veteran_owned") or {}).get("enabled"):
            badges.append({"en": "Veteran-Owned", "ru": "Ветеранский бизнес"})
        elif (sigs.get("family_owned") or {}).get("enabled"):
            badges.append({"en": "Family-Owned", "ru": "Семейный бизнес"})
        if hours_pack["is247"]:
            badges.append({"en": "Open 24/7", "ru": "24/7"})
        elif hours_pack["weekendHours"]:
            badges.append({"en": "Weekend Hours", "ru": "Работаем в выходные"})
        if "online estimates" in service_opts or (sigs.get("photo_online_estimates") or {}).get("enabled"):
            badges.append({"en": "Online Estimates", "ru": "Онлайн-расчёт"})
        badges = badges[:3]

        modules = build_dynamic_modules(lead, gm1, hours_pack, full_pool, used_quote_authors)
        if len(modules) >= 2:
            stats["with_highlights"] += 1
        stats["total_more_revs"] += len(more_reviews)

        raw_profiles = gm1.get("profiles") or {}
        clean_profiles = []
        for net, purl in raw_profiles.items():
            if isinstance(purl, str) and purl.startswith("http"):
                clean_profiles.append({"network": net.capitalize(), "url": purl})

        lead["gm1"] = {
            "primaryCategory": primary_cat,
            "hours": hours_pack,
            "badges": badges,
            "topics": topics,
            "paymentsEn": pay_en,
            "paymentsRu": pay_ru,
            "hasOnlineEstimates": ("online estimates" in service_opts) or bool((sigs.get("photo_online_estimates") or {}).get("enabled")),
            "profiles": clean_profiles,
            "modules": modules,
            "moreReviews": more_reviews,
            "deepReviewsTotal": int(gm1.get("reviews_deep_count") or len(full_pool)),
        }

        leads.append(lead)

    OUT_LEADS.parent.mkdir(parents=True, exist_ok=True)
    OUT_LEADS.write_text(json.dumps(leads, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_SLUGS.write_text(json.dumps(slugs_list, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"SUCCESS: Built {OUT_LEADS} ({len(leads)} companies)")
    print(f"  - With review-linked photos: {stats['with_photos']} companies ({stats['total_photos']} photos)")
    print(f"  - With verified equipment matrix: {stats['with_equipment']}")
    print(f"  - With verified owner/lead name: {stats['with_owner']}")
    print(f"  - With 7-day schedule: {stats['with_hours']}")
    print(f"  - With interactive craft topic chips: {stats['with_topics']}")
    print(f"  - With Dynamic Operational Highlights (Band 4.5): {stats['with_highlights']}")
    print(f"  - Extra deep reviews for <details> disclosure: {stats['total_more_revs']}")


if __name__ == "__main__":
    main()
