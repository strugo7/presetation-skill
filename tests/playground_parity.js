// Parity: the slide playground (shared/playground.js running the project files on alasql) must answer
// exactly like the real Express app (node app.js, on the alasql fake or on MySQL with TEST_DB=mysql).
// Usage: node tests/playground_parity.js examples/server-crud/code
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const root = path.resolve(process.argv[2]);
const P = require(path.join(__dirname, '..', 'shared', 'playground.js'));
const alasql = require(require.resolve('alasql', { paths: [root] }));

const scenario = [
  ['GET', '/api/products'], ['GET', '/api/products?category=school'], ['GET', '/api/products?category=a&category=b'],
  ['GET', '/api/products/2'], ['GET', '/api/products/999'], ['GET', '/api/products/abc'], ['GET', '/api/products/2.5'],
  ['GET', "/api/products?category=" + encodeURIComponent("x' OR '1'='1")],
  ['POST', '/api/products', '{"name":"Mouse","price":95,"category":"office"}'], ['GET', '/api/products/5'],
  ['PUT', '/api/products/5', '{"name":"Mouse","price":79.9,"category":"school"}'], ['GET', '/api/products/5'],
  ['PUT', '/api/products/999', '{"name":"X","price":1,"category":"c"}'], ['PUT', '/api/products/5', '{"name":"","price":1,"category":"c"}'],
  ['POST', '/api/products', '{"name":"A","price":"1","category":"c"}'], ['POST', '/api/products', '{"name": "x",}'],
  ['DELETE', '/api/products/5'], ['GET', '/api/products/5'], ['DELETE', '/api/products/5'], ['GET', '/api/products']
];

(async () => {
  const files = {};
  for (const f of ['app.js', 'routes/products.js', 'controllers/products.js', 'models/product.js', 'schema.sql', 'seed.sql'])
    files[f] = fs.readFileSync(path.join(root, f), 'utf8');
  const eng = P.createEngine({ files, entry: 'app.js', db: { module: 'util/database.js', schema: 'schema.sql', seed: 'seed.sql' }, alasql });

  if (process.env.TEST_DB === 'mysql') {
    const mysql = require(require.resolve('mysql2/promise', { paths: [root] }));
    const c = await mysql.createConnection({ host: 'localhost', user: 'root', password: process.env.DB_PASSWORD, multipleStatements: true });
    await c.query('DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;' + files['schema.sql'] + files['seed.sql']);
    await c.end();
  }
  const args = process.env.TEST_DB === 'mysql' ? ['app.js'] : ['--require', './test/fake-db.js', 'app.js'];
  const app = spawn(process.execPath, args, { cwd: root, stdio: ['ignore', 'pipe', 'pipe'], env: process.env });
  try {
    for (let i = 0; i < 50; i++) { try { await fetch('http://localhost:3000/api/products'); break; } catch (e) { await new Promise(r => setTimeout(r, 100)); } }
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
    console.log('parity ok:', n, 'requests', process.env.TEST_DB === 'mysql' ? '(MySQL)' : '(alasql fake)');
  } finally { app.kill(); }
})().catch(e => { console.error(e.message); process.exit(1); });
