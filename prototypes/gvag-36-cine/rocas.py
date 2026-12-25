"""Talla las letras como acantilados: campo de distancia en 3D (estratos, bloques, grietas, base comida por el mar) y su malla.

python3 (el de Blender, trae numpy) rocas.py contornos.json ALTURAS.raw(2048x2048 gray16) SALIDA.npz [vóxel en metros]
Unidades: metros. El nombre va centrado en x=0, la cara mira a -y, el agua está en z=0."""
import json
import sys
import time
from multiprocessing import Pool

import numpy as np

K, BASE, HONDO = 0.04, 10.0, 26.0      # metros por unidad de la tipografía; altura de la línea base; grueso de las letras
TRACK = 55                            # aire extra entre letras, en unidades de la tipografía
D = json.load(open(sys.argv[1]))
LETRAS = [int(c) for c in sys.argv[5]] if len(sys.argv) > 5 else range(9)
VOX = float(sys.argv[4]) if len(sys.argv) > 4 else 0.35
R = np.random.default_rng(36)
LAT = R.uniform(-1, 1, (64, 64, 64)).astype(np.float32)
HASH = R.uniform(0, 1, 65536).astype(np.float32)
BOUNDS = np.cumsum(np.r_[-20, R.choice([1.3, 2.4, 4.0, 6.0, 9.0], 60, p=[.18, .22, .25, .2, .15])]).astype(np.float32)
TEX = (np.fromfile(sys.argv[2], "<u2").reshape(2048, 2048) / 65535).astype(np.float32)
TEX = (TEX - TEX.mean()) / TEX.std()
WIDTH = D["ancho"] + TRACK * 8


def vnoise(x, y, z):
    """Ruido de valor en 3D, suave y repetible."""
    i = [np.floor(c).astype(np.int32) for c in (x, y, z)]
    f = [c - j for c, j in zip((x, y, z), i)]
    f = [t * t * t * (t * (t * 6 - 15) + 10) for t in f]
    a = [(j & 63, (j + 1) & 63) for j in i]
    out = 0
    for p in (0, 1):
        for q in (0, 1):
            c0, c1 = LAT[a[0][p], a[1][q], a[2][0]], LAT[a[0][p], a[1][q], a[2][1]]
            out = out + (f[0] if p else 1 - f[0]) * (f[1] if q else 1 - f[1]) * (c0 + (c1 - c0) * f[2])
    return out


def fbm(p, size, octs, gain=0.5, off=0.0, ridged=False):
    out, amp, k = 0, 1.0, 1 / size
    for o in range(octs):
        n = vnoise(p[0] * k + off + 7.3 * o, p[1] * k + 3.1 * o + off, p[2] * k + 11.7 * o)
        out = out + amp * (1 - 2 * np.abs(n) if ridged else n)
        amp *= gain
        k *= 2.03
    return out


def h(*ints):
    v = 0
    for m, i in zip((73856093, 19349663, 83492791, 2654435), ints):
        v = v ^ (i.astype(np.int64) * m)
    return HASH[(v ^ (v >> 13)) & 65535]


def ID(u, du):
    return np.floor(u + du).astype(np.int32)


def cells(u, v, g):
    """Bloques: Voronoi en planta. Distancia a la junta y un valor por bloque."""
    iu, iv = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    f1 = np.full(u.shape, 9.0, np.float32)
    f2 = f1.copy()
    val, du, dv = np.zeros_like(f1), np.zeros_like(f1), np.zeros_like(f1)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            cu, cv = iu + a, iv + b
            pu, pv = cu + 0.05 + 0.9 * h(cu, cv, g) - u, cv + 0.05 + 0.9 * h(cv, cu, g + 9) - v
            d = np.hypot(pu, pv).astype(np.float32)
            new = d < f1
            f2 = np.where(new, f1, np.minimum(f2, d))
            val = np.where(new, h(cu, cv, g + 77), val)
            du, dv = np.where(new, pu, du), np.where(new, pv, dv)
            f1 = np.where(new, d, f1)
    # cada bloque, con su cara inclinada: facetas y no ladrillos
    return f2 - f1, val, du * (h(ID(u, du), ID(v, dv), g + 5) - 0.5) + dv * (h(ID(v, dv), ID(u, du), g + 6) - 0.5)


