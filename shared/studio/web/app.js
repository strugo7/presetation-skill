/* Presentation Studio — editor client. Talks only to server.py; the deck is rendered by render_html.py. */
(() => {
'use strict';
const $ = id => document.getElementById(id);
const el = (tag, attrs, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === 'class') n.className = v; else if (k === 'style') n.style.cssText = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else if (v !== false && v != null) n.setAttribute(k, v);
  }
  for (const k of kids) if (k != null) n.append(k.nodeType ? k : document.createTextNode(k));
  return n;
};
const clone = o => JSON.parse(JSON.stringify(o));
const words = s => (s || '').trim().split(/\s+/).filter(Boolean).length;

const ROLE_HE = { cover: 'שער', stakes: 'מה על הכף', agenda: 'סדר יום', divider: 'מפריד', concept: 'רעיון', evidence: 'ראיה',
  process: 'תהליך', comparison: 'השוואה', quote: 'ציטוט', close: 'סיום', references: 'מקורות', appendix: 'נספח' };
const LAYOUT_HE = { statement: 'הצהרה', split: 'מפוצל', 'full-exhibit': 'תרשים מלא', 'big-number': 'מספר גדול' };
const PAL_HE = { bg: 'רקע', bgAlt: 'רקע משני', ink: 'טקסט', mute: 'טקסט משני', accent: 'הדגשה', accent2: 'הדגשה 2', hair: 'קווים', dark: 'שקף כהה' };
const DARK_ROLES = ['cover', 'stakes', 'close', 'quote', 'divider'];

const S = { bp: null, version: null, opt: null, cur: 0, undo: [], redo: [], lastKey: null, lastAt: 0,
  timer: null, saving: false, again: false, shown: null, front: 0, tab: 'slide', filter: 'all', base: '/api/projects/deck', pid: null };

/* ---------------- server ---------------- */
async function api(method, path, body) {
  const r = await fetch(path, { method, headers: body ? { 'Content-Type': 'application/json', 'X-Studio': '1' } : { 'X-Studio': '1' },
    body: body ? JSON.stringify(body) : undefined });
  let data = {}; try { data = await r.json(); } catch (e) { }
  return { status: r.status, data };
}
function status(text, cls) { const s = $('status'); s.textContent = text; s.className = 'status ' + (cls || ''); }
function banner(text, warn) { const b = $('banner'); b.hidden = !text; b.textContent = text || ''; b.className = 'banner' + (warn ? ' warn' : ''); }

async function boot(pid) {
  if (S.timer) { clearTimeout(S.timer); await save(); }          // flush the previous project's edit
  Object.assign(S, { pid, base: '/api/projects/' + encodeURIComponent(pid), bp: null, version: null, cur: 0, undo: [], redo: [],
    lastKey: null, shown: null, front: 0 });
  for (const f of frames()) { f.removeAttribute('src'); f.onload = null; }
  $('f0').hidden = false; $('f1').hidden = true; banner(''); status('טוען…');
  $('backToProject').href = '#/p/' + encodeURIComponent(pid);
  const [d, o] = await Promise.all([api('GET', S.base + '/deck'), api('GET', S.base + '/options')]);
  if (d.status !== 200) { status('אין מצגת', 'err'); banner(d.data.error || 'לפרויקט הזה עוד אין blueprint.json — בנו אותו ממסך הפתיחה.'); return; }
  S.opt = o.data; S.bp = d.data.blueprint; S.version = d.data.version;
  $('deckname').textContent = (S.bp.meta && S.bp.meta.title) || d.data.name;
  $('deckname').title = d.data.path;
  if (d.data.errors.length) banner('בעיות בקובץ:\n' + d.data.errors.slice(0, 6).join('\n'));
  fillStatic(); renderAll(); status('נשמר ✓', 'ok');
  showPreview(d.data.preview);
}

