// Render every *.html in a directory to a same-named PNG.
// Size comes from <meta name="capture-size" content="WxH"> (default 1920x1080);
// <meta name="capture-transparent" content="1"> keeps the background transparent.
// Usage: npm exec --no -- hypit capture run tools/capture-cards.mjs -- <dir> [--force]
import { readdirSync, existsSync, statSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const asRoot = typeof process.getuid === 'function' && process.getuid() === 0;
export const options = {
  launch: {
    defaultViewport: { width: 1920, height: 1080, deviceScaleFactor: 1 },
    args: asRoot ? ['--no-sandbox', '--disable-setuid-sandbox'] : [],
  },
};

export default async ({ page, args, log }) => {
  const dir = resolve(args[0] ?? '.');
  const force = args.includes('--force');
  const files = readdirSync(dir).filter((f) => f.endsWith('.html')).sort();
  let done = 0;
  for (const name of files) {
    const html = join(dir, name);
    const png = html.replace(/\.html$/, '.png');
    if (!force && existsSync(png) && statSync(png).mtimeMs >= statSync(html).mtimeMs) continue;
    const text = readFileSync(html, 'utf8');
    const m = text.match(/name="capture-size" content="(\d+)x(\d+)"/);
    const width = m ? Number(m[1]) : 1920;
    const height = m ? Number(m[2]) : 1080;
    const transparent = /name="capture-transparent" content="1"/.test(text);
    await page.setViewport({ width, height, deviceScaleFactor: 1 });
    await page.goto(pathToFileURL(html).href, { waitUntil: 'networkidle0' });
    await page.evaluate(async () => { await document.fonts.ready; });
    await page.screenshot({ path: png, omitBackground: transparent, type: 'png' });
    done += 1;
  }
  log(`rendered ${done} of ${files.length} cards in ${dir}`);
};
