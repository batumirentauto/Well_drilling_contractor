#!/usr/bin/env python3
"""
Generates all 178 English + 178 Russian static HTML showcase pages + National Directory
for Water Well Drilling, Geothermal Drilling, Well Pump & Hydrofracking contractors,
using the perfected 7-band + dynamic GM1 Band 4.5 multi-surface architecture:

  Band 1 (Dark Industrial + Blueprint Grid, 100dvh - 64px on Desktop):
      Offer Left + Contrasting Warm-Paper Reputation Dossier Right
  Band 2 (Warm Stone #F5F3EE):
      Sticky Split + Numbered Hairline Services Ledger (NO cards)
  Band 3 (Dark Industrial Blueprint #0E131D):
      Horizontal Equipment Specification Matrix (STRICTLY NO PHOTOS)
  Band 4 (Pure White #FFFFFF):
      Open 2x2 Editorial Work Standards with Unique Reviewer Pull-Quotes
  Band 4.5 (Dark Industrial, Dynamic):
      GM1 Evidence-Backed Operational Highlights (renders ONLY when >= 2 verified modules)
  Band 5 (Warm Stone + Floating Dark Console):
      100% Dynamic Well/Pump Ballpark Calculator + Live Itemized Paper Receipt
  Band 6 (Soft Stone #EBE7DE):
      Interactive Craft Topic Chips + Featured Photo-Backed Review Spotlight
      + Symmetrical Subgrid Reviews + <details> Extra Deep Reviews
      (Photos attached EXCLUSIVELY to their exact reviews!)
  Band 7 (Dark Industrial #0C1017):
      Direct Closing Contact Banner + Weekly Hours Disclosure + Footer

Ironclad Rules Enforced:
  - Zero Duplication, Zero Fabrication, Zero Meta-Copy, Zero Clichés.
  - Single-line desktop top menu (zero text wrapping).
  - English pages have NO language switcher and NO catalog link.
  - Russian pages include EN/RU switcher and Catalog link for internal QA.
  - CSS/JS content-hash cache-busting (?v=<hash>).
"""

import hashlib
import html
import json
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "site_data" / "leads_178.json"
OUT_PAGES = ROOT / "site_data" / "pages"
OUT_ASSETS = ROOT / "site_data" / "assets"

# High-contrast, WCAG-safe accent palettes tailored for Water Well & Subsurface Engineering
ACCENT_PALETTES = {
    "hydro":  {"accent": "#38bdf8", "hover": "#7dd3fc", "dark": "#0369a1", "ctaText": "#0c1017", "glow": "rgba(56, 189, 248, 0.16)", "grid": "rgba(56, 189, 248, 0.04)", "kicker": "#7dd3fc"},
    "cobalt": {"accent": "#60a5fa", "hover": "#93c5fd", "dark": "#1d4ed8", "ctaText": "#0c1017", "glow": "rgba(96, 165, 250, 0.15)", "grid": "rgba(96, 165, 250, 0.04)", "kicker": "#93c5fd"},
    "teal":   {"accent": "#2dd4bf", "hover": "#5eead4", "dark": "#0f766e", "ctaText": "#0c1017", "glow": "rgba(45, 212, 191, 0.15)", "grid": "rgba(45, 212, 191, 0.04)", "kicker": "#5eead4"},
    "steel":  {"accent": "#22d3ee", "hover": "#67e8f9", "dark": "#0e7490", "ctaText": "#0c1017", "glow": "rgba(34, 211, 238, 0.15)", "grid": "rgba(34, 211, 238, 0.04)", "kicker": "#67e8f9"},
    "amber":  {"accent": "#f59e0b", "hover": "#fbbf24", "dark": "#b45309", "ctaText": "#0c1017", "glow": "rgba(245, 158, 11, 0.16)", "grid": "rgba(245, 158, 11, 0.04)", "kicker": "#fcd34d"},
    "copper": {"accent": "#f97316", "hover": "#fb923c", "dark": "#c2410c", "ctaText": "#0c1017", "glow": "rgba(249, 115, 22, 0.16)", "grid": "rgba(249, 115, 22, 0.04)", "kicker": "#fdba74"},
}


def esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def render_stars_svg(rating: float, size: int = 16) -> str:
    empty_fill = "#cbd5e1"
    stars = []
    for i in range(5):
        fill_pct = max(0.0, min(1.0, rating - i))
        if fill_pct >= 0.99:
            stars.append(
                f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" class="star-icon">'
                f'<path fill="#f59e0b" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/></svg>'
            )
        elif fill_pct <= 0.01:
            stars.append(
                f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" class="star-icon">'
                f'<path fill="{empty_fill}" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/></svg>'
            )
        else:
            clip_w = round(24 * fill_pct, 1)
            cid = f"st_{int(rating * 10)}_{i}_{size}"
            stars.append(
                f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" class="star-icon">'
                f'<defs><clipPath id="{cid}"><rect x="0" y="0" width="{clip_w}" height="24"/></clipPath></defs>'
                f'<path fill="{empty_fill}" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/>'
                f'<path fill="#f59e0b" clip-path="url(#{cid})" d="M12 2.4l2.92 5.92 6.53.95-4.72 4.6 1.11 6.5L12 17.3l-5.84 3.07 1.11-6.5-4.72-4.6 6.53-.95L12 2.4z"/></svg>'
            )
    return f'<span class="stars-row" aria-label="Rating {rating:.1f} out of 5">{"".join(stars)}</span>'