function scheduleSave() {
  status('שומר…'); clearTimeout(S.timer); S.timer = setTimeout(save, 600);
}
async function save() {
  S.timer = null;
  if (S.saving) { S.again = true; return; }
  S.saving = true;
  const r = await api('PUT', S.base + '/deck', { blueprint: S.bp, baseVersion: S.version });
  S.saving = false;
  if (r.status === 200) {
    S.version = r.data.version; banner(''); status('נשמר ✓', 'ok');
    markBad([]); waitPreview();
  } else if (r.status === 422) {
    status('לא נשמר', 'err'); banner('השינוי לא נשמר — יש לתקן:\n' + r.data.errors.slice(0, 6).join('\n'));
    markBad(r.data.errors);
  } else if (r.status === 409) {
    status('הקובץ השתנה', 'err');
    if (confirm('הקובץ שונה מחוץ לסטודיו (אולי על ידי Claude). לטעון את הגרסה החדשה? (השינויים האחרונים כאן יבוטלו — אפשר לחזור אליהם עם "בטל")')) {
      pushUndo(); S.bp = r.data.blueprint; S.version = r.data.version; renderAll(); waitPreview();
      status('נטען מהדיסק', 'ok'); banner('');
    } else { S.version = r.data.version; scheduleSave(); }
  } else { status('שגיאה', 'err'); banner(r.data.error || 'שגיאת שרת'); }
  if (S.again) { S.again = false; save(); }
}

/* ---------------- preview (double-buffered iframes) ---------------- */
let waiting = false;
async function waitPreview() {
  if (waiting) return; waiting = true; $('rendering').hidden = false;
  try {
    for (let i = 0; i < 40; i++) {
      const r = await api('GET', S.base + '/preview?wait=1');
      if (r.data.error) { banner('שגיאת רינדור: ' + r.data.error); break; }
      if (!r.data.rendering && r.data.previewVersion === S.version) { showPreview(r.data); break; }
      if (!r.data.rendering && r.data.version !== S.version && !S.saving && !S.timer) break;
    }
  } finally { waiting = false; $('rendering').hidden = true; }
}
function frames() { return [$('f0'), $('f1')]; }
function showPreview(st) {
  if (!st || !st.previewUrl || st.previewUrl === S.shown) return;
  S.shown = st.previewUrl;
  const [a, b] = S.front ? [$('f1'), $('f0')] : [$('f0'), $('f1')];   // a = visible, b = back buffer
  const target = a.src ? b : a;
  const id = slide() ? slide().id : '';
  target.onload = () => {
    if (target !== a) { target.hidden = false; a.hidden = true; S.front = target === $('f1') ? 1 : 0; }
  };
  target.src = st.previewUrl + (id ? '#' + encodeURIComponent(id) : '');
  $('openPreview').href = st.previewUrl;
}
function frameDeck() { try { return frames()[S.front].contentWindow.deck; } catch (e) { return null; } }
setInterval(() => {   // follow navigation inside the preview
  if ($('viewEditor').hidden || !S.bp) return;
  const d = frameDeck(); if (!d || S.tab !== 'slide') return;
  const i = d.state().idx;
  if (i !== S.cur && i < S.bp.slides.length && !document.activeElement.matches('input,textarea,select')) select(i, true);
}, 500);

/* ---------------- editing ---------------- */
function slide() { return S.bp && S.bp.slides[S.cur]; }
function pushUndo() { S.undo.push(JSON.stringify(S.bp)); if (S.undo.length > 200) S.undo.shift(); S.redo = []; syncUndo(); }
function edit(key, fn, opts) {
  const now = Date.now();
  if (key !== S.lastKey || now - S.lastAt > 1500) pushUndo();   // typing into one field = one undo step
  S.lastKey = key; S.lastAt = now;
  fn(S.bp);
  renderList(); renderNotes();
  if (opts && opts.design) renderDesign();
  scheduleSave();
}
function restore(from, to) {
  if (!from.length) return;
  to.push(JSON.stringify(S.bp)); S.bp = JSON.parse(from.pop()); S.lastKey = null;
  S.cur = Math.min(S.cur, S.bp.slides.length - 1); renderAll(); syncUndo(); scheduleSave();
}
function syncUndo() { $('undo').disabled = !S.undo.length; $('redo').disabled = !S.redo.length; }
$('undo').onclick = () => restore(S.undo, S.redo);
$('redo').onclick = () => restore(S.redo, S.undo);
document.addEventListener('keydown', e => {
  if (!(e.ctrlKey || e.metaKey) || e.key.toLowerCase() !== 'z') return;
  if (document.activeElement.matches('input[type=text],textarea')) return;   // native undo while typing
  e.preventDefault(); e.shiftKey ? restore(S.redo, S.undo) : restore(S.undo, S.redo);
});

