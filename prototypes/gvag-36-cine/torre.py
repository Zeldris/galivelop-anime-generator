"""La Torre de Hércules, en piezas sueltas y sin Blender: vértices, caras y material de cada una. Proporciones de `escenas/faro/torre.py` (GVAG-38), medidas en fotos, en lados del cuerpo cuadrado.

La lámpara manda: su sitio lo pone plano.py, y de ella y de la plataforma sale el tamaño. La barca va siempre por la misma recta, así que la torre siempre se ve desde el mismo lado:
dos caras del cuerpo, una más de frente que otra, y el pináculo a la derecha de la linterna."""
import math

import numpy as np

import plano as P0

PIE = 5.6                                          # lo alto de la plataforma
CUERPO, SEGUNDO, TERCERO, LAMPARA = 2.80, 0.80, 0.36, 0.145
L = (P0.LAMPARA_Z - PIE) / (CUERPO + SEGUNDO + TERCERO + LAMPARA)
z_ = lambda lados: PIE + lados * L
HACIA = math.atan2(P0.CAM[0] - P0.FARO[0], -(P0.CAM[1] - P0.FARO[1]))      # hacia dónde cae la barca
GIRO = HACIA + math.radians(38)
T1, T2, GAL = z_(CUERPO), z_(CUERPO + SEGUNDO), z_(CUERPO + SEGUNDO + TERCERO)
A1, A2, A3, RG = 0.5 * L, 0.39 * L, 0.225 * L, 0.26 * L                    # apotemas
RL, CRISTAL = 0.15 * L, GAL + 0.235 * L                                    # linterna: radio y lo alto del cristal
PLAT = 32.40 / 11.75 / 2 * L
PASO = 0.52 * L
SUBE = PASO / 4
VW, VH = 0.145 * L, 0.25 * L
ABIERTAS = (((1, 0), (1, 1), (0, 1), (0, 1), (1, 1)), ((0, 0), (0, 1), (0, 0), (0, 1), (0, 1)), ((0, 0), (0, 1), (0, 0), (0, 1), (0, 1)), ((0, 0), (1, 0), (0, 1), (0, 1), (1, 0)))
ENCENDIDAS = {(0, 1, 1), (0, 3, 1), (3, 2, 1), (3, 1, 0)}                      # cara, fila desde arriba y columna: las que tienen luz dentro
_der, _fondo = np.array([math.cos(HACIA), math.sin(HACIA)]), np.array([-math.sin(HACIA), math.cos(HACIA)])      # a la derecha de quien mira, y hacia detrás de la torre


def sitio(der, fondo):
    return P0.FARO[:2] + (der * _der + fondo * _fondo) * L


def en_cara(c, u, lejos, z, giro=GIRO):
    a = giro + c * math.pi / 2
    return P0.FARO[0] + lejos * math.sin(a) + u * math.cos(a), P0.FARO[1] - lejos * math.cos(a) + u * math.sin(a), z


def anillo(z, a, d):
    """Los ocho vértices de un prisma: a, apotema de las caras; d, la de las esquinas (√2 a en el cuadrado)."""
    v = d * math.sqrt(2) - a
    return [en_cara(c, u, a, z) for c in range(4) for u in (-v, v)]


def anillos(R, tapas=True):
    n, V = len(R[0]), [p for r in R for p in r]
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(R) - 1) for i in range(n)]
    return V, F + ([tuple(range(n - 1, -1, -1)), tuple(range((len(R) - 1) * n, len(R) * n))] if tapas else [])


def torno(perfil, centro=None, lados=64, tapas=True, giro=0.0):
    x, y = P0.FARO[:2] if centro is None else centro
    return anillos([[(x + r * math.sin(giro + i / lados * math.tau), y - r * math.cos(giro + i / lados * math.tau), z) for i in range(lados)] for r, z in perfil], tapas)


def bloque(c, atras, delante, giro=GIRO):
    """Cuatro (u, lejos, z) detrás y cuatro delante, en el sentido contrario al reloj."""
    return [en_cara(c, *p, giro) for p in (*atras, *delante)], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]