SHARED_JS = r"""
(() => {
  // Mobile Drawer Toggle
  const menuBtn = document.getElementById('menuToggleBtn');
  const drawer = document.getElementById('mobileDrawer');
  if (menuBtn && drawer) {
    menuBtn.addEventListener('click', () => {
      const open = drawer.classList.toggle('open');
      menuBtn.setAttribute('aria-expanded', String(open));
    });
    drawer.querySelectorAll('a').forEach((a) => {
      a.addEventListener('click', () => {
        drawer.classList.remove('open');
        menuBtn.setAttribute('aria-expanded', 'false');
      });
    });
  }

  // Interactive Well Drilling & Pump Ballpark Calculator + Live Itemized Receipt
  const calc = document.getElementById('wellCalc');
  if (calc) {
    const state = { service: 'pump_replace', scale: 'std', cond: 'good' };
    const labels = { service: '', scale: '', cond: '' };
    const priceTable = {
      drill_new:       { small: [4200, 7500],  std: [7800, 14500], large: [14500, 24000], deep: [24000, 38000] },
      drill_turnkey:   { small: [6200, 10500], std: [10800, 18500],large: [18500, 29500], deep: [29500, 46000] },
      pump_replace:    { small: [1200, 2100],  std: [2100, 3600],  large: [3500, 5800],   deep: [5500, 8900] },
      pump_repair:     { small: [280, 620],    std: [450, 980],    large: [850, 1750],    deep: [1400, 2800] },
      pressure_tank:   { small: [850, 1450],   std: [1350, 2250],  large: [2100, 3400],   deep: [3200, 5200] },
      irrigation_well: { small: [3600, 6400],  std: [6500, 11800], large: [11500, 19500], deep: [19500, 32000] },
      water_treatment: { small: [1200, 2200],  std: [2100, 3800],  large: [3600, 6200],   deep: [5800, 9800] },
      well_rehab:      { small: [1800, 3400],  std: [3400, 5800],  large: [5500, 9200],   deep: [8800, 14500] },
      geothermal:      { small: [6500, 11500], std: [12000, 21000],large: [21000, 35000], deep: [35000, 58000] },
      emergency_water: { small: [350, 750],    std: [650, 1450],   large: [1350, 2800],   deep: [2400, 4600] },
    };
    const condMult = { good: 1.0, moderate: 1.15, heavy: 1.32 };

    const syncLabels = () => {
      ['service', 'scale', 'cond'].forEach((g) => {
        const activeBtn = calc.querySelector('.calc-btn.active[data-group="' + g + '"]');
        if (activeBtn) {
          state[g] = activeBtn.dataset.val;
          labels[g] = activeBtn.textContent.trim();
        }
      });
    };

    const update = () => {
      const base = (priceTable[state.service] && priceTable[state.service][state.scale]) || [1800, 3400];
      const mult = condMult[state.cond] || 1.0;
      const lo = Math.round((base[0] * mult) / 50) * 50;
      const hi = Math.round((base[1] * mult) / 50) * 50;
      const out = document.getElementById('calcRangeVal');
      if (out) out.textContent = '$' + lo.toLocaleString('en-US') + ' – $' + hi.toLocaleString('en-US');
      const rSvc = document.getElementById('rcptSvc');
      const rScale = document.getElementById('rcptScale');
      const rCond = document.getElementById('rcptCond');
      if (rSvc) rSvc.textContent = labels.service;
      if (rScale) rScale.textContent = labels.scale;
      if (rCond) rCond.textContent = labels.cond;
    };

    calc.querySelectorAll('.calc-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const g = btn.dataset.group;
        calc.querySelectorAll('.calc-btn[data-group="' + g + '"]').forEach((b) => b.classList.toggle('active', b === btn));
        syncLabels();
        update();
      });
    });
    syncLabels();
    update();
  }

  // Native <dialog closedby="any"> Lightbox + Safari fallback
  const dialog = document.getElementById('photoLightbox');
  const lbImg = document.getElementById('lightboxImg');
  const lbTitle = document.getElementById('lightboxTitle');
  const lbCaption = document.getElementById('lightboxCaption');

  if (dialog && lbImg) {
    document.querySelectorAll('[data-lightbox-src]').forEach((btn) => {
      btn.addEventListener('click', () => {
        lbImg.src = btn.getAttribute('data-lightbox-src') || '';
        lbImg.alt = btn.getAttribute('data-lightbox-title') || 'Customer review photo';
        if (lbTitle) lbTitle.textContent = btn.getAttribute('data-lightbox-title') || '';
        if (lbCaption) lbCaption.textContent = btn.getAttribute('data-lightbox-caption') || '';
        dialog.showModal();
      });
    });
    if (!('closedBy' in HTMLDialogElement.prototype)) {
      const outside = (e) => {
        const r = dialog.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      };
      let pressedOutside = false;
      dialog.addEventListener('pointerdown', (e) => { pressedOutside = outside(e); });
      dialog.addEventListener('pointerup', (e) => { if (pressedOutside && outside(e)) dialog.close(); });
    }
  }

  // Interactive Topic Chips (highlight matching reviews & auto-open extra reviews if matched there)
  const topicPills = Array.from(document.querySelectorAll('.topic-pill[data-topic]'));
  if (topicPills.length > 0) {
    const revCards = Array.from(document.querySelectorAll('#reviews .rev-spotlight, #reviews .rev-card'));
    const moreDisc = document.querySelector('#reviews details.gm1-disclosure');
    let activeTopic = '';
    topicPills.forEach((pill) => {
      pill.addEventListener('click', () => {
        const topic = (pill.getAttribute('data-topic') || '').toLowerCase();
        activeTopic = activeTopic === topic ? '' : topic;
        topicPills.forEach((p) => {
          const isAct = activeTopic !== '' && (p.getAttribute('data-topic') || '').toLowerCase() === activeTopic;
          p.classList.toggle('active', isAct);
          p.setAttribute('aria-pressed', String(isAct));
        });
        let matchedInMore = false;
        const words = activeTopic ? activeTopic.split(/\s+/).filter((w) => w.length >= 3) : [];
        revCards.forEach((card) => {
          if (!activeTopic) {
            card.classList.remove('topic-match');
            return;
          }
          const txt = (card.textContent || '').toLowerCase();
          const hit = txt.includes(activeTopic) || (words.length > 0 && words.every((w) => txt.includes(w)));
          card.classList.toggle('topic-match', hit);
          if (hit && moreDisc && moreDisc.contains(card)) matchedInMore = true;
        });
        if (matchedInMore && moreDisc && !moreDisc.open) moreDisc.open = true;
      });
    });
  }

  // Silent Visitor Radar (English showcase pages only)
  const slug = document.body.getAttribute('data-radar-slug');
  const lang = document.body.getAttribute('data-page-lang');
  if (slug && lang === 'en') {
    try {
      fetch('/api/radar', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slug,
          referrer: document.referrer || '',
          screen: window.innerWidth + 'x' + window.innerHeight,
        }),
        keepalive: true,
      }).catch(() => {});
    } catch (_) {}
  }
})();
""".strip()


