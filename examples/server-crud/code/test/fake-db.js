// Test/demo stand-in for util/database.js: the same db.execute(sql, params) contract as mysql2's
// promise pool, backed by alasql (in-memory SQL). Loaded with `node --require ./test/fake-db.js app.js`.
// The browser playground in the slides uses the same adapter (shared/playground.js).
const path = require('path');
const fs = require('fs');
const alasql = require('alasql');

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

function createDb(schemaSql, seedSql) {
  const db = new alasql.Database();
  runScript(db, schemaSql);
  runScript(db, seedSql);
  // mysql2 returns DECIMAL columns as strings ("12.50"); do the same so the fake can't hide a type bug
  const decimals = {};
  schemaSql.replace(/(\w+)\s+DECIMAL\s*\(\s*\d+\s*,\s*(\d+)\s*\)/gi, (m, col, scale) => { decimals[col] = +scale; return m; });
  const fmt = rows => rows.map(r => {
    const o = { ...r };
    for (const c in decimals) if (typeof o[c] === 'number') o[c] = o[c].toFixed(decimals[c]);
    return o;
  });
  return {
    async execute(sql, params = []) {
      const out = db.exec(sql, params);
      if (Array.isArray(out)) return [fmt(out), []];
      const table = (sql.match(/^\s*insert\s+into\s+(\w+)/i) || [])[1];
      const header = { affectedRows: out };
      if (table) header.insertId = db.autoval(table, 'id');
      return [header, undefined];
    },
    raw: db
  };
}

module.exports = { createDb };

if (require.main !== module && !process.env.NO_FAKE_DB) {
  const root = process.env.FAKE_DB_ROOT ? path.resolve(process.env.FAKE_DB_ROOT) : path.join(__dirname, '..');
  const target = require.resolve(path.join(root, 'util', 'database.js'));
  const db = createDb(fs.readFileSync(path.join(root, 'schema.sql'), 'utf8'),
                      fs.existsSync(path.join(root, 'seed.sql')) ? fs.readFileSync(path.join(root, 'seed.sql'), 'utf8') : '');
  require.cache[target] = { id: target, filename: target, loaded: true, exports: db };
}
