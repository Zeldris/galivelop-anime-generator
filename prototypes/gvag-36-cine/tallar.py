"""Talla el nombre en mármol: campo de distancia en 3D (cara labrada, cantos rotos, bancos de cantera, grietas) y su malla.

python3 (el de Blender, trae numpy) tallar.py DESCARGAS SALIDA.npz [vóxel en metros] [piezas, p. ej. 039]
Piezas 0 a 8, las letras; 9, la piedra redonda del punto; 10 a 13, bloques caídos. Cada una en su sitio propio: x centrada, la cara mira a -y, z desde el agua."""
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plano as P

DAT, VOX = sys.argv[1], float(sys.argv[3]) if len(sys.argv) > 3 else 0.3
PIEZAS = [int(c, 16) for c in sys.argv[4]] if len(sys.argv) > 4 else list(range(14))
R = np.random.default_rng(36)
LAT = R.uniform(-1, 1, (64, 64, 64)).astype(np.float32)
HASH = R.uniform(0, 1, 65536).astype(np.float32)


def alturas(a):
    t = (np.fromfile(f"{DAT}/{a}/alturas_1k.raw", "<u2").reshape(1024, 1024) / 65535).astype(np.float32)
    return (t - t.mean()) / t.std()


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
    for m, i in zip((73856093, 19349663, 83492791, 26544357), ints):
        v = v ^ (np.asarray(i).astype(np.int64) * m)
    return HASH[(v ^ (v >> 13)) & 65535]


def cells3(u, v, w, g):
    """Bloques en 3D (Voronoi): distancia a la junta, un valor por bloque y su cara, plana e inclinada."""
    b = [np.floor(c).astype(np.int32) for c in (u, v, w)]
    f1 = np.full(u.shape, 9.0, np.float32)
    f2, val, tilt = f1.copy(), np.zeros_like(f1), np.zeros_like(f1)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k in (-1, 0, 1):
                c = b[0] + i, b[1] + j, b[2] + k
                q = c[0] + 0.1 + 0.8 * h(*c, g) - u, c[1] + 0.1 + 0.8 * h(*c, g + 1) - v, c[2] + 0.1 + 0.8 * h(*c, g + 2) - w
                d = np.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2).astype(np.float32)
                new = d < f1
                f2 = np.where(new, f1, np.minimum(f2, d))
                f1 = np.where(new, d, f1)
                val = np.where(new, h(*c, g + 3), val)
                t = q[0] * (h(*c, g + 4) - 0.5) + q[1] * (h(*c, g + 5) - 0.5) + q[2] * (h(*c, g + 6) - 0.5)
                tilt = np.where(new, t, tilt).astype(np.float32)
    return f2 - f1, val, tilt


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


def caracter(i):
    """Lo que hace distinta a cada pieza: buzamiento de los bancos, su grueso y el sitio del ruido."""
    r = np.random.default_rng(360 + i)
    b = np.cumsum(np.r_[-40, r.choice([2.2, 4.0, 7.0, 11.0, 15.0], 40, p=[.14, .22, .28, .22, .14])]).astype(np.float32)
    return dict(dip=(r.uniform(-0.28, 0.28), r.uniform(-0.25, 0.25)), bancos=b, off=r.uniform(-300, 300, 3).astype(np.float32), g=1000 * (i + 1),
                bloque=r.uniform(8.5, 13.0), roto=r.uniform(0.8, 1.25), giro=r.uniform(-0.5, 0.5))