def render_contractor_page(lead: Dict[str, Any], css_v: str, js_v: str, is_ru: bool = False, total_leads: int = 178) -> str:
    pal = ACCENT_PALETTES.get(lead.get("palette", "hydro"), ACCENT_PALETTES["hydro"])
    loc_en = f"{lead['city']}, {lead['state']}" if lead["city"] else lead["state"]
    loc_ru = f"{lead['city']}, {lead['stateRu']}" if lead["city"] else lead["stateRu"]
    loc = loc_ru if is_ru else loc_en

    has_phone = bool((lead.get("phone") or "").strip() and (lead.get("phoneE164") or "").strip())
    has_equipment = bool(lead.get("equipment"))
    nav_items = [
        ("#services", "Услуги" if is_ru else "Services"),
        *([("#equipment", "Техника" if is_ru else "Equipment")] if has_equipment else []),
        ("#standards", "Стандарты" if is_ru else "Standards"),
        ("#calculator", "Расчёт" if is_ru else "Estimate"),
        ("#reviews", "Отзывы" if is_ru else "Reviews"),
    ]
    nav_html = "\n".join(f'<a href="{href}">{esc(label)}</a>' for href, label in nav_items)

    # RU-only internal review micro-bar (strictly OMITTED on EN pages!)
    ru_bar_html = ""
    if is_ru:
        ru_bar_html = f"""
        <div class="ru-bar">
          <div class="wrap ru-bar-inner">
            <a class="ru-back" href="/">← Все {total_leads} компаний</a>
            <div class="ru-lang-switch" aria-label="Переключатель языка">
              <a href="/{esc(lead['slug'])}">EN</a>
              <a href="/{esc(lead['slug'])}/ru" class="active">RU</a>
            </div>
          </div>
        </div>
        """

    headline = lead["offer"]["headlineRu"] if is_ru else lead["offer"]["headlineEn"]
    copy_pack = lead.get("copy") or {}
    subhead = (
        copy_pack.get("heroSubRu") if is_ru else copy_pack.get("heroSubEn")
    ) or (lead["offer"]["subRu"] if is_ru else lead["offer"]["subEn"])
    svc_lead = (
        copy_pack.get("servicesLeadRu") if is_ru else copy_pack.get("servicesLeadEn")
    ) or (f"Бурение, насосы и водоснабжение в {loc}." if is_ru else f"Well drilling, pump service, and groundwater systems across {loc}.")

    # Distinct Hero quote vs Featured Spotlight review (strictly zero duplication!)
    all_revs = lead.get("reviews") or []
    featured_idx = lead.get("featuredReviewIdx")
    hero_idx = lead.get("heroReviewIdx")
    featured_rev = all_revs[featured_idx] if (featured_idx is not None and featured_idx < len(all_revs)) else (all_revs[0] if all_revs else None)
    hero_rev = all_revs[hero_idx] if (hero_idx is not None and hero_idx < len(all_revs)) else featured_rev
    hero_quote_text = f"“{hero_rev['text']}”" if hero_rev else ""

    # Band 2: Numbered Architectural Services Ledger (ZERO boxed cards, ZERO meta-copy!)
    svc_rows = []
    for idx, s in enumerate(lead["services"], start=1):
        svc_rows.append(f"""
        <div class="ledger-row">
          <div class="ledger-num">{idx:02d}</div>
          <div class="ledger-body">
            <div class="ledger-top-line">
              <h3 class="ledger-title">{esc(s['titleRu'] if is_ru else s['titleEn'])}</h3>
              <span class="ledger-spec">{esc(s['specRu'] if is_ru else s['specEn'])}</span>
            </div>
            <p class="ledger-desc">{esc(s['descRu'] if is_ru else s['descEn'])}</p>
          </div>
        </div>
        """)

    # Band 3: Equipment Blueprint Spec Matrix (STRICTLY NO PHOTOS, ZERO meta-copy!)
    eq_section_html = ""
    if has_equipment:
        eq_rows = []
        for idx, eq in enumerate(lead["equipment"], start=1):
            pts = eq["pointsRu"] if is_ru else eq["pointsEn"]
            pts_html = "\n".join(f'<li><span class="spec-tick" aria-hidden="true">▸</span><span>{esc(pt)}</span></li>' for pt in pts)
            eq_rows.append(f"""
            <div class="spec-row">
              <div>
                <div class="spec-code">0{idx} · {esc(eq['badgeRu'] if is_ru else eq['badgeEn']).upper()}</div>
                <h3 class="spec-title">{esc(eq['titleRu'] if is_ru else eq['titleEn'])}</h3>
              </div>
              <p class="spec-desc">{esc(eq['descRu'] if is_ru else eq['descEn'])}</p>
              <ul class="spec-checks">{pts_html}</ul>
            </div>
            """)
        eq_section_html = f"""
        <section id="equipment" class="band-equipment">
          <div class="wrap">
            <div class="eq-head-row">
              <div>
                <span class="eyebrow-amber">{'Техническое оснащение' if is_ru else 'Equipment & Field Gear'}</span>
                <h2 class="h2-light">{'Чем и как работает бригада' if is_ru else 'How We Drill, Pull & Test'}</h2>
              </div>
            </div>
            <div class="spec-matrix">
              {''.join(eq_rows)}
            </div>
          </div>
        </section>
        """

    # Band 4: Standards Open Editorial Matrix — UNIQUE REVIEWER QUOTES ONLY (zero repetition!)
    used_std_authors = {hero_rev["author"]} if hero_rev else set()
    std_items = []
    for idx, p in enumerate(lead["pains"], start=1):
        q_html = ""
        p_author = p.get("proofAuthor")
        if p.get("proofQuote") and p_author and p_author not in used_std_authors:
            used_std_authors.add(p_author)
            qs = p["proofQuote"][:145] + ("…" if len(p["proofQuote"]) > 145 else "")
            q_html = f'<blockquote class="std-quote">“{esc(qs)}” — <strong>{esc(p_author)}</strong></blockquote>'
        std_items.append(f"""
        <article class="std-item">
          <div>
            <div class="std-num-line">
              <span class="std-num">{idx:02d}</span>
              <span class="std-badge">{esc(p['badgeRu'] if is_ru else p['badgeEn'])}</span>
            </div>
            <h3 class="std-title">{esc(p['titleRu'] if is_ru else p['titleEn'])}</h3>
            <p class="std-desc">{esc(p['descRu'] if is_ru else p['descEn'])}</p>
          </div>
          {q_html}
        </article>
        """)

    # Band 5: 100% Dynamic Calculator strictly derived from THIS company's verified `services`!
    svc_keys = {s["key"] for s in lead["services"]}
    has_drill = "well_drilling" in svc_keys
    has_pump = "well_pump" in svc_keys
    has_diag = "pump_repair" in svc_keys
    has_irrig = "irrigation_wells" in svc_keys
    has_treat = "water_treatment" in svc_keys
    has_rehab = "well_rehab" in svc_keys
    has_geo = "geothermal_drilling" in svc_keys
    has_emerg = "emergency_water" in svc_keys
    is_treatment_only = svc_keys == {"water_treatment"}
    is_drill_only = has_drill and not (has_pump or has_diag or has_emerg)
    has_any_photos = any(bool(r.get("photos")) for r in all_revs)

    # Step 01 · Service options (ONLY real services offered by this contractor — zero fabrication!)
    calc_service_opts = []
    for s in lead["services"]:
        sk = s["key"]
        if sk == "well_drilling":
            calc_service_opts.append(("drill_new", "Бурение новой скважины" if is_ru else "New Water Well Drilling"))
        elif sk == "well_pump":
            calc_service_opts.append(("pump_replace", "Замена / монтаж насоса" if is_ru else "Well Pump Replacement"))
        elif sk == "pump_repair":
            calc_service_opts.append(("pressure_tank", "Гидроаккумулятор / автоматика" if is_ru else "Pressure Tank & Switch Repair"))
        elif sk == "irrigation_wells":
            calc_service_opts.append(("irrigation_well", "Поливочная скважина" if is_ru else "Irrigation / Farm Well"))
        elif sk == "water_treatment":
            calc_service_opts.append(("water_treatment", "Фильтрация и умягчение воды" if is_ru else "Water Filtration / Softener"))
        elif sk == "well_rehab":
            calc_service_opts.append(("well_rehab", "Восстановление / гидроразрыв" if is_ru else "Well Rehab / Yield Recovery"))
        elif sk == "geothermal_drilling":
            calc_service_opts.append(("geothermal", "Геотермальное бурение" if is_ru else "Geothermal Loop Drilling"))
        elif sk == "emergency_water":
            calc_service_opts.append(("emergency_water", "Срочный выезд (нет воды)" if is_ru else "Urgent No-Water Service"))

    seen_c = set()
    dedup_opts = []
    for k, lbl in calc_service_opts:
        if k not in seen_c:
            seen_c.add(k)
            dedup_opts.append((k, lbl))
    calc_service_opts = dedup_opts[:4]

    if len(calc_service_opts) == 1:
        only_k = calc_service_opts[0][0]
        if only_k == "drill_new":
            calc_service_opts = [
                ("drill_new", "Бурение и обсадка скважины" if is_ru else "Well Drilling & Casing"),
                ("drill_turnkey", "Скважина под ключ (с обвязкой)" if is_ru else "Turnkey Well Setup"),
            ]
        elif only_k == "pump_replace":
            calc_service_opts = [
                ("pump_replace", "Замена глубинного насоса" if is_ru else "Submersible Pump Replacement"),
                ("pump_repair", "Диагностика и ремонт насоса" if is_ru else "Pump Diagnostics & Repair"),
            ]
    if not calc_service_opts:
        calc_service_opts = [("pump_replace", "Обслуживание скважины" if is_ru else "Well System Service")]

    default_price_map = {
        "drill_new": "$7,800 – $14,500",
        "drill_turnkey": "$10,800 – $18,500",
        "pump_replace": "$2,100 – $3,600",
        "pump_repair": "$450 – $980",
        "pressure_tank": "$1,350 – $2,250",
        "irrigation_well": "$6,500 – $11,800",
        "water_treatment": "$2,100 – $3,800",
        "well_rehab": "$3,400 – $5,800",
        "geothermal": "$12,000 – $21,000",
        "emergency_water": "$650 – $1,450",
    }
    initial_calc_price = default_price_map.get(calc_service_opts[0][0], "$2,100 – $3,600")

    calc_svc_btns_html = "\n".join(
        f'<button type="button" class="calc-btn {"active" if i == 0 else ""}" data-group="service" data-val="{esc(val)}">{esc(lbl)}</button>'
        for i, (val, lbl) in enumerate(calc_service_opts)
    )

    # Step 02 · Depth / Scale options (strictly adapted to trade)
    if is_treatment_only:
        step2_lbl = "02 · Масштаб объекта" if is_ru else "02 · Property Size"
        scale_opts = [
            ("small", "Небольшой дом (1–2 санузла)" if is_ru else "Standard Home (1–2 Baths)"),
            ("std", "Семейный дом (3+ санузла)" if is_ru else "Large Home (3+ Baths)"),
            ("large", "Высокое железо / жёсткость" if is_ru else "Heavy Iron / Sulfur Well"),
            ("deep", "Ферма / коммерческий объект" if is_ru else "Farm / Commercial Flow"),
        ]
        rcpt_scale_lbl = "Масштаб" if is_ru else "Property"
    else:
        step2_lbl = "02 · Примерная глубина скважины" if is_ru else "02 · Approximate Well Depth"
        scale_opts = [
            ("small", "Неглубокая (< 100 ft)" if is_ru else "Shallow (< 100 ft)"),
            ("std", "Стандартная (100–250 ft)" if is_ru else "Standard (100–250 ft)"),
            ("large", "Глубокая (250–450 ft)" if is_ru else "Deep (250–450 ft)"),
            ("deep", "Сверхглубокая (450+ ft)" if is_ru else "Extra Deep (450+ ft)"),
        ]
        rcpt_scale_lbl = "Глубина" if is_ru else "Depth"

    calc_scale_btns_html = "\n".join(
        f'<button type="button" class="calc-btn {"active" if val == "std" else ""}" data-group="scale" data-val="{esc(val)}">{esc(lbl)}</button>'
        for val, lbl in scale_opts
    )

    # Step 03 · Site / System Condition (strictly adapted to verified services)
    if is_drill_only:
        step3_lbl = "03 · Условия участка и грунта" if is_ru else "03 · Site Access & Ground"
        cond_opts = [
            ("good", "Свободный заезд буровой" if is_ru else "Open Yard Rig Access"),
            ("moderate", "Сложный подъезд / плотная застройка" if is_ru else "Tight / Wooded Lot Access"),
            ("heavy", "Скальные породы / сложный грунт" if is_ru else "Hard Rock / Deep Formation"),
        ]
        rcpt_cond_lbl = "Условия" if is_ru else "Site"
        receipt_note_txt = (
            "Точная смета подтверждается после осмотра подъезда для буровой и уточнения геологии участка."
            if is_ru else
            "Final written pricing is confirmed after checking rig access, local permits, and expected depth."
        )
    else:
        step3_lbl = "03 · Текущая ситуация с водой" if is_ru else "03 · Current Water Status"
        cond_opts = [
            ("good", "Плановая замена / модернизация" if is_ru else "Planned Upgrade / New Install"),
            ("moderate", "Слабый напор / перебои" if is_ru else "Low Pressure / Short-Cycling"),
            ("heavy", "Нет воды (нужен срочный выезд)" if is_ru else "No Water / Urgent Dispatch"),
        ]
        rcpt_cond_lbl = "Статус" if is_ru else "Status"
        receipt_note_txt = (
            "Точная стоимость подтверждается после диагностики на участке и уточнения глубины и типа оборудования."
            if is_ru else
            "Final pricing is confirmed on-site after inspecting well depth, electrical readings, and equipment specs."
        )

    calc_cond_btns_html = "\n".join(
        f'<button type="button" class="calc-btn {"active" if val == "good" else ""}" data-group="cond" data-val="{esc(val)}">{esc(lbl)}</button>'
        for val, lbl in cond_opts
    )

    # Dynamic Hero Footer scroll label (NEVER promises Equipment or Photos if not present!)
    foot_parts_en = ["Services"]
    foot_parts_ru = ["Услуги"]
    if has_equipment:
        foot_parts_en.append("Equipment")
        foot_parts_ru.append("техника")
    foot_parts_en.append("Standards")
    foot_parts_ru.append("стандарты")
    if has_any_photos:
        foot_parts_en.append("Project Photos")
        foot_parts_ru.append("фото работ")
    else:
        foot_parts_en.append("Reviews")
        foot_parts_ru.append("отзывы")
    hero_foot_label = (
        f"{', '.join(foot_parts_ru[:-1])} и {foot_parts_ru[-1]} ↓"
        if is_ru else
        f"Scroll for {', '.join(foot_parts_en[:-1])} & {foot_parts_en[-1]} ↓"
    )
    reviews_eyebrow = (
        ("Отзывы и фото работ" if has_any_photos else "Отзывы клиентов")
        if is_ru else
        ("Customer Reviews & Photos" if has_any_photos else "Customer Reviews")
    )
    reviews_heading = (
        ("Реальные выполненные работы" if has_any_photos else "Что говорят клиенты")
        if is_ru else
        ("Recent Jobs & Client Feedback" if has_any_photos else "What Local Clients Say")
    )

    # GM1 Evidence-Backed Dynamic Data Pack (gracefully omitted when absent)
    gm1 = lead.get("gm1") or {}
    gm1_badges = gm1.get("badges") or []
    gm1_modules = gm1.get("modules") or []
    gm1_topics = gm1.get("topics") or []
    gm1_hours = gm1.get("hours") or {}
    gm1_more_revs = gm1.get("moreReviews") or []
    gm1_payments = (gm1.get("paymentsRu") if is_ru else gm1.get("paymentsEn")) or []
    gm1_profiles = gm1.get("profiles") or []
    gm1_online_est = bool(gm1.get("hasOnlineEstimates"))

    # Hero compact verified badges (max 3 pills, zero bloat)
    hero_badges_html = ""
    if gm1_badges:
        pills = "".join(
            f'<span class="p-trust-pill"><span class="p-trust-dot" aria-hidden="true"></span>{esc(b["ru"] if is_ru else b["en"])}</span>'
            for b in gm1_badges[:3]
        )
        hero_badges_html = f'<div class="p-dossier-badges">{pills}</div>'

    # Dynamic Band 4.5: Operational Highlights (renders ONLY when >= 2 verified GM1 modules exist)
    highlights_section_html = ""
    if len(gm1_modules) >= 2:
        hl_cards = []
        for m in gm1_modules[:3]:
            q_html = ""
            if m.get("quoteText") and m.get("quoteAuthor"):
                q_html = f'<blockquote class="hl-quote">“{esc(m["quoteText"])}” — <strong>{esc(m["quoteAuthor"])}</strong></blockquote>'
            else:
                q_html = "<div></div>"
            hl_cards.append(f"""
            <article class="hl-card">
              <div>
                <span class="hl-tag">{esc(m['tagRu'] if is_ru else m['tagEn'])}</span>
                <h3 class="hl-title">{esc(m['titleRu'] if is_ru else m['titleEn'])}</h3>
              </div>
              <p class="hl-desc">{esc(m['descRu'] if is_ru else m['descEn'])}</p>
              {q_html}
            </article>
            """)
        cols_cls = "cols-3" if len(gm1_modules) >= 3 else "cols-2"
        highlights_section_html = f"""
        <section id="highlights" class="band-highlights">
          <div class="wrap">
            <div class="hl-head">
              <span class="eyebrow-amber">{'Специализация и график' if is_ru else 'Crew Profile & Dispatch'}</span>
              <h2 class="h2-light">{'Как мы работаем с объектами в регионе' if is_ru else f'Built for {loc} Well Owners'}</h2>
            </div>
            <div class="hl-grid {cols_cls}">
              {''.join(hl_cards)}
            </div>
          </div>
        </section>
        """

    # Calculator dynamic accepted payments + online estimates callout
    payments_line_html = ""
    if gm1_payments:
        payments_line_html = f'<div class="receipt-line"><span>{"Способы оплаты" if is_ru else "Payments"}</span><strong>{esc(", ".join(gm1_payments[:3]))}</strong></div>'
    online_est_html = ""
    if gm1_online_est:
        online_est_html = (
            '<div class="receipt-online-badge">'
            '<span class="p-trust-dot" aria-hidden="true"></span>'
            f'<span>{"Доступен предварительный расчёт по телефону или онлайн — сообщите глубину и симптомы." if is_ru else "Quick remote & online estimates available — share your well depth or symptoms."}</span>'
            '</div>'
        )

    owner_reply_title = (
        f"Ответ · {lead['ownerName']}" if (is_ru and lead.get("ownerName"))
        else ("Ответ компании" if is_ru
              else (f"Response from {lead['ownerName']}" if lead.get("ownerName") else "Owner response"))
    )

    def render_owner_reply(resp_text: str) -> str:
        if not resp_text:
            return ""
        return (
            '<div class="owner-reply">'
            f'<span class="owner-reply-label">{esc(owner_reply_title)}</span>'
            f'{esc(resp_text)}'
            '</div>'
        )

    # Band 6: Craft Topic Chips bar
    topic_bar_html = ""
    if gm1_topics:
        t_btns = "".join(
            f'<button type="button" class="topic-pill" data-topic="{esc(t["topic"])}" aria-pressed="false">'
            f'<span>{esc(t["labelRu"] if is_ru else t["labelEn"])}</span>'
            f'<span class="topic-cnt">{int(t["count"])}</span>'
            f'</button>'
            for t in gm1_topics[:6]
        )
        topic_bar_html = f'<div class="topic-bar" role="group" aria-label="{"Часто отмечают в отзывах" if is_ru else "Commonly mentioned in reviews"}">{t_btns}</div>'

    # Band 6: Featured Photo Review Spotlight + Balanced Subgrid
    spotlight_html = ""
    if featured_rev:
        has_spot_photos = bool(featured_rev.get("photos"))
        spot_photos_html = ""
        if has_spot_photos:
            p_btns = []
            for p_i, p_url in enumerate(featured_rev["photos"], start=1):
                pt = f"Фото к отзыву {featured_rev['author']} (#{p_i})" if is_ru else f"Customer photo from {featured_rev['author']}'s review (#{p_i})"
                cap = f"{featured_rev['author']} — {featured_rev['text'][:120]}…"
                p_btns.append(f"""
                <button type="button" class="rev-img-btn"
                  data-lightbox-src="{esc(p_url)}"
                  data-lightbox-title="{esc(pt)}"
                  data-lightbox-caption="{esc(cap)}"
                  aria-label="{esc(pt)}">
                  <img src="{esc(p_url)}" alt="{esc(pt)}" loading="lazy" decoding="async">
                </button>
                """)
            single_cls = " single-photo" if len(featured_rev["photos"]) == 1 else ""
            spot_photos_html = f'<div class="spot-photos{single_cls}">{"".join(p_btns)}</div>'
        spotlight_html = f"""
        <article class="rev-spotlight{' has-photos' if has_spot_photos else ''}">
          <div>
            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
              {render_stars_svg(featured_rev['rating'], 17)}
              <span class="rev-date">{esc(featured_rev['date'])}</span>
            </div>
            <p class="spot-quote">“{esc(featured_rev['text'])}”</p>
            <div class="rev-author">— {esc(featured_rev['author'])}</div>
            {render_owner_reply(featured_rev.get('ownerResponse') or '')}
          </div>
          {spot_photos_html}
        </article>
        """

    raw_other = [
        r for r in all_revs
        if r is not featured_rev and (r is not hero_rev or len(all_revs) <= 4)
    ]
    if len(raw_other) >= 4:
        other_revs = raw_other[:4]
        rev_grid_cls = "rev-grid"
    elif len(raw_other) == 3:
        other_revs = raw_other
        rev_grid_cls = "rev-grid cols-3"
    else:
        other_revs = raw_other
        rev_grid_cls = "rev-grid"

    def build_rev_card(r: Dict[str, Any]) -> str:
        photos_strip = ""
        if r.get("photos"):
            btns = []
            for pi, pu in enumerate(r["photos"], start=1):
                pt = f"Фото к отзыву {r['author']} (#{pi})" if is_ru else f"Customer photo from {r['author']}'s review (#{pi})"
                cap = f"{r['author']} — {r['text'][:120]}…"
                btns.append(f"""
                <button type="button" class="rev-img-btn"
                  data-lightbox-src="{esc(pu)}"
                  data-lightbox-title="{esc(pt)}"
                  data-lightbox-caption="{esc(cap)}"
                  aria-label="{esc(pt)}">
                  <img src="{esc(pu)}" alt="{esc(pt)}" loading="lazy" decoding="async">
                </button>
                """)
            photos_strip = f'<div class="rev-thumb-strip">{"".join(btns)}</div>'
        return f"""
        <article class="rev-card">
          <div class="rev-card-head">
            {render_stars_svg(r['rating'], 14)}
            <span class="rev-date">{esc(r['date'])}</span>
          </div>
          <div class="rev-body-col">
            <p class="rev-text">“{esc(r['text'])}”</p>
            {photos_strip}
            {render_owner_reply(r.get('ownerResponse') or '')}
          </div>
          <div class="rev-card-foot">
            <span class="rev-author">{esc(r['author'])}</span>
          </div>
        </article>
        """

    other_cards = [build_rev_card(r) for r in other_revs]

    more_reviews_html = ""
    if gm1_more_revs:
        m_cards = [build_rev_card(r) for r in gm1_more_revs[:6]]
        m_cnt = len(m_cards)
        m_cls = "rev-grid cols-3" if m_cnt in (3, 6) else "rev-grid"
        m_lbl = f"Показать ещё {m_cnt} отзывов клиентов" if is_ru else f"Read {m_cnt} more customer reviews"
        more_reviews_html = f"""
        <details class="gm1-disclosure">
          <summary>{esc(m_lbl)}</summary>
          <div class="more-rev-wrap">
            <div class="{m_cls}">{"".join(m_cards)}</div>
          </div>
        </details>
        """

    # Band 7: Dynamic Weekly Hours Disclosure + Verified Social Profiles
    contact_hours_html = ""
    hrs_sum = (gm1_hours.get("summaryRu") if is_ru else gm1_hours.get("summaryEn")) or ""
    hrs_rows = gm1_hours.get("rows") or []
    if hrs_sum:
        rows_markup = ""
        if len(hrs_rows) >= 5:
            h_items = "".join(
                f'<div class="hours-row{" is-closed" if hr.get("isClosed") else ""}">'
                f'<span>{esc(hr["dayRu"] if is_ru else hr["dayEn"])}</span>'
                f'<span>{esc(hr["hoursRu"] if is_ru else hr["hoursEn"])}</span>'
                f'</div>'
                for hr in hrs_rows
            )
            rows_markup = f"""
            <details class="hours-disclosure">
              <summary>{'Расписание на неделю' if is_ru else 'Full 7-day hours'}</summary>
              <div class="hours-table">{h_items}</div>
            </details>
            """
        contact_hours_html = f'<div class="contact-hours-line">🕒 {esc(hrs_sum)}</div>{rows_markup}'

    contact_links_items = []
    if lead.get("mapsUrl"):
        contact_links_items.append(f'<a href="{esc(lead["mapsUrl"])}" target="_blank" rel="noopener noreferrer">{"Построить маршрут ↗" if is_ru else "Get Directions ↗"}</a>')
    for prof in gm1_profiles:
        contact_links_items.append(f'<a href="{esc(prof["url"])}" target="_blank" rel="noopener noreferrer">{esc(prof["network"])} ↗</a>')
    contact_links_html = f'<div class="contact-links-row">{"".join(contact_links_items)}</div>' if contact_links_items else ""

    # CTA helpers (handles the 2 companies without phone cleanly!)
    if has_phone:
        header_cta_html = f"""
        <a href="tel:{esc(lead['phoneE164'])}" class="p-call-btn">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6.62 10.79a15.05 15.05 0 006.59 6.59l2.2-2.2a1 1 0 011.01-.24c1.12.37 2.33.57 3.58.57a1 1 0 011 1V20a1 1 0 01-1 1C10.61 21 3 13.39 3 4a1 1 0 011-1h3.5a1 1 0 011 1c0 1.25.2 2.46.57 3.58a1 1 0 01-.25 1.01l-2.2 2.2z"/></svg>
          <span class="ph-full">{esc(lead['phone'])}</span>
          <span class="ph-short">{'Позвонить' if is_ru else 'Call'}</span>
        </a>"""
        drawer_cta_html = f'<a href="tel:{esc(lead["phoneE164"])}" class="p-btn-amber" style="inline-size:100%;">{"Позвонить: " if is_ru else "Call "}{esc(lead["phone"])}</a>'
        hero_cta_html = f"""
        <a href="tel:{esc(lead['phoneE164'])}" class="p-btn-amber">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6.62 10.79a15.05 15.05 0 006.59 6.59l2.2-2.2a1 1 0 011.01-.24c1.12.37 2.33.57 3.58.57a1 1 0 011 1V20a1 1 0 01-1 1C10.61 21 3 13.39 3 4a1 1 0 011-1h3.5a1 1 0 011 1c0 1.25.2 2.46.57 3.58a1 1 0 01-.25 1.01l-2.2 2.2z"/></svg>
          <span>{'Позвонить: ' if is_ru else 'Call '}{esc(lead['phone'])}</span>
        </a>"""
        svc_cta_html = f'<a href="tel:{esc(lead["phoneE164"])}" class="btn-ink">{"Обсудить ваш объект →" if is_ru else "Discuss Your Well →"}</a>'
        rcpt_cta_html = f'<a href="tel:{esc(lead["phoneE164"])}" class="p-btn-amber" style="inline-size:100%;">{"Уточнить смету: " if is_ru else "Confirm Quote: "}{esc(lead["phone"])}</a>'
        contact_big_html = f'<a href="tel:{esc(lead["phoneE164"])}" class="big-phone-link">{esc(lead["phone"])}</a>'
        footer_right_txt = lead["phone"]
        mobile_primary_cta = f'<a href="tel:{esc(lead["phoneE164"])}" style="background:var(--accent);color:var(--accent-cta-text);">{"📞 Позвонить" if is_ru else "📞 Call " + esc(lead["phone"])}</a>'
    else:
        fallback_href = lead["mapsUrl"] if lead.get("mapsUrl") else "#contact"
        target_attr = ' target="_blank" rel="noopener noreferrer"' if lead.get("mapsUrl") else ""
        header_cta_html = f'<a href="#contact" class="p-call-btn"><span class="ph-full">{"Контакты" if is_ru else "Contact"}</span><span class="ph-short">{"Контакты" if is_ru else "Contact"}</span></a>'
        drawer_cta_html = f'<a href="#contact" class="p-btn-amber" style="inline-size:100%;">{"Связаться с бригадой" if is_ru else "Contact Crew"}</a>'
        hero_cta_html = f'<a href="{esc(fallback_href)}"{target_attr} class="p-btn-amber"><span>{"Связаться с бригадой ↗" if is_ru else "Get Directions & Contact ↗"}</span></a>'
        svc_cta_html = f'<a href="#contact" class="btn-ink">{"Связаться с нами →" if is_ru else "Get in Touch →"}</a>'
        rcpt_cta_html = f'<a href="{esc(fallback_href)}"{target_attr} class="p-btn-amber" style="inline-size:100%;">{"Запросить точную смету ↗" if is_ru else "Request Written Quote ↗"}</a>'
        contact_big_html = f'<a href="{esc(fallback_href)}"{target_attr} class="p-btn-amber" style="margin-block-start:16px;">{"Открыть карточку и маршрут ↗" if is_ru else "View Directions & Hours ↗"}</a>'
        footer_right_txt = loc
        mobile_primary_cta = f'<a href="#contact" style="background:var(--accent);color:var(--accent-cta-text);">{"📍 Контакты" if is_ru else "📍 Contact"}</a>'

    page_title = f"{lead['name']} — {headline}"
    return f"""<!doctype html>
<html lang="{'ru' if is_ru else 'en'}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(page_title)}</title>
  <meta name="description" content="{esc(subhead)}">
  <meta property="og:title" content="{esc(page_title)}">
  <meta property="og:description" content="{esc(subhead)}">
  <meta property="og:type" content="website">
  <link rel="stylesheet" href="/assets/well.css?v={css_v}">
  <style>
    :root {{
      --accent: {pal['accent']};
      --accent-hover: {pal['hover']};
      --accent-dark: {pal['dark']};
      --accent-cta-text: {pal['ctaText']};
      --accent-glow: {pal['glow']};
      --accent-grid: {pal['grid']};
      --accent-kicker: {pal['kicker']};
    }}
  </style>
</head>
<body data-page-lang="{'ru' if is_ru else 'en'}" data-radar-slug="{esc(lead['slug'])}">
  {ru_bar_html}

  <header class="p-header">
    <div class="wrap p-header-row">
      <a href="#top" class="p-brand">
        <span class="p-mark" aria-hidden="true">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2.5C12 2.5 6 9.5 6 14a6 6 0 0 0 12 0c0-4.5-6-11.5-6-11.5z"/><path d="M9.5 14.5a2.5 2.5 0 0 0 2.5 2.5"/></svg>
        </span>
        <span class="p-brand-meta">
          <span class="p-brand-name">{esc(lead['name'])}</span>
          <span class="p-brand-loc">{esc(loc)}</span>
        </span>
      </a>

      <nav class="p-nav" aria-label="{'Основная навигация' if is_ru else 'Primary navigation'}">
        {nav_html}
      </nav>

      <div class="p-head-actions">
        {header_cta_html}
        <button id="menuToggleBtn" type="button" class="p-menu-btn" aria-label="{'Меню' if is_ru else 'Toggle menu'}" aria-expanded="false" aria-controls="mobileDrawer">
          <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
        </button>
      </div>
    </div>

    <div id="mobileDrawer" class="p-drawer">
      <div class="p-drawer-grid">{nav_html}</div>
      {drawer_cta_html}
    </div>
  </header>

  <main id="top">
    <!-- BAND 1: FULL-VIEWPORT DARK INDUSTRIAL HERO + CONTRASTING WARM-PAPER DOSSIER -->
    <section class="p-hero">
      <div class="p-hero-main">
        <div class="wrap p-hero-grid">
          <div class="p-hero-left">
            <div class="p-kicker-row">
              <span class="p-kicker-bar" aria-hidden="true"></span>
              <span>{esc(loc)}</span>
            </div>

            <h1 class="p-hero-h1">{esc(headline)}</h1>
            <p class="p-hero-sub">{esc(subhead)}</p>

            <div class="p-hero-ctas">
              {hero_cta_html}
              <a href="#calculator" class="p-btn-ghost">{'Рассчитать бюджет →' if is_ru else 'Ballpark Calculator →'}</a>
            </div>
          </div>

          <aside class="p-dossier" aria-label="{'Репутация и контакты' if is_ru else 'Customer Rating & Info'}">
            <div class="p-dossier-top">
              <div class="p-dossier-score-wrap">
                <span class="p-dossier-score">{lead['rating']:.1f}</span>
                <div>
                  {render_stars_svg(lead['rating'], 17)}
                  <div class="p-dossier-cnt">{lead['reviewCount']} {'отзывов клиентов' if is_ru else 'customer reviews'}</div>
                </div>
              </div>
            </div>

            {hero_badges_html}

            {f'<blockquote class="p-dossier-quote">{esc(hero_quote_text)}</blockquote><div class="p-dossier-author">— {esc(hero_rev["author"])}</div>' if hero_rev else ''}

            <div class="p-dossier-rows">
              {f'<div class="p-dossier-row"><span class="p-dossier-k">{"Руководитель" if is_ru else "Crew Lead"}</span><span class="p-dossier-v">{esc(lead["ownerName"])}</span></div>' if lead.get("ownerName") else ''}
              <div class="p-dossier-row">
                <span class="p-dossier-k">{'Адрес' if is_ru else 'Service Area'}</span>
                <span class="p-dossier-v">{esc(lead['address'])}</span>
              </div>
              {f'<div class="p-dossier-row"><span class="p-dossier-k">{"Отзывы" if is_ru else "Reviews"}</span><span class="p-dossier-v"><a href="{esc(lead["mapsUrl"])}" target="_blank" rel="noopener noreferrer">{"Читать все отзывы ↗" if is_ru else "Read all reviews ↗"}</a></span></div>' if lead.get("mapsUrl") else ''}
            </div>
          </aside>
        </div>
      </div>

      <div class="wrap p-hero-foot">
        <a href="#services">{esc(hero_foot_label)}</a>
      </div>
    </section>

    <!-- BAND 2: WARM STONE · STICKY SPLIT + NUMBERED SERVICES LEDGER -->
    <section id="services" class="band-services">
      <div class="wrap split-ledger">
        <div class="ledger-sticky">
          <span class="eyebrow-dark">{'Услуги' if is_ru else 'Services'}</span>
          <h2 class="h2-dark">{'Какие работы выполняем' if is_ru else 'What We Handle'}</h2>
          <p class="lead-dark">{esc(svc_lead)}</p>
          {svc_cta_html}
        </div>

        <div class="ledger-list">
          {''.join(svc_rows)}
        </div>
      </div>
    </section>

    <!-- BAND 3: DARK BLUEPRINT EQUIPMENT SPEC SHEET (ZERO PHOTOS) -->
    {eq_section_html}

    <!-- BAND 4: PURE WHITE OPEN EDITORIAL STANDARDS (NO CARD BOXES) -->
    <section id="standards" class="band-standards">
      <div class="wrap">
        <div class="std-header">
          <span class="eyebrow-dark">{'Стандарты работы' if is_ru else 'Work Standards'}</span>
          <h2 class="h2-dark">{'Как организована работа на объекте' if is_ru else 'How Every Well Job Is Handled'}</h2>
        </div>

        <div class="std-matrix">
          {''.join(std_items)}
        </div>
      </div>
    </section>

    <!-- DYNAMIC BAND 4.5: GM1 EVIDENCE-BACKED OPERATIONAL HIGHLIGHTS -->
    {highlights_section_html}

    <!-- BAND 5: FLOATING DARK ESTIMATING CONSOLE + LIVE PAPER RECEIPT -->
    <section id="calculator" class="band-calc">
      <div class="wrap">
        <div class="std-header" style="margin-block-end:24px;">
          <span class="eyebrow-dark">{'Быстрый ориентир бюджета' if is_ru else '10-Second Ballpark Estimator'}</span>
          <h2 class="h2-dark">{'Прикиньте стоимость работ до звонка' if is_ru else 'Estimate Your Well Project Range'}</h2>
        </div>

        <div id="wellCalc" class="calc-console">
          <div class="calc-left">
            <div class="calc-grp">
              <span class="calc-step-lbl">{'01 · Тип работ' if is_ru else '01 · Project Type'}</span>
              <div class="calc-opts">
                {calc_svc_btns_html}
              </div>
            </div>

            <div class="calc-grp">
              <span class="calc-step-lbl">{esc(step2_lbl)}</span>
              <div class="calc-opts">
                {calc_scale_btns_html}
              </div>
            </div>

            <div class="calc-grp">
              <span class="calc-step-lbl">{esc(step3_lbl)}</span>
              <div class="calc-opts">
                {calc_cond_btns_html}
              </div>
            </div>
          </div>

          <div class="calc-receipt">
            <div>
              <div class="receipt-kicker">{'Ориентировочный расчёт' if is_ru else 'Estimated Project Range'}</div>
              <div id="calcRangeVal" class="receipt-price">{esc(initial_calc_price)}</div>
              <div class="receipt-lines">
                <div class="receipt-line"><span>{'Услуга' if is_ru else 'Scope'}</span><strong id="rcptSvc">—</strong></div>
                <div class="receipt-line"><span>{esc(rcpt_scale_lbl)}</span><strong id="rcptScale">—</strong></div>
                <div class="receipt-line"><span>{esc(rcpt_cond_lbl)}</span><strong id="rcptCond">—</strong></div>
                {payments_line_html}
              </div>
              {online_est_html}
            </div>
            <div>
              <p class="receipt-note" style="margin-block-end:12px;">{esc(receipt_note_txt)}</p>
              {rcpt_cta_html}
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- BAND 6: SOFT STONE REVIEWS · FEATURED PHOTO SPOTLIGHT + BALANCED SUBGRID -->
    <section id="reviews" class="band-reviews">
      <div class="wrap">
        <div class="rev-head-flex">
          <div>
            <span class="eyebrow-dark">{esc(reviews_eyebrow)}</span>
            <h2 class="h2-dark">{esc(reviews_heading)}</h2>
          </div>
          {f'<a href="{esc(lead["mapsUrl"])}" target="_blank" rel="noopener noreferrer" class="btn-ink">{"Все отзывы клиентов ↗" if is_ru else "Read More Reviews ↗"}</a>' if lead.get("mapsUrl") else ''}
        </div>

        {topic_bar_html}

        {spotlight_html}

        {f'<div class="{rev_grid_cls}">{"".join(other_cards)}</div>' if other_cards else ''}

        {more_reviews_html}
      </div>
    </section>

    <!-- BAND 7: BOLD CLOSING CONTACT BANNER -->
    <section id="contact" class="band-contact">
      <div class="wrap">
        <div class="contact-banner">
          <div>
            <span class="eyebrow-amber">{'Диагностика и расчёт' if is_ru else 'Site Visit & Estimate'}</span>
            <h2 class="h2-light">{'Запланировать выезд на участок' if is_ru else 'Schedule a Well Site Evaluation'}</h2>
            {contact_big_html}
          </div>

          <div class="contact-box">
            <div style="font-size:18px;font-weight:900;color:#ffffff;">{esc(lead['name'])}</div>
            <div>📍 {esc(lead['address'])}</div>
            {contact_hours_html}
            {contact_links_html}
          </div>
        </div>

        <footer class="footer-bottom">
          <span>© {esc(lead['name'])} · {esc(loc)}</span>
          <span>{esc(footer_right_txt)}</span>
        </footer>
      </div>
    </section>
  </main>

  <div class="p-mobile-bar">
    {mobile_primary_cta}
    <a href="#calculator" style="background:#161f30;color:#f8fafc;border:1px solid #334155;">{'Расчёт' if is_ru else 'Estimate'}</a>
  </div>

  <dialog id="photoLightbox" class="lightbox-dialog" closedby="any" aria-labelledby="lightboxTitle">
    <div class="lightbox-head">
      <h1 id="lightboxTitle" class="lightbox-title">{'Фотография из отзыва' if is_ru else 'Customer Photo'}</h1>
      <form method="dialog">
        <button type="submit" class="lightbox-close">{'Закрыть' if is_ru else 'Close'}</button>
      </form>
    </div>
    <div class="lightbox-body">
      <img id="lightboxImg" class="lightbox-img" src="" alt="">
      <p id="lightboxCaption" class="lightbox-caption"></p>
    </div>
  </dialog>

  <script src="/assets/well.js?v={js_v}" defer></script>
</body>
</html>
"""


