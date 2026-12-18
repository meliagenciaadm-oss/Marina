// Tira print dos s*.html gerados pelo gerar.py: node shot.js
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1350 } });
  for (const f of fs.readdirSync(__dirname).filter(f => /^s\d+\.html$/.test(f)).sort()) {
    await p.goto('file://' + path.join(__dirname, f)); await p.waitForTimeout(300);
    await p.screenshot({ path: path.join(__dirname, '..', 'slide-' + f.slice(1, 3) + '.png') }); }
  await b.close(); console.log('ok'); })();
