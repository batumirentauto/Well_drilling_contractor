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