def sdf2(rings, X, Z):
    """Distancia con signo al contorno, negativa dentro."""
    best = np.full(X.shape, 1e9, np.float32)
    inside = np.zeros(X.shape, bool)
    for r in rings:
        r = np.array(r, np.float32)
        for (ax, az), (bx, bz) in zip(r, np.roll(r, -1, 0)):
            dx, dz = bx - ax, bz - az
            n = dx * dx + dz * dz
            if n == 0:
                continue
            t = np.clip(((X - ax) * dx + (Z - az) * dz) / n, 0, 1)
            best = np.minimum(best, (X - ax - t * dx) ** 2 + (Z - az - t * dz) ** 2)
            c = (az > Z) != (bz > Z)
            if dz:
                inside ^= c & (X < ax + (Z - az) / dz * dx)
    return np.where(inside, -1, 1) * np.sqrt(best)


def bil(img, u, v):
    i, j = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    a, b = u - i, v - j
    H, W = img.shape
    return ((img[j % H, i % W] * (1 - a) + img[j % H, (i + 1) % W] * a) * (1 - b)
            + (img[(j + 1) % H, i % W] * (1 - a) + img[(j + 1) % H, (i + 1) % W] * a) * b)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def field(p, flat, rough):
    """p = x, y, z; flat(x, z) = distancia al contorno; devuelve distancia y hondura de grieta."""
    x, y, z = p
    n1, n2 = fbm(p, 9, 3), fbm(p, 9, 3, off=31.0)
    s2 = flat(x + 0.35 * n1, np.maximum(z + 0.35 * n2, BASE + 1.0))
    dy = np.abs(y) - HONDO / 2
    s = z + 0.10 * x + 0.16 * y + 2.4 * vnoise(x / 30, y / 30, z / 50) + 0.25 * n1
    layer = np.searchsorted(BOUNDS, s).astype(np.int32)
    ds = np.minimum(np.abs(s - BOUNDS[np.clip(layer, 0, 60)]), np.abs(s - BOUNDS[np.clip(layer - 1, 0, 60)]))
    grp = layer // 3
    w = fbm(p, 16, 2, off=5.0) * 1.5
    a, b = 0.90 * x + 0.34 * y + 0.10 * z + w, -0.34 * x + 0.94 * y + 0.12 * z + w
    e1, v1, t1 = cells(a / 11.0, b / 8.5, grp)
    e2, v2, t2 = cells(a / 4.8 + 40, b / 4.0, layer)
    bed = HASH[(layer * 7919) & 65535]
    front = 2.2 * (fbm(p, 26, 2, off=9.0) * 0.5 + 0.4) + 3.0 * v1 + 1.5 * t1 + 0.8 * v2 * (v1 > 0.3) + 0.5 * t2 + 0.6 * bed
    # donde la letra se estrecha, menos bocado al borde: el nombre se lee
    edge = 0.55 * (v1 - 0.55) + 0.3 * (v2 - 0.6) + 0.35 * (bed - 0.55) + 0.5 * t1 + 0.2 * t2
    top = step(BASE + 58, BASE + 64, z)
    edge = edge + top * (1.1 * fbm(p, 6, 2, off=77.0) + 0.3)
    q = np.maximum(s2 + edge, dy + np.maximum(front, 0))
    vert = np.exp(-(e1 / 0.055) ** 2) * (0.35 + 0.9 * v2) + 0.55 * np.exp(-(e2 / 0.07) ** 2) * (v1 > 0.35)
    # las grietas se abren y se cierran: nada de cuadrícula
    fade1, fade2 = step(-0.15, 0.5, fbm(p, 15, 2, off=41.0)), step(-0.1, 0.5, fbm(p, 11, 2, off=59.0))
    crack = 1.5 * vert * fade1 + 0.9 * np.exp(-(ds / 0.24) ** 2) * (0.25 + bed) * fade2
    d = q + crack - 0.05 * fbm(p, 3.2, 3, 0.55, ridged=True)
    # el mar: muesca a la altura de las olas y escombro por debajo
    d = d + 0.9 * step(1.5, 3.0, z) * (1 - step(4.0, 7.5, z)) * (0.6 + 0.5 * n2)
    d = d - (1 - step(-1.5, 2.6, z)) * (2.0 + 2.2 * fbm(p, 6, 3, ridged=True, off=3.0))
    return d, crack


