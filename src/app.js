(function () {
  // 1. Persistent EN / DE language with ?lang=de|en URL support
  function getInitialLang() {
    const params = new URLSearchParams(window.location.search);
    const q = params.get('lang');
    if (q === 'en' || q === 'de') {
      localStorage.setItem('torf_lang', q);
      return q;
    }
    const saved = localStorage.getItem('torf_lang');
    return saved === 'de' ? 'de' : 'en';
  }

  function applyLang(lang) {
    document.documentElement.lang = lang;
    localStorage.setItem('torf_lang', lang);
    document.querySelectorAll('.lang-btn').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.setLang === lang);
    });
  }

  applyLang(getInitialLang());

  document.querySelectorAll('.lang-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const next = btn.dataset.setLang;
      applyLang(next);
      try {
        const url = new URL(window.location.href);
        url.searchParams.set('lang', next);
        window.history.replaceState({}, '', url);
      } catch (_) {}
    });
  });

  // 2. Continuous 3-stop scroll interpolation: Deep Peat -> Warm Murky Peat (through Zagranitsa & Not Your War) -> Archival Paper (at Concept sketches)
  if (document.body.classList.contains('page-home')) {
    const root = document.documentElement;
    const peatDark = [11, 10, 9];     // #0b0a09 (Hero)
    const peatMid  = [27, 31, 24];    // #1b1f18 (Statement + Realized works: deep velvety bog-peat)
    const paper    = [246, 244, 239]; // #f6f4ef (Concept sketches onwards)

    const lightFg  = [238, 235, 229];
    const darkFg   = [24, 23, 21];

    const lerp = (a, b, t) => Math.round(a + (b - a) * t);
    const lerpRGB = (c1, c2, t) => [lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t)];
    const clamp01 = x => Math.max(0, Math.min(1, x));
    const smoothstep = x => x * x * (3 - 2 * x);
    let ticking = false;

    function updateStrata() {
      ticking = false;
      const hero = document.getElementById('top');
      const firstConceptGrid = document.querySelector('#shockwave .concept-grid') || document.querySelector('.concept-grid');
      if (!hero || !firstConceptGrid) return;

      const y = window.scrollY;
      // Phase 1: Hero bottom -> Statement & Realized works (deep peat -> warm murky peat)
      const p1Start = hero.offsetHeight * 0.35;
      const p1End = hero.offsetHeight * 1.15;
      const t1 = smoothstep(clamp01((y - p1Start) / Math.max(200, p1End - p1Start)));

      // Phase 2: Approaching first Concept grid (after Not Your War) -> Warm Archival Paper
      const p2Start = firstConceptGrid.offsetTop - window.innerHeight * 0.92;
      const p2End = firstConceptGrid.offsetTop - window.innerHeight * 0.28;
      const t2 = smoothstep(clamp01((y - p2Start) / Math.max(240, p2End - p2Start)));

      const bgMid = lerpRGB(peatDark, peatMid, t1);
      const bg = lerpRGB(bgMid, paper, t2);

      // Keep text crisp: flip foreground smoothly across the mid-brightness band of Phase 2
      const fgT = smoothstep(clamp01((t2 - 0.32) / 0.38));
      const fg = lerpRGB(lightFg, darkFg, fgT);

      root.style.setProperty('--bg', `rgb(${bg[0]}, ${bg[1]}, ${bg[2]})`);
      root.style.setProperty('--fg', `rgb(${fg[0]}, ${fg[1]}, ${fg[2]})`);
      root.style.setProperty('--muted', `rgba(${fg[0]}, ${fg[1]}, ${fg[2]}, 0.58)`);
      root.style.setProperty('--line', `rgba(${fg[0]}, ${fg[1]}, ${fg[2]}, ${(0.15 - 0.03 * fgT).toFixed(3)})`);
      root.style.setProperty('--bar-bg', `rgba(${bg[0]}, ${bg[1]}, ${bg[2]}, ${(0.74 + 0.14 * t2).toFixed(2)})`);
    }

    function onScroll() {
      if (!ticking) {
        ticking = true;
        window.requestAnimationFrame(updateStrata);
      }
    }

    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll, { passive: true });
    updateStrata();
  }

  // 3. Main Photo/Video Stage + Thumbnail Strip + Process Strip + Calm Museum Lightbox (Work pages)
  const stage = document.getElementById('galleryStage');
  const mainImg = document.getElementById('galleryMain');
  const mainVid = document.getElementById('galleryVideo');
  const capWrap = document.getElementById('galleryCap');
  const thumbs = Array.from(document.querySelectorAll('.gallery-thumb'));
  const processItems = Array.from(document.querySelectorAll('.process-item'));
  const lb = document.getElementById('lightbox');

  const mainItems = stage && (mainImg || mainVid) ? (thumbs.length ? thumbs : [stage]) : [];
  let mainIdx = 0;

  function selectThumb(i) {
    if (!mainItems.length || !stage) return;
    mainIdx = (i + mainItems.length) % mainItems.length;
    const el = mainItems[mainIdx];
    const isVid = el.dataset.type === 'video';
    stage.dataset.type = isVid ? 'video' : 'image';
    stage.dataset.src = el.dataset.src;
    stage.dataset.capEn = el.dataset.capEn || '';
    stage.dataset.capDe = el.dataset.capDe || '';

    if (isVid && mainVid) {
      if (mainImg) mainImg.style.display = 'none';
      mainVid.style.display = 'block';
      if (mainVid.getAttribute('src') !== el.dataset.src) {
        mainVid.setAttribute('src', el.dataset.src);
      }
      mainVid.muted = true;
      mainVid.play().catch(() => {});
    } else if (mainImg) {
      if (mainVid) {
        mainVid.pause();
        mainVid.style.display = 'none';
      }
      mainImg.style.display = 'block';
      mainImg.src = el.dataset.src;
    }

    if (capWrap) {
      const enSpan = capWrap.querySelector('[data-lang="en"]');
      const deSpan = capWrap.querySelector('[data-lang="de"]');
      if (enSpan) enSpan.textContent = el.dataset.capEn || '';
      if (deSpan) deSpan.textContent = el.dataset.capDe || '';
    }
    thumbs.forEach((t, ti) => t.classList.toggle('active', ti === mainIdx));
  }

  thumbs.forEach((t, i) => t.addEventListener('click', () => selectThumb(i)));

  if (lb && (mainItems.length || processItems.length)) {
    const lbImg = document.getElementById('lbImg');
    const lbVid = document.getElementById('lbVideo');
    const lbCap = document.getElementById('lbCap');
    let activeList = mainItems;
    let activeIdx = 0;

    function showLb(list, i, syncMain) {
      if (!list.length) return;
      activeList = list;
      activeIdx = (i + list.length) % list.length;
      if (syncMain) selectThumb(activeIdx);
      const el = activeList[activeIdx];
      const isVid = el.dataset.type === 'video';

      if (isVid && lbVid) {
        if (mainVid) mainVid.pause();
        lbImg.style.display = 'none';
        lbVid.style.display = 'block';
        lbVid.setAttribute('src', el.dataset.src);
        lbVid.muted = true;
        lbVid.play().catch(() => {});
      } else {
        if (lbVid) {
          lbVid.pause();
          lbVid.style.display = 'none';
        }
        lbImg.style.display = 'block';
        lbImg.src = el.dataset.src;
      }

      const lang = document.documentElement.lang === 'de' ? 'de' : 'en';
      lbCap.textContent = lang === 'de' ? (el.dataset.capDe || '') : (el.dataset.capEn || '');
      lb.classList.add('open');
      document.body.style.overflow = 'hidden';
    }

    function closeLb() {
      if (lbVid) lbVid.pause();
      lb.classList.remove('open');
      document.body.style.overflow = '';
    }

    if (stage) {
      stage.addEventListener('click', () => {
        if (stage.dataset.type === 'video') return;
        showLb(mainItems, mainIdx, true);
      });
    }
    processItems.forEach((item, i) => {
      item.addEventListener('click', () => showLb(processItems, i, false));
    });

    document.getElementById('lbClose').addEventListener('click', closeLb);
    document.getElementById('lbPrev').addEventListener('click', () => showLb(activeList, activeIdx - 1, activeList === mainItems));
    document.getElementById('lbNext').addEventListener('click', () => showLb(activeList, activeIdx + 1, activeList === mainItems));
    lb.addEventListener('click', e => { if (e.target === lb) closeLb(); });
    window.addEventListener('keydown', e => {
      if (!lb.classList.contains('open')) return;
      if (e.key === 'Escape') closeLb();
      if (e.key === 'ArrowRight') showLb(activeList, activeIdx + 1, activeList === mainItems);
      if (e.key === 'ArrowLeft') showLb(activeList, activeIdx - 1, activeList === mainItems);
    });
  }
})();
