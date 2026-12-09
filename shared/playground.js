/* API playground: runs the deck's real Express project in the browser (and in Node, for build-time checks).
 *
 * Engine (no DOM):  Playground.createEngine({ files, entry, db: { module, schema, seed }, alasql })
 *   files   {"app.js": "...source...", ...}   the project's own files, unchanged
 *   - `require('express')` gets a small Express 4 shim (app.use, Router, express.json, params, query, res.status/json/send/end)
 *   - the db module (e.g. util/database.js) is replaced by an in-memory SQL database (alasql) with mysql2's
 *     db.execute(sql, params) contract: [rows, fields] for SELECT, [{ affectedRows, insertId }] otherwise.
 *     DECIMAL columns come back as strings, as mysql2 returns them.
 *   - every request returns a trace: route -> controller -> model call -> SQL + params -> response.
 * UI (browser):  Playground.mount(element) reads its config from a <script type="application/json" class="pg-data">.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.Playground = factory();
})(this, function () {
  'use strict';

  function norm(p) {
    const out = [];
    p.split('/').forEach(s => { if (!s || s === '.') return; if (s === '..') out.pop(); else out.push(s); });
    return out.join('/');
  }
  function dirname(p) { const i = p.lastIndexOf('/'); return i < 0 ? '' : p.slice(0, i); }
  function clone(v) { return v === undefined ? undefined : JSON.parse(JSON.stringify(v)); }

  /* ---------- the database: alasql behind mysql2's contract ---------- */
  function decimalColumns(schema) {
    const cols = {};
    String(schema).replace(/(\w+)\s+DECIMAL\s*\(\s*\d+\s*,\s*(\d+)\s*\)/gi, (_, c, s) => { cols[c] = +s; return _; });
    return cols;
  }
  // Run a MySQL schema/seed script on alasql: skips CREATE DATABASE / USE (one in-memory database), maps
  // AUTO_INCREMENT, and turns "INSERT INTO t (cols) SELECT v1, v2 WHERE NOT EXISTS (q)" into a guarded VALUES insert.
  function runScript(db, sql) {
    String(sql || '').replace(/--[^\n]*/g, '').split(';').map(s => s.trim()).filter(Boolean).forEach(st => {
      if (/^(CREATE\s+DATABASE|USE)\b/i.test(st)) return;
      st = st.replace(/AUTO_INCREMENT/gi, 'AUTOINCREMENT').replace(/CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS/i, 'CREATE TABLE IF NOT EXISTS');
      const m = /^INSERT\s+INTO\s+(\w+)\s*\(([^)]*)\)\s*SELECT\s+([\s\S]+?)\s+WHERE\s+NOT\s+EXISTS\s*\(([\s\S]+)\)$/i.exec(st);
      if (m) { if (!db.exec(m[4]).length) db.exec('INSERT INTO ' + m[1] + ' (' + m[2] + ') VALUES (' + m[3] + ')'); return; }
      db.exec(st);
    });
  }
  function createDb(alasql, schema, seed, trace) {
    const db = new alasql.Database();
    runScript(db, schema);
    runScript(db, seed);
    const dec = decimalColumns(schema);
    const fmt = rows => rows.map(r => {
      const o = Object.assign({}, r);
      Object.keys(dec).forEach(c => { if (typeof o[c] === 'number') o[c] = o[c].toFixed(dec[c]); });
      return o;
    });
    return {
      raw: db, fmt,
      async execute(sql, params) {
        params = params || [];
        const t = { kind: 'sql', sql: String(sql).replace(/\s+/g, ' ').trim(), params: clone(params) };
        trace.push(t);
        let out;
        try { out = db.exec(sql, params); } catch (e) { t.error = e.message; throw e; }
        if (Array.isArray(out)) { const rows = fmt(out); t.result = rows.length + (rows.length === 1 ? ' row' : ' rows'); return [rows, []]; }
        const table = (String(sql).match(/^\s*insert\s+into\s+(\w+)/i) || [])[1];
        const header = { affectedRows: out };
        if (table) header.insertId = db.autoval(table, 'id');
        t.result = header;
        return [header, undefined];
      }
    };
  }

  /* ---------- a small Express 4 ---------- */
  function makeExpress(trace) {
    const METHODS = ['get', 'post', 'put', 'delete', 'patch'];
    function compile(path) {
      const keys = [];
      const src = String(path).replace(/\/+$/, '').replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/:(\w+)/g, (_, k) => { keys.push(k); return '([^/]+)'; });
      return { re: new RegExp('^' + src + '/?$'), keys };
    }
    function Router() {
      const r = { __router: true, routes: [] };
      METHODS.forEach(m => { r[m] = (path, ...hs) => { r.routes.push(Object.assign({ method: m.toUpperCase(), path, hs }, compile(path))); return r; }; });
      return r;
    }
    function express() {
      const app = {
        stack: [],
        use(p, ...hs) { if (typeof p !== 'string') { hs.unshift(p); p = '/'; } hs.forEach(h => app.stack.push({ prefix: p.replace(/\/+$/, ''), h })); return app; },
        listen(port, cb) { app.port = port; if (cb) cb(); return { close() { } }; },
        set() { return app; }
      };
      METHODS.forEach(m => { app[m] = (path, ...hs) => { const r = Router(); r[m](path, ...hs); app.stack.push({ prefix: '', h: r }); return app; }; });
      express.lastApp = app;
      return app;
    }
    express.Router = Router;
    express.json = function () {
      return function jsonParser(req, res, next) {
        req.body = req.body || {};
        const ct = String(req.headers['content-type'] || '').toLowerCase();
        if (!ct.includes('json') || req.rawBody == null || req.rawBody === '') return next();
        const s = String(req.rawBody).trim();
        let err = null;
        if (s[0] !== '{' && s[0] !== '[') err = 'strict mode: the body must be an object or an array';
        else { try { req.body = JSON.parse(s); } catch (e) { err = e.message; } }
        if (err) {
          trace.push({ kind: 'mw', name: 'express.json()', note: 'invalid JSON → 400 (the controller never runs)', error: err });
          res.status(400).send('SyntaxError: ' + err);
          return;
        }
        next();
      };
    };
    return express;
  }

  async function dispatch(app, req, res, trace) {
    for (const layer of app.stack) {
      if (res.sent) return;
      const pre = layer.prefix;
      if (pre && !(req.path === pre || req.path.indexOf(pre + '/') === 0)) continue;
      const h = layer.h;
      if (h && h.__router) {
        const sub = req.path.slice(pre.length) || '/';
        for (const rt of h.routes) {
          if (rt.method !== req.method) continue;
          const m = rt.re.exec(sub);
          if (!m) continue;
          req.params = {};
          rt.keys.forEach((k, i) => { req.params[k] = decodeURIComponent(m[i + 1]); });
          trace.push({ kind: 'route', method: rt.method, path: (pre + (rt.path === '/' ? '' : rt.path)) || '/', file: h.__file || '', params: clone(req.params) });
          for (const fn of rt.hs) {
            if (res.sent) break;
            trace.push({ kind: 'controller', name: fn.__name || fn.name || 'handler', file: fn.__file || '' });
            try { await fn(req, res, () => { }); }
            catch (e) { trace.push({ kind: 'error', text: String(e && e.message || e) }); if (!res.sent) res.status(500).send('Internal Server Error'); }
          }
          if (!res.sent) trace.push({ kind: 'warn', text: 'no response was sent: the client would wait until it times out' });
          return;
        }
      } else if (typeof h === 'function') {
        let go = false;
        await h(req, res, () => { go = true; });
        if (!go) return;
      }
    }
    if (!res.sent) { trace.push({ kind: 'nomatch', text: 'no route matched ' + req.method + ' ' + req.path }); res.status(404).send('Cannot ' + req.method + ' ' + req.path); }
  }

  function parseQuery(qs) {
    const q = {};
    if (!qs) return q;
    qs.split('&').forEach(pair => {
      if (!pair) return;
      const i = pair.indexOf('=');
      const k = decodeURIComponent((i < 0 ? pair : pair.slice(0, i)).replace(/\+/g, ' '));
      const v = i < 0 ? '' : decodeURIComponent(pair.slice(i + 1).replace(/\+/g, ' '));
      if (k in q) q[k] = [].concat(q[k], v); else q[k] = v;
    });
    return q;
  }

  /* ---------- the engine ---------- */
  function createEngine(o) {
    const trace = [];
    const files = Object.assign({}, o.files);
    const dbOpt = o.db || {};
    let db = null, cache = {}, express = null, app = null, bootLog = [];

    function tag(p, exp) {
      if (exp && exp.__router) { exp.__file = p; return; }
      if (typeof exp === 'function' && /^class\b/.test(Function.prototype.toString.call(exp))) {
        const cls = exp, nm = cls.name || 'Model';
        Object.getOwnPropertyNames(cls).forEach(k => {
          const f = cls[k];
          if (typeof f !== 'function' || k === 'prototype') return;
          cls[k] = function () { trace.push({ kind: 'model', name: nm + '.' + k, args: clone([].slice.call(arguments)), file: p }); return f.apply(this, arguments); };
        });
        Object.getOwnPropertyNames(cls.prototype).forEach(k => {
          const f = cls.prototype[k];
          if (typeof f !== 'function' || k === 'constructor') return;
          cls.prototype[k] = function () { trace.push({ kind: 'model', name: nm.charAt(0).toLowerCase() + nm.slice(1) + '.' + k, args: clone([].slice.call(arguments)), file: p, self: clone(Object.assign({}, this)) }); return f.apply(this, arguments); };
        });
        return;
      }
      if (exp && typeof exp === 'object') Object.keys(exp).forEach(k => { if (typeof exp[k] === 'function') { exp[k].__name = k; exp[k].__file = p; } });
    }
    const con = {
      log() { trace.push({ kind: 'log', text: [].map.call(arguments, a => typeof a === 'string' ? a : (a && a.message) || JSON.stringify(a)).join(' ') }); },
      error() { trace.push({ kind: 'log', level: 'error', text: [].map.call(arguments, a => typeof a === 'string' ? a : (a && a.message) || JSON.stringify(a)).join(' ') }); }
    };
    con.warn = con.error; con.info = con.log;

    function resolve(spec, from) {
      let p = norm(dirname(from) + '/' + spec);
      if (p + '.js' === dbOpt.module || p === dbOpt.module) return dbOpt.module;
      if (!(p in files) && (p + '.js') in files) p += '.js';
      else if (!(p in files) && (p + '/index.js') in files) p += '/index.js';
      return p;
    }
    function requireFrom(from) {
      return function (spec) {
        if (spec === 'express') return express;
        if (spec[0] !== '.') throw new Error("Cannot find module '" + spec + "' (the playground provides only express)");
        const p = resolve(spec, from);
        if (p === dbOpt.module) return db;
        if (cache[p]) return cache[p].exports;
        if (!(p in files)) throw new Error("Cannot find module '" + spec + "' from " + from);
        const module = { exports: {} };
        cache[p] = module;
        const fn = new Function('require', 'module', 'exports', '__filename', '__dirname', 'console', 'process', files[p] + '\n//# sourceURL=project/' + p);
        fn(requireFrom(p), module, module.exports, p, dirname(p), con, { env: {} });
        tag(p, module.exports);
        return module.exports;
      };
    }
    function boot(keepDb) {
      trace.length = 0; cache = {};
      if (!keepDb || !db) db = createDb(o.alasql, files[dbOpt.schema] || '', files[dbOpt.seed] || '', trace);
      express = makeExpress(trace);
      requireFrom('')('./' + o.entry);
      app = express.lastApp;
      if (!app) throw new Error(o.entry + ' did not create an express() app');
      bootLog = trace.splice(0);
    }
    async function request(method, url, body, headers) {
      trace.length = 0;
      method = String(method || 'GET').toUpperCase();
      const qi = String(url).indexOf('?');
      const path = qi < 0 ? String(url) : String(url).slice(0, qi);
      const h = Object.assign({}, headers || {});
      let raw = body;
      if (raw != null && typeof raw !== 'string') raw = JSON.stringify(raw);
      if (raw != null && raw !== '' && !h['content-type']) h['content-type'] = 'application/json';
      const req = { method, url: String(url), path, query: parseQuery(qi < 0 ? '' : String(url).slice(qi + 1)), params: {}, headers: h, rawBody: raw, body: undefined };
      const res = {
        statusCode: 200, sent: false, body: undefined, type: null,
        status(c) { this.statusCode = c; return this; },
        json(v) { this.body = clone(v === undefined ? null : v); this.type = 'json'; this.sent = true; return this; },
        send(v) { if (v !== null && typeof v === 'object') return this.json(v); this.body = v == null ? '' : String(v); this.type = 'text'; this.sent = true; return this; },
        sendStatus(c) { this.statusCode = c; return this.send(String(c)); },
        end() { this.sent = true; return this; },
        set() { return this; }, setHeader() { }, location() { return this; }
      };
      trace.push({ kind: 'request', method, url: String(url), body: raw == null || raw === '' ? undefined : raw });
      await dispatch(app, req, res, trace);
      const out = { status: res.statusCode, type: res.type, body: res.body, trace: trace.splice(0) };
      out.trace.push({ kind: 'response', status: out.status, type: out.type, body: out.body });
      return out;
    }
    function table(name) {
      try { return db.fmt(db.raw.exec('SELECT * FROM ' + name)); } catch (e) { return []; }
    }
    function setFiles(map) { Object.keys(map).forEach(k => { files[k] = map[k]; }); boot(true); }
    boot(false);
    return { request, table, reset: () => boot(false), setFiles, files: () => Object.assign({}, files), bootLog: () => bootLog.slice() };
  }

  /* ---------- UI ---------- */
  const STATUS = { 200: 'OK', 201: 'Created', 204: 'No Content', 400: 'Bad Request', 404: 'Not Found', 500: 'Internal Server Error' };
  function h(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function fmtArgs(a) { return (a || []).map(x => JSON.stringify(x)).join(', '); }

  function mount(el) {
    const cfg = JSON.parse(el.querySelector('.pg-data').textContent);
    const L = cfg.labels || {};
    const variants = cfg.variants || [];
    const base = Object.assign({}, cfg.files);
    let eng = null, err = null;
    try { eng = createEngine({ files: cfg.files, entry: cfg.entry, db: cfg.db, alasql: window.alasql }); } catch (e) { err = e; }
    el.textContent = '';
    if (err) { el.appendChild(h('div', 'pg-err', 'Playground failed to start: ' + err.message)); return; }

    const top = h('div', 'pg-top'), pres = h('div', 'pg-presets');
    (cfg.presets || []).forEach((p, i) => {
      const b = h('button', 'pg-chip'); b.type = 'button';
      b.appendChild(h('b', 'm-' + p.method.toLowerCase(), p.method)); b.appendChild(h('span', '', p.label || p.path));
      b.addEventListener('click', () => { setVariant(p.variant || null); load(p); send(); });
      b.dataset.i = i; pres.appendChild(b);
    });
    top.appendChild(pres);
    const tools = h('div', 'pg-tools');
    let variant = null;
    variants.forEach(v => {
      const t = h('button', 'pg-var'); t.type = 'button'; t.setAttribute('aria-pressed', 'false');
      t.appendChild(h('span', 'pg-sw')); t.appendChild(h('span', '', v.label || v.id));
      t.dataset.v = v.id;
      t.addEventListener('click', () => { setVariant(variant !== v.id ? v.id : null); const on = variant === v.id; note(on ? (v.note || '') : (cfg.hint || '')); });
      tools.appendChild(t);
    });
    function setVariant(id) {
      if ((id || null) === variant) return;
      const v = variants.find(x => x.id === id);
      const map = {};
      Object.keys(base).forEach(k => { map[k] = base[k]; });
      if (v) Object.keys(v.files).forEach(k => { map[k] = cfg.files[v.files[k]]; });
      eng.setFiles(map); variant = v ? v.id : null;
      tools.querySelectorAll('.pg-var').forEach(x => x.setAttribute('aria-pressed', String(x.dataset.v === variant)));
      el.classList.toggle('unsafe', !!(v && v.danger));
    }
    const rst = h('button', 'pg-reset', L.reset || 'Reset DB'); rst.type = 'button';
    rst.addEventListener('click', () => { eng.reset(); if (variant) { const v = variants.find(x => x.id === variant); const map = {}; Object.keys(v.files).forEach(k => { map[k] = cfg.files[v.files[k]]; }); eng.setFiles(map); } prev = null; drawTable(); trace.textContent = ''; resp.textContent = ''; });
    tools.appendChild(rst);
    top.appendChild(tools);
    el.appendChild(top);

    const form = h('form', 'pg-req'); form.setAttribute('autocomplete', 'off');
    const meth = h('select', 'pg-m'); ['GET', 'POST', 'PUT', 'DELETE'].forEach(m => { const o = h('option', '', m); o.value = m; meth.appendChild(o); });
    const url = h('input', 'pg-url'); url.type = 'text'; url.spellcheck = false; url.setAttribute('aria-label', 'URL');
    const go = h('button', 'pg-send', (L.send || 'Send') + ' ▶'); go.type = 'submit';
    const body = h('textarea', 'pg-body'); body.spellcheck = false; body.rows = 3; body.setAttribute('aria-label', 'JSON body'); body.placeholder = '{ "name": "...", "price": 0, "category": "..." }';
    const line = h('div', 'pg-line'); line.append(meth, url, go);
    form.append(line, body);
    el.appendChild(form);
    const msg = h('div', 'pg-note'); msg.setAttribute('dir', 'auto'); el.appendChild(msg);
    const cols = h('div', 'pg-cols');
    const left = h('div', 'pg-col'), right = h('div', 'pg-col');
    left.appendChild(h('div', 'pg-h', L.trace || 'What happened on the server'));
    const trace = h('ol', 'pg-trace'); trace.setAttribute('aria-live', 'polite'); left.appendChild(trace);
    right.appendChild(h('div', 'pg-h', L.response || 'Response'));
    const resp = h('div', 'pg-resp'); right.appendChild(resp);
    right.appendChild(h('div', 'pg-h', (L.table || 'Table') + ' · ' + (cfg.table || '')));
    const tbl = h('div', 'pg-table'); right.appendChild(tbl);
    cols.append(left, right); el.appendChild(cols);

    function note(t) { msg.textContent = t || ''; msg.classList.toggle('on', !!t); }
    function syncBody() { body.hidden = !(meth.value === 'POST' || meth.value === 'PUT'); }
    function load(p) { meth.value = p.method; url.value = p.path; body.value = p.body == null ? '' : (typeof p.body === 'string' ? p.body : JSON.stringify(p.body, null, 1).replace(/\n\s*/g, ' ')); syncBody(); note(p.note || cfg.hint || ''); }
    meth.addEventListener('change', syncBody);
    let prev = null;
    function drawTable() {
      const rows = eng.table(cfg.table);
      tbl.textContent = '';
      const cols_ = rows.length ? Object.keys(rows[0]) : (prev && prev.length ? Object.keys(prev[0]) : []);
      const t = h('table'), hr = h('tr');
      cols_.forEach(c => hr.appendChild(h('th', '', c))); t.appendChild(hr);
      const before = {}; (prev || []).forEach(r => { before[r.id] = JSON.stringify(r); });
      const now = {};
      rows.forEach(r => {
        now[r.id] = 1;
        const tr = h('tr', prev ? (!(r.id in before) ? 'new' : before[r.id] !== JSON.stringify(r) ? 'chg' : '') : '');
        cols_.forEach(c => tr.appendChild(h('td', '', r[c] == null ? 'NULL' : String(r[c])))); t.appendChild(tr);
      });
      (prev || []).forEach(r => { if (!(r.id in now)) { const tr = h('tr', 'gone'); cols_.forEach(c => tr.appendChild(h('td', '', String(r[c])))); t.appendChild(tr); } });
      tbl.appendChild(t);
      prev = rows;
    }
    function step(kind, label, main, sub) {
      const li = h('li', 'k-' + kind); li.appendChild(h('span', 'pg-k', label));
      const m = h('code', 'pg-v', main); li.appendChild(m);
      if (sub) li.appendChild(h('span', 'pg-s', sub));
      return li;
    }
    async function send() {
      const m = meth.value; let u = url.value.trim() || '/';
      if (!/^\//.test(u)) u = '/' + u.replace(/^https?:\/\/[^/]+/, '');
      const b = (m === 'POST' || m === 'PUT') ? body.value.trim() : null;
      go.disabled = true;
      let out;
      try { out = await eng.request(m, u, b); } finally { go.disabled = false; }
      trace.textContent = '';
      let i = 0;
      out.trace.forEach(t => {
        let li = null;
        if (t.kind === 'request') li = step('req', 'HTTP', t.method + ' ' + t.url, t.body || '');
        else if (t.kind === 'mw') li = step('err', t.name, t.note, t.error);
        else if (t.kind === 'route') li = step('route', 'Router', t.method + ' ' + t.path, (t.file ? t.file + ' · ' : '') + 'req.params = ' + JSON.stringify(t.params));
        else if (t.kind === 'controller') li = step('ctl', 'Controller', t.name + '(req, res)', t.file);
        else if (t.kind === 'model') li = step('model', 'Model', t.name + '(' + fmtArgs(t.args) + ')', t.file);
        else if (t.kind === 'sql') li = step('sql', 'MySQL', t.sql, 'params ' + JSON.stringify(t.params) + '  →  ' + (t.error ? 'ERROR ' + t.error : typeof t.result === 'string' ? t.result : JSON.stringify(t.result)));
        else if (t.kind === 'log') li = step(t.level === 'error' ? 'err' : 'log', t.level === 'error' ? 'console.error' : 'console.log', t.text);
        else if (t.kind === 'error' || t.kind === 'warn' || t.kind === 'nomatch') li = step('err', '!', t.text);
        else if (t.kind === 'response') li = step(t.status >= 400 ? 'bad' : 'ok', 'Response', t.status + ' ' + (STATUS[t.status] || ''));
        if (li) { li.style.animationDelay = (i++ * 0.11) + 's'; trace.appendChild(li); }
      });
      resp.textContent = '';
      const st = h('div', 'pg-st ' + (out.status >= 400 ? 'bad' : 'ok'), out.status + ' ' + (STATUS[out.status] || ''));
      resp.appendChild(st);
      const pre = h('pre', 'pg-json', out.type === 'json' ? JSON.stringify(out.body, null, 2) : (out.body == null || out.body === '' ? (L.empty || '(no body)') : String(out.body)));
      resp.appendChild(pre);
      drawTable();
    }
    form.addEventListener('submit', e => { e.preventDefault(); send(); });
    drawTable();
    if (cfg.presets && cfg.presets[0]) load(cfg.presets[0]); else syncBody();
  }

  return { createEngine, mount, parseQuery };
});
