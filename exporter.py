"""
Exporter for Google Maps Well Drilling Contractor Scraper.
Produces rich multi-sheet Excel reports and JSON database dumps.
"""

import json
import pandas as pd
from loguru import logger
from config import EXCEL_PATH, JSON_PATH
from db import get_db_connection


def export_to_json():
    """Dumps all database tables into a structured JSON file."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM companies")
        companies = [dict(r) for r in cursor.fetchall()]

        cursor.execute("SELECT * FROM reviews")
        reviews = [dict(r) for r in cursor.fetchall()]

        cursor.execute("SELECT * FROM photos")
        photos = [dict(r) for r in cursor.fetchall()]

    data = {
        "export_date": pd.Timestamp.now().isoformat(),
        "total_companies": len(companies),
        "qualified_companies": len([c for c in companies if c.get("is_qualified")]),
        "companies": companies,
        "reviews": reviews,
        "photos": photos
    }

    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    logger.info(f"JSON export completed: {JSON_PATH}")


def export_to_excel():
    """Generates an Excel workbook with formatted sheets for analysis."""
    with get_db_connection() as conn:
        df_companies = pd.read_sql_query("SELECT * FROM companies", conn)
        df_reviews = pd.read_sql_query("SELECT * FROM reviews", conn)
        df_photos = pd.read_sql_query("SELECT * FROM photos", conn)

    if df_companies.empty:
        logger.warning("No companies in database to export.")
        return

    # Filtered view: Qualified
    df_qualified = df_companies[df_companies["is_qualified"] == 1].copy()

    # Create State Summary
    df_state_summary = df_companies.groupby("state").agg(
        total_found=("id", "count"),
        qualified=("is_qualified", "sum"),
        avg_rating=("rating", "mean"),
        avg_reviews=("reviews_count", "mean"),
        avg_ticket=("estimated_avg_ticket", "mean")
    ).reset_index()

    # Create Website Status Breakdown
    df_website_summary = df_companies.groupby("website_status_type").agg(
        count=("id", "count"),
        passed_filter=("passed_website_filter", "sum")
    ).reset_index()

    with pd.ExcelWriter(EXCEL_PATH, engine="openpyxl") as writer:
        df_qualified.to_excel(writer, sheet_name="Qualified Companies", index=False)
        df_companies.to_excel(writer, sheet_name="All Discovered Companies", index=False)
        df_reviews.to_excel(writer, sheet_name="All Reviews", index=False)
        df_photos.to_excel(writer, sheet_name="Photos Archive", index=False)
        df_state_summary.to_excel(writer, sheet_name="State Summary", index=False)
        df_website_summary.to_excel(writer, sheet_name="Website Status Breakdown", index=False)

    logger.info(f"Excel workbook exported successfully: {EXCEL_PATH}")
