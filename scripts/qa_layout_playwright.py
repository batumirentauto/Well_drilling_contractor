#!/usr/bin/env python3
"""
Automated Multi-Viewport Layout & Integrity QA using Playwright Chromium.
Runs:
  Step 0: scripts/audit_consistency.py across ALL 356 EN + RU HTML pages
  Step 1: Playwright Chromium visual/layout/image/lightbox verification across
          Mobile (375x812, 390x844), iPad (768x1024, 1024x1366), Desktop (1280x800, 1440x900)
          covering longest company names, photo-heavy pages, no-phone pages, no-equipment pages,
          geothermal/rehab pages, and National Directory.
"""

import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
LEADS = json.loads((ROOT / "site_data" / "leads_178.json").read_text(encoding="utf-8"))

VIEWPORTS = [
    ("mobile_375", 375, 812),
    ("mobile_390", 390, 844),
    ("ipad_768", 768, 1024),
    ("ipad_1024", 1024, 1366),
    ("desktop_1280", 1280, 800),
    ("desktop_1440", 1440, 900),
]


def pick_test_leads():
    by_name_len = sorted(LEADS, key=lambda l: -len(l["name"]))
    longest = by_name_len[:2]
    with_photos = [l for l in LEADS if l["reviewPhotosCount"] >= 3][:2]
    without_equip = [l for l in LEADS if not l["equipment"]][:1]
    without_phone = [l for l in LEADS if not l["phone"]][:1]
    with_highlights = [l for l in LEADS if len(((l.get("gm1") or {}).get("modules") or [])) >= 3][:1]
    seen = set()
    picked = []
    for l in longest + with_photos + without_equip + without_phone + with_highlights:
        if l["slug"] not in seen:
            seen.add(l["slug"])
            picked.append(l)
    return picked


