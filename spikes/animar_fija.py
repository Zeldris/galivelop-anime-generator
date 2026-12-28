"""Exploración: animar una imagen fija (paralaje por capas, polvo, luz y viento). No es parte de gvag.

    blender -b --factory-startup --python spikes/animar_fija.py -- IMAGEN SALIDA [--fotogramas 0,120,239]

Las máscaras son polígonos a mano para una imagen concreta (orco junto a la roca, 2688x1536); sin modelos.
"""
import os
import subprocess
import sys

import numpy as np

W, H = 2688, 1536
OW, OH = 1920, 1080
FPS, N = 30, 240
F32 = np.float32

# Silueta izquierda de la roca (píxeles de la imagen) y horizonte.
ROCK = [(933, 0), (928, 60), (950, 110), (970, 140), (982, 180), (970, 200), (945, 260), (920, 330), (895, 420),
        (875, 490), (862, 560), (840, 620), (820, 690), (800, 740), (795, 790), (780, 830), (762, 880), (745, 920),
        (732, 980), (715, 1020), (705, 1060), (685, 1110), (665, 1150), (650, 1200), (625, 1260), (600, 1310),
        (590, 1370), (570, 1420), (640, 1470), (700, 1536), (2688, 1536), (2688, 0)]
# Orco (y la piedra donde se sienta), en las coordenadas de una vista de 2548 de ancho.
ORC = [(1320, 86), (1380, 100), (1425, 145), (1452, 160), (1432, 195), (1398, 240), (1450, 248), (1515, 262),
       (1560, 240), (1610, 258), (1668, 268), (1698, 322), (1762, 342), (1802, 405), (1832, 486), (1780, 492),
       (1712, 500), (1668, 505), (1720, 550), (1762, 575), (1840, 615), (1874, 665), (1868, 720), (1822, 755),
       (1790, 780), (1782, 800), (1798, 860), (1808, 905), (1812, 995), (1852, 1012), (1874, 1070), (1866, 1110),
       (1812, 1135), (1786, 1190), (1768, 1260), (1762, 1340), (1790, 1420), (1806, 1456), (1600, 1456),
       (1586, 1380), (1580, 1335), (1500, 1350), (1400, 1345), (1300, 1350), (1190, 1330), (1105, 1280),
       (1095, 1300), (1105, 1380), (1110, 1405), (1050, 1440), (960, 1456), (800, 1456), (790, 1425), (850, 1375),
       (925, 1315), (922, 1210), (905, 1180), (850, 1165), (830, 1090), (838, 1045), (878, 1025), (868, 990),
       (828, 965), (802, 900), (806, 850), (820, 800), (822, 765), (860, 725), (915, 672), (975, 610),
       (1008, 560), (968, 522), (972, 480), (1012, 455), (1040, 395), (1085, 355), (1135, 358), (1170, 358),
       (1180, 340), (1150, 325), (1126, 275), (1150, 280), (1192, 305), (1200, 262), (1192, 195), (1208, 140),
       (1245, 100)]
SUN = (368.0, 862.0)


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def polygon(points):
    """Máscara con cuatro muestras por fila y cobertura horizontal exacta."""
    pts = np.array(points, np.float64)
    a, b = pts, np.roll(pts, -1, 0)
    out = np.zeros((H, W), F32)
    xs = np.arange(W)
    for y in range(H):
        for sub in (0.125, 0.375, 0.625, 0.875):
            yy = y + sub
            hit = (a[:, 1] <= yy) != (b[:, 1] <= yy)
            cut = np.sort(a[hit, 0] + (yy - a[hit, 1]) * (b[hit, 0] - a[hit, 0]) / (b[hit, 1] - a[hit, 1]))
            for x0, x1 in zip(cut[::2], cut[1::2]):
                out[y] += np.clip(np.minimum(xs + 1, x1) - np.maximum(xs, x0), 0, 1) * 0.25
    return out


