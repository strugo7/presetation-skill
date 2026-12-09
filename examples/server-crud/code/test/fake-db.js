// Test/demo stand-in for util/database.js: the same db.execute(sql, params) contract as mysql2's
// promise pool, backed by alasql (in-memory SQL). Loaded with `node --require ./test/fake-db.js app.js`.
// The browser playground in the slides uses the same adapter (shared/playground.js).
const path = require('path');
const fs = require('fs');
const alasql = require('alasql');

function createDb(schemaSql, seedSql) {
  const db = new alasql.Database();
  db.exec(schemaSql.replace(/AUTO_INCREMENT/gi, 'AUTOINCREMENT'));
  if (seedSql) seedSql.split(';').map(s => s.trim()).filter(Boolean).forEach(s => db.exec(s));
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
  const root = path.join(__dirname, '..');
  const target = require.resolve(path.join(root, 'util', 'database.js'));
  const db = createDb(fs.readFileSync(path.join(root, 'schema.sql'), 'utf8'),
                      fs.readFileSync(path.join(root, 'seed.sql'), 'utf8'));
  require.cache[target] = { id: target, filename: target, loaded: true, exports: db };
}
