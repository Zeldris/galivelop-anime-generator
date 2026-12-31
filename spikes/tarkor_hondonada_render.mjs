// Ensayo (GVAG-47): Previo de la tormenta sobre la hondonada de Tarkor, a 30 fps, con su hoja de fotogramas.
// Con FOTOS (segundos del clip separados por comas) solo saca esos fotogramas y la hoja.
// Uso: GW_PLAYWRIGHT_DIR=<repo con playwright> gvrun hold cpu,gpu -- node spikes/tarkor_hondonada_render.mjs CARPETA_CAPAS SALIDA [ANCHO] [FOTOS]
import { execFileSync, spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const [capas, salida, ancho = '960', fotos] = process.argv.slice(2);
const FPS = 30;   // el del vídeo que los monta
const { chromium } = createRequire(join(resolve(process.env.GW_PLAYWRIGHT_DIR), 'x.js'))('playwright');
mkdirSync(salida, { recursive: true });
const browser = await chromium.launch({ args: ['--use-angle=gl', '--enable-gpu', '--ignore-gpu-blocklist'] });
const fallos = [];
try {
  const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
  page.setDefaultTimeout(600000);   // con la máquina cargada, una captura tarda más de los 30 s de serie
  page.on('pageerror', (e) => fallos.push(e.message));
  page.on('console', (m) => m.type() === 'error' && fallos.push(m.text()));
  await page.goto(`${pathToFileURL(join(aqui, 'tarkor_hondonada.html')).href}?w=${ancho}`);
  console.log('GL:', await page.evaluate(() => { const g = document.getElementById('gl').getContext('webgl');
    const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : '?'; }));
  const url = (n) => `data:image/png;base64,${readFileSync(join(capas, `tarkor-1-hondonada-capa-${n}.png`)).toString('base64')}`;
  await page.evaluate((s) => window.lista(s), ['1-cielo', '2-montanas', '3-hondonada', '4-primer-plano'].map(url));
  const foto = async (seg) => Buffer.from(await page.evaluate((t) => window.video.foto(t), seg), 'base64');
  const hoja = (entrada, filtro) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...entrada, '-vf',
    `${filtro}scale=640:-1,tile=3x4:padding=4`, '-frames:v', '1', join(salida, 'tarkor-hondonada-hoja.png')]);
  if (fotos) {
    for (const [i, seg] of fotos.split(',').map(Number).entries()) writeFileSync(join(salida, `foto-${i}.jpg`), await foto(seg));
    hoja(['-i', join(salida, 'foto-%d.jpg')], '');
  } else {
  const total = await page.evaluate(() => window.video.duration) * FPS;
  const mp4 = join(salida, 'tarkor-hondonada-previo.mp4');
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-', '-c:v', 'libx264',
    '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', mp4], { stdio: ['pipe', 'inherit', 'inherit'] });
  const fin = once(ff, 'close');
  for (let n = 0; n < total; n++) {
    if (!ff.stdin.write(await foto(n / FPS))) await once(ff.stdin, 'drain');
    if (n % FPS === 0) console.log('fotograma', n);
  }
  ff.stdin.end();
  const [codigo] = await fin;
  if (codigo) fallos.push(`ffmpeg salió con ${codigo}`);
  hoja(['-i', mp4], `select='${[1, 2.5, 3.5, 4.2, 5, 5.6, 7, 8.6, 9.4, 10, 10.8, 11.7].map((seg) => `eq(n,${Math.round(seg * FPS)})`).join('+')}',`);
  }
} finally {
  await browser.close();
}
if (fallos.length) { console.error(fallos); process.exit(1); }
