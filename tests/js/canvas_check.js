// Drives the non-linear example: links + back stack, nested detail, region zoom, deep link, key repeat.
const { chromium } = require('playwright');
(async () => {
  const file = 'file://' + process.argv[2];
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1280, height: 720 } });
  const errors = []; pg.on('pageerror', e => errors.push(e.message));
  await pg.goto(file); await pg.waitForTimeout(600);
  const st = () => pg.evaluate(() => deck.state()); const out = {};
  const ids = await pg.evaluate(() => [...document.querySelectorAll('#world > .slide')].map(s => s.id.slice(2)));
  const at = id => ids.indexOf(id);
  await pg.evaluate(() => deck.setRM(true));                                   // instant: test logic, not timing
  await pg.evaluate(i => deck.go(i, { inst: true }), at('hub'));
  await pg.click('#s-hub .tile >> nth=1'); out.tile = (await st()).idx === at('sign1');
  await pg.keyboard.press('ArrowRight'); out.zoomK = (await st()).cam.k;     // step 1 zooms into the exhibit
  await pg.keyboard.press('1'); const d = await st(); out.detail = d.idx === at('sign1d'); out.detailK = d.cam.k; out.hist = d.hist;
  await pg.keyboard.press('u'); const bk = await st(); out.back = bk.idx === at('sign1') && bk.step === 1;
  out.hash = await pg.evaluate(() => location.hash);
  await pg.evaluate(() => deck.setRM(false));
  await pg.evaluate(i => deck.go(i, { inst: true }), at('cover'));
  await pg.keyboard.down('ArrowRight'); await pg.keyboard.down('ArrowRight'); await pg.keyboard.up('ArrowRight'); // second is a repeat
  await pg.waitForTimeout(2600); out.repeatIdx = (await st()).idx;
  const p2 = await b.newPage(); p2.on('pageerror', e => errors.push(e.message));
  await p2.goto(file + '#evidence/1'); await p2.waitForTimeout(800);
  const s2 = await p2.evaluate(() => deck.state()); out.deep = [s2.idx === at('evidence'), s2.step, s2.cam.r];
  out.errors = errors; console.log(JSON.stringify(out)); await b.close();
})();