def render_directory_page(leads: List[Dict[str, Any]]) -> str:
    rows_html = []
    cnt_drill = 0
    cnt_pump = 0
    cnt_photos = 0
    cnt_247 = 0

    for l in leads:
        skeys = {s["key"] for s in l["services"]}
        tags = []
        if "well_drilling" in skeys or "geothermal_drilling" in skeys:
            tags.append("drill")
            cnt_drill += 1
        if "well_pump" in skeys or "pump_repair" in skeys:
            tags.append("pump")
            cnt_pump += 1
        if l.get("reviewPhotosCount", 0) > 0:
            tags.append("photos")
            cnt_photos += 1
        if ((l.get("gm1") or {}).get("hours") or {}).get("is247"):
            tags.append("247")
            cnt_247 += 1

        photo_badge = f"📷 {l['reviewPhotosCount']}" if l.get("reviewPhotosCount", 0) > 0 else ""
        phone_txt = f" · 📞 {l['phone']}" if l.get("phone") else ""
        rows_html.append(f"""
        <article class="dir-card" data-search="{esc((l['name'] + ' ' + l['city'] + ' ' + l['state'] + ' ' + l['stateRu']).lower())}" data-tags="{esc(' '.join(tags))}">
          <div class="dir-top">
            <span class="dir-pill">{esc(l['state'])} · {esc(l['timezone'])}</span>
            {f'<span class="dir-mgr">{photo_badge}</span>' if photo_badge else ''}
            <span class="dir-rating">★ {l['rating']:.1f} ({l['reviewCount']})</span>
          </div>
          <h2 class="dir-name">{esc(l['name'])}</h2>
          <p class="dir-meta">📍 {esc(l['city'] or l['state'])}, {esc(l['state'])}{esc(phone_txt)}</p>
          <p class="dir-svcs">{esc(' • '.join(s['titleEn'] for s in l['services'][:3]))}</p>
          <div class="dir-links">
            <a href="/{esc(l['slug'])}" target="_blank" class="dir-btn primary">EN Витрина ↗</a>
            <a href="/{esc(l['slug'])}/ru" target="_blank" class="dir-btn">RU Проверка ↗</a>
          </div>
        </article>
        """)

    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Zonus Water Well &amp; Pump Showcase — {len(leads)} компаний</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif; background: #0c1017; color: #e2e8f0; padding: 24px 16px 48px; }}
    .wrap {{ max-width: 1220px; margin: 0 auto; }}
    h1 {{ margin: 0 0 8px; font-size: clamp(1.5rem, 2.5vw, 2.1rem); color: #fff; }}
    .sub {{ color: #94a3b8; font-size: 14px; margin: 0 0 20px; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 20px; }}
    .search-in {{ flex: 1 1 260px; padding: 11px 14px; border-radius: 10px; border: 1px solid #334155; background: #111827; color: #fff; font-size: 14px; }}
    .filter-btn {{ padding: 9px 14px; border-radius: 10px; border: 1px solid #334155; background: #111827; color: #cbd5e1; font-weight: 700; font-size: 13px; cursor: pointer; }}
    .filter-btn.active {{ background: #38bdf8; border-color: #38bdf8; color: #0c1017; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }}
    .dir-card {{ background: #121a29; border: 1px solid #223047; border-radius: 14px; padding: 16px; display: flex; flex-direction: column; justify-content: space-between; gap: 10px; }}
    .dir-top {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 11.5px; }}
    .dir-pill {{ background: #1e293b; color: #cbd5e1; padding: 3px 8px; border-radius: 6px; font-weight: 700; }}
    .dir-mgr {{ background: rgba(56,189,248,0.14); color: #7dd3fc; padding: 3px 8px; border-radius: 6px; font-weight: 700; }}
    .dir-rating {{ margin-left: auto; color: #fcd34d; font-weight: 800; }}
    .dir-name {{ margin: 0; font-size: 16px; color: #fff; line-height: 1.3; }}
    .dir-meta {{ margin: 0; font-size: 12.5px; color: #94a3b8; }}
    .dir-svcs {{ margin: 0; font-size: 12px; color: #cbd5e1; }}
    .dir-links {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; padding-top: 6px; }}
    .dir-btn {{ text-align: center; padding: 8px 10px; border-radius: 9px; text-decoration: none; font-size: 12.5px; font-weight: 700; background: #1e293b; color: #e2e8f0; border: 1px solid #334155; }}
    .dir-btn.primary {{ background: #38bdf8; color: #0c1017; border-color: #38bdf8; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Water Well Drilling, Geothermal &amp; Pump Service — {len(leads)} Витрин</h1>
    <p class="sub">EN-версии без переключателя языков · RU-версии для проверки · Собрано по базе Site1 + GM1 ({len(leads)} компаний · 4 404 отзыва · {cnt_photos} компаний с фото из отзывов)</p>

    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin-bottom:22px;">
      <a href="/askar" style="display:flex;align-items:center;justify-content:space-between;padding:14px 16px;border-radius:14px;background:#131c2c;border:1px solid rgba(56,189,248,0.4);color:#fff;text-decoration:none;font-weight:800;"><span>👨‍💼 Звонилка: Аскар (Well Drilling)</span><span style="font-size:12px;color:#7dd3fc;background:rgba(56,189,248,0.14);padding:3px 9px;border-radius:999px;">50 лидов →</span></a>
    </div>

    <div class="controls">
      <input id="q" class="search-in" type="search" placeholder="Поиск по названию, городу, штату...">
      <button type="button" class="filter-btn active" data-tag="all">Все ({len(leads)})</button>
      <button type="button" class="filter-btn" data-tag="drill">Бурение скважин ({cnt_drill})</button>
      <button type="button" class="filter-btn" data-tag="pump">Насосы и ремонт ({cnt_pump})</button>
      <button type="button" class="filter-btn" data-tag="photos">С фото работ ({cnt_photos})</button>
      <button type="button" class="filter-btn" data-tag="247">24/7 ({cnt_247})</button>
    </div>

    <div id="dirGrid" class="grid">
      {''.join(rows_html)}
    </div>
  </div>
  <script>
    const q = document.getElementById('q');
    const cards = Array.from(document.querySelectorAll('.dir-card'));
    let activeTag = 'all';
    const apply = () => {{
      const v = (q.value || '').trim().toLowerCase();
      cards.forEach(c => {{
        const tags = (c.dataset.tags || '').split(' ');
        const okTag = activeTag === 'all' || tags.includes(activeTag);
        const okQ = !v || (c.dataset.search || '').includes(v);
        c.style.display = (okTag && okQ) ? '' : 'none';
      }});
    }};
    q.addEventListener('input', apply);
    document.querySelectorAll('.filter-btn').forEach(b => {{
      b.addEventListener('click', () => {{
        activeTag = b.dataset.tag;
        document.querySelectorAll('.filter-btn').forEach(x => x.classList.toggle('active', x === b));
        apply();
      }});
    }});
  </script>
</body>
</html>
"""


def main():
    leads = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    OUT_ASSETS.mkdir(parents=True, exist_ok=True)
    OUT_PAGES.mkdir(parents=True, exist_ok=True)

    css_path = OUT_ASSETS / "well.css"
    css_text = css_path.read_text(encoding="utf-8")
    css_v = hashlib.md5(css_text.encode("utf-8")).hexdigest()[:8]
    js_v = hashlib.md5(SHARED_JS.encode("utf-8")).hexdigest()[:8]

    (OUT_ASSETS / "well.js").write_text(SHARED_JS, encoding="utf-8")

    for lead in leads:
        slug_dir = OUT_PAGES / lead["slug"]
        ru_dir = slug_dir / "ru"
        slug_dir.mkdir(parents=True, exist_ok=True)
        ru_dir.mkdir(parents=True, exist_ok=True)

        (slug_dir / "index.html").write_text(
            render_contractor_page(lead, css_v, js_v, is_ru=False, total_leads=len(leads)),
            encoding="utf-8",
        )
        (ru_dir / "index.html").write_text(
            render_contractor_page(lead, css_v, js_v, is_ru=True, total_leads=len(leads)),
            encoding="utf-8",
        )

    (OUT_PAGES / "index.html").write_text(render_directory_page(leads), encoding="utf-8")
    print(f"SUCCESS: Rendered all {len(leads)} EN + {len(leads)} RU pages + National Directory (css v={css_v}, js v={js_v})")


if __name__ == "__main__":
    main()
