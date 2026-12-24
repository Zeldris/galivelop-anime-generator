// PROTOTIPO GVAG-1. node three.mjs LOOK FOTOGRAMAS CARPETA [cpu]   (PLAYWRIGHT = carpeta de node_modules con playwright-core)
import { createRequire } from 'node:module';
import { readFile, writeFile } from 'node:fs/promises';
import { dirname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
const [look, frames, out, cpu] = process.argv.slice(2), here = dirname(fileURLToPath(import.meta.url));
const { chromium } = createRequire(join(process.env.PLAYWRIGHT, 'x.js'))('playwright-core');
const three = join(process.env.HOME, '.local/share/galivelop/prueba-3d/three/0.188.0/package');
const t0 = performance.now();
const b = await chromium.launch({ args: cpu ? [] : ['--enable-gpu', '--use-angle=vulkan', '--enable-features=Vulkan'] });
const page = await b.newPage({ viewport: { width: 1920, height: 1080 } });
page.on('console', m => console.log('CONSOLA', m.text())); page.on('pageerror', e => console.log('Error', e.message));
await page.route('**/*', async r => {
  const p = normalize(new URL(r.request().url()).pathname);
  if (p === '/faro.html') return r.fulfill({ contentType: 'text/html', body: await readFile(join(here, 'faro.html')) });
  if (p.startsWith('/three/')) return r.fulfill({ contentType: 'text/javascript', body: await readFile(join(three, p.slice(7))) });
  return r.fulfill({ status: 404, body: '' });
});
await page.goto(`http://faro.local/faro.html?look=${look}`);
await page.waitForFunction('window.ready', null, { timeout: 60000 });
console.log('GPU', await page.evaluate('gpu')); console.log('MONTAJE', ((performance.now() - t0) / 1000).toFixed(2));
const seen = new Set(); let i = 0;
for (const f of frames.split(',').map(Number)) {
  const t = performance.now(), pinta = await page.evaluate(x => seek(x), f);
  const png = await page.screenshot({ type: 'png' });
  await writeFile(join(out, `${String(f).padStart(4, '0')}${seen.has(f) ? '_bis' : ''}.png`), png); seen.add(f);
  console.log('FOTOGRAMA', i++, f, ((performance.now() - t) / 1000).toFixed(3), 'pinta_ms', pinta.toFixed(1));
}
await b.close();
