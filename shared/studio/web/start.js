/* Presentation Studio — router, home and start screen (topic, uploads, planning chat, build).
   Everything Claude does here runs the plugin's skills through the server (agent.py). */
(() => {
'use strict';
const $ = id => document.getElementById(id);
const el = (tag, attrs, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === 'class') n.className = v; else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) n.setAttribute(k, v);
  }
  for (const k of kids) if (k != null) n.append(k.nodeType ? k : document.createTextNode(k));
  return n;
};
async function api(method, path, body) {
  const r = await fetch(path, { method, headers: body !== undefined ? { 'Content-Type': 'application/json', 'X-Studio': '1' } : { 'X-Studio': '1' },
    body: body !== undefined ? JSON.stringify(body) : undefined });
  let data = {}; try { data = await r.json(); } catch (e) { }
  return { status: r.status, data };
}

const CHOICES = {
  audience: [['students', 'סטודנטים'], ['management', 'הנהלה'], ['clients', 'לקוחות'], ['team', 'צוות'], ['conference', 'כנס'], ['general', 'קהל רחב']],
  duration: [['5', '5 דק׳'], ['10', '10 דק׳'], ['20', '20 דק׳'], ['45', '45 דק׳'], ['90', '90 דק׳']],
  formats: [['html', 'HTML'], ['pptx', 'PowerPoint'], ['pdf', 'PDF']],
  language: [['he', 'עברית'], ['en', 'English']],
};
const STAGES = [['sources', 'מקורות'], ['brief', 'תקציר'], ['structure', 'מבנה'], ['design', 'עיצוב וטקסט'], ['motion', 'תנועה'], ['build', 'קבצים']];

const P = { id: null, meta: {}, status: null, agent: null, es: null, lastSeq: 0, bubble: null, running: false, kind: null,
  active: null, saveT: null };

