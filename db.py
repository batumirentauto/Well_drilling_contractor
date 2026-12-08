"""
SQLite Database manager for companies, reviews, photos and qualification filtering.
"""

import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Any, Optional, Set
from config import DB_PATH, scraper_settings

# In-memory mirror of checked place_ids (both qualified and rejected) for O(1) dedup
_seen_places_cache: Set[str] = set()
_seen_cache_loaded: bool = False


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=15000;")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initializes SQLite schema for the scraper."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # Companies table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            place_id TEXT UNIQUE,
            name TEXT NOT NULL,
            state TEXT,
            city TEXT,
            address TEXT,
            phone TEXT,
            website TEXT,
            maps_url TEXT,
            rating REAL,
            reviews_count INTEGER,
            latest_review_date TEXT,
            latest_review_days_ago INTEGER,
            latest_review_valid BOOLEAN,
            estimated_avg_ticket REAL,
            passed_ticket_filter BOOLEAN,
            avg_explicit_price REAL,
            is_team BOOLEAN,
            team_confidence REAL,
            team_mentions_count INTEGER,
            solo_mentions_count INTEGER,
            team_quotes TEXT,
            price_quotes TEXT,
            is_qualified BOOLEAN,
            rejection_reasons TEXT,
            website_status_type TEXT,
            passed_website_filter BOOLEAN,
            website_details TEXT,
            photos_count INTEGER DEFAULT 0,
            reviews_collected_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # Schema migrations for existing databases
        cursor.execute("PRAGMA table_info(companies)")
        existing_cols = [col[1] for col in cursor.fetchall()]
        if "website_status_type" not in existing_cols:
            cursor.execute("ALTER TABLE companies ADD COLUMN website_status_type TEXT")
        if "passed_website_filter" not in existing_cols:
            cursor.execute("ALTER TABLE companies ADD COLUMN passed_website_filter BOOLEAN")
        if "website_details" not in existing_cols:
            cursor.execute("ALTER TABLE companies ADD COLUMN website_details TEXT")

        # Reviews table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER,
            place_id TEXT,
            review_id TEXT,
            author_name TEXT,
            rating REAL,
            date_text TEXT,
            estimated_days_ago INTEGER,
            review_text TEXT,
            owner_response TEXT,
            extracted_prices TEXT,
            has_team_signal BOOLEAN,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE,
            UNIQUE(company_id, review_id)
        );
        """)

        # Photos table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS photos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER,
            place_id TEXT,
            review_id TEXT,
            photo_url TEXT,
            local_filepath TEXT,
            is_downloaded BOOLEAN DEFAULT 0,
            caption TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
        );
        """)

        # Processed query search log (v3: tracks scroll_steps so deeper rescans run automatically)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS search_queries (
            query TEXT PRIMARY KEY,
            results_found INTEGER,
            scroll_steps INTEGER DEFAULT 2,
            completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # Schema migration for search_queries.scroll_steps (v2 -> v3)
        cursor.execute("PRAGMA table_info(search_queries)")
        sq_cols = [col[1] for col in cursor.fetchall()]
        if "scroll_steps" not in sq_cols:
            cursor.execute("ALTER TABLE search_queries ADD COLUMN scroll_steps INTEGER DEFAULT 2")

        # Cache of ALL evaluated place_ids (qualified, rejected, prefiltered) to avoid re-checking across cities/queries
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS seen_places (
            place_id TEXT PRIMARY KEY,
            status TEXT,
            reason TEXT,
            checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        conn.commit()
    load_seen_places_cache()


def load_seen_places_cache() -> int:
    """Loads all previously seen place_ids (companies + seen_places) into RAM for O(1) lookup."""
    global _seen_places_cache, _seen_cache_loaded
    with get_db_connection() as conn:
        cursor = conn.cursor()
        ids = set()
        for row in cursor.execute("SELECT place_id FROM companies WHERE place_id IS NOT NULL"):
            ids.add(row[0])
        for row in cursor.execute("SELECT place_id FROM seen_places WHERE place_id IS NOT NULL"):
            ids.add(row[0])
        _seen_places_cache = ids
        _seen_cache_loaded = True
    return len(_seen_places_cache)


def is_place_seen(place_id: str) -> bool:
    """Returns True if place_id has already been evaluated (qualified or rejected)."""
    if not place_id:
        return False
    if not _seen_cache_loaded:
        load_seen_places_cache()
    return place_id in _seen_places_cache


def claim_place_if_unseen(place_id: str) -> bool:
    """
    Atomically (within the asyncio event loop) checks if place_id was already seen or claimed
    by another concurrent worker. Returns True if caller claimed it, False if already seen/in-flight.
    """
    if not place_id:
        return True
    if not _seen_cache_loaded:
        load_seen_places_cache()
    if place_id in _seen_places_cache:
        return False
    _seen_places_cache.add(place_id)
    return True


def mark_place_seen(place_id: str, status: str = "rejected", reason: str = ""):
    """Records a place_id as evaluated so it is never re-checked in subsequent queries."""
    if not place_id:
        return
    _seen_places_cache.add(place_id)
    with get_db_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO seen_places (place_id, status, reason, checked_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP)",
            (place_id, status, reason[:200])
        )
        conn.commit()


