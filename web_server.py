#!/usr/bin/env python3
"""
Lightweight async web server for Well Drilling, Geothermal & Pump Service showcase pages.
Serves:
  - /                  -> National Directory (178 companies)
  - /<slug>            -> English Contractor Showcase (no language switcher)
  - /<slug>/ru         -> Russian Review Version (with EN/RU toggle & Directory back link)
  - /assets/*          -> Shared CSS/JS
  - /photos/*          -> Verified review-linked local photos
  - /api/radar         -> Silent visitor beacon endpoint
  - /health            -> Healthcheck
"""

import os
from pathlib import Path
from aiohttp import web

ROOT = Path(__file__).resolve().parent
SITE_DATA = ROOT / "site_data"
PAGES_DIR = SITE_DATA / "pages"
ASSETS_DIR = SITE_DATA / "assets"
PHOTOS_DIR = SITE_DATA / "photos"


async def handle_health(_request: web.Request) -> web.Response:
    return web.json_response({"status": "ok"})


async def handle_radar(_request: web.Request) -> web.Response:
    return web.json_response({"ok": True})


async def handle_index(_request: web.Request) -> web.StreamResponse:
    idx = PAGES_DIR / "index.html"
    if idx.exists():
        return web.FileResponse(idx)
    raise web.HTTPNotFound()


async def handle_slug(request: web.Request) -> web.StreamResponse:
    slug = request.match_info["slug"]
    page = PAGES_DIR / slug / "index.html"
    if page.exists():
        return web.FileResponse(page)
    raise web.HTTPNotFound()


async def handle_slug_ru(request: web.Request) -> web.StreamResponse:
    slug = request.match_info["slug"]
    page = PAGES_DIR / slug / "ru" / "index.html"
    if page.exists():
        return web.FileResponse(page)
    raise web.HTTPNotFound()


def create_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/health", handle_health)
    app.router.add_post("/api/radar", handle_radar)
    app.router.add_get("/", handle_index)
    if ASSETS_DIR.exists():
        app.router.add_static("/assets", ASSETS_DIR)
    if PHOTOS_DIR.exists():
        app.router.add_static("/photos", PHOTOS_DIR)
    app.router.add_get("/{slug}/ru", handle_slug_ru)
    app.router.add_get("/{slug}/ru/", handle_slug_ru)
    app.router.add_get("/{slug}", handle_slug)
    app.router.add_get("/{slug}/", handle_slug)
    return app


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8790"))
    web.run_app(create_app(), host="0.0.0.0", port=port)
