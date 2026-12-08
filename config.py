"""
Configuration settings for Google Maps Scraper (v4 — Deep Scroll x8 & Niche-Focused).
Adapted for: Well Drilling Contractor (Бурение водяных и геотермальных скважин, монтаж скважинных насосов, гидроразрыв).
"""

import os
from pathlib import Path
from typing import List
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
PHOTOS_DIR = DATA_DIR / "photos"
DB_PATH = DATA_DIR / "well_drilling.db"
EXCEL_PATH = DATA_DIR / "well_drilling.xlsx"
JSON_PATH = DATA_DIR / "well_drilling.json"
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
IS_RAILWAY = bool(os.environ.get("RAILWAY_ENVIRONMENT") or os.environ.get("RAILWAY_PROJECT_ID"))

# Ensure directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
PHOTOS_DIR.mkdir(parents=True, exist_ok=True)


class NicheConfig(BaseModel):
    niche_name: str = "Well Drilling Contractor (Water & Geothermal Wells, Well Pumps, Hydrofracking)"

    # High-yield core search templates (3 templates = ~88-90% recall in 1/3 the time)
    core_templates: List[str] = [
        "well drilling contractor {city} {state}",
        "water well drilling {city} {state}",
        "well pump installation {city} {state}",
    ]

    # Additional templates used only when --extended is passed
    extended_templates: List[str] = [
        "geothermal well drilling {city} {state}",
        "well hydrofracturing hydrofracking {city} {state}",
    ]

    # High-density states for private water wells, geothermal loops & bedrock hydrofracturing
    priority_states: List[str] = [
        "TX", "FL", "MI", "PA", "NC", "NY", "OH", "WI", "CA", "VA",
        "WA", "GA", "MN", "IN", "TN", "SC", "MO", "OR", "ME", "NH",
        "VT", "CT", "MA", "CO", "AZ", "ID"
    ]

    # Protected keywords: if company name contains ANY of these, never auto-exclude by category/name stop-list
    # and automatically satisfy niche relevance.
    niche_keep_keywords: List[str] = [
        "well drilling", "water well", "water wells", "well driller", "well drillers",
        "well service", "well services", "well & pump", "well and pump",
        "pump & well", "pump and well", "well pump", "well pumps",
        "artesian well", "artesian wells", "artesian", "borehole",
        "geothermal drilling", "geothermal well", "geothermal wells", "geothermal loop",
        "hydrofracking", "hydrofracturing", "hydro-fracking", "hydro-fracturing", "hydrofrac",
        "deep well", "irrigation well", "agricultural well", "groundwater drilling",
        "drilling & pump", "drilling and pump", "drilling & well", "drilling and well",
        "water drilling", "well rehabilitation", "well repair", "well water systems",
        "well & water", "well and water", "submersible pump", "turbine pump",
        "well contractor", "well contractors", "well specialists", "well pros"
    ]

    # Non-target business name keywords (applied ONLY if none of niche_keep_keywords match name)
    exclude_name_keywords: List[str] = [
        # Oil & gas / petroleum exploration
        "oilfield", "oil field", "oil & gas", "oil and gas", "petroleum",
        "energy exploration", "natural gas", "pipeline",
        # Water softeners / bottled water / filtration-only chains
        "culligan", "kinetico", "rainsoft", "ecowater", "water softener",
        "bottled water", "water delivery", "spring water",
        # Restoration / residential water-fire-mold franchises
        "servpro", "puroclean", "belfor", "servicemaster", "rainbow restoration",
        "paul davis", "water damage restoration", "fire damage restoration",
        "carpet cleaning", "duct cleaning", "air duct", "dryer vent",
        # Drain / sewer / septic / portable toilets
        "roto-rooter", "rotorooter", "mr. rooter", "drain cleaning", "sewer",
        "septic", "portable toilet", "porta potty",
        # Waste / trash / junk / recycling
        "waste management", "republic services", "waste connections", "trash removal",
        "garbage", "junk removal", "1-800-got-junk", "dumpster rental", "roll-off",
        "recycling center", "scrap metal",
        # Real estate / title / legal / mortgage / appraisal
        "realty", "realtor", "real estate", "keller williams", "coldwell banker",
        "re/max", "remax", "century 21", "sotheby", "compass real", "berkshire hathaway",
        "title company", "title agency", "escrow", "mortgage", "appraisal", "appraiser",
        "attorney", "law office", "law firm", "legal services", "notary",
        # Government / municipal water utilities / nonprofit
        "city of ", "town of ", "county of ", "municipality", "courthouse",
        "water department", "water utility", "municipal water", "water district",
        "water authority", "public utilities", "state park", "national park",
        # Retail & supply stores
        "equipment rental", "tool rental", "sunbelt rentals", "united rentals", "herc rentals",
        "home depot", "lowe's", "lowes", "menards", "ace hardware", "tractor supply",
        "building supply", "plumbing supply", "electrical supply", "pipe supply",
        "mulch supply", "nursery", "garden center",
        # Unrelated trades
        "lawn sprinkler", "sprinkler system", "sprinkler repair",
        "towing", "wrecker", "tow service", "auto transport", "roadside",
        "tree service", "tree care", "tree trimming", "arborist",
        "lawn care", "lawn mowing", "mowing", "turf care", "fertiliz", "weed control",
        "landscaping", "landscape design",
        "residential moving", "household moving", "moving and storage", "van lines", "movers",
        "house cleaning", "maid", "janitorial", "auto repair", "mechanic", "body shop", "locksmith",
        "spray foam", "attic insulation", "insulation",
        "roofing", "gutters", "hvac", "heating and air",
        "drywall", "wallpaper", "painting", "remodeling", "remodels", "handyman",
        "kitchen", "bathroom", "cabinet", "flooring", "tile",
        "pest control", "exterminator", "termite", "wildlife control", "wildlife removal",
        "solar", "window", "siding", "garage door", "fencing", "fence",
        "electrician", "electrical", "swimming pool", "pool service",
        "home inspection", "home inspector"
    ]

    # Google Maps primary categories visible on feed cards to skip early
    # (applied ONLY if none of niche_keep_keywords match the company name)
    # Note: Well drilling contractor, Drilling contractor, Water pump supplier, Pump supplier,
    # Geothermal heating contractor, Excavating contractor are kept and verified via passes_niche_relevance.
    exclude_gmaps_categories: List[str] = [
        "water utility company", "water softening equipment supplier",
        "water purification company", "water filter supplier", "water testing service",
        "bottled water supplier", "lawn sprinkler system contractor",
        "oil & natural gas company", "oilfield equipment supplier",
        "real estate agency", "real estate agent", "real estate consultant", "real estate appraiser",
        "commercial real estate agency", "property management company",
        "title company", "escrow service", "mortgage broker", "mortgage lender",
        "home inspector", "building inspector",
        "insurance agency", "insurance broker",
        "law firm", "lawyer", "attorney", "notary public",
        "government office", "county government office", "city government office",
        "local government office", "state government office", "federal government office",
        "courthouse", "non-profit organization", "association / organization",
        "waste management service", "garbage collection service", "dumpster rental service",
        "junk removal service", "recycling center", "scrap metal dealer", "septic system service",
        "water damage restoration service", "fire damage restoration service",
        "equipment rental agency", "construction equipment supplier", "tool rental service",
        "building materials store", "hardware store", "home improvement store",
        "plumbing supply store", "electrical supply store", "garden center", "plant nursery",
        "lawn care service", "tree service", "landscaper", "landscape designer",
        "insulation contractor", "roofing contractor", "gutter cleaning service", "gutter service",
        "fence contractor", "deck builder", "swimming pool contractor", "pool cleaning service",
        "hvac contractor", "air conditioning contractor", "heating contractor",
        "remodeler", "home builder", "handyman", "drywall contractor", "painter",
        "flooring contractor", "carpet cleaning service", "janitorial service", "house cleaning service",
        "pest control service", "animal control service",
        "siding contractor", "window installation service", "garage door supplier",
        "solar energy contractor", "towing service", "moving company", "auto repair shop",
        "plumber", "electrician"
    ]

    # Core niche verification on reviews (prevents pure plumbers, water-softener dealers, or unrelated trades)
    require_niche_relevance: bool = True
    core_review_keywords: List[str] = [
        "well drilling", "drilled our well", "drilled a well", "drilled my well",
        "drilled the well", "drill a well", "drill our well", "drill my well",
        "water well", "new well", "deep well", "artesian well", "borehole",
        "well casing", "casing", "drilling rig", "drill rig", "well driller", "well drillers",
        "submersible pump", "well pump", "jet pump", "booster pump", "turbine pump",
        "pressure tank", "pressure switch", "drop pipe", "pitless adapter",
        "well head", "wellhead", "constant pressure", "pulled the pump", "pulled our pump",
        "replaced our well pump", "replaced the well pump", "new well pump",
        "well water", "gpm", "gallons per minute", "water table", "aquifer", "bedrock",
        "geothermal", "geothermal well", "geothermal loop", "ground loop", "vertical loop",
        "hydrofracking", "hydrofracturing", "hydro-fracking", "hydro-fracturing",
        "hydrofrack", "hydrofrac", "well yield", "low yield", "dry well",
        "well rehab", "well rehabilitation", "well abandonment", "well sealing",
        "irrigation well", "farm well", "agricultural well", "well system", "no water"
    ]
    min_core_review_hits_if_not_in_name: int = 2


