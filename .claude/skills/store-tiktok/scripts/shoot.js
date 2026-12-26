// Store screenshots with the pre-installed Playwright. usage: node shoot.js <store_url> <out_dir> [path ...]
// default paths: / and /search?q=elite&type=product ; viewport 820x1600 @2x (4-column grid), popups closed.
const { chromium } = require('playwright');
(async () => {
  const [store, out, ...paths] = process.argv.slice(2);
  const list = paths.length ? paths : ['/', '/search?q=elite&type=product'];
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 820, height: 1600 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true,
    userAgent: 'Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1' });
  const p = await ctx.newPage();
  for (const path of list) {
    await p.goto(store + path, { waitUntil: 'domcontentloaded', timeout: 30000 }).catch(() => {});
    await p.waitForTimeout(6000); await p.keyboard.press('Escape').catch(() => {});
    for (const sel of ['button[aria-label*="Close" i]', '[class*="popup"] [class*="close"]', 'button:has-text("No thanks")']) {
      const el = await p.$(sel); if (el) await el.click().catch(() => {});
    }
    await p.waitForTimeout(1500);
    const name = (path.replace(/[^a-z0-9]+/gi, '_').replace(/^_|_$/g, '') || 'home');
    await p.screenshot({ path: `${out}/${name}.png` }); console.log(`${out}/${name}.png`);
  }
  await b.close();
})();