def save_company(data: Dict[str, Any]) -> int:
    """Inserts or updates a company record."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        team_quotes_json = json.dumps(data.get("sample_team_quotes", []))
        price_quotes_json = json.dumps(data.get("sample_price_quotes", []))
        rejection_reasons_json = json.dumps(data.get("rejection_reasons", []))

        cursor.execute("""
        INSERT INTO companies (
            place_id, name, state, city, address, phone, website, maps_url,
            rating, reviews_count, latest_review_date, latest_review_days_ago,
            latest_review_valid, estimated_avg_ticket, passed_ticket_filter,
            avg_explicit_price, is_team, team_confidence, team_mentions_count,
            solo_mentions_count, team_quotes, price_quotes, is_qualified,
            rejection_reasons, website_status_type, passed_website_filter,
            website_details, photos_count, reviews_collected_count, updated_at
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, CURRENT_TIMESTAMP
        )
        ON CONFLICT(place_id) DO UPDATE SET
            name=excluded.name,
            rating=excluded.rating,
            reviews_count=excluded.reviews_count,
            phone=CASE WHEN excluded.phone IS NOT NULL AND excluded.phone != '' THEN excluded.phone ELSE companies.phone END,
            website=CASE WHEN excluded.website IS NOT NULL AND excluded.website != '' THEN excluded.website ELSE companies.website END,
            address=CASE WHEN excluded.address IS NOT NULL AND excluded.address != '' THEN excluded.address ELSE companies.address END,
            latest_review_date=excluded.latest_review_date,
            latest_review_days_ago=excluded.latest_review_days_ago,
            latest_review_valid=excluded.latest_review_valid,
            estimated_avg_ticket=excluded.estimated_avg_ticket,
            passed_ticket_filter=excluded.passed_ticket_filter,
            avg_explicit_price=excluded.avg_explicit_price,
            is_team=excluded.is_team,
            team_confidence=excluded.team_confidence,
            team_mentions_count=excluded.team_mentions_count,
            solo_mentions_count=excluded.solo_mentions_count,
            team_quotes=excluded.team_quotes,
            price_quotes=excluded.price_quotes,
            is_qualified=excluded.is_qualified,
            rejection_reasons=excluded.rejection_reasons,
            website_status_type=excluded.website_status_type,
            passed_website_filter=excluded.passed_website_filter,
            website_details=excluded.website_details,
            photos_count=excluded.photos_count,
            reviews_collected_count=excluded.reviews_collected_count,
            updated_at=CURRENT_TIMESTAMP
        """, (
            data.get("place_id"),
            data.get("name"),
            data.get("state"),
            data.get("city"),
            data.get("address"),
            data.get("phone"),
            data.get("website"),
            data.get("maps_url"),
            data.get("rating"),
            data.get("reviews_count"),
            data.get("latest_review_date"),
            data.get("latest_review_days_ago"),
            1 if data.get("latest_review_valid") else 0,
            data.get("estimated_avg_ticket"),
            1 if data.get("passed_ticket_filter") else 0,
            data.get("avg_explicit_price"),
            1 if data.get("is_team") else 0,
            data.get("team_confidence"),
            data.get("team_mentions_count", 0),
            data.get("solo_mentions_count", 0),
            team_quotes_json,
            price_quotes_json,
            1 if data.get("is_qualified") else 0,
            rejection_reasons_json,
            data.get("website_status_type"),
            1 if data.get("passed_website_filter") else 0,
            data.get("website_details"),
            data.get("photos_count", 0),
            data.get("reviews_collected_count", 0)
        ))
        conn.commit()

        cursor.execute("SELECT id FROM companies WHERE place_id = ?", (data.get("place_id"),))
        row = cursor.fetchone()
        return row["id"] if row else 0


def save_reviews(company_id: int, place_id: str, reviews: List[Dict[str, Any]]):
    """Saves parsed reviews for a company."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        for rev in reviews:
            prices_json = json.dumps(rev.get("extracted_prices", []))
            cursor.execute("""
            INSERT OR REPLACE INTO reviews (
                company_id, place_id, review_id, author_name, rating,
                date_text, estimated_days_ago, review_text, owner_response,
                extracted_prices, has_team_signal
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                company_id,
                place_id,
                rev.get("review_id"),
                rev.get("author_name"),
                rev.get("rating"),
                rev.get("date_text"),
                rev.get("estimated_days_ago"),
                rev.get("text"),
                rev.get("owner_response"),
                prices_json,
                1 if rev.get("has_team_signal") else 0
            ))
        conn.commit()


def save_photos(company_id: int, place_id: str, photos: List[Dict[str, Any]]):
    """Saves photo metadata and review associations."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        for p in photos:
            cursor.execute("""
            INSERT INTO photos (
                company_id, place_id, review_id, photo_url,
                local_filepath, is_downloaded, caption
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                company_id,
                place_id,
                p.get("review_id"),
                p.get("photo_url"),
                p.get("local_filepath"),
                1 if p.get("is_downloaded") else 0,
                p.get("caption")
            ))
        conn.commit()


def mark_search_done(query: str, results_found: int, scroll_steps: Optional[int] = None):
    steps = scraper_settings.feed_scroll_steps if scroll_steps is None else scroll_steps
    with get_db_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO search_queries (query, results_found, scroll_steps, completed_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP)",
            (query, results_found, steps),
        )
        conn.commit()


def is_search_done(query: str, min_scroll_steps: Optional[int] = None) -> bool:
    required_steps = scraper_settings.feed_scroll_steps if min_scroll_steps is None else min_scroll_steps
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM search_queries WHERE query = ? AND COALESCE(scroll_steps, 2) >= ?",
            (query, required_steps),
        )
        return cursor.fetchone() is not None


def company_exists(place_id: str) -> bool:
    if is_place_seen(place_id):
        return True
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM companies WHERE place_id = ?", (place_id,))
        return cursor.fetchone() is not None


def get_qualified_companies() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM companies WHERE is_qualified = 1 ORDER BY rating DESC, reviews_count DESC")
        return [dict(row) for row in cursor.fetchall()]


def get_all_companies() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM companies ORDER BY is_qualified DESC, rating DESC")
        return [dict(row) for row in cursor.fetchall()]