class FilterConfig(BaseModel):
    # Requirement: Reviews >= 15 and <= 250
    min_reviews: int = 15
    max_reviews: int = 250

    # Rating 4.5 - 5.0
    min_rating: float = 4.5
    max_rating: float = 5.0

    # Latest review within 6 months
    max_review_age_months: int = 6

    # Average ticket >= $1500 (Well pump install $2k-$6k; hydrofracking $3k-$8k; water/geothermal well drilling $8k-$35k+)
    min_avg_ticket_usd: float = 1500.0

    # Team contractor, not solo master
    require_team: bool = True

    # Website deficiency filter (Вариант А: no site, broken site, Facebook page, or aggregator)
    require_website_deficiency: bool = True


class ScraperConfig(BaseModel):
    # Headless browser settings
    headless: bool = True
    browser_timeout_ms: int = 30000
    action_delay_min_sec: float = 0.6
    action_delay_max_sec: float = 1.5

    # Concurrency & browser health
    default_concurrency: int = 6
    website_check_concurrency: int = 10
    recycle_browser_every_queries: int = 400

    # Feed scrolling (v4: 8 scrolls loads ~75-100+ listings to reach deeper local contractors without SEO/websites)
    feed_scroll_steps: int = 8
    feed_scroll_delay_sec: float = 0.6

    # Download settings
    download_photos: bool = False
    max_photos_per_company: int = 20
    photo_concurrency: int = 5

    # Target limits
    max_results_per_query: int = 120
    max_scroll_attempts: int = 25

    # macOS sleep prevention
    prevent_sleep: bool = True

    # Gemini / LLM optional settings for deep analysis
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")


niche = NicheConfig()
filters = FilterConfig()
scraper_settings = ScraperConfig()