/* ---------------- router ---------------- */
function show(view) { for (const v of ['viewHome', 'viewStart', 'viewEditor']) $(v).hidden = v !== view; }
async function route() {
  const h = location.hash || '#/';
  let m;
  if ((m = h.match(/^#\/p\/([\w-]+)\/edit$/))) { closeStream(); show('viewEditor'); window.Editor.open(m[1]); return; }
  await window.Editor.flush();
  if ((m = h.match(/^#\/p\/([\w-]+)$/))) { show('viewStart'); openStart(m[1]); return; }
  if (h === '#/new') { show('viewStart'); openStart(null); return; }
  closeStream(); show('viewHome'); openHome();
}
addEventListener('hashchange', route);

/* ---------------- agent availability ---------------- */
async function agentStatus() {
  if (!P.agent) P.agent = (await api('GET', '/api/agent')).data;
  const a = P.agent;
  for (const b of [$('agentBadge'), $('agentBadge2')]) {
    b.textContent = a.available ? 'Claude Code · מחובר' : 'Claude Code לא נמצא';
    b.className = 'agentBadge ' + (a.available ? 'on' : 'off');
    b.title = a.version || '';
  }
  $('noAgent').hidden = a.available;
  $('noAgent').textContent = a.hint || '';
  for (const id of ['startPlan', 'send', 'build']) $(id).disabled = !a.available || P.running;
  return a;
}

/* ---------------- home ---------------- */
async function openHome() {
  agentStatus();
  const r = await api('GET', '/api/projects');
  $('wsPath').textContent = 'תיקיית העבודה: ' + (r.data.workspace || '');
  const box = $('projectCards');
  box.querySelectorAll('.card:not(.new)').forEach(n => n.remove());
  for (const p of r.data.projects || []) {
    const steps = [p.sources ? (p.sources === 1 ? 'קובץ אחד' : p.sources + ' קבצים') : null, p.hasBrief ? 'תקציר ✓' : null, p.hasBlueprint ? 'מצגת ✓' : null].filter(Boolean);
    const go = '#/p/' + p.id + (p.hasBlueprint ? '/edit' : '');
    box.append(el('div', { class: 'card', role: 'link', tabindex: '0', onclick: e => { if (!e.target.closest('a')) location.hash = go; },
      onkeydown: e => { if (e.key === 'Enter') location.hash = go; } },
      el('b', { dir: 'auto' }, p.title || p.id),
      el('span', { class: 'muted', dir: 'auto' }, (p.topic || '').slice(0, 90)),
      el('span', { class: 'steps' }, steps.join(' · ') || 'טיוטה'),
      el('span', { class: 'muted small' }, p.external ? 'נפתח מקובץ' : (p.updatedAt || '').replace('T', ' ').slice(0, 16)),
      el('span', { class: 'links' },
        el('a', { href: '#/p/' + p.id }, 'תכנון'),
        p.hasBlueprint ? el('a', { href: '#/p/' + p.id + '/edit' }, 'עורך') : null)));
  }
}

/* ---------------- start screen ---------------- */
function buildChips() {
  for (const box of document.querySelectorAll('.chips[data-field]')) {
    const f = box.dataset.field; box.textContent = '';
    for (const [v, label] of CHOICES[f]) box.append(el('button', { type: 'button', class: 'chip', 'data-v': v, onclick: () => pickChip(f, v) }, label));
  }
}
function chipValue(f) {
  const v = P.meta[f];
  if (f === 'formats') return v || ['html'];
  if (f === 'language') return v || 'he';
  return v;
}
function syncChips() {
  for (const box of document.querySelectorAll('.chips[data-field]')) {
    const f = box.dataset.field, v = chipValue(f);
    box.querySelectorAll('.chip').forEach(c => c.classList.toggle('on', Array.isArray(v) ? v.includes(c.dataset.v) : String(v) === c.dataset.v));
  }
}
function pickChip(f, v) {
  if (f === 'formats') {
    const cur = new Set(chipValue('formats')); cur.has(v) ? cur.delete(v) : cur.add(v);
    if (!cur.size) cur.add('html');
    P.meta.formats = CHOICES.formats.map(x => x[0]).filter(x => cur.has(x));
  } else P.meta[f] = P.meta[f] === v ? null : v;
  syncChips(); saveMeta();
}
function formMeta() {
  return { title: $('sTitle').value.trim(), topic: $('sTopic').value.trim(), audience: P.meta.audience || null,
    duration: P.meta.duration || null, formats: chipValue('formats'), language: chipValue('language') };
}
function saveMeta() {
  if (!P.id) return;
  clearTimeout(P.saveT);
  P.saveT = setTimeout(() => api('PATCH', '/api/projects/' + P.id, formMeta()), 500);
}
$('sTitle').addEventListener('input', () => { $('startTitle').textContent = $('sTitle').value || 'מצגת חדשה'; saveMeta(); });
$('sTopic').addEventListener('input', saveMeta);

async function ensureProject() {
  if (P.id) return P.id;
  const r = await api('POST', '/api/projects', formMeta());
  if (r.status !== 201) throw new Error(r.data.error || 'לא הצלחתי ליצור פרויקט');
  P.id = r.data.id; history.replaceState(null, '', '#/p/' + P.id);
  openStream(0);
  return P.id;
}

async function openStart(pid) {
  closeStream();
  Object.assign(P, { id: pid, meta: {}, status: null, lastSeq: 0, bubble: null, running: false, kind: null, active: null });
  buildChips(); $('chat').querySelectorAll('.msg,.tool,.err').forEach(n => n.remove());
  $('chatEmpty').hidden = false; $('briefCard').hidden = true; $('toEditor').hidden = true;
  $('sTitle').value = ''; $('sTopic').value = ''; $('startTitle').textContent = 'מצגת חדשה';
  agentStatus();
  if (!pid) { syncChips(); renderFiles([]); renderPipeline(); return; }
  const r = await api('GET', '/api/projects/' + pid);
  if (r.status !== 200) { location.hash = '#/'; return; }
  const d = r.data;
  P.meta = d; P.status = d.status;
  $('sTitle').value = d.title || ''; $('sTopic').value = d.topic || ''; $('startTitle').textContent = d.title || pid;
  syncChips(); renderFiles(d.status.sources); renderBrief(); renderPipeline();
  $('toEditor').hidden = !d.status.hasBlueprint; $('toEditor').href = '#/p/' + pid + '/edit';
  const st = d.agent;   // replay: the saved transcript, then live events from the current turn (if any)
  const cut = st.running ? st.runStart : Infinity;
  for (const m of (await api('GET', '/api/projects/' + pid + '/chat')).data.messages || [])
    if (!(m.seq >= cut)) addMsg(m.role, m.text);
  setRunning(st.running, st.kind);
  openStream(st.running ? st.runStart - 1 : st.lastSeq);
  agentStatus();
}

/* ---------------- uploads ---------------- */
function fmtSize(n) { return n > 1048576 ? (n / 1048576).toFixed(1) + 'MB' : Math.max(1, Math.round(n / 1024)) + 'KB'; }
function renderFiles(list) {
  const ul = $('files'); ul.textContent = '';
  for (const f of list) ul.append(el('li', {}, el('span', { class: 'fname', dir: 'auto' }, f.name), el('span', { class: 'muted small' }, fmtSize(f.size)),
    el('button', { type: 'button', title: 'הסר', onclick: async () => {
      const r = await api('DELETE', '/api/projects/' + P.id + '/sources/' + encodeURIComponent(f.name));
      if (r.status === 200) { renderFiles(r.data.sources); refreshStatus(); }
    } }, '×')));
}
function upload(file) {
  return new Promise(async (resolve) => {
    await ensureProject();
    const li = el('li', { class: 'uploading' }, el('span', { class: 'fname', dir: 'auto' }, file.name), el('progress', { max: 100, value: 0 }));
    $('files').append(li);
    const x = new XMLHttpRequest();
    x.open('POST', '/api/projects/' + P.id + '/sources');
    x.setRequestHeader('X-Studio', '1'); x.setRequestHeader('X-Filename', encodeURIComponent(file.name));
    x.upload.onprogress = e => { if (e.lengthComputable) li.querySelector('progress').value = 100 * e.loaded / e.total; };
    x.onload = () => {
      let d = {}; try { d = JSON.parse(x.responseText); } catch (e) { }
      if (x.status === 201) renderFiles(d.sources);
      else { li.classList.add('bad'); li.querySelector('progress').replaceWith(el('span', { class: 'small' }, d.error || 'נכשל')); }
      resolve();
    };
    x.onerror = () => { li.classList.add('bad'); resolve(); };
    x.send(file);
  });
}
async function uploadAll(files) { for (const f of files) await upload(f); refreshStatus(); }
$('drop').addEventListener('click', () => $('fileInput').click());
$('drop').addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); $('fileInput').click(); } });
$('fileInput').addEventListener('change', e => { uploadAll([...e.target.files]); e.target.value = ''; });
for (const ev of ['dragenter', 'dragover']) $('drop').addEventListener(ev, e => { e.preventDefault(); $('drop').classList.add('over'); });
for (const ev of ['dragleave', 'drop']) $('drop').addEventListener(ev, e => { e.preventDefault(); $('drop').classList.remove('over'); });
$('drop').addEventListener('drop', e => uploadAll([...e.dataTransfer.files]));

/* ---------------- status, brief, pipeline ---------------- */
async function refreshStatus() {
  if (!P.id) return;
  const r = await api('GET', '/api/projects/' + P.id);
  if (r.status !== 200) return;
  P.status = r.data.status; renderBrief(); renderPipeline();
  $('toEditor').hidden = !P.status.hasBlueprint; $('toEditor').href = '#/p/' + P.id + '/edit';
}
function txt(v) { return Array.isArray(v) ? v.map(txt).join(' · ') : (v && typeof v === 'object') ? Object.values(v).map(txt).filter(Boolean).join(' · ') : (v == null ? '' : String(v)); }
function renderBrief() {
  const b = P.status && P.status.brief, card = $('briefCard');
  card.hidden = !b; if (!b) return;
  card.textContent = '';
  const pick = (...keys) => { for (const k of keys) { const v = k.split('.').reduce((o, x) => o && o[x], b); if (v) return txt(v); } return ''; };
  const rows = [['המסר', pick('oneSentence', 'message', 'coreMessage', 'thesis')], ['הקהל', pick('audience.profile', 'audience.who', 'audience')],
    ['הבקשה', pick('ask', 'callToAction')], ['לדעת', pick('objectives.know', 'know')], ['להרגיש', pick('objectives.feel', 'feel')],
    ['לעשות', pick('objectives.do', 'do')]].filter(r => r[1]);
  card.append(el('div', { class: 'bh' }, el('b', {}, 'התקציר מוכן'), el('span', { class: 'muted small' }, 'brief.json')));
  for (const [k, v] of rows) card.append(el('div', { class: 'br' }, el('span', { class: 'k' }, k), el('span', { dir: 'auto' }, v.slice(0, 300))));
}
function renderPipeline() {
  const s = P.status || { sources: [], hasBrief: false, hasBlueprint: false, build: [] };
  const done = { sources: s.sources.length > 0, brief: s.hasBrief, structure: s.hasBlueprint, design: s.hasBlueprint,
    motion: s.hasBlueprint, build: (s.build || []).length > 0 };
  const ol = $('pipeline'); ol.textContent = '';
  STAGES.forEach(([id, label], i) => ol.append(el('li', { class: (done[id] ? 'done ' : '') + (P.running && P.active === id ? 'active' : '') },
    el('span', { class: 'dot' }, done[id] ? '✓' : String(i + 1)), label)));
}

/* ---------------- chat + events ---------------- */
function setRich(node, text) {   // **bold** only; everything else stays plain text
  node.textContent = '';
  String(text || '').split(/\*\*(.+?)\*\*/g).forEach((part, i) => node.append(i % 2 ? el('b', {}, part) : part));
}
function addMsg(role, text) {
  $('chatEmpty').hidden = true;
  const m = el('div', { class: 'msg ' + (role === 'user' ? 'user' : 'claude'), dir: 'auto' });
  if (role === 'user') m.textContent = text || ''; else setRich(m, text);
  $('chat').append(m); m.scrollIntoView({ block: 'end' });
  return m;
}
function addLine(cls, text) {
  $('chatEmpty').hidden = true;
  const n = el('div', { class: cls, dir: 'auto' }, text); $('chat').append(n); n.scrollIntoView({ block: 'end' });
}
function setRunning(on, kind) {
  P.running = on; P.kind = kind;
  $('stop').hidden = !on; $('send').hidden = on;
  $('chat').classList.toggle('busy', on);
  if (!on) { P.bubble = null; P.active = null; }
  agentStatus(); renderPipeline();
}
function closeStream() { if (P.es) { P.es.close(); P.es = null; } }
function openStream(since) {
  closeStream(); if (!P.id) return;
  P.lastSeq = since;
  const es = new EventSource('/api/projects/' + P.id + '/events?since=' + since);
  es.onmessage = e => { const ev = JSON.parse(e.data); if (ev.seq <= P.lastSeq) return; P.lastSeq = ev.seq; onEvent(ev); };
  P.es = es;
}
function onEvent(ev) {
  switch (ev.type) {
    case 'start': setRunning(true, ev.kind); if (ev.kind === 'build') addLine('tool', 'מתחיל לבנות את המצגת…'); break;
    case 'user': addMsg('user', ev.text); break;
    case 'delta':
      if (!P.bubble) P.bubble = addMsg('claude', '');
      P.bubble.textContent += ev.text; P.bubble.scrollIntoView({ block: 'end' }); break;
    case 'text':
      if (!P.bubble) P.bubble = addMsg('claude', '');
      setRich(P.bubble, ev.text); P.bubble = null; break;
    case 'tool':
      P.bubble = null;
      addLine('tool', '⚙ ' + ev.label);
      if (ev.stage) { P.active = ev.stage; renderPipeline(); }
      if (ev.stageDone || ev.stage === 'sources') refreshStatus();
      break;
    case 'error': addLine('err', 'שגיאה: ' + ev.message); break;
    case 'done':
      if (ev.stopped) addLine('tool', 'נעצר.');
      else if (!ev.ok && ev.error) addLine('err', ev.error);
      setRunning(false); refreshStatus(); break;
    case 'ready':
      $('toEditor').hidden = false; $('toEditor').href = ev.editUrl;
      addLine('tool ok', 'המצגת מוכנה — פותח בעורך…');
      setTimeout(() => { if (location.hash === '#/p/' + P.id) location.hash = ev.editUrl; }, 1200);
      break;
  }
}
async function send(text) {
  try { await ensureProject(); } catch (e) { addLine('err', e.message); return; }
  clearTimeout(P.saveT); await api('PATCH', '/api/projects/' + P.id, formMeta());
  const r = await api('POST', '/api/projects/' + P.id + '/chat', { text });
  if (r.status !== 202) addLine('err', r.data.error || 'שגיאה');
}
$('startPlan').onclick = () => {
  const t = $('sTopic').value.trim();
  if (!t && !$('files').children.length) { $('sTopic').focus(); $('sTopic').placeholder = 'כתבו לפחות כמה מילים על הנושא, או העלו קבצים'; return; }
  send(t || 'התחל מהקבצים שהעליתי');
};
$('composer').addEventListener('submit', e => {
  e.preventDefault(); const t = $('chatInput').value.trim(); if (!t || P.running) return;
  $('chatInput').value = ''; send(t);
});
$('chatInput').addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $('composer').requestSubmit(); } });
$('stop').onclick = () => P.id && api('POST', '/api/projects/' + P.id + '/stop', {});
$('build').onclick = async () => {
  try { await ensureProject(); } catch (e) { addLine('err', e.message); return; }
  clearTimeout(P.saveT); await api('PATCH', '/api/projects/' + P.id, formMeta());
  const r = await api('POST', '/api/projects/' + P.id + '/build', { formats: chipValue('formats') });
  if (r.status !== 202) addLine('err', r.data.error || 'שגיאה');
};

route();
})();