/* ---------------- slide list + inspector ---------------- */
function markBad(errors) {
  const bad = new Set(); for (const e of errors) { const m = String(e).match(/slide[s]?\[?['"]?([\w-]+)/i); if (m) bad.add(m[1]); }
  document.querySelectorAll('.thumb').forEach(t => t.classList.toggle('bad', bad.has(t.dataset.id)));
}
function renderList() {
  const box = $('slideList'); box.textContent = '';
  S.bp.slides.forEach((s, i) => {
    const dark = s.dark != null ? s.dark : DARK_ROLES.includes(s.role);
    box.append(el('button', { class: 'thumb' + (dark ? ' dark' : ''), 'data-id': s.id, 'aria-current': i === S.cur ? 'true' : 'false',
      onclick: () => select(i) },
      el('span', { class: 'n' }, String(i + 1)),
      el('span', { class: 't', dir: 'auto' }, s.actionTitle || s.kicker || s.id, el('span', { class: 'role' }, ROLE_HE[s.role] || s.role || ''))));
  });
}
function renderNotes() { const s = slide(); $('notesPreview').textContent = (s && s.speakerNotes) || '—'; }
function select(i, fromFrame) {
  S.cur = i; S.lastKey = null; renderList(); renderInspector(); renderNotes();
  if (!fromFrame) { const d = frameDeck(); if (d) d.go(i, { inst: true }); }
}
function fillStatic() {
  if (S.filled) return; S.filled = true;
  const role = $('fRole'); role.textContent = '';
  for (const r of S.opt.roles) role.append(el('option', { value: r }, (ROLE_HE[r] || r) + ' · ' + r));
  for (const l of S.opt.layouts) $('fLayout').append(el('option', { value: l }, LAYOUT_HE[l] || l));
  for (const s of S.opt.systems) $('dSystem').append(el('option', { value: s.id }, s.id + (s.alias ? ' (' + s.base + ')' : '')));
  for (const p of S.opt.pairings) $('dPairing').append(el('option', { value: p.id }, p.id + ' — ' + p.display + ' / ' + p.body));
  for (const k of S.opt.backgrounds) $('dBackground').append(el('option', { value: k }, k));
  const heb = isHebrew();
  for (const sel of document.querySelectorAll('.fontSel')) {
    sel.append(el('option', { value: '' }, 'לפי הערכה'));
    for (const f of S.opt.families) sel.append(el('option', { value: f.family }, f.family + (heb && !f.hebrew ? ' (ללא עברית)' : '')));
  }
}
function renderInspector() {
  const s = slide(); if (!s) return;
  $('slideTitleHead').textContent = 'שקף ' + (S.cur + 1) + ' מתוך ' + S.bp.slides.length;
  $('slideIdHead').textContent = s.id;
  $('fRole').value = s.role || 'concept';
  $('fLayout').value = s.layout || '';
  $('fDark').checked = s.dark != null ? !!s.dark : DARK_ROLES.includes(s.role);
  $('fKicker').value = s.kicker || '';
  $('fTitle').value = s.actionTitle || '';
  $('fNotes').value = s.speakerNotes || '';
  $('captionWrap').hidden = !s.exhibit;
  $('fCaption').value = (s.exhibit && s.exhibit.caption) || '';
  renderBullets(); hints();
  $('moveUp').disabled = S.cur === 0; $('moveDown').disabled = S.cur === S.bp.slides.length - 1;
  $('delSlide').disabled = S.bp.slides.length < 2;
}
function hints() {
  const s = slide(), tw = words(s.actionTitle), nw = words(s.speakerNotes);
  const th = $('titleHint'); th.textContent = tw + ' מילים' + (tw > 15 ? ' · ארוכה — כותרת פעולה עובדת הכי טוב עד ~15 מילים' : '');
  th.className = 'hint' + (tw > 15 ? ' warn' : '');
  $('notesHint').textContent = nw + ' מילים · כ־' + Math.max(0, Math.round(nw / 2.2)) + ' שניות דיבור';
}
function renderBullets() {
  const s = slide(), box = $('bullets'); box.textContent = '';
  (s.bullets || []).forEach((b, i) => {
    const inp = el('input', { type: 'text', dir: 'auto', value: typeof b === 'string' ? b : (b.text || '') });
    inp.addEventListener('input', () => edit('b' + S.cur + ':' + i, bp => {
      const L = bp.slides[S.cur].bullets; L[i] = typeof L[i] === 'string' ? inp.value : Object.assign(L[i], { text: inp.value });
    }));
    box.append(el('li', {}, el('span', { class: 'dot' }, '•'), inp,
      el('button', { title: 'הסר נקודה', onclick: () => { edit('x', bp => { bp.slides[S.cur].bullets.splice(i, 1);
        if (!bp.slides[S.cur].bullets.length) delete bp.slides[S.cur].bullets; }); renderBullets(); } }, '×')));
  });
  $('addBullet').disabled = (s.bullets || []).length >= 4;
}
$('addBullet').onclick = () => {
  edit('x', bp => { const s = bp.slides[S.cur]; (s.bullets = s.bullets || []).push({ text: '' }); });
  renderBullets(); const ins = $('bullets').querySelectorAll('input'); ins[ins.length - 1].focus();
};
const bind = (id, key, apply) => $(id).addEventListener('input', () => { edit(key + S.cur, bp => apply(bp.slides[S.cur], $(id))); hints(); });
const setOrDel = (o, k, v) => { if (v === '' || v == null) delete o[k]; else o[k] = v; };
bind('fKicker', 'k', (s, n) => setOrDel(s, 'kicker', n.value));
bind('fTitle', 't', (s, n) => { s.actionTitle = n.value; });
bind('fNotes', 'n', (s, n) => setOrDel(s, 'speakerNotes', n.value));
bind('fCaption', 'c', (s, n) => { if (s.exhibit) setOrDel(s.exhibit, 'caption', n.value); });
bind('fRole', 'r', (s, n) => { s.role = n.value; });
bind('fLayout', 'l', (s, n) => setOrDel(s, 'layout', n.value));
bind('fDark', 'd', (s, n) => { s.dark = n.checked; });

function uniqueId(base) { const ids = new Set(S.bp.slides.map(s => s.id)); let i = 2, id = base + '-copy'; while (ids.has(id)) id = base + '-copy' + i++; return id; }
function fixRefs(bp, oldId, newId) {   // keep sections[].slideIds in step with list edits
  for (const sec of bp.sections || []) if (sec.slideIds) {
    const j = sec.slideIds.indexOf(oldId);
    if (j >= 0) { if (newId) sec.slideIds.splice(j + 1, 0, newId); else sec.slideIds.splice(j, 1); }
  }
}
function move(d) {
  const i = S.cur, j = i + d; if (j < 0 || j >= S.bp.slides.length) return;
  edit('x', bp => { const L = bp.slides; [L[i], L[j]] = [L[j], L[i]]; }); S.cur = j; renderList(); renderInspector();
}
$('moveUp').onclick = () => move(-1);
$('moveDown').onclick = () => move(1);
$('dupSlide').onclick = () => {
  const s = clone(slide()); const old = s.id; s.id = uniqueId(old);
  edit('x', bp => { bp.slides.splice(S.cur + 1, 0, s); fixRefs(bp, old, s.id); });
  select(S.cur + 1, true);
};
$('delSlide').onclick = () => {
  const s = slide(); if (!confirm('למחוק את השקף "' + (s.actionTitle || s.id) + '"? (אפשר לבטל)')) return;
  edit('x', bp => { bp.slides.splice(S.cur, 1); fixRefs(bp, s.id, null);
    if (bp.navigation && bp.navigation.startSlideId === s.id) delete bp.navigation.startSlideId; });
  select(Math.min(S.cur, S.bp.slides.length - 1), true);
};

/* ---------------- design ---------------- */
function isHebrew() { return ((S.bp.meta && S.bp.meta.language) || '').split('-')[0] === 'he'; }
function design() { return S.bp.design = S.bp.design || {}; }
function themeById(id) { return S.opt.themes.find(t => t.id === id); }
function sysById(id) { return S.opt.systems.find(s => s.id === id); }
function themeFonts(t) { return (isHebrew() && t.fontsHe) || t.fonts || {}; }
function effective() {
  const d = design(), th = d.theme && themeById(d.theme);
  const sys = sysById(d.system || (th && th.base)) || sysById('clear') || S.opt.systems[0];
  const palette = Object.assign({}, S.opt.defaultPalette, th ? {} : sys.palette, th ? th.palette : {}, d.palette || {});
  const pair = id => { const p = S.opt.pairings.find(x => x.id === id); return p ? { display: p.display, body: p.body, mono: p.mono } : null; };
  let fonts;
  if (d.fontPairing && !d.fonts) fonts = pair(d.fontPairing);
  else fonts = Object.assign({}, th ? themeFonts(th) : (pair(d.fontPairing || sys.pairing) || {}), d.fonts || {});
  const bg = d.background ? (typeof d.background === 'string' ? d.background : d.background.light || '') : (th && th.background) || '';
  return { th, sys, palette, fonts: fonts || {}, background: bg };
}
const lum = h => { const c = [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(v => v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
  return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; };

function renderDesign() {
  const d = design(), eff = effective(), q = $('themeSearch').value.trim().toLowerCase();
  $('themeNow').textContent = eff.th ? eff.th.name : (d.system || '');
  const box = $('themes'); box.textContent = '';
  for (const t of S.opt.themes) {
    if (S.filter === 'user' && t.origin !== 'user') continue;
    if ((S.filter === 'light' || S.filter === 'dark') && t.scheme !== S.filter) continue;
    if (q && !(t.name + ' ' + t.id + ' ' + (t.tagline || '') + ' ' + (t.mood || []).join(' ')).toLowerCase().includes(q)) continue;
    const p = t.palette, f = themeFonts(t);
    box.append(el('button', { class: 'theme', 'aria-pressed': d.theme === t.id ? 'true' : 'false', title: (t.tagline || '') + (t.bestFor ? '\nמתאים ל: ' + [].concat(t.bestFor).join(', ') : ''),
      onclick: () => pickTheme(t.id) },
      el('div', { class: 'sw', style: 'background:#' + p.bg + ';color:#' + p.ink },
        el('div', { class: 'ttl', style: 'font-family:"' + (f.display || 'Heebo') + '";font-weight:' + ((t.tokens && t.tokens.titleWeight) || 700) }, isHebrew() ? 'כותרת' : 'Aa Title'),
        el('div', { class: 'bar' }, ...['accent', 'accent2', 'dark', 'mute'].map(k => el('i', { style: 'background:#' + p[k] })))),
      el('div', { class: 'meta' }, el('b', {}, t.name, t.origin === 'user' ? el('span', { class: 'tag' }, 'שלי') : null), el('span', {}, t.tagline || ''))));
  }
  if (!box.children.length) box.append(el('div', { class: 'muted small' }, S.filter === 'user' ? 'עוד אין ערכות משלך — שמרו אחת למטה.' : 'לא נמצאו ערכות.'));
  $('dSystem').value = eff.sys ? eff.sys.id : '';
  $('dPairing').value = d.fontPairing || '';
  $('dDisplay').value = (d.fonts && d.fonts.display) || ''; $('dBody').value = (d.fonts && d.fonts.body) || ''; $('dMono').value = (d.fonts && d.fonts.mono) || '';
  for (const k of ['display', 'body', 'mono']) {   // label the inherited choice
    const sel = $('d' + k[0].toUpperCase() + k.slice(1)); sel.options[0].textContent = '↳ ' + (eff.fonts[k] || '—');
  }
  $('specimen').querySelector('.sd').style.fontFamily = '"' + eff.fonts.display + '"';
  $('specimen').querySelector('.sb').style.fontFamily = '"' + eff.fonts.body + '"';
  $('specimen').style.background = '#' + eff.palette.bg; $('specimen').style.color = '#' + eff.palette.ink;
  $('dBackground').value = typeof d.background === 'string' ? d.background : '';
  $('dBackground').options[0].textContent = 'לפי הערכה · ' + (eff.background || 'ברירת מחדל');
  const sw = $('swatches'); sw.textContent = '';
  for (const k of S.opt.paletteKeys) {
    const v = eff.palette[k], set = d.palette && d.palette[k];
    const inp = el('input', { type: 'color', value: '#' + v.toLowerCase(), 'aria-label': PAL_HE[k] });
    inp.addEventListener('input', () => edit('p' + k, bp => { const dd = bp.design; dd.palette = dd.palette || {}; dd.palette[k] = inp.value.slice(1).toUpperCase(); }));
    inp.addEventListener('change', renderDesign);
    sw.append(el('label', { class: 'swatch' + (set ? ' set' : '') }, PAL_HE[k] || k, inp, el('code', {}, v)));
  }
  if (d.palette && Object.keys(d.palette).length) sw.append(el('button', { class: 'mini', style: 'grid-column:1/-1', onclick: () => edit('x', bp => { delete bp.design.palette; }, { design: true }) }, 'אפס צבעים לערכה'));
}
function pickTheme(id) {
  edit('x', bp => { const d = bp.design = bp.design || {}; d.theme = id;
    for (const k of ['palette', 'fonts', 'fontPairing', 'background', 'tokens', 'system']) delete d[k]; }, { design: true });
}
$('themeFilters').addEventListener('click', e => {
  const b = e.target.closest('.chip'); if (!b) return; S.filter = b.dataset.f;
  document.querySelectorAll('#themeFilters .chip').forEach(c => c.classList.toggle('on', c === b)); renderDesign();
});
$('themeSearch').addEventListener('input', renderDesign);
$('dSystem').addEventListener('change', e => edit('x', bp => { const d = bp.design = bp.design || {};
  for (const k of ['theme', 'palette', 'fonts', 'tokens']) delete d[k]; d.system = e.target.value; }, { design: true }));
$('dPairing').addEventListener('change', e => edit('x', bp => { const d = bp.design = bp.design || {};
  setOrDel(d, 'fontPairing', e.target.value); delete d.fonts; }, { design: true }));
for (const k of ['display', 'body', 'mono']) $('d' + k[0].toUpperCase() + k.slice(1)).addEventListener('change', e => edit('x', bp => {
  const d = bp.design = bp.design || {}; d.fonts = d.fonts || {}; setOrDel(d.fonts, k, e.target.value);
  if (!Object.keys(d.fonts).length) delete d.fonts; }, { design: true }));
$('dBackground').addEventListener('change', e => edit('x', bp => setOrDel(bp.design = bp.design || {}, 'background', e.target.value), { design: true }));

$('tName').addEventListener('input', () => {
  if ($('tId').dataset.touched) return;
  $('tId').value = $('tName').value.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
});
$('tId').addEventListener('input', () => { $('tId').dataset.touched = '1'; });
$('saveTheme').onclick = async () => {
  const eff = effective(), msg = $('themeMsg'), id = $('tId').value.trim(), name = $('tName').value.trim();
  if (!name || !/^[a-z0-9][a-z0-9-]*$/.test(id)) { msg.textContent = 'צריך שם, ומזהה באותיות לטיניות קטנות, ספרות ומקפים.'; msg.className = 'hint warn'; return; }
  const fam = n => S.opt.families.find(f => f.family === n);
  const fonts = { display: eff.fonts.display, body: eff.fonts.body, mono: eff.fonts.mono || 'JetBrains Mono' };
  const base = eff.th || {};
  const theme = { id, name, tagline: base.name ? 'מבוסס על ' + base.name : '', scheme: lum(eff.palette.bg) < 0.25 ? 'dark' : 'light',
    palette: eff.palette, fonts: isHebrew() ? (base.fonts || fonts) : fonts, background: eff.background || 'solid',
    tokens: Object.assign({}, base.tokens || {}, design().tokens || {}) };
  if (isHebrew() && fam(fonts.display) && fam(fonts.display).hebrew && fam(fonts.body) && fam(fonts.body).hebrew) theme.fontsHe = fonts;
  else if (base.fontsHe) theme.fontsHe = base.fontsHe;
  if (base.id) theme.derivedFrom = base.id;
  const r = await api('POST', S.base + '/themes', { theme, scope: $('tDeck').checked ? 'deck' : 'user' });
  if (r.status !== 200) { msg.textContent = (r.data.errors || [r.data.error]).join(' · '); msg.className = 'hint warn'; return; }
  msg.textContent = 'נשמר: ' + r.data.path + (r.data.warnings && r.data.warnings.length ? ' · ' + r.data.warnings.join(' · ') : ''); msg.className = 'hint';
  S.opt = (await api('GET', S.base + '/options')).data; pickTheme(id);
};

/* ---------------- tabs ---------------- */
document.querySelectorAll('.tabs button').forEach(b => b.addEventListener('click', () => {
  S.tab = b.dataset.tab;
  document.querySelectorAll('.tabs button').forEach(x => x.setAttribute('aria-selected', x === b ? 'true' : 'false'));
  $('panelSlide').hidden = S.tab !== 'slide'; $('panelDesign').hidden = S.tab !== 'design';
  $('layout').classList.toggle('design', S.tab === 'design');
  if (S.tab === 'design') renderDesign();
}));

function renderAll() { renderList(); renderInspector(); renderNotes(); if (S.tab === 'design') renderDesign(); syncUndo(); }

/* ---------------- Claude in the editor (ask / new theme) + export ---------------- */
const A = { es: null, running: false };
function lockEditing(on) {
  A.running = on;
  document.querySelectorAll('#panelSlide input, #panelSlide textarea, #panelSlide select, #panelSlide .mini, #panelDesign input, #panelDesign select, #panelDesign textarea, #panelDesign .theme, #panelDesign .btn')
    .forEach(x => { x.disabled = on; });
  for (const id of ['askStop', 'aiThemeStop']) $(id).disabled = false;
  $('layout').classList.toggle('claudeBusy', on);
  if (on) status('Claude עובד…'); else if (!S.saving && !S.timer) status('נשמר ✓', 'ok');
}
function logLine(box, cls, text) { box.hidden = false; const n = el('div', { class: cls, dir: 'auto' }, text); box.append(n); box.scrollTop = box.scrollHeight; return n; }
async function runClaude(action, body, ui, onFinish) {
  if (A.running) return;
  if (S.timer) { clearTimeout(S.timer); await save(); }
  const proj = await api('GET', S.base);
  if (proj.status !== 200) return;
  let since = proj.data.agent.lastSeq, reply = null;
  ui.log.textContent = ''; ui.log.hidden = false;
  lockEditing(true); ui.go.hidden = true; ui.stop.hidden = false;
  const finish = ok => {
    if (A.es) { A.es.close(); A.es = null; }
    lockEditing(false); ui.go.hidden = false; ui.stop.hidden = true;
  };
  A.es = new EventSource(S.base + '/events?since=' + since);
  A.es.onmessage = async e => {
    const ev = JSON.parse(e.data); if (ev.seq <= since) return; since = ev.seq;
    if (ev.type === 'delta') { if (!reply) reply = logLine(ui.log, 'reply', ''); reply.textContent += ev.text; }
    else if (ev.type === 'text') { if (!reply) reply = logLine(ui.log, 'reply', ''); reply.textContent = ev.text; reply = null; }
    else if (ev.type === 'tool') { reply = null; logLine(ui.log, 'tool', '⚙ ' + ev.label); }
    else if (ev.type === 'error') logLine(ui.log, 'err', ev.message);
    else if (ev.type === 'done') {
      if (ev.stopped) logLine(ui.log, 'tool', 'נעצר.');
      else if (!ev.ok && ev.error) logLine(ui.log, 'err', ev.error);
    }
    else if (ev.type === 'changed' || ev.type === 'theme') { finish(); await onFinish(ev); }
  };
  const r = await api('POST', S.base + '/' + action, body);
  if (r.status !== 202) { logLine(ui.log, 'err', r.data.error || 'שגיאה'); finish(); }
}
async function reloadFromDisk(note) {
  const d = await api('GET', S.base + '/deck');
  if (d.status !== 200) return;
  pushUndo(); S.bp = d.data.blueprint; S.version = d.data.version; S.lastKey = null;
  S.cur = Math.min(S.cur, S.bp.slides.length - 1); renderAll(); waitPreview();
  status(note, 'ok');
}
$('askGo').onclick = () => {
  const text = $('askText').value.trim(); if (!text) { $('askText').focus(); return; }
  const body = { text, slideId: $('askScope').value === 'slide' && slide() ? slide().id : null };
  runClaude('ask', body, { log: $('askLog'), go: $('askGo'), stop: $('askStop') }, async ev => {
    if (ev.changed) { $('askText').value = ''; await reloadFromDisk('Claude עדכן ✓ — אפשר לבטל עם ↶'); }
    else logLine($('askLog'), 'tool', 'לא בוצע שינוי בקובץ.');
  });
};
$('askText').addEventListener('keydown', e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) $('askGo').click(); });
$('askStop').onclick = () => api('POST', S.base + '/stop', {});
$('aiThemeGo').onclick = () => {
  const text = $('aiThemeText').value.trim(); if (!text) { $('aiThemeText').focus(); return; }
  runClaude('new-theme', { text }, { log: $('aiThemeLog'), go: $('aiThemeGo'), stop: $('aiThemeStop') }, async ev => {
    if (!ev.ids || !ev.ids.length) { logLine($('aiThemeLog'), 'err', 'לא נוצרה ערכה.'); return; }
    S.opt = (await api('GET', S.base + '/options')).data;
    logLine($('aiThemeLog'), 'tool ok', 'נוצרה ערכה: ' + ev.ids.join(', ') + ' — והוחלה על המצגת.');
    S.filter = 'all'; pickTheme(ev.ids[0]);
  });
};
$('aiThemeStop').onclick = () => api('POST', S.base + '/stop', {});

$('exportBtn').onclick = e => { e.stopPropagation(); const m = $('exportMenu'); m.hidden = !m.hidden; $('exportBtn').setAttribute('aria-expanded', String(!m.hidden)); };
document.addEventListener('click', () => { $('exportMenu').hidden = true; $('exportBtn').setAttribute('aria-expanded', 'false'); });
$('exportMenu').addEventListener('click', async e => {
  const b = e.target.closest('button[data-f]'); if (!b) return;
  const f = b.dataset.f, label = b.textContent;
  if (S.timer) { clearTimeout(S.timer); await save(); }
  $('exportBtn').disabled = true; status('מייצא ' + label + '…');
  const r = await api('POST', S.base + '/export', { format: f });
  $('exportBtn').disabled = false;
  if (r.status !== 200) { status('הייצוא נכשל', 'err'); banner(label + ': ' + (r.data.error || 'שגיאה')); return; }
  status('יוצא ✓ ' + r.data.name, 'ok'); banner('');
  const a = el('a', { href: r.data.url, download: r.data.name }); document.body.append(a); a.click(); a.remove();
});

window.Editor = { open: pid => boot(pid).catch(e => { status('שגיאה', 'err'); banner('לא הצלחתי להתחבר לשרת הסטודיו: ' + e.message); }),
  flush: () => S.timer ? (clearTimeout(S.timer), save()) : Promise.resolve() };
})();
