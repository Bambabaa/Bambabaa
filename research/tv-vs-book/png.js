const { chromium } = require('playwright'); const fs = require('fs');
(async () => { const svg = fs.readFileSync(process.argv[2], 'utf8'); const m = svg.match(/width="(\d+)" height="(\d+)"/);
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: +m[1], height: +m[2] }, deviceScaleFactor: 2 });
  await p.setContent(`<html><body style="margin:0">${svg}</body></html>`); await p.screenshot({ path: process.argv[3], fullPage: true }); await b.close(); })();
