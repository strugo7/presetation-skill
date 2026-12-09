// Drives the studio editor: edit a title + notes -> saved and shown in the preview; pick a theme; undo.
// usage: node studio_check.js http://127.0.0.1:PORT/
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = []; pg.on('pageerror', e => errors.push(e.message));
  const out = {};
  const saved = () => pg.waitForFunction(() => document.getElementById('status').textContent.includes('נשמר'), null, { timeout: 15000 });
  const frameText = () => pg.evaluate(() => { const f = [...document.querySelectorAll('.frame iframe')].find(x => !x.hidden);
    try { return f.contentDocument.body.innerText; } catch (e) { return ''; } });
  const frameState = () => pg.evaluate(() => { const f = [...document.querySelectorAll('.frame iframe')].find(x => !x.hidden);
    try { return f.contentWindow.deck.state(); } catch (e) { return null; } });
  await pg.goto(process.argv[2]); await pg.waitForSelector('.thumb');
  out.thumbs = await pg.locator('.thumb').count();
  await pg.click('.thumb >> nth=1');
  await pg.fill('#fTitle', 'STUDIO-EDIT title');
  await pg.fill('#fNotes', 'STUDIO-EDIT notes');
  await saved();
  await pg.waitForFunction(() => { const f = [...document.querySelectorAll('.frame iframe')].find(x => !x.hidden);
    try { return f.contentDocument.body.innerText.includes('STUDIO-EDIT title'); } catch (e) { return false; } }, null, { timeout: 15000 });
  out.previewHasTitle = (await frameText()).includes('STUDIO-EDIT title');
  out.previewIdx = (await frameState() || {}).idx;
  out.notesStrip = await pg.textContent('#notesPreview');
  await pg.click('[data-tab=design]');
  out.themes = await pg.locator('.theme').count();
  await pg.click('.chip[data-f=dark]');
  out.darkThemes = await pg.locator('.theme').count();
  await pg.click('.theme >> nth=0');
  out.picked = await pg.getAttribute('.theme >> nth=0', 'aria-pressed');
  await saved();
  await pg.click('#undo');                                // undo the theme pick
  out.unpicked = await pg.getAttribute('.theme >> nth=0', 'aria-pressed');
  await saved();
  out.errors = errors;
  console.log(JSON.stringify(out));
  await b.close();
})().catch(e => { console.log(JSON.stringify({ errors: [String(e)] })); process.exit(1); });