def field(p, flat, C, frente, punto=False):
    """p = x, y, z; flat(x, z) = distancia al contorno; frente = y de la cara. Devuelve distancia y hondura de grieta."""
    x, y, z = p
    o = [c + k for c, k in zip(p, C["off"])]
    n1 = fbm(o, 14, 2)
    dentro = y - frente                                   # metros por detrás de la cara
    raw = step(1.0, 9.0, dentro)                          # la cara, limpia; hacia atrás, el corte en bruto
    ca, sa = math.cos(C["giro"]), math.sin(C["giro"])
    a, b = o[0] * ca + o[1] * sa, -o[0] * sa + o[1] * ca
    s = z + C["dip"][0] * x + C["dip"][1] * y + 0.7 * n1  # bancos de cantera: planos, casi rectos
    B = C["bancos"]
    ly = np.clip(np.searchsorted(B, s), 1, len(B) - 1).astype(np.int32)
    ds = np.minimum(s - B[ly - 1], B[ly] - s)
    bed = h(ly, ly * 0 + C["g"])
    S = C["bloque"]
    e1, v1, t1 = cells3(a / S, b / S, s / (S * 1.25), C["g"])
    e2, v2, t2 = cells3(a / 4.3, b / 4.3, s / 5.2, C["g"] + 50)
    e3, v3, t3 = cells3(a / 1.9, b / 1.9, s / 2.0, C["g"] + 90)
    s2 = flat(x + 0.12 * n1, np.maximum(z, P.BASE + 0.8) if not punto else z)
    # canto: junto a la cara respeta la letra; detrás crece y se quiebra
    k = C["roto"]
    lado = (0.35 * (v1 - 0.45) + 0.6 * t1 + 0.35 * (v2 - 0.5)) * (1 - raw) + raw * k * (2.0 - 3.2 * v1 + 4.2 * t1 - 1.4 * (v2 - 0.5) + 1.2 * t2 - 0.9 * (bed - 0.3))
    lado = lado + 0.22 * t3 * (0.4 + raw)
    dl = s2 + lado
    if punto:
        dl = dl + np.where(y < 0, P.PANZA * np.abs(y / frente) ** 3, 7.0 * np.abs(y / frente) ** 2) + 0.9 * raw * n1       # canto rodado: panza en medio, y por detrás se cierra: así se ve el cielo por debajo
    # cara: grandes planos labrados, con saltos de menos de un metro entre bancos
    cara = 1.0 * v1 * (v1 > 0.45) + 0.7 * t1 + 0.7 * bed + 0.12 * t2 * (v2 > 0.6)
    if punto:
        cara = 0.10 * v1 + 0.12 * t1 + 0.05 * t2
    df = np.maximum(-dentro + cara, y + frente + 2.0 * t1 + 2.0 * v2)
    q = np.maximum(dl, df)
    # esquirlas: el canto de la cara, saltado a trozos en planos
    salto = 0.25 + 1.0 * step(0.5, 0.95, v2) + 2.2 * step(0.72, 0.98, v1) * k + 0.5 * step(0.6, 1.0, v3)
    if punto:
        salto = salto * 0.45 + 0.7
    q = np.maximum(q, (dl + df) * 0.7071 + salto + 0.6 * t2)
    abre1, abre2 = step(-0.1, 0.45, fbm(o, 19, 2, off=41.0)), step(0.0, 0.5, fbm(o, 12, 2, off=59.0))
    crack = 1.3 * np.exp(-(e1 / 0.030) ** 2) * abre1 * (0.12 + 0.88 * raw) + 0.28 * np.exp(-(e2 / 0.045) ** 2) * abre2 * raw
    crack = crack + 0.9 * np.exp(-(ds / 0.20) ** 2) * step(0.35, 0.8, bed) * (0.25 + 0.45 * abre2 + 0.3 * raw)
    if punto:
        crack = crack * (0.25 + 0.75 * raw)
    d = q + crack
    if not punto:
        # al pie, escombro del propio mármol, y una muesca donde bate el mar
        d = d + 0.7 * step(1.0, 2.5, z) * (1 - step(3.5, 7.0, z)) * (0.6 + 0.5 * n1)
        d = d - (1 - step(-2.5, 1.8, z)) * (1.8 + 3.0 * v2 + 1.5 * t1)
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


def trazo(x, z):
    """Distancia a los trazos GV, en metros sobre la cara de la piedra."""
    best = np.full(x.shape, 1e9, np.float32)
    for t in P.TRAZOS:
        q = np.array([P.logo_m(*p) for p in t], np.float32)
        for (ax, az), (bx, bz) in zip(q, q[1:]):
            dx, dz = bx - ax, bz - az
            u = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
            best = np.minimum(best, np.hypot(x - ax - u * dx, z - az - u * dz))
    return best - 6 * P.KL


def en_rejilla(f, r, paso=0.06):
    """f(x, z) muestreada una vez en una rejilla fina y leída por interpolación."""
    g = np.arange(-r, r, paso, dtype=np.float32)
    T = f(*np.meshgrid(g, g)).astype(np.float32)
    return lambda x, z: bil(T, np.clip((x + r) / paso, 0, len(g) - 2), np.clip((z + r) / paso, 0, len(g) - 2))


SURCO = 2.3                      # hondura del grabado, metros


def pieza(i):
    """Contorno, caja y frente de cada pieza."""
    if i < 9:
        rs = P.anillos(i)
        xs, zs = [p[0] for r in rs for p in r], [p[1] for r in rs for p in r]
        return rs, (min(xs), max(xs), -5.0, max(zs)), P.HONDO, VOX
    if i == 9:
        r = P.PUNTO_R
        g = np.linspace(0, math.tau, 73)[:-1]
        k = r * (1 + 0.028 * np.sin(2 * g + 0.6) + 0.022 * np.sin(3 * g + 1) + 0.014 * np.sin(5 * g + 2) + 0.010 * np.sin(9 * g))
        return [list(zip(k * np.cos(g), k * np.sin(g)))], (-r, r, -r, r), 27.0, VOX * 0.6
    r = np.random.default_rng(i)
    w, t = 7.0, 9.0
    rs = [[(-w * r.uniform(.7, 1.1), -4), (w * r.uniform(.7, 1.1), -4), (w * r.uniform(.6, 1), t * r.uniform(.5, .8)), (w * r.uniform(-.2, .4), t), (-w * r.uniform(.5, 1), t * r.uniform(.4, .8))]]
    return rs, (-8, 8, -5, 10), 11.0, VOX


