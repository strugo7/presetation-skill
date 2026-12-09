// Parity: the slide playground (shared/playground.js running the project files on alasql) must answer
// exactly like the real Express app (node app.js, on the alasql fake or on MySQL with TEST_DB=mysql).
// Usage: node tests/playground_parity.js <project dir> [tests/parity/<scenario>.json]   (default: products.json)
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const root = path.resolve(process.argv[2]);
const spec = JSON.parse(fs.readFileSync(process.argv[3] || path.join(__dirname, 'parity', 'products.json'), 'utf8'));
const FAKE = path.join(__dirname, '..', 'examples', 'server-crud', 'code', 'test', 'fake-db.js');   // the in-memory db used by the tests
const P = require(path.join(__dirname, '..', 'shared', 'playground.js'));
const alasql = require(require.resolve('alasql', { paths: [root, path.dirname(FAKE)] }));

const scenario = spec.scenario;

(async () => {
  const files = {};
  for (const f of spec.files) files[f] = fs.readFileSync(path.join(root, f), 'utf8');
  const eng = P.createEngine({ files, entry: 'app.js', db: { module: 'util/database.js', schema: 'schema.sql', seed: files['seed.sql'] !== undefined ? 'seed.sql' : '' }, alasql });

  if (process.env.TEST_DB === 'mysql') {
    const mysql = require(require.resolve('mysql2/promise', { paths: [root, path.dirname(FAKE)] }));
    const c = await mysql.createConnection({ host: 'localhost', user: 'root', password: process.env.DB_PASSWORD, multipleStatements: true });
    await c.query(`DROP DATABASE IF EXISTS ${spec.db}; CREATE DATABASE ${spec.db}; USE ${spec.db};` + files['schema.sql'] + (files['seed.sql'] || ''));
    await c.end();
  }
  const args = process.env.TEST_DB === 'mysql' ? ['app.js'] : ['--require', FAKE, 'app.js'];
  const env = Object.assign({}, process.env, { FAKE_DB_ROOT: root, DB_HOST: 'localhost', DB_USER: process.env.DB_USER || 'root', DB_NAME: spec.db,
                                               NODE_PATH: path.join(path.dirname(FAKE), '..', 'node_modules') });
  const app = spawn(process.execPath, args, { cwd: root, stdio: ['ignore', 'pipe', 'pipe'], env });
  try {
    for (let i = 0; i < 50; i++) { try { await fetch('http://localhost:3000' + spec.base); break; } catch (e) { await new Promise(r => setTimeout(r, 100)); } }
    let n = 0;
    for (const [m, u, b] of scenario) {
      const r = await fetch('http://localhost:3000' + u, { method: m, headers: b ? { 'content-type': 'application/json' } : {}, body: b });
      const txt = await r.text();
      let real; try { real = JSON.parse(txt); } catch (e) { real = txt === '' ? undefined : 'text'; }
      const sim = await eng.request(m, u, b);
      const simBody = sim.type === 'json' ? sim.body : (sim.body == null || sim.body === '' ? undefined : 'text');
      assert.strictEqual(sim.status, r.status, `${m} ${u}: status ${sim.status} (playground) vs ${r.status} (express)`);
      assert.deepStrictEqual(simBody, real, `${m} ${u}: body differs`);
      n++;
    }
    console.log('parity ok:', spec.table, n, 'requests', process.env.TEST_DB === 'mysql' ? '(MySQL)' : '(alasql fake)');
  } finally { app.kill(); }
})().catch(e => { console.error(e.message); process.exit(1); });
