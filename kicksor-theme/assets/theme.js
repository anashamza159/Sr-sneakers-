/* KICKSOR Pitch — theme script (vanilla, no dependencies) */
(() => {
  'use strict';
  const K = window.Kicksor || {};
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fetchJSON = (url, opts = {}) =>
    fetch(url, { headers: { 'Content-Type': 'application/json', Accept: 'application/json', 'X-Requested-With': 'XMLHttpRequest' }, ...opts })
      .then(async (r) => { const d = await r.json().catch(() => ({})); if (!r.ok) throw d; return d; });

  /* ---------------- Toast ---------------- */
  let toastTimer;
  const toast = (msg) => {
    const t = $('[data-toast]'); if (!t || !msg) return;
    t.textContent = msg; t.classList.add('is-visible');
    clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove('is-visible'), 2600);
  };

  /* ---------------- Reveal on scroll ---------------- */
  const revealObserver = ('IntersectionObserver' in window && K.motion && !reduced)
    ? new IntersectionObserver((entries) => {
        entries.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('is-in'); revealObserver.unobserve(e.target); } });
      }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 })
    : null;
  const initReveal = (root = document) => {
    $$('[data-reveal], [data-reveal-root]', root).forEach((el) => {
      if (revealObserver) revealObserver.observe(el); else el.classList.add('is-in');
    });
    $$('[data-stagger]', root).forEach((wrap) => { Array.from(wrap.children).forEach((c, i) => c.style.setProperty('--i', i % 8)); });
  };

  /* ---------------- Drawers ---------------- */
  let lastFocus = null;
  const openDrawer = (el) => {
    if (!el) return;
    lastFocus = document.activeElement;
    el.hidden = false; el.removeAttribute('aria-hidden');
    requestAnimationFrame(() => { el.classList.add('is-open'); });
    document.body.classList.add('is-locked');
    const focusTarget = el.querySelector('[data-autofocus]') || el.querySelector('.drawer__panel, .modal-page__panel');
    setTimeout(() => focusTarget && focusTarget.focus({ preventScroll: true }), 60);
  };
  const closeDrawer = (el) => {
    if (!el || !el.classList.contains('is-open')) return;
    el.classList.remove('is-open'); el.setAttribute('aria-hidden', 'true');
    if (!$('.drawer.is-open, .modal-page.is-open')) document.body.classList.remove('is-locked');
    setTimeout(() => { if (!el.classList.contains('is-open')) el.hidden = true; }, 520);
    if (lastFocus) lastFocus.focus({ preventScroll: true });
  };
  document.addEventListener('click', (e) => {
    const opener = e.target.closest('[data-open]');
    if (opener) { e.preventDefault(); openDrawer(document.getElementById(opener.dataset.open)); return; }
    const closer = e.target.closest('[data-drawer-close]');
    if (closer) { e.preventDefault(); closeDrawer(closer.closest('.drawer, .modal-page')); }
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') $$('.drawer.is-open, .modal-page.is-open').forEach(closeDrawer);
    if (e.key === 'Tab') {
      const open = $$('.drawer.is-open, .modal-page.is-open').pop(); if (!open) return;
      const f = $$('a[href], button:not([disabled]), input:not([type=hidden]), select, textarea, [tabindex]:not([tabindex="-1"])', open).filter((x) => x.offsetParent !== null);
      if (!f.length) return;
      const first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  });

  /* ---------------- Header ---------------- */
  const initHeader = () => {
    const wrap = $('[data-header]'); if (!wrap) return;
    const sec = wrap.closest('.shopify-section') || wrap; const ann = $('.section-announcement');
    const sticky = wrap.dataset.sticky !== 'false'; const stickyAnn = wrap.dataset.stickyAnn === 'true'; const shrink = wrap.dataset.shrink === 'true';
    const root = document.documentElement;
    const setH = () => {
      const a = stickyAnn && ann ? ann.offsetHeight : 0;
      root.style.setProperty('--ann-sticky-h', a + 'px');
      root.style.setProperty('--header-h', sticky ? (a + wrap.offsetHeight) + 'px' : '0px');
    };
    setH(); window.addEventListener('resize', setH, { passive: true });
    if ('ResizeObserver' in window) new ResizeObserver(setH).observe(wrap);
    let compact = false;
    const onScroll = () => {
      const y = window.scrollY;
      wrap.classList.toggle('is-scrolled', y > 10);
      if (sticky && shrink) {
        // hysteresis avoids flicker around the threshold; margin compensation in CSS avoids layout jumps
        if (!compact && y > 140) { compact = true; sec.classList.add('is-compact'); setH(); }
        else if (compact && y < 40) { compact = false; sec.classList.remove('is-compact'); setH(); }
      }
    };
    window.addEventListener('scroll', onScroll, { passive: true }); onScroll();

    $$('.nav__item[data-has-mega]').forEach((item) => {
      const btn = $('.nav__link', item); let t;
      const open = () => { clearTimeout(t); $$('.nav__item.is-open').forEach((o) => o !== item && o.classList.remove('is-open')); item.classList.add('is-open'); btn.setAttribute('aria-expanded', 'true'); };
      const close = () => { t = setTimeout(() => { item.classList.remove('is-open'); btn.setAttribute('aria-expanded', 'false'); }, 120); };
      item.addEventListener('mouseenter', open); item.addEventListener('mouseleave', close);
      item.addEventListener('focusin', open); item.addEventListener('focusout', (e) => { if (!item.contains(e.relatedTarget)) close(); });
      btn.addEventListener('click', (e) => {
        if (btn.tagName === 'BUTTON') { e.preventDefault(); item.classList.contains('is-open') ? close() : open(); }
      });
      item.addEventListener('keydown', (e) => { if (e.key === 'Escape') { item.classList.remove('is-open'); btn.focus(); } });
    });
  };

  /* ---------------- Announcement marquee ---------------- */
  const initMarquee = () => {
    $$('[data-marquee]').forEach((m) => {
      const track = $('.marquee__track', m); if (!track || reduced) return;
      const clone = track.cloneNode(true); clone.setAttribute('aria-hidden', 'true'); m.appendChild(clone);
      const btn = $('[data-marquee-toggle]', m.parentElement);
      if (btn) btn.addEventListener('click', () => { m.classList.toggle('is-paused'); btn.setAttribute('aria-pressed', m.classList.contains('is-paused')); });
    });
  };

  /* ---------------- Carousels ---------------- */
  const initCarousels = (root = document) => {
    $$('[data-carousel]', root).forEach((c) => {
      if (c.dataset.ready) return; c.dataset.ready = '1';
      const track = $('.carousel__track', c); if (!track) return;
      const prev = $('[data-prev]', c.closest('section') || c), next = $('[data-next]', c.closest('section') || c), bar = $('.carousel__progress span', c);
      const step = () => { const item = track.children[0]; return item ? item.getBoundingClientRect().width + 16 : track.clientWidth; };
      const update = () => {
        const max = track.scrollWidth - track.clientWidth;
        if (prev) prev.disabled = track.scrollLeft <= 4;
        if (next) next.disabled = track.scrollLeft >= max - 4;
        if (bar) { const w = Math.max(track.clientWidth / track.scrollWidth, 0.08); bar.style.setProperty('--w', (w * 100) + '%'); bar.style.setProperty('--x', ((max ? track.scrollLeft / max : 0) * ((1 - w) / w) * 100) + '%'); }
      };
      prev && prev.addEventListener('click', () => track.scrollBy({ left: -step() * 2, behavior: reduced ? 'auto' : 'smooth' }));
      next && next.addEventListener('click', () => track.scrollBy({ left: step() * 2, behavior: reduced ? 'auto' : 'smooth' }));
      track.addEventListener('scroll', () => requestAnimationFrame(update), { passive: true });
      window.addEventListener('resize', update, { passive: true }); update();
    });
  };

  /* ---------------- Tabs ---------------- */
  const initTabs = (root = document) => {
    $$('[data-tabs]', root).forEach((w) => {
      const tabs = $$('[role=tab]', w);
      tabs.forEach((tab, idx) => {
        tab.addEventListener('click', () => select(tab));
        tab.addEventListener('keydown', (e) => {
          if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { const n = tabs[(idx + (e.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length]; n.focus(); select(n); }
        });
      });
      function select(tab) {
        tabs.forEach((t) => { const on = t === tab; t.setAttribute('aria-selected', on); t.tabIndex = on ? 0 : -1; const p = document.getElementById(t.getAttribute('aria-controls')); if (p) { p.hidden = !on; if (on) { p.classList.remove('is-entering'); void p.offsetWidth; p.classList.add('is-entering'); $$('.card', p).forEach((c, i) => c.style.setProperty('--i', i)); } } });
        initCarousels(w);
      }
    });
  };

  /* ---------------- Accordions (animated <details>) ---------------- */
  const initAccordions = (root = document) => {
    $$('details[data-accordion]', root).forEach((d) => {
      if (d.dataset.ready) return; d.dataset.ready = '1';
      const summary = $('summary', d), content = $('.accordion__content', d); if (!content || reduced) return;
      summary.addEventListener('click', (e) => {
        e.preventDefault();
        if (d.open) {
          const h = content.offsetHeight;
          content.animate([{ height: h + 'px' }, { height: '0px' }], { duration: 320, easing: 'cubic-bezier(.2,.7,.2,1)' }).onfinish = () => { d.open = false; };
        } else {
          d.open = true; const h = content.offsetHeight;
          content.animate([{ height: '0px', opacity: 0 }, { height: h + 'px', opacity: 1 }], { duration: 380, easing: 'cubic-bezier(.2,.7,.2,1)' });
        }
      });
    });
  };

  /* ---------------- Cart ---------------- */
  const Cart = {
    drawer: () => document.getElementById('CartDrawer'),
    sections: () => ['cart-drawer', 'cart-count'].concat($('[data-main-cart]') ? [$('[data-main-cart]').dataset.section] : []),
    async add(formData, btn, opts = {}) {
      formData.append('sections', this.sections().join(','));
      formData.append('sections_url', window.location.pathname);
      btn && btn.classList.add('is-loading');
      try {
        const res = await fetch(K.routes.cartAdd, { method: 'POST', headers: { Accept: 'application/javascript', 'X-Requested-With': 'XMLHttpRequest' }, body: formData });
        const data = await res.json();
        if (data.status) throw data;
        this.render(data.sections);
        if (btn) { btn.classList.remove('is-loading'); btn.classList.add('is-done'); const label = btn.querySelector('[data-label]'); const orig = label && label.textContent; if (label) label.textContent = K.strings.added; setTimeout(() => { btn.classList.remove('is-done'); if (label) label.textContent = orig; }, 1600); }
        const qa = document.getElementById('QuickAdd'); if (qa && qa.classList.contains('is-open')) closeDrawer(qa);
        if (opts.silent) toast(K.strings.addedShort || K.strings.added);
        else if (document.body.dataset.cartOpen !== 'false') openDrawer(this.drawer()); else toast(K.strings.added);
      } catch (err) {
        btn && btn.classList.remove('is-loading');
        toast((err && (err.description || err.message)) || K.strings.error);
      }
    },
    async change(line, quantity, el) {
      const item = el && el.closest('.cart-item');
      if (item) item.classList.add(quantity === 0 ? 'is-removing' : 'is-updating');
      $$('.cart-totals').forEach((t) => t.classList.add('is-updating'));
      try {
        const data = await fetchJSON(K.routes.cartChange, { method: 'POST', body: JSON.stringify({ line, quantity, sections: this.sections(), sections_url: window.location.pathname }) });
        setTimeout(() => this.render(data.sections), quantity === 0 ? 380 : 0);
        if (data.errors) toast(data.errors);
      } catch (err) { toast((err && err.description) || K.strings.error); this.refresh(); }
    },
    async refresh() {
      const res = await fetch(`${K.routes.root}?sections=${this.sections().join(',')}`); this.render(await res.json());
    },
    render(sections) {
      if (!sections) return;
      const parse = (html) => new DOMParser().parseFromString(html, 'text/html');
      if (sections['cart-drawer']) {
        const doc = parse(sections['cart-drawer']); const src = $('[data-cart-drawer-inner]', doc); const dst = $('[data-cart-drawer-inner]');
        if (src && dst) dst.replaceWith(src);
      }
      if (sections['cart-count']) {
        const doc = parse(sections['cart-count']); const n = $('[data-cart-count]', doc);
        $$('[data-cart-count]').forEach((b) => { b.textContent = n ? n.textContent : ''; b.classList.remove('is-bump'); void b.offsetWidth; b.classList.add('is-bump'); setTimeout(() => b.classList.remove('is-bump'), 300); });
      }
      const main = $('[data-main-cart]');
      if (main && sections[main.dataset.section]) { const doc = parse(sections[main.dataset.section]); const src = $('[data-main-cart]', doc); if (src) main.replaceWith(src); }
    }
  };
  /* Name on the back (jerseys): optional, adds the paid printing add-on with the shirt. */
  const persoOn = (p) => { const t = p && $('[data-perso-toggle]', p); return !!(t && t.checked); };
  const persoData = (form, p) => {
    const nameEl = $('[data-perso-name]', p); const numEl = $('[data-perso-num]', p); const err = $('[data-perso-err]', p);
    const name = nameEl.value.trim().replace(/\s+/g, ' ').toUpperCase();
    const num = numEl ? numEl.value.trim() : '';
    if (!name || (num && !/^[0-9]{1,2}$/.test(num))) { err.hidden = false; nameEl.setAttribute('aria-invalid', 'true'); (name ? numEl : nameEl).focus(); return null; }
    const qtyEl = form.querySelector('[name=quantity]'); const qty = Math.max(1, Number(qtyEl && qtyEl.value) || 1);
    const idEl = form.querySelector('[name=id]'); const d = p.dataset;
    const fd = new FormData();
    fd.append('items[0][id]', idEl.value); fd.append('items[0][quantity]', qty);
    fd.append(`items[0][properties][${d.propName}]`, name); if (num) fd.append(`items[0][properties][${d.propNumber}]`, num);
    const sv = $('[data-sticky-variant]'); const vt = sv && sv.textContent.trim();
    fd.append('items[1][id]', d.addon); fd.append('items[1][quantity]', qty);
    fd.append(`items[1][properties][${d.propShirt}]`, d.title + (vt ? ` (${vt})` : ''));
    fd.append(`items[1][properties][${d.propName}]`, name); if (num) fd.append(`items[1][properties][${d.propNumber}]`, num);
    return fd;
  };
  document.addEventListener('change', (e) => {
    const t = e.target.closest('[data-perso-toggle]'); if (!t) return;
    const p = t.closest('[data-perso]'); const fields = $('.perso__fields', p); const on = t.checked;
    fields.hidden = !on; t.setAttribute('aria-expanded', on ? 'true' : 'false');
    $$('.perso__input', p).forEach((i) => { i.disabled = !on; });
    $('[data-perso-err]', p).hidden = true;
    /* Buy it now can't carry the add-on, so it is hidden while printing is on. */
    const form = p.closest('form'); const dc = form && $('.dynamic-checkout', form); if (dc) dc.hidden = on;
    if (on) $('[data-perso-name]', p).focus();
  });
  document.addEventListener('input', (e) => {
    const i = e.target.closest('.perso__input'); if (!i) return;
    const p = i.closest('[data-perso]');
    if (i.hasAttribute('data-perso-num')) i.value = i.value.replace(/[^0-9]/g, '').slice(0, 2);
    else { const pos = i.selectionStart; i.value = i.value.replace(/[^A-Za-zÀ-ÖØ-öø-ÿ .'-]/g, '').toUpperCase(); try { i.setSelectionRange(pos, pos); } catch (_) {} const c = $('[data-perso-count]', p); if (c) c.textContent = i.value.length; }
    i.removeAttribute('aria-invalid'); $('[data-perso-err]', p).hidden = true;
  });
  document.addEventListener('submit', (e) => {
    const form = e.target.closest('form[data-product-form]'); if (!form) return;
    e.preventDefault();
    const btn = form.querySelector('[type=submit]'); const p = $('[data-perso]', form);
    if (persoOn(p)) { const fd = persoData(form, p); if (fd) Cart.add(fd, btn); else p.scrollIntoView({ block: 'center', behavior: 'smooth' }); return; }
    Cart.add(new FormData(form), btn);
  });
  document.addEventListener('click', (e) => {
    const q = e.target.closest('[data-qty-change]');
    if (q) {
      const wrap = q.closest('.qty'); const input = $('input', wrap); const step = Number(q.dataset.qtyChange);
      const v = Math.max(Number(input.min || 0), Number(input.value || 0) + step); input.value = v;
      if (wrap.dataset.line) Cart.change(Number(wrap.dataset.line), v, q); return;
    }
    const rm = e.target.closest('[data-remove-line]');
    if (rm) { e.preventDefault(); Cart.change(Number(rm.dataset.removeLine), 0, rm); return; }
    const directAdd = e.target.closest('[data-add-variant]');
    if (directAdd) { e.preventDefault(); if (directAdd.classList.contains('is-loading')) return; const fd = new FormData(); fd.append('id', directAdd.dataset.addVariant); fd.append('quantity', '1'); Cart.add(fd, directAdd, { silent: directAdd.hasAttribute('data-card-add') }); }
  });
  document.addEventListener('change', (e) => {
    const input = e.target.closest('.qty[data-line] input');
    if (input) Cart.change(Number(input.closest('.qty').dataset.line), Math.max(0, Number(input.value)), input);
    const note = e.target.closest('[data-cart-note]');
    if (note) fetchJSON('/cart/update.js', { method: 'POST', body: JSON.stringify({ note: note.value }) }).catch(() => {});
  });

  /* ---------------- Quick add ---------------- */
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('[data-quick-add]'); if (!btn) return;
    e.preventDefault();
    const drawer = document.getElementById('QuickAdd'); const body = $('[data-quick-add-body]', drawer);
    body.innerHTML = '<div class="skeleton" style="aspect-ratio:1;margin-bottom:16px"></div><div class="skeleton" style="height:18px;width:60%;margin-bottom:10px"></div><div class="skeleton" style="height:14px;width:30%"></div>';
    openDrawer(drawer);
    try {
      const res = await fetch(`${btn.dataset.quickAdd}${btn.dataset.quickAdd.includes('?') ? '&' : '?'}section_id=quick-add`);
      const doc = new DOMParser().parseFromString(await res.text(), 'text/html');
      const content = $('[data-quick-add-content]', doc);
      body.innerHTML = ''; if (content) body.appendChild(content);
      initProduct(body); initWishlist(body);
    } catch (err) { body.textContent = K.strings.error; }
  });

  /* ---------------- Product form / variants ---------------- */
  const money = (cents, fmt) => {
    const f = fmt || window.Kicksor.moneyFormat || '€{{amount}}';
    const v = (cents / 100).toFixed(2);
    return f.replace(/\{\{\s*(\w+)\s*\}\}/, (_, k) => {
      if (k === 'amount_with_comma_separator') return v.replace('.', ',');
      if (k === 'amount_no_decimals') return Math.round(cents / 100).toString();
      if (k === 'amount_no_decimals_with_comma_separator') return Math.round(cents / 100).toString();
      return v.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    });
  };
  const initProduct = (root = document) => {
    $$('[data-product]', root).forEach((p) => {
      if (p.dataset.ready) return; p.dataset.ready = '1';
      const dataEl = $('[data-variants]', p); if (!dataEl) return;
      const variants = JSON.parse(dataEl.textContent); const fmt = p.dataset.moneyFormat;
      const idInput = $('input[name=id]', p); const atc = $('[data-atc]', p); const atcLabel = atc && $('[data-label]', atc);
      const priceEl = $('[data-price]', p); const stockEl = $('[data-stock]', p); const skuEl = $('[data-sku]', p);
      const sticky = document.querySelector('[data-sticky-atc]');
      const selected = () => $$('[data-option]', p).map((fs) => { const c = $('input:checked', fs); return c ? c.value : null; });
      const sync = () => {
        const opts = selected();
        const missing = opts.some((o) => o === null);
        const v = missing ? null : variants.find((x) => x.options.every((o, i) => o === opts[i]));
        // availability per value
        $$('[data-option]', p).forEach((fs, idx) => {
          $$('input', fs).forEach((inp) => {
            const test = opts.slice(); test[idx] = inp.value;
            const match = variants.find((x) => x.options.every((o, i) => o === test[i]));
            inp.closest('label').classList.toggle('is-unavailable', !match || !match.available);
          });
          const out = $('[data-option-value]', fs); if (out) out.textContent = opts[idx] || '';
        });
        if (!v) { if (idInput && missing) { idInput.value = ''; idInput.disabled = true; } if (atc) { atc.disabled = true; atcLabel.textContent = missing ? K.strings.selectSize : K.strings.unavailable; } return; }
        if (idInput) { idInput.disabled = false; idInput.value = v.id; idInput.dispatchEvent(new Event('change', { bubbles: true })); }
        if (atc) { atc.disabled = !v.available; atcLabel.textContent = v.available ? K.strings.addToCart : K.strings.soldOut; }
        if (priceEl) {
          const sale = v.compare_at_price && v.compare_at_price > v.price;
          priceEl.classList.toggle('price--sale', !!sale);
          priceEl.innerHTML = `<span class="price__current">${money(v.price, fmt)}</span>${sale ? `<s class="price__compare">${money(v.compare_at_price, fmt)}</s>` : ''}`;
        }
        if (stockEl) {
          stockEl.classList.toggle('stock--out', !v.available);
          stockEl.textContent = v.available ? stockEl.dataset.inStock : stockEl.dataset.outStock;
        }
        if (skuEl) skuEl.textContent = v.sku || '';
        if (v.featured_media && p.dataset.updateUrl !== 'false') { const g = $('[data-gallery]', p.closest('[data-product-section]') || p); g && g.dispatchEvent(new CustomEvent('gallery:goto', { detail: v.featured_media })); }
        if (p.dataset.updateUrl === 'true') { const u = new URL(window.location.href); u.searchParams.set('variant', v.id); history.replaceState({}, '', u.toString()); }
        if (sticky) { const sv = $('[data-sticky-variant]', sticky); if (sv) sv.textContent = v.title === 'Default Title' ? '' : v.title; const sb = $('button', sticky); if (sb) { sb.disabled = !v.available; } }
      };
      p.addEventListener('change', (e) => { if (e.target.closest('[data-option]')) sync(); });
      sync();
    });
  };

  /* ---------------- Gallery ---------------- */
  const initGallery = (root = document) => {
    $$('[data-gallery]', root).forEach((g) => {
      if (g.dataset.ready) return; g.dataset.ready = '1';
      const track = $('.gallery__track', g); const slides = $$('.gallery__slide', g);
      const thumbs = $$('.gallery__thumb', g); const dots = $$('.gallery__dot', g);
      if (!track || !slides.length) return;
      const go = (i, smooth = true) => { i = Math.max(0, Math.min(slides.length - 1, i)); track.scrollTo({ left: slides[i].offsetLeft, behavior: smooth && !reduced ? 'smooth' : 'auto' }); };
      const current = () => Math.round(track.scrollLeft / track.clientWidth);
      const mark = () => { const i = current(); thumbs.forEach((t, x) => t.setAttribute('aria-current', x === i)); dots.forEach((t, x) => t.setAttribute('aria-current', x === i)); slides.forEach((s) => s.classList.remove('is-zoomed')); };
      track.addEventListener('scroll', () => requestAnimationFrame(mark), { passive: true });
      thumbs.forEach((t, i) => t.addEventListener('click', () => go(i)));
      dots.forEach((t, i) => t.addEventListener('click', () => go(i)));
      const pv = $('[data-gallery-prev]', g), nx = $('[data-gallery-next]', g);
      pv && pv.addEventListener('click', () => go(current() - 1)); nx && nx.addEventListener('click', () => go(current() + 1));
      g.addEventListener('gallery:goto', (e) => { const idx = slides.findIndex((s) => s.dataset.mediaId == e.detail); if (idx > -1) go(idx); });
      // desktop zoom
      if (window.matchMedia('(hover:hover)').matches) {
        slides.forEach((s) => {
          if (!s.querySelector('img')) return;
          s.addEventListener('click', () => s.classList.toggle('is-zoomed'));
          s.addEventListener('mousemove', (e) => { const r = s.getBoundingClientRect(); s.style.setProperty('--zx', ((e.clientX - r.left) / r.width * 100) + '%'); s.style.setProperty('--zy', ((e.clientY - r.top) / r.height * 100) + '%'); });
          s.addEventListener('mouseleave', () => s.classList.remove('is-zoomed'));
        });
      }
      const start = slides.findIndex((s) => s.dataset.selected === 'true'); if (start > 0) go(start, false);
      mark();
    });
  };

  /* ---------------- Sticky add to cart ---------------- */
  const initSticky = () => {
    const bar = $('[data-sticky-atc]'); const anchor = $('[data-atc]'); if (!bar || !anchor || !('IntersectionObserver' in window)) return;
    new IntersectionObserver(([e]) => {
      const on = !e.isIntersecting && e.boundingClientRect.top < 0;
      bar.classList.toggle('is-visible', on); bar.setAttribute('aria-hidden', !on);
      document.body.classList.toggle('has-sticky-atc', on);
      document.documentElement.style.setProperty('--sticky-atc-h', on ? bar.offsetHeight + 'px' : '0px');
    }).observe(anchor);
    $('button', bar).addEventListener('click', () => { const form = anchor.closest('form'); if (form) form.requestSubmit ? form.requestSubmit(anchor) : anchor.click(); });
  };

  /* ---------------- Modals (size guide) ---------------- */
  // handled by data-open / data-drawer-close

  /* ---------------- Wishlist (stored on device) ---------------- */
  const WKEY = 'kicksor:wishlist';
  const wList = () => { try { return JSON.parse(localStorage.getItem(WKEY)) || []; } catch (e) { return []; } };
  const wSave = (l) => { try { localStorage.setItem(WKEY, JSON.stringify(l)); } catch (e) {} updateWishCount(); };
  const updateWishCount = () => { const n = wList().length; $$('[data-wish-count]').forEach((b) => (b.textContent = n || '')); };
  const initWishlist = (root = document) => {
    const l = wList();
    $$('[data-wish]', root).forEach((b) => b.setAttribute('aria-pressed', l.includes(b.dataset.wish)));
  };
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-wish]'); if (!b) return;
    e.preventDefault(); e.stopPropagation();
    const h = b.dataset.wish; let l = wList(); const on = !l.includes(h);
    l = on ? [h, ...l].slice(0, 60) : l.filter((x) => x !== h); wSave(l);
    $$(`[data-wish="${CSS.escape(h)}"]`).forEach((x) => { x.setAttribute('aria-pressed', on); x.setAttribute('aria-label', on ? x.dataset.labelRemove : x.dataset.labelAdd); x.classList.remove('is-pop'); void x.offsetWidth; x.classList.add('is-pop'); });
    toast(on ? K.strings.wishAdd : K.strings.wishRemove);
    const page = $('[data-wishlist-page]'); if (page && !on) { const card = b.closest('[data-wish-card]'); card && card.remove(); if (!wList().length) renderWishlistPage(); }
  });
  const loadCards = async (handles, target) => {
    const html = await Promise.all(handles.map((h) => fetch(`${K.routes.root.replace(/\/$/, '')}/products/${encodeURIComponent(h)}?view=card`).then((r) => (r.ok ? r.text() : '')).catch(() => '')));
    target.innerHTML = html.join('');
    initWishlist(target); initReveal(target);
  };
  const renderWishlistPage = () => {
    const page = $('[data-wishlist-page]'); if (!page) return;
    const grid = $('[data-wishlist-grid]', page); const empty = $('[data-wishlist-empty]', page);
    const l = wList(); empty.hidden = !!l.length; grid.hidden = !l.length;
    if (l.length) { grid.innerHTML = Array(Math.min(l.length, 8)).fill('<div class="skeleton-card"><div class="skeleton"></div><div class="skeleton"></div><div class="skeleton"></div></div>').join(''); loadCards(l, grid); }
  };

  /* ---------------- Recently viewed ---------------- */
  const RKEY = 'kicksor:recent';
  const trackRecent = () => {
    const el = $('[data-recent-handle]'); if (!el) return;
    let l = []; try { l = JSON.parse(localStorage.getItem(RKEY)) || []; } catch (e) {}
    const h = el.dataset.recentHandle; l = [h, ...l.filter((x) => x !== h)].slice(0, 12);
    try { localStorage.setItem(RKEY, JSON.stringify(l)); } catch (e) {}
  };
  const renderRecent = () => {
    $$('[data-recently-viewed]').forEach((sec) => {
      let l = []; try { l = JSON.parse(localStorage.getItem(RKEY)) || []; } catch (e) {}
      const current = sec.dataset.exclude; l = l.filter((x) => x !== current).slice(0, Number(sec.dataset.limit || 8));
      if (!l.length) return;
      sec.hidden = false; const track = $('[data-recent-track]', sec);
      loadCards(l, track).then(() => initCarousels(sec));
    });
  };

  /* ---------------- Predictive search ---------------- */
  const initSearch = () => {
    const modal = document.getElementById('SearchModal'); if (!modal) return;
    const input = $('input[type=search]', modal); const out = $('[data-predictive]', modal); const idle = $('[data-search-idle]', modal);
    if (!input || !out || modal.dataset.predictive !== 'true') return;
    let t, ctrl;
    input.addEventListener('input', () => {
      clearTimeout(t); const q = input.value.trim();
      if (q.length < 2) { out.innerHTML = ''; idle && (idle.hidden = false); return; }
      t = setTimeout(async () => {
        ctrl && ctrl.abort(); ctrl = new AbortController();
        try {
          const res = await fetch(`${K.routes.predictive}?q=${encodeURIComponent(q)}&resources[type]=product,collection,query&resources[limit]=8&section_id=predictive-search`, { signal: ctrl.signal });
          const doc = new DOMParser().parseFromString(await res.text(), 'text/html');
          const content = $('[data-predictive-content]', doc);
          out.innerHTML = content ? content.innerHTML : ''; idle && (idle.hidden = true);
        } catch (e) { /* aborted */ }
      }, 220);
    });
  };

  /* ---------------- Collection filters (Section Rendering API) ---------------- */
  const initFacets = () => {
    const sectionEl = $('[data-facets-section]'); if (!sectionEl) return;
    const sectionId = sectionEl.dataset.facetsSection;
    const render = async (url, push = true) => {
      const results = $('[data-results]'); results && results.classList.add('is-loading');
      const u = new URL(url, window.location.origin); u.searchParams.set('section_id', sectionId);
      try {
        const res = await fetch(u.toString()); const doc = new DOMParser().parseFromString(await res.text(), 'text/html');
        ['[data-results]', '[data-facets-drawer-body]', '[data-active-filters]', '[data-toolbar-count]', '[data-filter-count]'].forEach((sel) => {
          const src = $(sel, doc); $$(sel).forEach((dst) => { if (src) dst.innerHTML = src.innerHTML; });
        });
        const r = $('[data-results]'); r && r.classList.remove('is-loading');
        initReveal(r); initWishlist(r);
        $$('.card', r).forEach((c, i) => { c.style.setProperty('--i', i % 8); c.style.animation = reduced ? '' : 'fadeUp .55s cubic-bezier(.2,.7,.2,1) both'; c.style.animationDelay = (i % 8) * 45 + 'ms'; });
        const clean = new URL(url, window.location.origin); clean.searchParams.delete('section_id');
        if (push) history.pushState({ facets: true }, '', clean.pathname + clean.search);
      } catch (e) { window.location.href = url; }
    };
    const formUrl = (form) => {
      const fd = new FormData(form); const params = new URLSearchParams();
      for (const [k, v] of fd.entries()) { if (v !== '') params.append(k, v); }
      const sort = $('[data-sort]'); if (sort && sort.value) params.set('sort_by', sort.value);
      const q = new URL(window.location.href).searchParams.get('q'); if (q && !params.has('q')) params.set('q', q);
      return `${window.location.pathname}?${params.toString()}`;
    };
    let t;
    document.addEventListener('change', (e) => {
      const form = e.target.closest('[data-facets-form]');
      if (form) { clearTimeout(t); t = setTimeout(() => render(formUrl(form)), e.target.type === 'number' ? 600 : 50); return; }
      if (e.target.matches('[data-sort]')) { const f = $('[data-facets-form]'); if (f) render(formUrl(f)); else { const u = new URL(window.location.href); u.searchParams.set('sort_by', e.target.value); render(u.pathname + u.search); } }
    });
    document.addEventListener('submit', (e) => { const form = e.target.closest('[data-facets-form]'); if (form) { e.preventDefault(); render(formUrl(form)); closeDrawer(document.getElementById('FacetsDrawer')); } });
    document.addEventListener('click', (e) => {
      const a = e.target.closest('[data-facet-link]'); if (!a) return;
      e.preventDefault(); render(a.href);
    });
    window.addEventListener('popstate', (e) => { if (e.state && e.state.facets) render(window.location.href, false); });
  };

  /* ---------------- Load more (pagination) ---------------- */
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('[data-load-more]'); if (!btn) return;
    e.preventDefault(); btn.classList.add('is-loading');
    try {
      const res = await fetch(btn.href); const doc = new DOMParser().parseFromString(await res.text(), 'text/html');
      const grid = $('[data-product-grid]'); const newCards = $$('[data-product-grid] > *', doc);
      newCards.forEach((c, i) => { c.style.animation = reduced ? '' : `fadeUp .55s cubic-bezier(.2,.7,.2,1) ${i % 8 * 45}ms both`; grid.appendChild(c); });
      const nextPag = $('[data-pagination]', doc); const curPag = $('[data-pagination]');
      if (curPag) curPag.innerHTML = nextPag ? nextPag.innerHTML : '';
      initWishlist(grid); initReveal(grid);
    } catch (err) { window.location.href = btn.href; }
  });

  /* ---------------- Localization auto-submit ---------------- */
  document.addEventListener('change', (e) => { const s = e.target.closest('[data-localization-select]'); if (s) s.form.submit(); });

  /* ---------------- Floating social launcher (draggable) ---------------- */
  const initLauncher = () => {
    const sl = $('[data-social-launcher]'); if (!sl || sl.dataset.ready) return; sl.dataset.ready = '1';
    const btn = $('[data-sl-toggle]', sl); const menu = $('.sl__menu', sl);
    const KEY = 'kicksor:sl-pos'; const EDGE = 16;
    const setSide = (side) => { sl.classList.toggle('sl--left', side === 'left'); sl.classList.toggle('sl--right', side !== 'left'); document.body.classList.toggle('sl-is-left', side === 'left'); };
    const maxBottom = () => {
      const h = window.innerHeight; const head = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--header-h')) || 0;
      return Math.max(EDGE, h - head - btn.offsetHeight - EDGE - 8);
    };
    const setBottom = (b) => sl.style.setProperty('--sl-b', Math.round(Math.min(Math.max(EDGE, b), maxBottom())) + 'px');
    try { const p = JSON.parse(sessionStorage.getItem(KEY)); if (p) { setSide(p.side); setBottom(p.bottom); } } catch (e) {}
    if (!sl.classList.contains('sl--left') && !sl.classList.contains('sl--right')) setSide('right');
    document.body.classList.toggle('sl-is-left', sl.classList.contains('sl--left'));

    const open = (on) => {
      menu.hidden = !on; sl.classList.toggle('is-open', on); btn.setAttribute('aria-expanded', on);
      btn.setAttribute('aria-label', on ? btn.dataset.labelClose : btn.dataset.labelOpen);
      if (on) { const first = $('a', menu); first && first.focus({ preventScroll: true }); }
    };
    let start = null; let dragging = false; let suppressClick = false;
    btn.addEventListener('pointerdown', (e) => {
      if (e.button !== undefined && e.button !== 0) return;
      start = { x: e.clientX, y: e.clientY, rect: sl.getBoundingClientRect() }; dragging = false;
    });
    const move = (e) => {
      if (!start) return;
      const dx = e.clientX - start.x; const dy = e.clientY - start.y;
      if (!dragging && Math.hypot(dx, dy) < 8) return; // small moves stay taps
      if (!dragging) { dragging = true; try { btn.setPointerCapture(e.pointerId); } catch (err) {} sl.classList.add('is-dragging'); open(false); }
      const w = window.innerWidth; const h = window.innerHeight; const r = start.rect;
      const nx = Math.min(Math.max(dx, -r.left + 4), w - r.right - 4); const ny = Math.min(Math.max(dy, -r.top + 4), h - r.bottom - 4);
      sl.style.transform = `translate3d(${nx}px, ${ny}px, 0)`;
      e.preventDefault();
    };
    const end = (e) => {
      if (!start) return;
      if (dragging) {
        const r = sl.getBoundingClientRect(); const w = window.innerWidth; const h = window.innerHeight;
        const side = r.left + r.width / 2 < w / 2 ? 'left' : 'right';
        const lift = document.body.classList.contains('has-sticky-atc') ? (parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--sticky-atc-h')) || 0) : 0;
        const bottom = h - r.bottom - lift - (parseFloat(getComputedStyle(sl).getPropertyValue('--sl-safe')) || 0);
        sl.style.transform = ''; sl.classList.remove('is-dragging');
        setSide(side); setBottom(bottom);
        try { sessionStorage.setItem(KEY, JSON.stringify({ side, bottom: parseFloat(sl.style.getPropertyValue('--sl-b')) })); } catch (err) {}
        suppressClick = true; setTimeout(() => { suppressClick = false; }, 60);
      }
      start = null; dragging = false;
    };
    window.addEventListener('pointermove', move, { passive: false });
    window.addEventListener('pointerup', end); window.addEventListener('pointercancel', end);
    btn.addEventListener('click', (e) => { if (suppressClick) { e.preventDefault(); return; } open(menu.hidden); });
    document.addEventListener('click', (e) => { if (!menu.hidden && !sl.contains(e.target)) open(false); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !menu.hidden) { open(false); btn.focus(); } });
    window.addEventListener('resize', () => { const b = parseFloat(sl.style.getPropertyValue('--sl-b')); if (b) setBottom(b); }, { passive: true });
  };

  /* ---------------- Back to top ---------------- */
  const initBackToTop = () => {
    const b = $('[data-back-to-top]'); if (!b) return;
    b.hidden = false;
    const toggle = () => b.classList.toggle('is-visible', window.scrollY > 700);
    window.addEventListener('scroll', toggle, { passive: true }); toggle();
    b.addEventListener('click', () => { window.scrollTo({ top: 0, behavior: reduced ? 'auto' : 'smooth' }); const main = document.getElementById('MainContent'); main && main.focus({ preventScroll: true }); });
  };

  /* ---------------- Reviews (demo preview + interactions) ---------------- */
  const isLiveTheme = () => !!(window.Shopify && Shopify.theme && Shopify.theme.role === 'main' && !Shopify.designMode);
  const initReviews = (root = document) => {
    let demo = false;
    if (!isLiveTheme()) {
      $$('template[data-demo-reviews]', root).forEach((t) => { const slot = t.previousElementSibling; if (slot && slot.matches('[data-demo-reviews-slot]')) { slot.replaceWith(t.content.cloneNode(true)); demo = true; } t.remove(); });
    }
    demo = demo || !!$('[data-rv-demo-empty]');
    const demoEmpty = demo && /[?&]rv_demo=empty\b/.test(location.search);
    if (demoEmpty) { $$('[data-rv-demo-full]').forEach((e) => { e.hidden = true; }); $$('[data-rv-demo-empty]').forEach((e) => { e.hidden = false; }); }
    // Rating summary under the title: real app present -> "No reviews yet" link; theme preview -> labelled demo summary.
    $$('template[data-demo-rating]').forEach((t) => { if (demo && !demoEmpty) t.replaceWith(t.content.cloneNode(true)); });
    if ($('[data-reviews-live]') || demoEmpty) $$('[data-rv-empty-link]').forEach((a) => { a.hidden = false; });
    $$('[data-reviews]', root).forEach((sec) => {
      if (sec.dataset.ready) return; sec.dataset.ready = '1';
      const items = $$('.rv__item', sec); const empty = $('[data-rv-empty]', sec);
      sec.addEventListener('click', (e) => {
        const f = e.target.closest('[data-rv-filter]'); if (!f) return;
        const v = f.dataset.rvFilter; let shown = 0;
        $$('.rv__chip', sec).forEach((c) => c.setAttribute('aria-pressed', c.dataset.rvFilter === v));
        items.forEach((it) => { const ok = v === 'all' || (v === 'photos' ? Number(it.dataset.photos) > 0 : it.dataset.stars === v); it.hidden = !ok; if (ok) shown++; });
        if (empty) empty.hidden = shown > 0;
      });
    });
    $$('[data-review-form]', root).forEach((form) => {
      if (form.dataset.ready) return; form.dataset.ready = '1';
      const stars = $('[data-star-input]', form); const labels = (stars.dataset.labels || '').split('|'); const txt = $('[data-star-text]', form);
      const paint = (n) => $$('.rv-star', stars).forEach((l) => l.classList.toggle('is-on', Number(l.dataset.star) <= n));
      const value = () => { const c = $('input[name=rating]:checked', form); return c ? Number(c.value) : 0; };
      stars.addEventListener('change', () => { paint(value()); txt.textContent = labels[value() - 1] || ''; const fe = $('[data-form-error]', form); if (fe && !fe.classList.contains('is-success')) fe.hidden = true; });
      $$('.rv-star', stars).forEach((l) => { l.addEventListener('mouseenter', () => paint(Number(l.dataset.star))); l.addEventListener('mouseleave', () => paint(value())); });
      // photos
      const input = $('#RvPhotos', form); const list = $('[data-photo-list]', form); const msg = $('[data-photo-msg]', form);
      const max = Number($('[data-photo-input]', form).dataset.max || 5); let files = [];
      const render = () => {
        list.innerHTML = '';
        files.forEach((f, i) => {
          const li = document.createElement('li'); li.className = 'rv-upload__item';
          const img = document.createElement('img'); img.alt = ''; img.src = URL.createObjectURL(f); img.onload = () => URL.revokeObjectURL(img.src);
          const rm = document.createElement('button'); rm.type = 'button'; rm.className = 'rv-upload__remove'; rm.setAttribute('aria-label', `${form.dataset.remove} ${i + 1}`); rm.innerHTML = '&times;';
          rm.addEventListener('click', () => { files.splice(i, 1); msg.textContent = ''; render(); });
          li.append(img, rm); list.appendChild(li);
        });
      };
      input.addEventListener('change', () => {
        const picked = Array.from(input.files || []).filter((f) => f.type.startsWith('image/'));
        const room = max - files.length; if (picked.length > room) msg.textContent = form.dataset.limit; else msg.textContent = '';
        files = files.concat(picked.slice(0, Math.max(0, room))); input.value = ''; render();
      });
      form.addEventListener('submit', (e) => {
        e.preventDefault();
        const err = $('[data-form-error]', form); err.classList.remove('is-success');
        const body = form.elements.body.value.trim(); const name = form.elements.name.value.trim(); const email = form.elements.email.value.trim();
        if (!value()) { err.textContent = form.dataset.errRating; err.hidden = false; stars.querySelector('input').focus(); return; }
        if (!body || !name || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { err.textContent = form.dataset.errRequired; err.hidden = false; return; }
        if (form.dataset.demo === 'true') { err.textContent = form.dataset.sent; err.classList.add('is-success'); err.hidden = false; }
      });
    });
  };

  /* ---------------- Init ---------------- */
  const init = () => {
    document.body.dataset.cartOpen = document.body.dataset.cartOpen || (window.Kicksor.cartOpen === false ? 'false' : 'true');
    initHeader(); initMarquee(); initReveal(); initCarousels(); initTabs(); initAccordions(); initProduct(); initGallery(); initSticky(); initWishlist(); updateWishCount(); trackRecent(); renderRecent(); renderWishlistPage(); initSearch(); initFacets(); initLauncher(); initBackToTop(); initReviews();
    $$('.hero[data-hero]').forEach((h) => requestAnimationFrame(() => h.classList.add('is-in')));
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();

  document.addEventListener('kicksor:refresh', (e) => { const t = e.detail || document; initReveal(t); initCarousels(t); initWishlist(t); });
  document.addEventListener('shopify:section:load', (e) => { initReveal(e.target); initCarousels(e.target); initTabs(e.target); initAccordions(e.target); initProduct(e.target); initGallery(e.target); initWishlist(e.target); initReviews(e.target); $$('.hero[data-hero]', e.target).forEach((h) => h.classList.add('is-in')); if (e.target.querySelector('[data-header]')) initHeader(); });
  window.KicksorCart = Cart;
})();

/* Delivery timeline dates (boots) */
(function () {
  var fmt = function (d) { return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }); };
  var add = function (n) { var d = new Date(); d.setDate(d.getDate() + n); return d; };
  var range = function (a, b) { return a === b ? fmt(add(a)) : fmt(add(a)) + '–' + fmt(add(b)); };
  document.querySelectorAll('[data-eta]').forEach(function (el) {
    var n = function (k) { return parseInt(el.getAttribute('data-' + k), 10) || 0; };
    var set = function (sel, txt) { var t = el.querySelector(sel); if (t) t.textContent = txt; };
    set('[data-eta-ordered]', fmt(new Date()));
    set('[data-eta-shipped]', range(n('ship-min'), n('ship-max')));
    set('[data-eta-delivered]', range(n('del-min'), n('del-max')));
  });
})();
