// Editor + Claude (fake): ask on one slide -> notes + preview update -> undo; theme from a description
// -> created and applied; export HTML -> a download. usage: node studio_editor_ai_check.js URL
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1440, height: 900 }, acceptDownloads: true });
  const errors = []; pg.on('pageerror', e => errors.push(e.message));
  const out = {};
  const idle = () => pg.waitForFunction(() => document.getElementById('askStop').hidden && document.getElementById('aiThemeStop').hidden
    && document.getElementById('status').textContent.includes('✓'), null, { timeout: 30000 });
  await pg.goto(process.argv[2]); await pg.waitForSelector('#viewEditor:not([hidden]) .thumb');
  await pg.click('.thumb >> nth=1');
  await pg.fill('#askText', 'קצר את ההערות');
  await pg.click('#askGo');
  await pg.waitForFunction(() => document.getElementById('fNotes').value === 'FAKE-SHORT', null, { timeout: 30000 });
  await idle();
  out.notesAfterAsk = await pg.inputValue('#fNotes');
  await pg.waitForFunction(() => { const f = [...document.querySelectorAll('.frame iframe')].find(x => !x.hidden);
    try { return f.contentDocument.body.innerHTML.includes('FAKE-SHORT'); } catch (e) { return false; } }, null, { timeout: 20000 });
  out.previewHasChange = true;
  await pg.click('#undo');
  out.notesAfterUndo = await pg.inputValue('#fNotes');
  await pg.waitForFunction(() => document.getElementById('status').textContent.includes('נשמר'), null, { timeout: 15000 });
  await pg.click('[data-tab=design]');
  await pg.click('#aiThemeSect summary');
  await pg.fill('#aiThemeText', 'חם ואקדמי, ירוק יער');
  await pg.click('#aiThemeGo');
  await pg.waitForSelector('.theme[aria-pressed=true]', { timeout: 30000 });
  out.pickedTheme = await pg.textContent('.theme[aria-pressed=true] .meta b');
  await idle();
  await pg.waitForFunction(() => document.getElementById('status').textContent.includes('נשמר'), null, { timeout: 15000 });
  await pg.click('#exportBtn');
  const [dl] = await Promise.all([pg.waitForEvent('download', { timeout: 60000 }), pg.click('#exportMenu button[data-f=html]')]);
  out.download = dl.suggestedFilename();
  out.errors = errors;
  console.log(JSON.stringify(out));
  await b.close();
})().catch(e => { console.log(JSON.stringify({ errors: [String(e)] })); process.exit(1); });
