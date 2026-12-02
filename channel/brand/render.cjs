// チャンネルのアイコンとバナーを PNG にする: node channel/brand/render.cjs
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const b = await chromium.launch();
  const jobs = [['icon.html', 800, 800, 'icon.png'], ['banner.html', 2560, 1440, 'banner.png']];
  for (const [src, w, h, out] of jobs) {
    const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
    await p.goto('file://' + path.join(__dirname, src));
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: path.join(__dirname, out) });
    if (src === 'banner.html') {   // 見える範囲の確認用（赤い点線）
      await p.evaluate(() => { document.getElementById('guide').style.display = 'block'; });
      await p.screenshot({ path: path.join(__dirname, 'banner-guide.png') });
    }
    await p.close();
  }
  await b.close();
})();
