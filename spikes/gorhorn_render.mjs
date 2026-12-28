// Ensayo: cámara, paralaje, polvo y arena de la muestra de video-generator sobre los fotogramas de gorhorn_piezas.py.
// Uso: GW_PLAYWRIGHT_DIR=<repo con playwright> node gorhorn_render.mjs IMAGEN SALIDA [sol] [fotogramas sueltos 0,90]
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const [imagen, salida, version, sueltos] = process.argv.slice(2);
const sufijo = version === 'sol' ? '-sol' : '';
const { chromium } = createRequire(join(resolve(process.env.GW_PLAYWRIGHT_DIR), 'x.js'))('playwright');
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
const fallos = [];
page.on('pageerror', (e) => fallos.push(e.message));
page.on('console', (m) => m.type() === 'error' && fallos.push(m.text()));
await page.goto(pathToFileURL(join(aqui, 'gorhorn_camara.html')).href + (sufijo && '?sol'));
const url = (ruta) => `data:image/png;base64,${readFileSync(ruta).toString('base64')}`;
await page.evaluate((s) => window.lista(s), url(imagen));
const fase = (n) => url(join(salida, `fases${sufijo}`, `${String(n).padStart(3, '0')}.png`));
if (sueltos) {
  for (const n of sueltos.split(',').map(Number)) {
    await page.evaluate(([s, t]) => window.pinta(s, t), [fase(n), n / 30]);
    await page.screenshot({ path: join(salida, `suelto${sufijo}-${String(n).padStart(3, '0')}.png`) });
  }
  await browser.close();
  if (fallos.length) { console.error(fallos); process.exit(1); }
  process.exit(0);
}
const total = await page.evaluate(() => window.video.duration * 30);
const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-i', '-', '-c:v', 'libx264',
  '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', join(salida, `gorhorn${sufijo}.mp4`)],
  { stdio: ['pipe', 'inherit', 'inherit'] });
for (let n = 0; n < total; n++) {
  await page.evaluate(([s, t]) => window.pinta(s, t), [fase(n), n / 30]);
  const foto = await page.screenshot({ type: 'jpeg', quality: 97 });
  if (!ff.stdin.write(foto)) await once(ff.stdin, 'drain');
  if (n % 30 === 0) console.log('fotograma', n);
}
ff.stdin.end();
const [codigo] = await once(ff, 'close');
await browser.close();
if (codigo || fallos.length) { console.error(codigo, fallos); process.exit(1); }
console.log(`${total} fotogramas`);