def caja(c, plano, u, z0, z1, ancho, sale, entra=0.1):
    q = ((u - ancho / 2, z0), (u + ancho / 2, z0), (u + ancho / 2, z1), (u - ancho / 2, z1))
    return bloque(c, *[[(x, l, z) for x, z in q] for l in (plano - entra, plano + sale)])


def alero(a, z, alto, vuelo, k):
    """Cornisa de dos escalones que acaba en z."""
    return [anillo(zz, aa, aa * k) for zz, aa in ((z - alto, a), (z - alto * .8, a + vuelo * .35), (z - alto * .5, a + vuelo * .45), (z - alto * .42, a + vuelo), (z, a + vuelo))]


def ventanas():
    """(cara, fila desde arriba, columna, u, z de abajo, z de arriba): entre línea y línea de la banda."""
    out = []
    for c in range(4):
        for col, t in enumerate((0.31, 0.67)):
            s = []
            for k in range(-4, 8):
                z = z_(0.16) + SUBE * (c - 3 + t) + PASO * k + PASO / 2
                a, b = max(z - VH / 2, z_(0.012)), z + VH / 2
                if b - a > 0.6 * VH and b < z_(2.62):
                    s.append((a, b))
            out += [(c, len(s) - 1 - i, col, (2 * t - 1) * A1, a, b) for i, (a, b) in enumerate(s)]
    return out


def pared(c, H, z0, z1):
    """Una cara del cuerpo con sus huecos de verdad: el muro, y lo que se hunde cada ventana. H = (u, ancho, z0, z1, hondo)."""
    us = sorted({-A1, A1, *(u + s * w / 2 for u, w, *_ in H for s in (-1, 1))})
    zs = sorted({z0, z1, *(z for h in H for z in h[2:4])})
    V, F = [], []

    def cuadro(p):
        F.append(tuple(range(len(V), len(V) + 4)))
        V.extend(en_cara(c, *q) for q in p)
    for a, b in zip(us, us[1:]):
        for p, q in zip(zs, zs[1:]):
            m, n = (a + b) / 2, (p + q) / 2
            if not any(abs(m - u) < w / 2 and h0 < n < h1 for u, w, h0, h1, _ in H):
                cuadro([(a, A1, p), (b, A1, p), (b, A1, q), (a, A1, q)])
    for u, w, a, b, d in H:
        l, r, f = u - w / 2, u + w / 2, A1 - d
        cuadro([(l, A1, a), (l, f, a), (l, f, b), (l, A1, b)])
        cuadro([(r, f, a), (r, A1, a), (r, A1, b), (r, f, b)])
        cuadro([(l, A1, a), (r, A1, a), (r, f, a), (l, f, a)])
        cuadro([(l, f, b), (r, f, b), (r, A1, b), (l, A1, b)])
        cuadro([(l, f, a), (r, f, a), (r, f, b), (l, f, b)])
    return V, F


def faldon(pasos=14):
    """De cuadrado a octógono: las caras se abren abajo y en cada esquina queda una cuña de piedra."""
    fuera, canto, centro, R = A1 * 1.03, A2 * math.tan(math.pi / 8), A2 / math.sqrt(2), []
    for j in range(pasos + 1):
        t, z = j / pasos, T1 - 0.05 + j / pasos * 0.43 * L
        cara, lomo = A2 + (fuera - A2) * max(1 - 1.5 * t, 0) ** 2, centro + (fuera - centro) * (1 - t) ** 1.6
        pie = canto + (centro - canto) * t, cara + (centro - cara) * t
        R.append([en_cara(c, u, l, z) for c in range(4) for u, l in ((-canto, cara), (canto, cara), pie, (lomo, lomo), pie[::-1])])
    return R


def barra(p, q, w):
    p, q = np.array(p, float), np.array(q, float)
    d = (q - p) / np.linalg.norm(q - p)
    a = np.cross(d, (0, 0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0, 0))
    a = a / np.linalg.norm(a)
    b = np.cross(d, a)
    return [tuple(o + (sa * a + sb * b) * w) for o in (p, q) for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]