def carve(i):
    t = time.time()
    rings, (x0, x1, z0, z1), hondo, vox = pieza(i)
    C, frente, punto = caracter(i), -hondo / 2, i >= 9
    lo, hi = np.array([x0 - 6, frente - 2.5, z0 - (6 if punto else 0)]), np.array([x1 + 6, -frente + 5, z1 + 6])
    gx, gz = np.arange(lo[0] - 3, hi[0] + 3, 0.2), np.arange(lo[2] - 3, hi[2] + 3, 0.2)
    G = sdf2(rings, *np.meshgrid(gx, gz)).astype(np.float32)
    flat = lambda x, z: bil(G, np.clip((x - gx[0]) / 0.2, 0, len(gx) - 2), np.clip((z - gz[0]) / 0.2, 0, len(gz) - 2))
    ax = [np.arange(a, b, vox, dtype=np.float32) for a, b in zip(lo, hi)]
    F = np.empty([len(a) for a in ax], np.float32)
    corte = en_rejilla(trazo, 24.0) if i == 9 else None
    grab = lambda x, y, z: np.maximum(corte(x, z), y - (frente + SURCO + 0.4)) if i == 9 else None
    for n in range(0, len(ax[0]), 24):                    # por rebanadas: poca memoria
        X, Y, Z = np.meshgrid(ax[0][n:n + 24], ax[1], ax[2], indexing="ij")
        rough = np.maximum(flat(X, Z if punto else np.maximum(Z, P.BASE + 1)), np.abs(Y) - hondo / 2)
        f = np.where(rough > 0, 9.0, -9.0).astype(np.float32)
        m = (rough < (4.0 if i == 9 else 5.8)) & (rough > (-5.0 if i == 9 else -7.5))
        p = X[m], Y[m], Z[m]
        d = field(p, flat, C, frente, punto)[0]
        if i == 9:
            d = np.maximum(d, -grab(*p))
        f[m] = d
        F[n:n + 24] = f
    F[:, :, 0] = F[0] = F[-1] = F[:, 0] = F[:, -1] = F[:, :, -1] = 9
    V, Q = nets(F, lo, vox)
    del F
    # detalle: escaneos de acantilado de mármol, por los tres ejes; en la cara, el de roca lisa
    N = normals(V, Q)
    W = np.abs(N) ** 4
    W /= W.sum(1)[:, None]
    raw = step(0.5, 5.0, V[:, 1] - frente)
    disp = 0
    for T, size, amp in ((alturas("marble_cliff_06"), 27.0, 0.03 + 0.20 * raw), (alturas("marble_cliff_03"), 15.0, 0.02 + 0.09 * raw), (alturas("marble_rock_02"), 21.0, 0.10 * (1 - raw))):
        q = V * (1024 / size) + 311 * i
        disp = disp + amp * (W[:, 0] * bil(T, q[:, 1], -q[:, 2]) + W[:, 1] * bil(T, q[:, 0], -q[:, 2]) + W[:, 2] * bil(T, q[:, 0], q[:, 1]))
    surco = np.zeros(len(V), np.float32)
    if i == 9:
        e = corte(V[:, 0], V[:, 2])
        disp = disp * (0.35 + 0.65 * raw) * step(0.0, 1.2, np.where(raw < 0.5, e, 9))
        surco = np.where((e < 0.25) & (V[:, 1] < frente + 5), 1, 0).astype(np.float32)
    V = V + N * np.asarray(disp)[:, None]
    crack = np.concatenate([field(tuple(v.T), flat, C, frente, punto)[1] for v in np.array_split(V, max(1, len(V) // 200000))])
    print(i, len(V), f"{time.time() - t:.1f}s", flush=True)
    return i, V.astype(np.float32), Q.astype(np.int32), crack.astype(np.float32), raw.astype(np.float32), surco


if __name__ == "__main__":
    out = {}
    if os.path.exists(sys.argv[2]):                       # se rehacen solo las piezas pedidas
        z = np.load(sys.argv[2])
        out = {k: z[k] for k in z.files}
    with Pool(int(os.environ.get("GVAG_PROC", "3"))) as pool:
        for i, *a in pool.imap_unordered(carve, sorted(PIEZAS, key=lambda i: i != 9), chunksize=1):
            out |= {f"{n}{i}": v for n, v in zip("vqcrs", a)}
    np.savez(sys.argv[2], **out)