def main():
    audit_script = ROOT / "scripts" / "audit_consistency.py"
    print("Running Step 0: Cross-Block Consistency Audit (all 356 EN+RU pages)...")
    audit_res = subprocess.run([sys.executable, str(audit_script)], cwd=str(ROOT))
    if audit_res.returncode != 0:
        print("ABORTING QA: Cross-Block Consistency Audit failed!")
        sys.exit(audit_res.returncode)

    env = os.environ.copy()
    env["PORT"] = "8791"
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "web_server.py")],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    failures = []
    try:
        for _ in range(30):
            try:
                with urllib.request.urlopen("http://127.0.0.1:8791/health", timeout=2) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(0.25)
        else:
            raise RuntimeError("Local web_server failed to start")

        test_leads = pick_test_leads()
        print(f"Testing {len(test_leads)} representative EN+RU pages + Directory across {len(VIEWPORTS)} viewports...")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()

            # Check Directory
            for vp_name, w, h in [("mobile_375", 375, 812), ("desktop_1440", 1440, 900)]:
                page.set_viewport_size({"width": w, "height": h})
                resp = page.goto("http://127.0.0.1:8791/", wait_until="networkidle", timeout=15000)
                if not resp or resp.status != 200:
                    failures.append(f"[{vp_name}] /: HTTP {resp.status if resp else 'ERR'}")
                else:
                    ov = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                    cnt = page.evaluate("() => document.querySelectorAll('.dir-card').length")
                    if ov > 1:
                        failures.append(f"[{vp_name}] /: OVERFLOW {ov}px")
                    if cnt != len(LEADS):
                        failures.append(f"[{vp_name}] /: expected {len(LEADS)} cards, got {cnt}")
            print(f"  Checked National Directory / ({len(LEADS)} cards)")

            # Check Contractor Pages (EN and RU)
            for lead in test_leads:
                for is_ru in (False, True):
                    url = f"http://127.0.0.1:8791/{lead['slug']}" + ("/ru" if is_ru else "")
                    for vp_name, w, h in VIEWPORTS:
                        page.set_viewport_size({"width": w, "height": h})
                        resp = page.goto(url, wait_until="networkidle", timeout=15000)
                        if not resp or resp.status != 200:
                            failures.append(f"[{vp_name}] {url}: HTTP {resp.status if resp else 'ERR'}")
                            continue

                        top_metrics = page.evaluate("""() => {
                          const navLinks = Array.from(document.querySelectorAll('.p-nav a'));
                          const visibleNav = navLinks.filter(a => a.offsetParent !== null);
                          let navWrapped = false;
                          let navMaxH = 0;
                          if (visibleNav.length > 0) {
                            const tops = visibleNav.map(a => Math.round(a.getBoundingClientRect().top));
                            navMaxH = Math.max(...visibleNav.map(a => Math.round(a.getBoundingClientRect().height)));
                            if (Math.max(...tops) - Math.min(...tops) > 6 || navMaxH > 28) {
                              navWrapped = true;
                            }
                          }
                          const headerRow = document.querySelector('.p-header-row');
                          const headerH = headerRow ? Math.round(headerRow.getBoundingClientRect().height) : 0;
                          const hero = document.querySelector('section.p-hero');
                          const heroBottom = hero ? Math.round(hero.getBoundingClientRect().bottom) : 0;
                          return { navWrapped, navMaxH, headerH, heroBottom };
                        }""")

                        page.evaluate("""async () => {
                          const rev = document.getElementById('reviews');
                          if (rev) rev.scrollIntoView({ behavior: 'instant' });
                          await new Promise(r => setTimeout(r, 120));
                          const imgs = Array.from(document.querySelectorAll('#reviews img'));
                          await Promise.all(imgs.map(img => img.complete ? Promise.resolve() : new Promise(res => {
                            img.addEventListener('load', res, { once: true });
                            img.addEventListener('error', res, { once: true });
                            setTimeout(res, 3000);
                          })));
                          window.scrollTo(0, 0);
                        }""")

                        metrics = page.evaluate("""() => {
                          const docOverflow = document.documentElement.scrollWidth - window.innerWidth;
                          const bodyOverflow = document.body.scrollWidth - window.innerWidth;
                          const badCards = [];
                          document.querySelectorAll('.p-dossier, .rev-card, .rev-spotlight, .calc-console, .p-header').forEach((el) => {
                            if (el.scrollWidth > el.clientWidth + 3) {
                              badCards.push(el.className + '(+' + (el.scrollWidth - el.clientWidth) + 'px)');
                            }
                          });
                          const heroImgs = document.querySelectorAll('.p-hero img').length;
                          const equipImgs = document.querySelectorAll('#equipment img').length;
                          const revImgs = Array.from(document.querySelectorAll('#reviews img'));
                          const brokenImgs = revImgs.filter(img => !img.complete || img.naturalWidth === 0).length;
                          const hasRuSwitch = Boolean(document.querySelector('.ru-lang-switch'));
                          return {
                            docOverflow, bodyOverflow, badCards, heroImgs, equipImgs,
                            revImgCount: revImgs.length, brokenImgs, hasRuSwitch
                          };
                        }""")
                        metrics.update(top_metrics)

                        if metrics["docOverflow"] > 1 or metrics["bodyOverflow"] > 1:
                            failures.append(f"[{vp_name}] {url}: HORIZONTAL OVERFLOW doc={metrics['docOverflow']}px body={metrics['bodyOverflow']}px")
                        if metrics["navWrapped"]:
                            failures.append(f"[{vp_name}] {url}: TOP NAV WRAPPED (maxLinkH={metrics['navMaxH']}px)")
                        if metrics["headerH"] > 70:
                            failures.append(f"[{vp_name}] {url}: HEADER TOO TALL ({metrics['headerH']}px)")
                        if vp_name == "desktop_1280" and not is_ru and (metrics["heroBottom"] < 795 or metrics["heroBottom"] > 845):
                            failures.append(f"[{vp_name}] {url}: HERO HEIGHT OUT OF 100dvh TARGET (bottom={metrics['heroBottom']}px)")
                        if vp_name == "desktop_1440" and not is_ru and (metrics["heroBottom"] < 895 or metrics["heroBottom"] > 945):
                            failures.append(f"[{vp_name}] {url}: HERO HEIGHT OUT OF 100dvh TARGET (bottom={metrics['heroBottom']}px)")
                        if metrics["badCards"]:
                            failures.append(f"[{vp_name}] {url}: BOX OVERFLOW {metrics['badCards']}")
                        if metrics["heroImgs"] > 0:
                            failures.append(f"[{vp_name}] {url}: UNEXPECTED HERO IMG ({metrics['heroImgs']})")
                        if metrics["equipImgs"] > 0:
                            failures.append(f"[{vp_name}] {url}: UNEXPECTED EQUIPMENT IMG ({metrics['equipImgs']})")
                        if metrics["brokenImgs"] > 0:
                            failures.append(f"[{vp_name}] {url}: BROKEN REVIEW IMGS ({metrics['brokenImgs']})")
                        if not is_ru and metrics["hasRuSwitch"]:
                            failures.append(f"[{vp_name}] {url}: EN PAGE MUST NOT HAVE LANGUAGE SWITCHER")

                        if vp_name == "desktop_1280" and not is_ru and metrics["revImgCount"] > 0:
                            page.locator(".rev-img-btn").first.click()
                            is_open = page.evaluate("() => document.getElementById('photoLightbox').open")
                            if not is_open:
                                failures.append(f"[{vp_name}] {url}: LIGHTBOX DID NOT OPEN")
                            else:
                                page.keyboard.press("Escape")

                    print(f"  Checked {'RU' if is_ru else 'EN'} /{lead['slug']} (name len={len(lead['name'])}, heroBottom@1440={metrics['heroBottom']}px)")

            # Check Askar Dialer (/askar) across Mobile, iPad, Desktop (RU & EN modes)
            for vp_name, w, h in [("mobile_375", 375, 812), ("ipad_768", 768, 1024), ("desktop_1280", 1280, 800)]:
                page.set_viewport_size({"width": w, "height": h})
                resp = page.goto("http://127.0.0.1:8791/askar", wait_until="networkidle", timeout=15000)
                if not resp or resp.status != 200:
                    failures.append(f"[{vp_name}] /askar: HTTP {resp.status if resp else 'ERR'}")
                    continue
                for test_lang in ("RU", "EN"):
                    page.locator(f'.lang-btn[data-lang="{test_lang}"]').click()
                    dm = page.evaluate("""() => {
                      const docOverflow = document.documentElement.scrollWidth - window.innerWidth;
                      const bodyTxt = document.body.innerText;
                      return {
                        docOverflow,
                        hasOutbound: bodyTxt.includes('+1 (585) 438-0111'),
                        hasTaboo: bodyTxt.includes("Who I’m talking with?") || bodyTxt.includes("Who I'm talking with?"),
                        outcomeBtns: document.querySelectorAll('.outcome-btn').length,
                        leadCountOption: document.querySelectorAll('#leadQuickSelect option').length,
                      };
                    }""")
                    if dm["docOverflow"] > 1:
                        failures.append(f"[{vp_name}] /askar ({test_lang}): DIALER OVERFLOW {dm['docOverflow']}px")
                    if not dm["hasOutbound"]:
                        failures.append(f"[{vp_name}] /askar ({test_lang}): MISSING OUTBOUND NUMBER")
                    if not dm["hasTaboo"]:
                        failures.append(f"[{vp_name}] /askar ({test_lang}): MISSING TABOO ALERT")
                    if dm["outcomeBtns"] != 7:
                        failures.append(f"[{vp_name}] /askar ({test_lang}): EXPECTED 7 OUTCOME BUTTONS, GOT {dm['outcomeBtns']}")
                    if dm["leadCountOption"] != 50:
                        failures.append(f"[{vp_name}] /askar ({test_lang}): EXPECTED 50 LEADS, GOT {dm['leadCountOption']}")
            print("  Checked Dialer /askar (50 leads, 7 outcomes, EN/RU, Mobile/iPad/Desktop)")

            browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()

    if failures:
        print(f"\nQA FAILED with {len(failures)} issues:")
        for f in failures:
            print("  FAIL:", f)
        sys.exit(1)
    else:
        print("\nALL PLAYWRIGHT MULTI-VIEWPORT QA CHECKS PASSED (0 FAILURES)!")


if __name__ == "__main__":
    main()
