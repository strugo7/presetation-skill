#!/usr/bin/env node
/* Run a playground config at build time (same engine as the slide): node playground_cli.js < config.json
 * stdin  {"root": "/abs/project", "files": {...}, "entry", "db", "requests": [{method, path, body, variant?}], "variants": [...]}
 * stdout [{status, type, body, trace}]   — used for the static (PPTX / PDF) version and by the tests. */
const path = require('path');
const P = require('./playground.js');

function loadAlasql(root) {
  try { return require(require.resolve('alasql', { paths: [root] })); } catch (e) { /* fall back to the vendored build */ }
  const log = console.log; console.log = () => { };
  try { return require(path.join(__dirname, 'vendor', 'alasql.min.js')); } finally { console.log = log; }
}

let input = '';
process.stdin.on('data', d => { input += d; });
process.stdin.on('end', async () => {
  const cfg = JSON.parse(input);
  const eng = P.createEngine({ files: cfg.files, entry: cfg.entry, db: cfg.db, alasql: loadAlasql(cfg.root || process.cwd()) });
  const out = [];
  let cur = null;
  for (const r of cfg.requests || []) {
    if ((r.variant || null) !== cur) {
      const v = (cfg.variants || []).find(x => x.id === r.variant);
      const map = {};
      for (const k of Object.keys(cfg.files)) map[k] = cfg.files[k];
      if (v) for (const k of Object.keys(v.files)) map[k] = cfg.files[v.files[k]];
      eng.setFiles(map); cur = r.variant || null;
    }
    out.push(await eng.request(r.method, r.path, r.body == null ? null : r.body));
  }
  process.stdout.write(JSON.stringify(out));
});
