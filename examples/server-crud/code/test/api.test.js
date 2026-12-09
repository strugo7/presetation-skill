// Runs the real app.js and drives the whole product lifecycle over HTTP (what the slides ask students
// to do in Postman). Backend: TEST_DB=mysql (a real MySQL/MariaDB "shop", DB_PASSWORD set) or the
// in-memory stand-in (default).
const { test, before, after } = require('node:test');
const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const BASE = 'http://localhost:3000/api/products';
const REAL = process.env.TEST_DB === 'mysql';
let server;

async function resetMysql() {
  const mysql = require('mysql2/promise');
  const c = await mysql.createConnection({ host: 'localhost', user: 'root', password: process.env.DB_PASSWORD,
                                           database: 'shop', multipleStatements: true });
  await c.query('DROP TABLE IF EXISTS products');
  await c.query(fs.readFileSync(path.join(ROOT, 'schema.sql'), 'utf8'));
  await c.query(fs.readFileSync(path.join(ROOT, 'seed.sql'), 'utf8'));
  await c.end();
}

async function waitUp() {
  for (let i = 0; i < 50; i++) {
    try { await fetch(BASE); return; } catch { await new Promise(r => setTimeout(r, 100)); }
  }
  throw new Error('server did not start');
}

const call = (method, url, body) => fetch(url, {
  method, headers: body === undefined ? {} : { 'Content-Type': 'application/json' },
  body: body === undefined ? undefined : (typeof body === 'string' ? body : JSON.stringify(body))
});

before(async () => {
  if (REAL) await resetMysql();
  const args = REAL ? ['app.js'] : ['--require', './test/fake-db.js', 'app.js'];
  server = spawn(process.execPath, args, { cwd: ROOT, stdio: ['ignore', 'ignore', 'inherit'], env: process.env });
  await waitUp();
});
after(() => server && server.kill());

test('GET all and filter by category (query parameter)', async () => {
  const all = await (await call('GET', BASE)).json();
  assert.equal(all.length, 4);
  const office = await call('GET', BASE + '?category=office');
  assert.equal(office.status, 200);
  const rows = await office.json();
  assert.deepEqual(rows.map(p => p.name).sort(), ['Desk lamp', 'Keyboard']);
  assert.equal((await call('GET', BASE + '?category=a&category=b')).status, 400);   // ?x=a&x=b is an array
});

test('GET by id: 200, 404 for a missing id, 400 for an invalid id', async () => {
  const ok = await call('GET', BASE + '/2');
  assert.equal(ok.status, 200);
  assert.equal((await ok.json()).name, 'Keyboard');
  assert.equal((await call('GET', BASE + '/999')).status, 404);
  for (const bad of ['abc', '0', '-3', '2.5']) assert.equal((await call('GET', BASE + '/' + bad)).status, 400, bad);
});

test('the placeholder keeps "5 OR 1=1" a value, not SQL', async () => {
  const r = await call('GET', BASE + '?category=' + encodeURIComponent("x' OR '1'='1"));
  assert.equal(r.status, 200);
  assert.deepEqual(await r.json(), []);
});

test('full lifecycle: POST -> GET -> PUT -> GET -> DELETE -> GET', async () => {
  const created = await call('POST', BASE, { name: 'Mouse', price: 95, category: 'office' });
  assert.equal(created.status, 201);
  const { insertedId: id } = await created.json();
  assert.ok(Number.isInteger(id));

  assert.equal((await (await call('GET', `${BASE}/${id}`)).json()).name, 'Mouse');

  const upd = await call('PUT', `${BASE}/${id}`, { name: 'Mouse', price: 79.9, category: 'school' });
  assert.equal(upd.status, 200);
  const after = await (await call('GET', `${BASE}/${id}`)).json();
  assert.equal(Number(after.price), 79.9);
  assert.equal(after.category, 'school');

  assert.equal((await call('PUT', BASE + '/999', { name: 'X', price: 1, category: 'c' })).status, 404);
  assert.equal((await call('PUT', `${BASE}/${id}`, { name: '', price: 1, category: 'c' })).status, 400);
  assert.equal((await call('PUT', `${BASE}/${id}`, { name: 'X', price: '1', category: 'c' })).status, 400);

  const del = await call('DELETE', `${BASE}/${id}`);
  assert.equal(del.status, 204);
  assert.equal((await del.text()), '');
  assert.equal((await call('GET', `${BASE}/${id}`)).status, 404);
  assert.equal((await call('DELETE', `${BASE}/${id}`)).status, 404);
});

test('POST validation and malformed JSON', async () => {
  assert.equal((await call('POST', BASE, { name: 'A', price: -1, category: 'c' })).status, 400);
  assert.equal((await call('POST', BASE, '{"name": "A",')).status, 400);   // express.json() rejects it
});