def piezas():
    """Todo lo que no es luz: (nombre, vértices, caras, material, ángulo de canto vivo)."""
    k2, H, out = math.sqrt(2), {c: [] for c in range(4)}, []
    pon = lambda n, g, m, s=30: out.append((n, *g, m, s))
    esq = lambda z, a: anillo(z, a, a)
    pon("plataforma", anillos([esq(-1, PLAT + .5), esq(1.5, PLAT + .25), esq(PIE - .5, PLAT), esq(PIE - .45, PLAT + .18), esq(PIE, PLAT + .18)]), "muro")
    pon("murete", anillos([esq(PIE - .1, PLAT + .1), esq(PIE + .85, PLAT + .1), esq(PIE + .85, PLAT - .3), esq(PIE - .1, PLAT - .3)], False), "muro")
    for c, fila, col, u, a, b in ventanas():
        ab = ABIERTAS[c][fila][col]
        H[c].append((u, VW * .74, a + VW * .13, b - VW * .13, 1.0 if ab else 0.28))
        g = VW * .13
        for q in ((u - VW / 2 + g / 2, a, b, g), (u + VW / 2 - g / 2, a, b, g), (u, a, a + g, VW), (u, b - g, b, VW)):      # marco
            pon("marco", caja(c, A1, *q, 0.07), "sillar")
        pon("dintel", caja(c, A1, u, b, b + .14, VW + .25, 0.24), "sillar")
        if ab:
            w, z0, z1 = VW * .74, a + g, b - g
            pon("vano", caja(c, A1 - .62, u, z0, z1, w, 0.02, .02), "ventana" if (c, fila, col) in ENCENDIDAS else "vidrio")
            for q in ((u, z0, z1, .06), (u - w / 2 + .04, z0, z1, .08), (u + w / 2 - .04, z0, z1, .08), *((u, z0 + (z1 - z0) * t - .03, z0 + (z1 - z0) * t + .03, w) for t in (.02, .35, .68, .98))):
                pon("carpinteria", caja(c, A1 - .60, *q, 0.05, .01), "hierro")
    top = T1 - 0.05 * L
    for c in range(4):
        pon("cuerpo", pared(c, H[c], PIE - .5, top), "torre", None)
        for k in range(-4, 8):                             # la banda: una hélice que sube hacia la derecha y dobla las esquinas a inglete
            z = z_(0.16) + SUBE * (c - 3) + PASO * k
            t0, t1 = max((PIE + .4 - z) / SUBE, 0), min((top - .4 - z) / SUBE, 1)
            if t1 - t0 > .02:
                pon("banda", bloque(c, *[[((2 * t - 1) * l, l, z + SUBE * t + d) for t, d in ((t0, -.11), (t1, -.11), (t1, .11), (t0, .11))] for l in (A1 - .05, A1 + .13)]), "sillar")
    pon("cornisa", anillos(alero(A1, T1, .05 * L, .075 * L, k2)), "sillar")
    pon("faldon", anillos(faldon()), "torre", 25)
    pon("segundo", anillos([esq(T1 - .1, A2), *alero(A2, T2, .075 * L, .05 * L, 1)]), "torre")
    pon("tercero", anillos([esq(T2 - .1, A3), *alero(A3, GAL - .14, .05 * L, .02 * L, 1)]), "torre")
    pon("galeria", anillos([esq(GAL - .14, RG), esq(GAL, RG)]), "sillar")
    for c, ab in enumerate((1, 0, 1, 1)):
        for pl, w, a, b in ((A2, .13 * L, T1 + .285 * L, T1 + .515 * L), (A3, .09 * L, T2 + .095 * L, T2 + .245 * L)):
            g = w * .14
            for q in ((-w / 2 + g / 2, a, b, g), (w / 2 - g / 2, a, b, g), (0, a, a + g, w), (0, b - g, b, w)):
                pon("marco", caja(c, pl, *q, 0.09), "sillar")
            pon("dintel", caja(c, pl, 0, b, b + .12, w + .2, .2), "sillar")
            pon("vano", caja(c, pl, 0, a + g, b - g, w - 2 * g, .012), "vidrio" if ab else "torre")
    zc = CRISTAL + .12
    x = [(RL, CRISTAL), (RL + .12, CRISTAL), (RL + .12, zc)] + [(RL * math.cos(a), zc + .095 * L * math.sin(a)) for a in np.linspace(0, 1.4, 12)]
    pon("cupula", torno(x + [(.13, zc + .10 * L), (.13, zc + .11 * L), (.21, zc + .127 * L), (.13, zc + .145 * L), (.01, zc + .16 * L)]), "cupula", 35)
    p = sitio(.26, .10)
    b0, b1, zp = .068 * L, .033 * L, z_(4.57)              # pináculo: un cono de piedra con anillos
    perf = [(b0, T2 - .1), (b0, T2 + .1)]
    for t in np.linspace(.12, .94, 7):
        r, z = b0 + (b1 - b0) * t, T2 + (zp - T2) * t
        perf += [(r, z - .07), (r + .06, z - .05), (r + .06, z + .05), (r - .01, z + .07)]
    pon("pinaculo", torno(perf + [(b1, zp - .24), (b1 * .6, zp - .07), (.01, zp)], p, 24), "sillar", 40)
    pon("pararrayos", barra((*p, zp - .2), (*p, z_(4.70)), .035), "hierro")
    r, z = .085 * L, T2 + .16 * L
    pon("garita", torno([(r, T2 - .1), (r, z), (r * 1.3, z + .1), (r * 1.3, z + .2)] + [(r * math.cos(a), z + .2 + .065 * L * math.sin(a)) for a in np.linspace(0, 1.45, 9)], sitio(-.17, -.25), 24), "sillar", 40)
    r, z = .24 * L, PIE + .17 * L
    pon("caseta", torno([(r, PIE - .1), (r, z), (r * 1.12, z + .08), (r * 1.12, z + .24), (.05, z + .1 * L)], sitio(-1.0, -.12), 4, giro=GIRO + math.pi / 4), "muro")
    q, h_ = RG - .06, .096 * L
    pon("baranda", torno([(q + .035 * math.cos(a), GAL + h_ + .035 * math.sin(a)) for a in np.linspace(0, math.tau, 9)], None, 64, False), "baranda", 60)
    pon("baranda", torno([(q + .02 * math.cos(a), GAL + h_ * .55 + .02 * math.sin(a)) for a in np.linspace(0, math.tau, 7)], None, 64, False), "baranda", 60)
    polar = lambda r, a, z: (P0.FARO[0] + r * math.sin(a), P0.FARO[1] - r * math.cos(a), z)
    for i in range(24):
        a = (i + .5) / 24 * math.tau
        pon("baranda", barra(polar(q, a, GAL), polar(q, a, GAL + h_), .022), "baranda", None)
    for i in range(10):
        a, a2 = (i + .35) / 10 * math.tau, (i + 1.35) / 10 * math.tau
        pon("montante", barra(polar(RL, a, GAL), polar(RL, a, CRISTAL), .04), "baranda", None)
        for h in (.33, .67):
            pon("montante", barra(polar(RL, a, GAL + h * (CRISTAL - GAL)), polar(RL, a2, GAL + h * (CRISTAL - GAL)), .022), "baranda", None)
    pon("zocalo", torno([(RL + .06, GAL - .05), (RL + .06, GAL + .35), (RL - .1, GAL + .35)], None, 48, False), "hierro", 30)
    return out


if __name__ == "__main__":
    P = piezas()
    V = np.array([v for p in P for v in p[1]])
    print("lado", round(L, 2), "piezas", len(P), "vértices", len(V), "de", V.min(0).round(1), "a", V.max(0).round(1), "cristal de", round(GAL, 1), "a", round(CRISTAL, 1))
    print("ventanas", [(c, f, k) for c, f, k, *_ in ventanas()])
    print("la luz libra la galería hasta", round(math.degrees(math.atan2(P0.LAMPARA_Z - GAL, RG)), 1), "° por debajo y la cúpula hasta", round(math.degrees(math.atan2(CRISTAL - P0.LAMPARA_Z, RL)), 1), "° por arriba")
