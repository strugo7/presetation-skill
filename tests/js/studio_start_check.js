// Drives the studio start screen against a server whose `claude` is tests/fake_claude.py:
// new project -> topic + chips + upload -> planning chat (streamed reply) -> brief -> build -> editor.
// usage: node studio_start_check.js http://127.0.0.1:PORT/ /path/to/upload.txt
const { chromium } = require('playwright');
(async () => {
  const [base, upload] = process.argv.slice(2);
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = []; pg.on('pageerror', e => errors.push(e.message));
  const out = {};
  await pg.goto(base); await pg.waitForSelector('#viewHome:not([hidden]) .card.new');
  await pg.click('.card.new'); await pg.waitForSelector('#viewStart:not([hidden])');
  await pg.waitForFunction(() => document.getElementById('agentBadge2').textContent.length > 0);
  out.agentOn = await pg.evaluate(() => document.getElementById('agentBadge2').classList.contains('on'));
  await pg.fill('#sTitle', 'Spaced practice');
  await pg.fill('#sTopic', 'הרצאה על למידה מרווחת');
  await pg.click('.chips[data-field=audience] .chip[data-v=students]');
  await pg.click('.chips[data-field=duration] .chip[data-v="10"]');
  await pg.setInputFiles('#fileInput', upload);
  await pg.waitForSelector('#files li:not(.uploading) .fname');
  out.files = await pg.$$eval('#files li .fname', n => n.map(x => x.textContent));
  await pg.click('#startPlan');
  await pg.waitForFunction(() => [...document.querySelectorAll('.msg.claude')].some(m => m.textContent.includes('?')), null, { timeout: 20000 });
  await pg.waitForFunction(() => !document.getElementById('send').hidden, null, { timeout: 20000 });
  out.firstReply = await pg.$eval('.msg.claude', n => n.textContent);
  await pg.fill('#chatInput', 'I am ready');
  await pg.keyboard.press('Enter');
  await pg.waitForSelector('#briefCard:not([hidden])', { timeout: 20000 });
  out.brief = (await pg.textContent('#briefCard')).includes('Spaced practice beats cramming');
  await pg.waitForFunction(() => !document.getElementById('send').hidden, null, { timeout: 20000 });
  await pg.reload(); await pg.waitForSelector('#viewStart:not([hidden])');                // history survives a reload
  await pg.waitForFunction(() => document.querySelectorAll('.msg').length >= 4, null, { timeout: 10000 });
  out.reloadedChat = await pg.locator('.msg').count();
  await pg.click('#build');
  await pg.waitForSelector('#viewEditor:not([hidden])', { timeout: 30000 });
  await pg.waitForSelector('.thumb');
  out.editorThumbs = await pg.locator('.thumb').count();
  await pg.click('#backToProject'); await pg.waitForSelector('#viewStart:not([hidden])');
  await pg.waitForFunction(() => document.querySelectorAll('#pipeline li.done').length >= 3, null, { timeout: 10000 });
  out.pipelineDone = await pg.locator('#pipeline li.done').count();
  await pg.click('#viewStart a.brand'); await pg.waitForSelector('#viewHome:not([hidden]) .card:not(.new)');
  out.homeHasProject = (await pg.textContent('#projectCards')).includes('Spaced practice');
  out.errors = errors;
  console.log(JSON.stringify(out));
  await b.close();
})().catch(e => { console.log(JSON.stringify({ errors: [String(e)] })); process.exit(1); });