def box(a, r):
    """Media en una ventana de lado 2r+1 (bordes repetidos)."""
    for axis in (0, 1):
        pad = [(0, 0)] * a.ndim
        pad[axis] = (r + 1, r)
        c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis, dtype=np.float64)
        n = a.shape[axis]
        hi = [slice(None)] * a.ndim
        lo = list(hi)
        hi[axis], lo[axis] = slice(2 * r + 1, 2 * r + 1 + n), slice(0, n)
        a = ((c[tuple(hi)] - c[tuple(lo)]) / (2 * r + 1)).astype(F32)
    return a


def guided(guide, mask, r, eps):
    mg, mm = box(guide, r), box(mask, r)
    a = (box(guide * mask, r) - mg * mm) / (box(guide * guide, r) - mg * mg + eps)
    return np.clip(box(a, r) * guide + box(mm - a * mg, r), 0, 1)


def push_pull(img, known):
    """Rellena lo desconocido desde lo conocido con una pirámide."""
    if min(img.shape[:2]) <= 2:
        total = (img * known[..., None]).sum((0, 1)) / max(known.sum(), 1e-6)
        return img * known[..., None] + total * (1 - known[..., None])
    h, w = known.shape
    ph, pw = h + h % 2, w + w % 2
    i = np.pad(img, ((0, ph - h), (0, pw - w), (0, 0)), mode="edge")
    k = np.pad(known, ((0, ph - h), (0, pw - w)), mode="edge")
    ik = (i * k[..., None]).reshape(ph // 2, 2, pw // 2, 2, 3).sum((1, 3))
    kk = k.reshape(ph // 2, 2, pw // 2, 2).sum((1, 3))
    low = push_pull(ik / np.maximum(kk, 1e-6)[..., None], np.minimum(kk, 1).astype(F32))
    up = box(np.repeat(np.repeat(low, 2, 0), 2, 1), 1)[:h, :w]
    return (img * known[..., None] + up * (1 - known[..., None])).astype(F32)


def noise(h, w, cell, seed):
    """Ruido de valor periódico en [0, 1]."""
    g = np.random.default_rng(seed).random((h // cell, w // cell)).astype(F32)
    ys, xs = np.arange(h) / cell, np.arange(w) / cell
    y0, x0 = ys.astype(int), xs.astype(int)
    fy, fx = smooth(ys - y0)[:, None], smooth(xs - x0)[None, :]
    y1, x1 = (y0 + 1) % g.shape[0], (x0 + 1) % g.shape[1]
    y0, x0 = y0 % g.shape[0], x0 % g.shape[1]
    top = g[y0][:, x0] * (1 - fx) + g[y0][:, x1] * fx
    bot = g[y1][:, x0] * (1 - fx) + g[y1][:, x1] * fx
    return (top * (1 - fy) + bot * fy).astype(F32)


def prepare(img):
    luma = img @ np.array([0.299, 0.587, 0.114], F32)
    xs, ys = np.arange(W, dtype=F32)[None, :], np.arange(H, dtype=F32)[:, None]

    rock = polygon(ROCK)
    # Contra el cielo, el borde lo decide la luz dentro de una franja alrededor del polígono.
    band = (box(rock, 14) > 0.001) & (box(rock, 14) < 0.999) & (ys < 880) & (xs > 500) & (xs < 1100)
    keyed = smooth((0.70 - luma) / 0.22)
    rock = np.where(band, keyed, rock).astype(F32)
    rock = box(rock, 1)

    orc = polygon([(x * W / 2548, y * W / 2548) for x, y in ORC])
    orc = box(orc, 2)
    fine = guided(luma, orc, 6, 0.0015)
    edge = (box(orc, 7) > 0.01) & (box(orc, 7) < 0.99)
    orc = np.where(edge, 0.5 * orc + 0.5 * smooth((fine - 0.15) / 0.7), orc).astype(F32)

    # Fondo detrás de la roca: cada fila se refleja a partir del borde.
    solid = rock > 0.04
    first = np.where(solid.any(1), solid.argmax(1), W)
    first = np.array([first[max(0, y - 6):y + 7].min() for y in range(H)])
    far = img.copy()
    for y in range(H):
        e = int(first[y]) - 10
        if e >= W:
            continue
        span = 260
        k = (np.arange(W - e) % (2 * span))
        k = np.where(k < span, k, 2 * span - 1 - k)
        far[y, e:] = img[y, np.clip(e - 1 - k, 0, W - 1)]
    soft = box(far, 3)
    deep = smooth((xs - (first[:, None] - 10)) / 40)[..., None]
    far = (far * (1 - deep) + soft * deep).astype(F32)

    # Roca detrás del orco.
    hole = box((orc > 0.03).astype(F32), 7) > 0.001
    known = ((~hole) & (rock > 0.99)).astype(F32)
    fill = push_pull(img, known)
    grain = noise(H, W, 3, 1) - 0.5 + (noise(H, W, 12, 2) - 0.5) * 1.2
    fill = fill * (1 + 0.11 * grain[..., None])
    a = box(hole.astype(F32), 3)[..., None]
    near = (img * (1 - a) + fill * a).astype(F32)
    near = np.where(hole[..., None], fill, near).astype(F32)
    return far, near, rock, orc


def bilinear(a, x, y):
    x = np.clip(x, 0, a.shape[1] - 1.001)
    y = np.clip(y, 0, a.shape[0] - 1.001)
    x0, y0 = x.astype(np.int32), y.astype(np.int32)
    fx, fy = x - x0, y - y0
    i = y0 * a.shape[1] + x0
    f = a.ravel()
    top = f.take(i) * (1 - fx) + f.take(i + 1) * fx
    bot = f.take(i + a.shape[1]) * (1 - fx) + f.take(i + a.shape[1] + 1) * fx
    return top * (1 - fy) + bot * fy


def bicubic(img, x, y):
    """Catmull-Rom sobre los puntos (x, y), en vectores."""
    x = np.clip(x, 1, W - 2.001)
    y = np.clip(y, 1, H - 2.001)
    x0, y0 = x.astype(np.int32), y.astype(np.int32)

    def weights(t):
        t2, t3 = t * t, t * t * t
        return (-0.5 * t3 + t2 - 0.5 * t, 1.5 * t3 - 2.5 * t2 + 1,
                -1.5 * t3 + 2 * t2 + 0.5 * t, 0.5 * t3 - 0.5 * t2)

    wx, wy = weights(x - x0), weights(y - y0)
    flat = img.reshape(-1, 3)
    out = np.zeros((x.size, 3), F32)
    base = (y0 - 1) * W + x0 - 1
    for j in range(4):
        row = 0
        for i in range(4):
            row = row + flat.take(base + j * W + i, axis=0) * wx[i][:, None]
        out += row * wy[j][:, None]
    return out


def ground(y):
    s = np.clip((y - 895) / (H - 895), 0, 1)
    return np.where(y < 890, 0.02, 0.04 + 0.86 * s ** 1.3).astype(F32)


def depth_rock(y):
    g = ground(y)
    d = g - 0.72
    return (0.72 + 0.5 * (d + np.sqrt(d * d + 0.002))).astype(F32)


def depth_orc(y):
    d = depth_rock(y) - 0.86
    return (0.86 + 0.5 * (d + np.sqrt(d * d + 0.002))).astype(F32)


def camera(t):
    u = t / ((N - 1) / FPS)
    e = 0.35 * u + 0.65 * u * u * (3 - 2 * u)
    return e, -52 + 104 * e, 5 - 10 * e


def inverse(depth, X, Y, t):
    """Punto de la imagen que cae en cada píxel de salida, para una capa."""
    e, cx, cy = camera(t)
    # El encuadre se ancla abajo: los pies tocan casi el borde de la imagen.
    y = 1525 + (Y - OH) * 1.34
    for _ in range(3):
        p = depth(y)
        k = (W / OW) / (1.03 + 0.033 * e * (0.25 + 0.75 * p))
        x = 1344 + (X - OW / 2) * k + cx * (p - 0.6)
        y = 1525 + (Y - OH) * k + cy * (p - 0.6)
    return x.astype(F32), y.astype(F32)


# Centro, radios, amplitud (x, y), frecuencia y fase: pelo, plumas, faldón y la pluma del bote.
SWAY = [((1262, 665), (55, 110), (5.0, 0.8), 0.55, 0.0), ((1465, 640), (65, 140), (4.5, 0.6), 0.48, 1.7),
        ((1530, 250), (90, 90), (2.5, 0.5), 0.62, 0.9), ((1095, 500), (75, 80), (4.5, 2.5), 0.85, 0.4),
        ((1110, 390), (60, 55), (2.5, 1.5), 1.05, 2.2), ((1860, 380), (90, 80), (4.0, 2.5), 0.9, 1.1),
        ((1650, 500), (75, 55), (2.5, 1.5), 1.1, 3.0), ((1420, 1360), (100, 100), (6.0, 1.2), 0.7, 0.6),
        ((2218, 1300), (26, 48), (5.0, 2.0), 1.2, 0.2)]


def sway(x, y, t):
    gust = 0.75 + 0.25 * np.sin(2 * np.pi * 0.19 * t + 0.5)
    dx, dy = np.zeros_like(x), np.zeros_like(y)
    for (px, py), (rx, ry), (ax, ay), f, ph in SWAY:
        r = ((x - px) / rx) ** 2 + ((y - py) / ry) ** 2
        i = np.flatnonzero(r < 6)
        g = np.exp(-r[i])
        wave = 2 * np.pi * f * t + ph - (x[i] - px) / 90 - (y[i] - py) / 120
        dx[i] += gust * ax * g * (np.sin(wave) + 0.25 * np.sin(2.3 * wave + 1))
        dy[i] += gust * ay * g * np.cos(wave)
    return dx, dy


class Dust:
    def __init__(self):
        r = np.random.default_rng(7)
        self.groups = []
        # cantidad, sigma, opacidad, velocidad en px/s, alargamiento
        for n, sig, alpha, speed, stretch in ((420, 0.8, 0.30, 55, 1.5), (110, 1.6, 0.26, 130, 2.5),
                                              (16, 4.5, 0.10, 300, 4.0)):
            x = r.uniform(0, OW + 200, n)
            y = OH - r.beta(1.1, 2.6, n) * OH
            self.groups.append((x, y, sig * r.uniform(0.7, 1.4, n), alpha * r.uniform(0.3, 1, n),
                                speed * r.uniform(0.6, 1.4, n), r.uniform(0, 6.28, n), stretch))

    def add(self, out, t):
        color = np.array([1.0, 0.82, 0.58], F32)
        layer = np.zeros((OH, OW), F32)
        for x, y, sig, alpha, speed, ph, stretch in self.groups:
            px = (x + speed * t) % (OW + 200) - 100
            py = y - 0.04 * speed * t + 9 * np.sin(1.7 * t + ph)
            for i in range(x.size):
                sx, sy = sig[i] * stretch, sig[i]
                x0, x1 = max(int(px[i] - 3 * sx), 0), min(int(px[i] + 3 * sx) + 2, OW)
                y0, y1 = max(int(py[i] - 3 * sy), 0), min(int(py[i] + 3 * sy) + 2, OH)
                if x0 >= x1 or y0 >= y1:
                    continue
                gx = np.exp(-0.5 * ((np.arange(x0, x1) - px[i]) / sx) ** 2)
                gy = np.exp(-0.5 * ((np.arange(y0, y1) - py[i]) / sy) ** 2)
                layer[y0:y1, x0:x1] += (alpha[i] * np.outer(gy, gx)).astype(F32)
        # Menos polvo sobre la cara.
        yy, xx = np.ogrid[:OH, :OW]
        layer *= 1 - 0.8 * np.exp(-(((xx - 920) / 130.0) ** 2 + ((yy - 210) / 140.0) ** 2)).astype(F32)
        out += (np.minimum(layer, 0.6)[..., None] * color) * (1 - out)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    source, target = args[0], args[1]
    frames = [int(v) for v in args[args.index("--fotogramas") + 1].split(",")] if "--fotogramas" in args else None
    os.makedirs(target, exist_ok=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", source, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         check=True, capture_output=True).stdout
    img = (np.frombuffer(raw, np.uint8).reshape(H, W, 3) / 255.0).astype(F32)
    far, near, rock, orc = prepare(img)
    dust = Dust()
    haze_a, haze_b = noise(OH, OW, 120, 3), noise(OH, OW, 40, 4)
    Y, X = np.mgrid[0:OH, 0:OW].astype(F32)
    X, Y = X.ravel(), Y.ravel()
    yy = np.linspace(0, 1, OH, dtype=F32)[:, None]
    xx = np.linspace(0, 1, OW, dtype=F32)[None, :]
    low = smooth((yy - 0.62) / 0.3) * (1 - 0.55 * smooth((xx - 0.25) / 0.4))

    def video(path):
        return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                 "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow",
                                 "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path],
                                stdin=subprocess.PIPE)

    out_video = None if frames else video(os.path.join(target, "animar-fija.mp4"))
    for n in frames or range(N):
        t = n / FPS
        xc, yc = inverse(depth_orc, X, Y, t)
        dx, dy = sway(xc, yc, t)
        xc, yc = xc - dx, yc - dy
        ac = bilinear(orc, xc, yc)
        xb, yb = inverse(depth_rock, X, Y, t)
        # La pluma del bote va en la capa de la roca.
        bx, by = sway(xb, yb, t)
        jar = (xb > 2100) & (yb > 1180)
        xb, yb = xb - bx * jar, yb - by * jar
        ab = bilinear(rock, xb, yb)
        xa, ya = inverse(ground, X, Y, t)

        out = np.zeros((X.size, 3), F32)
        i = np.flatnonzero((ab < 0.999) & (ac < 0.999))
        out[i] = bicubic(far, xa[i], ya[i])
        i = np.flatnonzero((ab > 0.001) & (ac < 0.999))
        out[i] += (bicubic(near, xb[i], yb[i]) - out[i]) * ab[i][:, None]
        i = np.flatnonzero(ac > 0.001)
        out[i] += (bicubic(img, xc[i], yc[i]) - out[i]) * ac[i][:, None]
        out = np.clip(out, 0, 1).reshape(OH, OW, 3)

        # Arena arrastrada a ras de suelo.
        a = np.roll(haze_a, int(t * 170), 1)
        b = np.roll(haze_b, int(t * 290), 1)
        haze = (low * smooth((a * 0.65 + b * 0.35 - 0.42) / 0.4) * 0.17)[..., None]
        out += haze * (np.array([0.82, 0.60, 0.42], F32) - out)
        dust.add(out, t)

        # Luz: el sol respira y la tarde se calienta un poco.
        sun_i = np.argmin((xa[::7] - SUN[0]) ** 2 + (ya[::7] - SUN[1]) ** 2) * 7
        sx, sy = X[sun_i], Y[sun_i]
        d = ((np.arange(OW, dtype=F32)[None, :] - sx) ** 2 + (np.arange(OH, dtype=F32)[:, None] - sy) ** 2)
        pulse = 0.5 + 0.35 * np.sin(2 * np.pi * 0.23 * t) + 0.15 * np.sin(2 * np.pi * 0.61 * t + 1)
        glow = (np.exp(-d / 90.0 ** 2) * 0.10 + np.exp(-d / 520.0 ** 2) * 0.055) * (0.35 + pulse)
        out += glow[..., None].astype(F32) * np.array([1.0, 0.72, 0.38], F32) * (1 - out)
        e = camera(t)[0]
        exposure = 1.0 + 0.022 * np.sin(2 * np.pi * 0.17 * t + 0.7) - 0.03 * e
        out *= exposure * np.array([1 + 0.020 * e, 1.0, 1 - 0.035 * e], F32)

        grain = np.random.default_rng(1000 + n).random((OH, OW, 1), dtype=F32) - 0.5
        data = (np.clip(out + grain / 255.0, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes()
        if out_video:
            out_video.stdin.write(data)
        else:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}",
                            "-i", "-", os.path.join(target, f"f{n:03d}.png")], input=data, check=True)
        if n % 30 == 0:
            print("fotograma", n, flush=True)
    if out_video:
        out_video.stdin.close()
        if out_video.wait():
            sys.exit("ffmpeg falló")


main()
