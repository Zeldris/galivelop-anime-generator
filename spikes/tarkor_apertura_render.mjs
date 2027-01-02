// Ensayo (GVAG-47): el clip del niño a 30 fps, o solo unos fotogramas en una hoja.
// Uso: GW_PLAYWRIGHT_DIR=<repo con playwright> gvrun hold cpu,gpu -- node spikes/tarkor_apertura_render.mjs CAPAS SALIDA [ANCHO] [FOTOS]
// FOTOS: segundos del vídeo entero (33,7 a 49,5) separados por comas.
import { execFileSync, spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const [capas, salida, ancho = '960', fotos] = process.argv.slice(2);
const FPS = 30, INICIO = 33.7;
const nombres = ['cielo', 'terreno', 'luz', 'suelo', 'suelo-pasos', ...[1, 2, 3, 4, 5, 6].map((i) => `humo-${i}`), ...[1, 2, 3, 4, 5, 6, 7].map((i) => `fuego-${i}`),
  ...['de-pie', 'de-rodillas', 'alzando', 'grito'].flatMap((p) => [`clave-${p}-grande`, `clave-${p}-sombra`])];
const { chromium } = createRequire(join(resolve(process.env.GW_PLAYWRIGHT_DIR), 'x.js'))('playwright');
mkdirSync(salida, { recursive: true });
// Servidor local solo con la página y las capas: los dibujos son grandes para ir como texto en la página.
const servidor = createServer((q, r) => {
  const n = q.url.split('?')[0].slice(1);
  if (n === '') return r.end(readFileSync(join(aqui, 'tarkor_apertura.html')));
  if (nombres.includes(n)) return r.end(readFileSync(join(capas, `tarkor-apertura-${n}.png`)));
  r.writeHead(404).end();
}).listen(0, '127.0.0.1');
await once(servidor, 'listening');
const browser = await chromium.launch({ args: ['--use-angle=gl', '--enable-gpu', '--ignore-gpu-blocklist'] });
const fallos = [];
try {
  const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
  page.setDefaultTimeout(600000);
  page.on('pageerror', (e) => fallos.push(e.message));
  page.on('console', (m) => m.type() === 'error' && !m.text().includes('404') && fallos.push(m.text()));
  await page.goto(`http://127.0.0.1:${servidor.address().port}/?w=${ancho}`);
  await page.evaluate((n) => window.lista(Object.fromEntries(n.map((x) => [x, '/' + x]))), nombres);
  const foto = async (seg) => Buffer.from(await page.evaluate((t) => window.video.foto(t), seg), 'base64');
  const t0 = Date.now();
  if (fotos) {
    const lista = fotos.split(',').map(Number);
    for (const [i, seg] of lista.entries()) writeFileSync(join(salida, `foto-${String(i).padStart(2, '0')}.jpg`), await foto(seg - INICIO));
    const col = Math.min(4, Math.ceil(Math.sqrt(lista.length)));
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', join(salida, 'foto-%02d.jpg'), '-frames:v', '1', '-vf',
      `select='lt(n,${lista.length})',scale=${col > 3 ? 480 : 800}:-1,tile=${col}x${Math.ceil(lista.length / col)}:padding=4`, join(salida, 'hoja.jpg')]);
  } else {
    const total = Math.round(await page.evaluate(() => window.video.duration) * FPS), mp4 = join(salida, 'tarkor-apertura.mp4');
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow',
      '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', mp4], { stdio: ['pipe', 'inherit', 'inherit'] });
    const fin = once(ff, 'close');
    for (let n = 0; n < total; n++) {
      if (!ff.stdin.write(await foto(n / FPS))) await once(ff.stdin, 'drain');
      if (n % 90 === 0) console.log('fotograma', n, 'de', total);
    }
    ff.stdin.end();
    const [codigo] = await fin;
    if (codigo) fallos.push(`ffmpeg salió con ${codigo}`);
  }
  console.log(((Date.now() - t0) / 1000).toFixed(0), 's');
} finally { await browser.close(); servidor.close(); }
if (fallos.length) { console.error(fallos); process.exit(1); }
