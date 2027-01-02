// Ensayo (GVAG-47): un trozo de la escena del niño con los efectos que se pidan, a 1920×1080 y 30 fps.
// Se pinta al tamaño del dibujo (2688×1512, un píxel por píxel) y se reduce al final, para no perder detalle.
// Uso: GW_PLAYWRIGHT_DIR=<repo con playwright> gvrun hold cpu,gpu -- node spikes/tarkor_apertura_render.mjs CAPAS SALIDA DESDE HASTA NOMBRE=EFECTOS...
// DESDE y HASTA: segundos del vídeo entero (33,7 a 49,5). EFECTOS: lista con comas; vacía, el dibujo intacto. De cada uno salen el
// vídeo y un PNG del segundo central al tamaño del dibujo.
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdirSync, readFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const [capas, salida, desde, hasta, ...pruebas] = process.argv.slice(2);
const FPS = 30, INICIO = 33.7, AN = +(process.env.ANCHO ?? 2688), AL = AN * 9 / 16;   // ANCHO=1344: prueba rápida
const nombres = ['cielo', 'terreno', 'luz', 'suelo', 'suelo-pasos', ...[1, 2, 3, 4, 5, 6].map((i) => `humo-${i}`), ...[1, 2, 3, 4, 5, 6, 7].map((i) => `fuego-${i}`),
  ...['de-pie', 'de-rodillas', 'alzando', 'grito'].flatMap((p) => [`clave-${p}-grande`, `clave-${p}-sombra`])];
const { chromium } = createRequire(join(resolve(process.env.GW_PLAYWRIGHT_DIR), 'x.js'))('playwright');
mkdirSync(salida, { recursive: true });
let cuadro;
const servidor = createServer(async (q, r) => {
  const n = q.url.split('?')[0].slice(1);
  if (n === '') return r.end(readFileSync(join(aqui, 'tarkor_apertura.html')));
  if (n === 'cuadro') { const t = []; for await (const x of q) t.push(x); cuadro = Buffer.concat(t); return r.end(); }
  if (nombres.includes(n)) return r.end(readFileSync(join(capas, `tarkor-apertura-${n}.png`)));
  r.writeHead(404).end();
}).listen(0, '127.0.0.1');
await once(servidor, 'listening');
const ffmpeg = (args) => { const p = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${AN}x${AL}`, '-r', String(FPS), '-i', '-', ...args], { stdio: ['pipe', 'inherit', 'inherit'] });
  return { p, fin: once(p, 'close') }; };
const browser = await chromium.launch({ args: ['--use-angle=gl', '--enable-gpu', '--ignore-gpu-blocklist'] });
const fallos = [];
try {
  for (const prueba of pruebas) {
    const [nombre, efectos] = prueba.split('='), t0 = Date.now();
    const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
    page.setDefaultTimeout(600000);
    page.on('pageerror', (e) => fallos.push(e.message));
    await page.goto(`http://127.0.0.1:${servidor.address().port}/?w=${AN}&con=${efectos}`);
    await page.evaluate((n) => window.lista(Object.fromEntries(n.map((x) => [x, '/' + x]))), nombres);
    const foto = async (T) => { await page.evaluate(async (t) => { await window.video.foto(t); }, T - INICIO); return cuadro; };
    const f = ffmpeg(['-frames:v', '1', '-vf', 'vflip', '-pix_fmt', 'rgb24', join(salida, `${nombre}.png`)]);
    f.p.stdin.end(await foto((+desde + +hasta) / 2)); await f.fin;
    const v = ffmpeg(['-vf', 'vflip,scale=1920:1080:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '14',
      '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', join(salida, `${nombre}.mp4`)]);
    const total = Math.round((hasta - desde) * FPS);
    for (let n = 0; n < total; n++) if (!v.p.stdin.write(await foto(+desde + n / FPS))) await once(v.p.stdin, 'drain');
    v.p.stdin.end(); const [codigo] = await v.fin; if (codigo) fallos.push(`ffmpeg salió con ${codigo}`);
    await page.close(); console.log(nombre, total, 'fotogramas', ((Date.now() - t0) / 1000).toFixed(0), 's');
  }
} finally { await browser.close(); servidor.close(); }
if (fallos.length) { console.error(fallos); process.exit(1); }
