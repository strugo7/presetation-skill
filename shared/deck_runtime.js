/* presentation-studio deck runtime — inlined into index.html by render_html.py (no libraries, works offline).
   Camera: every slide has a place in one space {x,y (centre px), z, s (scale), r (deg), tx, ty (3D tilt)};
   the world is transformed so the current slide fills the stage. Flights use van Wijk & Nuij smooth zoom.
   Transitions per slide (data-tr): zoom/unset = camera flight, fade, push, morph (FLIP on shared elements), none.
   Presenter rules from the reference decks: back is always safe, key-repeat never skips, pressing during a
   transition speeds it up instead of skipping, reduced motion makes everything instant. */
(() => {
const C = /*CFG*/{};
const POS = C.POS, RTL = C.RTL, T = C.T, HUB = C.HUB;
const SW = 1920, SH = 1080;
const $ = id => document.getElementById(id);
const stage = $('stage'), world = $('world'), mv = $('mv'), tl = $('tl');
const slides = [...world.children].filter(e => e.classList.contains('slide'));
let RM = C.RM || !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
function setRM(v) { RM = v; if (typeof GEN !== 'undefined' && GEN.cv) { const c = GEN.cv; genStop(); setTimeout(() => genFor([...slides].indexOf(c.closest('.slide'))), 0); } document.body.classList.toggle('rm', RM); const b = document.querySelector('[data-a=rm]'); if (b) b.setAttribute('aria-pressed', RM ? 'true' : 'false'); }
setRM(RM);

/* ---------- place the slides ---------- */
slides.forEach((s, i) => {
  const p = POS[i];
  s.style.left = (p.x - SW / 2) + 'px'; s.style.top = (p.y - SH / 2) + 'px';
  const tf = [];
  if (p.z) tf.push(`translateZ(${p.z}px)`); if (p.tx) tf.push(`rotateX(${p.tx}deg)`); if (p.ty) tf.push(`rotateY(${p.ty}deg)`);
  if (p.r) tf.push(`rotate(${p.r}deg)`); if (p.s !== 1) tf.push(`scale(${p.s})`);
  s.style.transform = tf.join(' ');
  const o = s.querySelector('.ov'); if (o) o.textContent = String(i + 1).padStart(2, '0');
  const pg = s.querySelector('.runhead .pg'); if (pg) pg.textContent = String(i + 1).padStart(2, '0');
});
let F = 1;
function layout() { F = Math.min(innerWidth / SW, innerHeight / SH); stage.style.transform = `translate(${(innerWidth - SW * F) / 2}px,${(innerHeight - SH * F) / 2}px) scale(${F})`; }
addEventListener('resize', layout); layout();

/* ---------- camera ---------- */
const cam = { cx: SW / 2, cy: SH / 2, k: 1, r: 0, tx: 0, ty: 0, cz: 0 };
function apply() {
  world.style.transform = `translate(${SW / 2}px,${SH / 2}px) scale(${cam.k}) rotate(${-cam.r}deg)` +
    (cam.ty ? ` rotateY(${-cam.ty}deg)` : '') + (cam.tx ? ` rotateX(${-cam.tx}deg)` : '') +
    ` translate3d(${-cam.cx}px,${-cam.cy}px,${-cam.cz}px)`;
}
const tgt = i => { const p = POS[i]; return { cx: p.x, cy: p.y, cz: p.z, k: 1 / p.s, r: p.r, tx: p.tx, ty: p.ty }; };
function zoomsOf(i) { try { return JSON.parse(slides[i].dataset.zooms || '{}'); } catch (e) { return {}; } }
function lbox(el, sl) { let x = 0, y = 0, e = el; while (e && e !== sl) { x += e.offsetLeft; y += e.offsetTop; e = e.offsetParent; } return { x, y, w: el.offsetWidth, h: el.offsetHeight }; }
/* where the camera should be for slide i at step s: the slide, or a region of its exhibit */
function stepTarget(i, s) {
  const z = zoomsOf(i)[String(s)], t = tgt(i);
  if (!z) return t;
  const sl = slides[i], ex = sl.querySelector('[data-rk=exhibit]'), el = (ex && ex.querySelector('figure,.diagram,table,.bn-v')) || ex || sl, b = lbox(el, sl);
  const pw = Math.max(40, z.w * b.w), ph = Math.max(40, z.h * b.h);
  const lx = b.x + z.x * b.w + pw / 2 - SW / 2, ly = b.y + z.y * b.h + ph / 2 - SH / 2, p = POS[i], a = p.r * Math.PI / 180;
  return { ...t, cx: p.x + p.s * (lx * Math.cos(a) - ly * Math.sin(a)), cy: p.y + p.s * (lx * Math.sin(a) + ly * Math.cos(a)),
           k: Math.min(6, Math.min(SW / pw, SH / ph) * 0.9) / p.s };
}
let raf = 0, fid = 0, RATE = 1, flying = false;
function vw(w0, w1, d, rho) { const r2 = rho * rho, r4 = r2 * r2; const b0 = (w1 * w1 - w0 * w0 + r4 * d * d) / (2 * w0 * r2 * d), b1 = (w1 * w1 - w0 * w0 - r4 * d * d) / (2 * w1 * r2 * d); const r0 = Math.log(Math.sqrt(b0 * b0 + 1) - b0), r1 = Math.log(Math.sqrt(b1 * b1 + 1) - b1); const S = (r1 - r0) / rho; return { S, f: t => { const s = t * S, u = (w0 / r2) * Math.cosh(r0) * Math.tanh(rho * s + r0) - (w0 / r2) * Math.sinh(r0); return { u: u / d, w: w0 * Math.cosh(r0) / Math.cosh(rho * s + r0) }; } }; }
function fly(to, inst) {
  cancelAnimationFrame(raf); const id = ++fid, fr = { ...cam }; RATE = 1;
  if (inst || RM) { Object.assign(cam, to); apply(); flying = false; return Promise.resolve(); }
  const dr = ((to.r - fr.r) % 360 + 540) % 360 - 180;
  const w0 = SW / fr.k, w1 = SW / to.k, dx = to.cx - fr.cx, dy = to.cy - fr.cy, dd = Math.hypot(dx, dy); let S, f;
  if (dd < 2) { const L = Math.log(w1 / w0); S = Math.abs(L) / 1.35 + .001; f = t => ({ u: 0, w: w0 * Math.exp(L * t) }); } else { const o = vw(w0, w1, dd, 1.35); S = o.S; f = o.f; }
  const turn = Math.max(Math.abs(dr), Math.abs(to.tx - fr.tx), Math.abs(to.ty - fr.ty));
  const dur = Math.min(2400, Math.max(dd < 2 && turn < 1 ? 700 : 1000, S * 600, turn * 9));
  let t = 0, last = performance.now(); flying = true;
  return new Promise(res => {
    const st = now => {
      if (id !== fid) return res();
      t = Math.min(1, t + (now - last) * RATE / dur); last = now;
      const e = t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2, q = f(e);
      cam.cx = fr.cx + (dd < 2 ? 0 : dx * q.u); cam.cy = fr.cy + (dd < 2 ? 0 : dy * q.u); cam.k = SW / q.w;
      cam.r = fr.r + dr * e; cam.tx = fr.tx + (to.tx - fr.tx) * e; cam.ty = fr.ty + (to.ty - fr.ty) * e; cam.cz = fr.cz + (to.cz - fr.cz) * e;
      apply();
      if (t < 1) raf = requestAnimationFrame(st); else { Object.assign(cam, to); apply(); flying = false; res(); }
    };
    raf = requestAnimationFrame(st);
  });
}

/* ---------- slide transitions (fade / push / morph) ---------- */
let busy = [];
function hurry() { RATE = 3.5; busy.forEach(a => { try { a.playbackRate = 3.5; } catch (e) { } }); }
function clearTL() {
  const b = busy; busy = []; b.forEach(a => { try { a.cancel(); } catch (e) { } });
  tl.innerHTML = ''; document.querySelectorAll('.mhide').forEach(e => e.classList.remove('mhide')); mv.getAnimations && mv.getAnimations().forEach(a => a.cancel());
}
function shown(e) { const cs = getComputedStyle(e); if (cs.visibility === 'hidden' || +cs.opacity < .05) return false; const st = e.closest('[data-step]'); return !st || st.classList.contains('on'); }
function mkeys(sl) {
  const m = new Map(), add = (k, e) => { if (k && e && !m.has(k)) m.set(k, e); };
  sl.querySelectorAll('[data-morph]').forEach(e => add('M:' + e.dataset.morph, e));
  add('T', sl.querySelector('.cover h1,[data-rk=title]')); add('K', sl.querySelector('.kicker,.eyebrow'));
  add('BN', sl.querySelector('.bn-v'));
  sl.querySelectorAll('.node,.timeline .ev').forEach(e => { const n = e.querySelector('.nm'); if (n) add('N:' + n.textContent.trim(), e); });
  sl.querySelectorAll('.pts li').forEach(e => add('B:' + e.textContent.trim(), e));
  sl.querySelectorAll('.tile').forEach(e => add('L:' + e.textContent.trim(), e));
  sl.querySelectorAll('img').forEach(e => add('I:' + (e.getAttribute('src') || '').slice(-120), e.closest('figure') || e));
  return m;
}
function snapshot(i) {
  const sl = slides[i], keys = mkeys(sl), rects = new Map();
  keys.forEach((e, k) => { if (shown(e)) rects.set(k, e.getBoundingClientRect()); });
  const c = sl.cloneNode(true); c.removeAttribute('id'); c.querySelectorAll('[id]').forEach(e => e.removeAttribute('id'));
  c.classList.add('in'); c.inert = true; c.style.transform = 'none';
  return { c, rects };
}
const CS = ['color', 'fontSize', 'fontWeight', 'fontFamily', 'lineHeight', 'letterSpacing', 'textAlign', 'direction', 'backgroundColor',
  'backgroundImage', 'borderRadius', 'padding', 'border', 'boxShadow', 'whiteSpace', 'display', 'flexDirection', 'alignItems', 'justifyContent'];
function runTr(tr, snap, i, back) {
  clearTL();
  const D = 680, ease = 'cubic-bezier(.65,0,.2,1)', anim = (el, kf, o) => { const a = el.animate(kf, { duration: D, easing: ease, fill: 'both', ...(o || {}) }); busy.push(a); return a; };
  const done = a => a.finished.then(() => { if (busy.includes(a)) clearTL(); }, () => { });
  if (tr === 'none' || !snap) return;
  tl.appendChild(snap.c);
  if (tr === 'fade') { done(anim(snap.c, [{ opacity: 1 }, { opacity: 0 }], { duration: 520 })); return; }
  if (tr === 'push') {
    const dir = (back ? -1 : 1) * (RTL ? -1 : 1);
    anim(snap.c, [{ transform: 'translateX(0)' }, { transform: `translateX(${-dir * SW}px)` }]);
    done(anim(mv, [{ transform: `translateX(${dir * SW}px)` }, { transform: 'translateX(0)' }]));
    return;
  }
  /* morph: elements that exist on both slides fly from their old box to their new one; the rest cross-fades */
  const sr = stage.getBoundingClientRect(), nk = mkeys(slides[i]), ck = mkeys(snap.c);
  snap.rects.forEach((o, k) => {
    const n = nk.get(k); if (!n || !shown(n)) return;
    const r = n.getBoundingClientRect(); if (!r.width || !r.height) return;
    const fl = n.cloneNode(true), cs = getComputedStyle(n);
    CS.forEach(p => { fl.style[p] = cs[p]; });
    fl.removeAttribute('data-step'); fl.querySelectorAll('[data-step]').forEach(e => e.removeAttribute('data-step'));
    fl.querySelectorAll('[id]').forEach(e => e.removeAttribute('id'));
    Object.assign(fl.style, { left: (r.left - sr.left) / F + 'px', top: (r.top - sr.top) / F + 'px', width: r.width / F + 'px', height: r.height / F + 'px',
      boxSizing: 'border-box', transformOrigin: '0 0', listStyle: 'none', opacity: 1 });
    fl.classList.add('fl');
    const oc = ck.get(k); if (oc) oc.style.visibility = 'hidden';
    tl.appendChild(fl); n.classList.add('mhide');
    anim(fl, [{ transform: `translate(${(o.left - r.left) / F}px,${(o.top - r.top) / F}px) scale(${o.width / r.width},${o.height / r.height})` }, { transform: 'none' }], { duration: 760 });
  });
  done(anim(snap.c, [{ opacity: 1 }, { opacity: 0 }], { duration: 760 }));
}

/* ---------- state ---------- */
let idx = 0, step = 0, ov = false, started = false;
const hist = [];
function maxStep(i) { return +slides[i].dataset.max || 0; }
function stepNote(i, s) { try { return (JSON.parse(slides[i].dataset.snotes || '{}'))[String(s)] || ''; } catch (e) { return ''; } }
function setStep(i, s) { if (typeof codeStep === "function") codeStep(slides[i], s); slides[i].querySelectorAll('[data-step]').forEach(e => e.classList.toggle('on', +e.dataset.step <= s));
  slides[i].querySelectorAll('.strike').forEach(e => e.classList.toggle('x', s > (+e.dataset.step || 0))); step = s; }
function notesText(i) { const n = slides[i].querySelector('.notes'); return n ? n.textContent : ''; }

/* ---- generative backgrounds: drawn only on the active slide, still under reduced motion / print ---- */
var GEN = { cv: null, raf: 0, t0: 0, st: null };
function hexRGB(h) { return [0, 2, 4].map(k => parseInt(h.substr(k, 2), 16)); }
function genInit(cv) {
  const [base, a1, a2, ink] = cv.dataset.c.split(',').map(hexRGB), I = +cv.dataset.i || 1, kind = cv.dataset.gen;
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const P = []; const n = kind === 'particles' ? 90 : kind === 'flow' ? 420 : 0;
  for (let k = 0; k < n; k++) P.push({ x: rnd() * 960, y: rnd() * 540, vx: (rnd() - .5) * .6, vy: (rnd() - .5) * .6 });
  return { base, a1, a2, ink, I, kind, P, lt: (base[0] + base[1] + base[2]) > 384, ctx: cv.getContext('2d') };
}
const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
function genFrame(st, t) {
  const g = st.ctx, W = 960, H = 540, I = st.I;
  if (st.kind === 'aurora') {
    g.fillStyle = rgba(st.base, 1); g.fillRect(0, 0, W, H); g.globalCompositeOperation = 'lighter';
    [[st.a1, .3, .21], [st.a2, .7, .17], [st.a1, .55, .13]].forEach(([c, x0, sp], k) => {
      const x = W * (x0 + .18 * Math.sin(t * sp + k * 2)), y = H * (.45 + .25 * Math.cos(t * sp * .8 + k)), r = H * (.55 + .1 * Math.sin(t * .3 + k));
      const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, rgba(c, .22 * I)); gr.addColorStop(1, rgba(c, 0));
      g.fillStyle = gr; g.fillRect(0, 0, W, H);
    });
    g.globalCompositeOperation = 'source-over';
  } else if (st.kind === 'particles') {
    g.fillStyle = rgba(st.base, 1); g.fillRect(0, 0, W, H);
    st.P.forEach(p => { p.x = (p.x + p.vx + W) % W; p.y = (p.y + p.vy + H) % H; });
    g.lineWidth = 1;
    for (let a = 0; a < st.P.length; a++) for (let b = a + 1; b < st.P.length; b++) {
      const dx = st.P[a].x - st.P[b].x, dy = st.P[a].y - st.P[b].y, d = dx * dx + dy * dy;
      if (d < 9000) { g.strokeStyle = rgba(st.ink, (1 - d / 9000) * .14 * I); g.beginPath(); g.moveTo(st.P[a].x, st.P[a].y); g.lineTo(st.P[b].x, st.P[b].y); g.stroke(); }
    }
    st.P.forEach((p, k) => { g.fillStyle = rgba(k % 5 ? st.ink : st.a1, (k % 5 ? .25 : .6) * I); g.beginPath(); g.arc(p.x, p.y, k % 5 ? 1.6 : 2.6, 0, 6.3); g.fill(); });
  } else if (st.kind === 'flow') {
    if (!st.painted) { g.fillStyle = rgba(st.base, 1); g.fillRect(0, 0, W, H); st.painted = 1; }
    g.fillStyle = rgba(st.base, .04); g.fillRect(0, 0, W, H);
    g.lineWidth = 1.2;
    st.P.forEach((p, k) => {
      const ang = Math.sin(p.x * .006 + t * .15) * 2 + Math.cos(p.y * .008 - t * .1) * 2;
      const x0 = p.x, y0 = p.y; p.x += Math.cos(ang) * 1.1; p.y += Math.sin(ang) * 1.1;
      if (p.x < 0 || p.x > W || p.y < 0 || p.y > H) { p.x = Math.random() * W; p.y = Math.random() * H; return; }
      g.strokeStyle = rgba(k % 7 ? st.ink : st.a1, (k % 7 ? (st.lt ? .05 : .10) : (st.lt ? .2 : .35)) * I); g.beginPath(); g.moveTo(x0, y0); g.lineTo(p.x, p.y); g.stroke();
    });
  } else {  // waves
    g.fillStyle = rgba(st.base, 1); g.fillRect(0, 0, W, H); g.lineWidth = 1.2;
    for (let k = 0; k < 22; k++) {
      const y0 = H * (.25 + .75 * k / 22); g.strokeStyle = rgba(k % 6 ? st.ink : st.a1, (k % 6 ? .09 : .3) * I); g.beginPath();
      for (let x = 0; x <= W; x += 12) { const u = x / W, y = y0 + 30 * Math.sin(6.9 * u + t * .5 + k * .12) + 15 * Math.sin(5.1 * u - t * .3 - k * .2) - 45 * Math.exp(-((u - .7) ** 2) / .05) * (k / 22); x ? g.lineTo(x, y) : g.moveTo(x, y); }
      g.stroke();
    }
  }
}
function genStop() { cancelAnimationFrame(GEN.raf); GEN.raf = 0; if (GEN.cv) GEN.cv.classList.remove('on'); GEN.cv = null; }
function genFor(i) {
  const cv = slides[i] && slides[i].querySelector('canvas.gen');
  if (cv === GEN.cv && (GEN.raf || RM)) return;
  genStop(); if (!cv || C.PDF) return;
  GEN.cv = cv; GEN.st = cv._st || (cv._st = genInit(cv)); cv.classList.add('on');
  if (RM) { genFrame(GEN.st, 4); return; }   // one still frame
  GEN.t0 = performance.now();
  const loop = now => { if (GEN.cv !== cv) return; genFrame(GEN.st, (now - GEN.t0) / 1000 + 4); GEN.raf = requestAnimationFrame(loop); };
  GEN.raf = requestAnimationFrame(loop);
}
document.addEventListener('visibilitychange', () => { if (document.hidden) genStop(); else genFor(idx); });
function activate(i) {
  slides.forEach((s, j) => { s.classList.toggle('in', j === i); s.inert = (j !== i) && !ov; });
  $('count').textContent = (i + 1) + ' / ' + slides.length;
  genFor(i);
  sync();
}
function sync() {
  const sn = stepNote(idx, step);
  $('notes').textContent = notesText(idx) + (sn ? '\n\n▸ ' + sn : '');
  $('hb').classList.toggle('on', hist.length > 0);
  if (started && !C.PDF) { try { history.replaceState(null, '', '#' + encodeURIComponent(C.IDS[idx]) + (step ? '/' + step : '')); } catch (e) { } }
  syncP();
}
function go(i, opt) {
  opt = opt || {}; i = Math.max(0, Math.min(slides.length - 1, i));
  const from = idx, wasOv = ov;
  if (ov) { ov = false; document.body.classList.remove('overview'); }
  if (document.activeElement && document.activeElement !== document.body && slides[from].contains(document.activeElement)) document.activeElement.blur();
  let tr = (opt.back ? slides[from].dataset.tr : slides[i].dataset.tr) || 'zoom';
  if (!started || opt.inst || wasOv || i === from) tr = 'zoom';
  const snap = (!RM && tr !== 'zoom' && tr !== 'none') ? snapshot(from) : null;
  clearTL();
  idx = i; setStep(i, opt.step === 'max' ? maxStep(i) : Math.min(maxStep(i), opt.step | 0)); activate(i);
  if (tr === 'zoom') fly(stepTarget(i, step), opt.inst);
  else { fly(stepTarget(i, step), true); if (!RM) runTr(tr, snap, i, opt.back); }
}
function moving() { return flying || busy.length > 0; }
function restep(s) { const z0 = zoomsOf(idx)[String(step)], z1 = zoomsOf(idx)[String(s)]; setStep(idx, s); if (z0 || z1) fly(stepTarget(idx, s)); sync(); }
function next() { if (ov) return; if (moving()) { hurry(); return; } if (step < maxStep(idx)) restep(step + 1); else if (idx < slides.length - 1) go(idx + 1); }
function prev() { if (ov) return; if (moving()) { hurry(); return; } if (step > 0) restep(step - 1); else if (idx > 0) go(idx - 1, { step: 'max', back: true }); }
function follow(j, kind) {
  if (kind === 'back' || j < 0) { back(); return; }
  hist.push({ idx, step }); go(j);
}
function back() { if (hist.length) { const h = hist.pop(); go(h.idx, { step: h.step, back: true }); } else go(HUB, { back: true }); }
function overview() {
  if (ov) { go(idx); return; }
  ov = true; document.body.classList.add('overview'); slides.forEach(s => { s.classList.add('in'); s.inert = false; });
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  POS.forEach(p => { const a = p.r * Math.PI / 180, c = Math.abs(Math.cos(a)), s = Math.abs(Math.sin(a)), hw = p.s * (SW * c + SH * s) / 2, hh = p.s * (SW * s + SH * c) / 2;
    x0 = Math.min(x0, p.x - hw); x1 = Math.max(x1, p.x + hw); y0 = Math.min(y0, p.y - hh); y1 = Math.max(y1, p.y + hh); });
  const W = x1 - x0, H = y1 - y0;
  fly({ cx: (x0 + x1) / 2, cy: (y0 + y1) / 2, cz: 0, r: 0, tx: 0, ty: 0, k: Math.min(SW / (W * 1.08), SH / (H * 1.08)) });
}

/* ---------- presenter window (P): current, step cue, notes, next, timer; keys drive the deck ---------- */
let PW = null, t0 = 0;
function presenter() {
  if (PW && !PW.closed) { PW.focus(); return; }
  PW = window.open('', 'deck-presenter', 'width=1180,height=760'); if (!PW) return; t0 = Date.now();
  const d = PW.document;
  d.open();
  d.write('<!doctype html><html lang="' + C.LANG + '"' + (RTL ? ' dir="rtl"' : '') + '><head><meta charset="utf-8"><title>' + T.presenter + '</title><style>' +
    'body{margin:0;background:#0e1620;color:#e8eef3;font:20px system-ui,sans-serif;display:grid;grid-template-rows:auto auto 1fr auto;height:100vh}' +
    '#top{display:flex;gap:28px;align-items:baseline;padding:18px 28px;background:#16212d}#tm{font:700 40px ui-monospace,monospace;color:#ffd36b}#ck,#pos{color:#9fb0c0}' +
    '#cur{padding:22px 28px 6px;font-size:34px;font-weight:800;line-height:1.2}#cue{margin:0 28px;padding:10px 16px;border-radius:10px;background:#2a3a1e;color:#d9f5b0;font-size:24px}#cue:empty{display:none}' +
    '#nt{padding:16px 28px;font-size:26px;line-height:1.55;overflow:auto;white-space:pre-wrap}#nx{padding:14px 28px;background:#16212d;color:#9fb0c0}#nx b{color:#e8eef3}' +
    '</style></head><body><div id="top"><span id="tm">00:00</span><span id="ck"></span><span id="pos"></span></div><div><div id="cur"></div><div id="cue"></div></div><div id="nt"></div><div id="nx"></div></body></html>');
  d.close();
  d.addEventListener('keydown', e => { onKey(e); });
  syncP();
}
function syncP() {
  if (!PW || PW.closed) return;
  const d = PW.document, g = id => d.getElementById(id); if (!g('cur')) return;
  g('cur').textContent = (idx + 1) + '. ' + C.TITLES[idx];
  g('pos').textContent = (idx + 1) + ' / ' + slides.length + (maxStep(idx) ? ' · ' + T.step + ' ' + step + '/' + maxStep(idx) : '');
  g('cue').textContent = stepNote(idx, step);
  g('nt').textContent = notesText(idx);
  g('nx').innerHTML = ''; const b = d.createElement('b'); b.textContent = T.next + ': ';
  g('nx').append(b, step < maxStep(idx) ? '(' + T.step + ' ' + (step + 1) + ')' : (idx < slides.length - 1 ? C.TITLES[idx + 1] : T.end));
}
setInterval(() => {
  if (!PW || PW.closed) return; const d = PW.document, s = Math.floor((Date.now() - t0) / 1000);
  const tm = d.getElementById('tm'), ck = d.getElementById('ck'); if (!tm) return;
  tm.textContent = String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');
  ck.textContent = new Date().toLocaleTimeString(C.LANG, { hour: '2-digit', minute: '2-digit' });
}, 1000);

/* ---------- quizzes + local polls: real radio buttons, local feedback, no network ---------- */
document.querySelectorAll('.engage').forEach(g => {
  const opts = [...g.querySelectorAll('.opt')]; if (!opts.length) return;
  const fb = g.querySelector('.eg-fb'), mode = g.dataset.mode, corr = g.dataset.correct, counts = {}; let total = 0;
  opts.forEach((b, i) => { b.tabIndex = i ? -1 : 0; });
  function choose(b) {
    opts.forEach(o => { o.setAttribute('aria-checked', o === b ? 'true' : 'false'); o.tabIndex = o === b ? 0 : -1; });
    if (mode === 'quiz') { opts.forEach(o => o.classList.remove('ok', 'no')); const ok = b.dataset.opt === corr; b.classList.add(ok ? 'ok' : 'no'); fb.textContent = (ok ? T.correct : T.incorrect) + (b.dataset.fb ? ' ' + b.dataset.fb : ''); }
    else { counts[b.dataset.opt] = (counts[b.dataset.opt] || 0) + 1; total++; opts.forEach(o => { const c = counts[o.dataset.opt] || 0; o.querySelector('.cnt').textContent = c; o.querySelector('.bar').style.width = (100 * c / total) + '%'; }); }
  }
  opts.forEach((b, i) => {
    b.addEventListener('click', e => { e.stopPropagation(); choose(b); });
    b.addEventListener('keydown', e => {
      const fwd = ['ArrowDown', RTL ? 'ArrowLeft' : 'ArrowRight'], bk = ['ArrowUp', RTL ? 'ArrowRight' : 'ArrowLeft'];
      if (fwd.includes(e.key) || bk.includes(e.key)) { e.preventDefault(); const j = (i + (fwd.includes(e.key) ? 1 : -1) + opts.length) % opts.length; opts[j].focus(); }
      else if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); choose(b); }
      e.stopPropagation();
    });
  });
  const rv = g.querySelector('.eg-reveal');
  if (rv) rv.addEventListener('click', e => { e.stopPropagation(); const c = opts.find(o => o.dataset.opt === corr); if (!c) return; opts.forEach(o => o.classList.remove('no')); c.classList.add('ok'); c.focus(); fb.textContent = g.querySelector('.eg-ans').textContent; });
});