def nets(F, org, vox):
    """Surface nets: un vértice por celda cruzada, un cuadro por arista cruzada."""
    S = F < 0
    nx, ny, nz = F.shape
    acc = np.zeros((nx - 1, ny - 1, nz - 1, 3), np.float32)
    cnt = np.zeros((nx - 1, ny - 1, nz - 1), np.float32)
    sl = lambda o, n: slice(o, n - 1 + o)
    C = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    for c in C:
        for ax in range(3):
            if c[ax]:
                continue
            e = list(c)
            e[ax] = 1
            A = F[sl(c[0], nx), sl(c[1], ny), sl(c[2], nz)]
            B = F[sl(e[0], nx), sl(e[1], ny), sl(e[2], nz)]
            m = (A < 0) != (B < 0)
            t = A[m] / (A[m] - B[m])
            for k in range(3):
                acc[..., k][m] += c[k] + (t if k == ax else 0)
            cnt[m] += 1
    on = cnt > 0
    idx = np.full(on.shape, -1, np.int64)
    idx[on] = np.arange(on.sum())
    V = (np.argwhere(on) + acc[on] / cnt[on][:, None]) * vox + org
    Q = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        a = np.moveaxis(S, ax, 0)
        m = np.moveaxis(a[:-1] != a[1:], 0, ax)
        P = np.argwhere(m)
        P = P[(P[:, u] > 0) & (P[:, v] > 0) & (P[:, u] < idx.shape[u]) & (P[:, v] < idx.shape[v])]
        def at(du, dv):
            q = P.copy()
            q[:, u] -= du
            q[:, v] -= dv
            return idx[q[:, 0], q[:, 1], q[:, 2]]
        q = np.stack([at(1, 1), at(0, 1), at(0, 0), at(1, 0)], 1)
        flip = ~S[P[:, 0], P[:, 1], P[:, 2]]
        q[flip] = q[flip][:, ::-1]
        Q.append(q)
    return V.astype(np.float32), np.concatenate(Q)


def normals(V, Q):
    n = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]])
    N = np.stack([np.bincount(Q.ravel(), np.repeat(n[:, k], 4), len(V)) for k in range(3)], 1)
    return (N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]).astype(np.float32)


def carve(i):
    t = time.time()
    L = D["letras"][i]
    x0 = (L["x"] + TRACK * i - WIDTH / 2) * K
    rings = [[(x * K + x0, z * K + BASE) for x, z in r] for r in L["contornos"]]
    xs = [p[0] for r in rings for p in r]
    lo = np.array([min(xs) - 5, -HONDO / 2 - 6, -5.0])
    hi = np.array([max(xs) + 5, HONDO / 2 + 6, BASE + 68])
    gx, gz = np.arange(lo[0] - 3, hi[0] + 3, 0.2), np.arange(lo[2] - 3, hi[2] + 3, 0.2)
    G = sdf2(rings, *np.meshgrid(gx, gz)).astype(np.float32)
    flat = lambda x, z: bil(G, np.clip((x - gx[0]) / 0.2, 0, len(gx) - 2), np.clip((z - gz[0]) / 0.2, 0, len(gz) - 2))
    ax = [np.arange(a, b, VOX, dtype=np.float32) for a, b in zip(lo, hi)]
    X, Y, Z = np.meshgrid(*ax, indexing="ij")
    rough = np.maximum(flat(X, np.maximum(Z, BASE + 1)), np.abs(Y) - HONDO / 2)
    F = np.where(rough > 0, 9.0, -9.0).astype(np.float32)
    m = (rough < 7.5) & (rough > -11.0)
    F[m] = field((X[m], Y[m], Z[m]), flat, rough[m])[0]
    F[:, :, 0] = F[0] = F[-1] = 9
    F[:, 0] = F[:, -1] = 9
    V, Q = nets(F, lo, VOX)
    # detalle fino: el relieve escaneado de la roca, proyectado por los tres ejes, en dos tamaños
    N = normals(V, Q)
    W = np.abs(N) ** 4
    W /= W.sum(1)[:, None]
    disp = 0
    for size, amp in ((38.0, 0.36), (13.0, 0.10)):
        k = 2048 / size
        P = V * k + 311 * i
        disp = disp + amp * (W[:, 0] * bil(TEX, P[:, 1], -P[:, 2]) + W[:, 1] * bil(TEX, P[:, 0], -P[:, 2]) + W[:, 2] * bil(TEX, P[:, 0], P[:, 1]))
    V = V + N * disp[:, None]
    crack = field((V[:, 0], V[:, 1], V[:, 2]), flat, None)[1]
    print(L["c"], len(V), f"{time.time() - t:.1f}s", flush=True)
    return V.astype(np.float32), Q.astype(np.int32), crack.astype(np.float32)


if __name__ == "__main__":
    with Pool(2) as pool:
        res = pool.map(carve, LETRAS, chunksize=1)
    out = {}
    for i, (V, Q, c) in zip(LETRAS, res):
        out |= {f"v{i}": V, f"q{i}": Q, f"c{i}": c}
    np.savez(sys.argv[3], **out)
