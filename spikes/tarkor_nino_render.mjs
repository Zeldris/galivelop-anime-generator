// Previo de tarkor-2: 8 s a 24 fps, pintado a 1920x1080 y reducido a 960x540.
// Uso: GW_PLAYWRIGHT_DIR=<repo con playwright> node tarkor_nino_render.mjs SALIDA [config.json]
// Capas: las rutas de "capas" del JSON (relativas a él); si son null, SALIDA/capas/*.png.
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const [salida, config = join(aqui, 'tarkor_nino.json')] = process.argv.slice(2);
const cfg = JSON.parse(readFileSync(config, 'utf8'));
const { chromium } = createRequire(join(resolve(process.env.GW_PLAYWRIGHT_DIR), 'x.js'))('playwright');
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
const fallos = [];
page.on('pageerror', (e) => fallos.push(e.message));
page.on('console', (m) => m.type() === 'error' && fallos.push(m.text()));
await page.goto(pathToFileURL(join(aqui, 'tarkor_nino.html')).href);
const url = (ruta) => `data:image/png;base64,${readFileSync(ruta).toString('base64')}`;
const capa = (n) => url(cfg.capas[n] ? resolve(dirname(config), cfg.capas[n]) : join(salida, 'capas', `${n}.png`));
await page.evaluate(([c, k]) => window.lista(c, k), [{
  fondo: capa('fondo'), humo: cfg.separar || cfg.capas.humo ? capa('humo') : null, figura: capa('figura'),
}, cfg]);
const mp4 = join(salida, 'tarkor-2-previo.mp4');
const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '24', '-i', '-', '-vf',
  'scale=960:540:flags=lanczos', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
  '-movflags', '+faststart', mp4], { stdio: ['pipe', 'inherit', 'inherit'] });
for (let n = 0; n < cfg.duracion * 24; n++) {
  await page.evaluate((t) => window.pinta(t), n / 24);
  const foto = await page.screenshot({ type: 'jpeg', quality: 97 });
  if (!ff.stdin.write(foto)) await once(ff.stdin, 'drain');
  if (n % 24 === 0) console.log('fotograma', n);
}
ff.stdin.end();
const [codigo] = await once(ff, 'close');
await browser.close();
if (codigo || fallos.length) { console.error(codigo, fallos); process.exit(1); }
console.log(mp4);