/* ---------- input ---------- */
const full = () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
const toggle = (id, c) => $(id).classList.toggle(c || 'on');
document.addEventListener('click', e => {
  const a = e.target.closest('[data-a]');
  if (a) { ({ map: () => { hist.push({ idx, step }); go(HUB); }, back, ov: overview, n: () => toggle('notes', 'open'), rm: () => setRM(!RM), f: full })[a.dataset.a](); return; }
  if (e.target.closest('#help')) { toggle('help'); return; }
  if (e.target.closest('.engage')) return;
  if (ov) { const s = e.target.closest('.slide'); if (s) go(slides.indexOf(s)); return; }
  const l = e.target.closest('[data-link]'); if (l) { follow(+l.dataset.link, l.dataset.kind); return; }
  const g = e.target.closest('[data-goto]'); if (g) { follow(+g.dataset.goto, 'branch'); return; }
});
function onKey(e) {
  const k = e.key, t = e.target;
  if (t && t.closest && t.closest('.engage,input,textarea,select,[contenteditable]')) return;      /* interaction owns its keys */
  if ((k === ' ' || k === 'Enter') && t && t.closest && t.closest('button,a')) return;            /* let the focused control act */
  const nav = [' ', 'ArrowRight', 'ArrowDown', 'PageDown', 'Enter', 'ArrowLeft', 'ArrowUp', 'PageUp', 'Backspace'];
  if (nav.includes(k)) { e.preventDefault(); if (e.repeat) return; }                               /* a held key never skips slides */
  if ($('blk').classList.contains('on') && !['b', 'B', '.', 'Escape'].includes(k)) { $('blk').classList.remove('on'); return; }
  if ([' ', 'ArrowRight', 'ArrowDown', 'PageDown', 'Enter'].includes(k)) next();
  else if (['ArrowLeft', 'ArrowUp', 'PageUp', 'Backspace'].includes(k)) prev();
  else if (k === 'Home') go(0, { back: true }); else if (k === 'End') go(slides.length - 1);
  else if (/^[1-9]$/.test(k)) { const b = slides[idx].querySelector(`[data-n="${k}"]`); if (b) follow(+b.dataset.link, b.dataset.kind); }
  else if (k === 'u' || k === 'U') back();
  else if (k === 'm' || k === 'M') { hist.push({ idx, step }); go(HUB); }
  else if (k === 'o' || k === 'O') overview();
  else if (k === 'n' || k === 'N') toggle('notes', 'open');
  else if (k === 'p' || k === 'P') presenter();
  else if (k === 'b' || k === 'B' || k === '.') toggle('blk');
  else if (k === '?') toggle('help');
  else if (k === 'r' || k === 'R') setRM(!RM);
  else if (k === 'f' || k === 'F') full();
  else if (k === 'Escape') { $('notes').classList.remove('open'); $('help').classList.remove('on'); $('blk').classList.remove('on'); if (ov) go(idx); }
}
addEventListener('keydown', onKey);
let it;
addEventListener('mousemove', () => { document.body.classList.add('ui'); document.body.classList.remove('nocur'); clearTimeout(it); it = setTimeout(() => { document.body.classList.remove('ui'); document.body.classList.add('nocur'); }, 2500); });

/* ---------- start: #slide-id/step deep link, else navigation.startSlideId ---------- */
function fromHash() {
  const h = decodeURIComponent((location.hash || '').slice(1)); if (!h) return null;
  const m = h.match(/^(.*?)(?:\/(\d+))?$/), i = C.IDS.indexOf(m[1]);
  return i < 0 ? null : { i, s: +(m[2] || 0) };
}
(document.fonts ? document.fonts.ready : Promise.resolve()).then(() => {
  const h = fromHash(); go(h ? h.i : C.START, { inst: true, step: h ? h.s : 0 }); started = true; sync();
});
window.deck = { go, next, prev, overview, setRM, follow, back, presenter, state: () => ({ idx, step, RM, ov, hist: hist.length, cam: { ...cam } }) };
})();
