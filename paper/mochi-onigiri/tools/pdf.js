// Print site/paper.html to site/mochi-onigiri-paper.pdf (A4) with Playwright's Chromium.
// Usage (from paper/mochi-onigiri/): node tools/pdf.js
// Last updated: 2026-12-05 · © Computational Classnotes · CC BY-NC-SA 4.0
const path = require('path');
const { chromium } = require('playwright');
(async () => {
  const site = path.resolve(__dirname, '..', 'site');
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://' + path.join(site, 'paper.html'), { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  await page.pdf({
    path: path.join(site, 'mochi-onigiri-paper.pdf'), format: 'A4', printBackground: true,
    displayHeaderFooter: true, headerTemplate: '<span></span>',
    footerTemplate: '<div style="font:8px sans-serif;color:#5A6270;width:100%;text-align:center">Two honest voices on a small open model · © Computational Classnotes · CC BY-NC-SA 4.0 · <span class="pageNumber"></span>/<span class="totalPages"></span></div>',
    margin: { top: '16mm', bottom: '18mm', left: '15mm', right: '15mm' },
  });
  await browser.close();
})();
