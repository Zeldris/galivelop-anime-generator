"""La ola del final: una cinta con el perfil de la ola (crece, vuelca y se deshace en espuma) que cruza el nombre y llega a la barca. Sin Blender ni simulación.

Todo sale de un reloj propio, de EMPIEZA a ACABA, que reloj(t) saca del segundo t del vídeo: así cambia su ritmo (COMPAS) sin tocar su forma. Avanza hacia -y; q = metros por delante de la cresta, en alturas de ola. Sin argumentos, comprueba los números."""
import math
import os

import numpy as np

import plano as P0

EMPIEZA, ACABA = 12.2, 16.2
INICIO = 14.25 + 11 / 12                          # cuándo empieza en el vídeo; 11 fotogramas después que en la v3b
# el compás: (segundos de vídeo desde INICIO, reloj). La llegada, a menos de la mitad de velocidad que en ola-v1; la pared rota y el golpe, solo algo más lentos
COMPAS = [(0, 12.2), (1.3, 12.85), (2.6, 13.35), (3.8, 13.85), (5.2, 15.0), (5.6, 15.33), (20 / 3, ACABA)]
FINAL = INICIO + COMPAS[-1][0]
FRENO = 5.05, 5.75, 0.15                          # al pasar el islote pierde esos segundos, repartidos entre los dos primeros: el faro tarda más en quedar cubierto
BARCA = P0.CAM.copy()
T = np.arange(11.0, 17.0, 1 / 96)
X_I = P0.sitio(P0.LETRAS[3]["x"])[0]


def _curva(s, *kv):
    k = np.arange(-int(3 * s * 96), int(3 * s * 96) + 1) / 96
    g, n = np.exp(-0.5 * (k / s) ** 2), len(k) // 2
    return np.convolve(np.pad(np.interp(T, [a for a, _ in kv], [b for _, b in kv]), n, mode="edge"), g / g.sum(), "valid")


esc = lambda t, a, b: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))
_Y = _curva(0.14, (12.2, 330), (13.1, 165), (13.7, 88), (14.2, 28), (14.6, -34), (14.83, -62), (15.0, -78), (15.2, -92), (15.46, -111), (15.7, -128), (16.5, -160))
_H = _curva(0.12, (12.38, 0), (12.8, 66), (13.3, 116), (13.8, 134), (14.4, 138), (15.1, 158), (15.7, 158))


def pchip(tk, vk, t):
    """Curva por los puntos dados, sin pasarse de ninguno y sin saltos de velocidad; quieta fuera de ellos."""
    tk, vk = np.asarray(tk, float), np.asarray(vk, float)
    h, d = np.diff(tk), np.diff(vk) / np.diff(tk)
    m = np.zeros(len(tk))
    for i in range(1, len(tk) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    t = np.clip(t, tk[0], tk[-1])
    i = np.clip(np.searchsorted(tk, t, "right") - 1, 0, len(h) - 1)
    u = (t - tk[i]) / h[i]
    return vk[i] * (1 + 2 * u) * (1 - u) ** 2 + h[i] * m[i] * u * (1 - u) ** 2 + vk[i + 1] * u * u * (3 - 2 * u) + h[i] * m[i + 1] * u * u * (u - 1)


# un punto de más a cada lado, para que el reloj no arranque ni acabe parado
_TK, _VK = zip((-1.3, 11.55), *COMPAS, (COMPAS[-1][0] + 0.5, ACABA + 0.4))


def reloj(t):
    """El reloj de la ola en el segundo t del vídeo."""
    v = t - INICIO
    return float(pchip(_TK, _VK, v - FRENO[2] * esc(v, *FRENO[:2])))


# --- ruido liso y fijo, en una rejilla que se repite
_R = np.random.default_rng(361).random((4, 256, 256)).astype(np.float32)


def ruido(u, v, k=0):
    """De 0 a 1, con bultos de una unidad."""
    i, j = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    a, b = u - i, v - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    r = _R[k]
    return ((r[j & 255, i & 255] * (1 - a) + r[j & 255, (i + 1) & 255] * a) * (1 - b)
            + (r[(j + 1) & 255, i & 255] * (1 - a) + r[(j + 1) & 255, (i + 1) & 255] * a) * b)


# --- el perfil, en trece puntos de la base a la espalda: (delante, alto, espuma, luz que la atraviesa)
MONTE = np.array([(2.4, -.05, 0, 0), (1.9, 0, 0, 0), (1.4, .06, 0, 0), (1.05, .17, 0, 0), (.8, .32, 0, .05), (.6, .48, 0, .15), (.42, .65, .05, .3), (.28, .80, .15, .5), (.15, .93, .35, .7),
                  (0, 1, .5, .6), (-.3, .93, .3, .2), (-.9, .5, .1, 0), (-2.2, -.05, 0, 0)])
VUELCA = np.array([(1.5, -.05, .5, 0), (1.0, 0, .6, 0), (.62, .06, .45, 0), (.36, .16, .28, .1), (.20, .32, .20, .3), (.15, .50, .20, .6), (.19, .67, .30, .9), (.33, .77, .60, 1), (.50, .77, 1, .8),
                   (.33, .95, .9, .3), (0, 1, .6, .1), (-.7, .6, .3, 0), (-2.2, -.05, 0, 0)])
ROTA = np.array([(1.15, -.06, 1, 0), (.98, 0, 1, 0), (.90, .08, 1, 0), (.84, .18, .86, .05), (.77, .30, .74, .1), (.69, .43, .68, .15), (.60, .56, .70, .25), (.50, .68, .78, .35), (.39, .80, .92, .3),
                 (.24, .92, 1, .1), (.05, 1, .95, 0), (-.7, .7, .6, 0), (-2.2, -.05, .2, 0)])


# la llegada: el pie deja de ser un filo y es un rodillo de espuma de unos 20 m, que pasa por encima del islote y del faro y cruza el agua hasta la barca
LLEGA = np.array([(1.10, -.06, 1, 0), (1.17, .01, 1, 0), (1.18, .07, 1, 0), (1.12, .125, 1, 0), (1.03, .17, 1, .05), (.94, .26, .95, .1), (.84, .38, .9, .15), (.72, .53, .9, .2), (.56, .70, .92, .3),
                  (.34, .88, 1, .1), (.05, 1, .95, 0), (-.7, .7, .6, 0), (-2.2, -.05, .2, 0)])
APAGA = 15.05, 15.24                              # el agua sube por la torre y apaga la linterna, las ventanas y el haz
CUBRE = 15.27, 15.92                              # el frente pasa por encima de la barca


def cresta(x, t):
    """Dónde va la cresta, cuánto mide, cuánto vuelca y cuánto se ha roto en cada x. Frente a la I va con retraso: el GV es lo último que tapa."""
    d = ruido(x / 95, 0 * x + 3.3) - 0.5
    y = np.interp(t, T, _Y) + 34 * d + 9 * (ruido(x / 31, 0 * x + 8.7) - 0.5) + 20 * np.exp(-((x - X_I) / 24) ** 2) * (1 - esc(t, 14.35, 14.8))
    y = y + 13 * np.clip((-94 - x) / 30, -1, 1) * esc(t, 14.3, 15.0)      # al final se adelanta por el lado del faro
    h = np.interp(t, T, _H) * (0.93 + 0.16 * ruido(x / 70, 0 * x + 5.1) + 0.05 * ruido(x / 17, 0 * x + 1.4))
    return y, h, esc(t + 0.5 * d, 12.7, 13.45), esc(t + 0.9 * d, 13.35, 14.15)


def puntos(x, t):
    """Los trece puntos en cada x: (13, x, 4) con y, z, espuma y luz."""
    y, h, v, r = cresta(x, t)
    c = MONTE[:, None] * (1 - v)[..., None] + VUELCA[:, None] * v[..., None]
    k = esc(t, 14.35, 15.05)
    c = c * (1 - r)[..., None] + (ROTA[:, None] * (1 - k)[..., None] + LLEGA[:, None] * k[..., None] if np.ndim(k) else (ROTA * (1 - k) + LLEGA * k)[:, None]) * r[..., None]
    return np.stack([y - c[..., 0] * h, c[..., 1] * h, c[..., 2], c[..., 3]], -1)


def _base(s):
    """Pesos de cada punto para una curva suave que pasa por todos (Catmull-Rom); s de 0 a 12."""
    s = np.atleast_1d(s)
    i = np.clip(np.floor(s).astype(int), 0, 11)
    u, B = s - i, np.zeros((len(s), 13))
    for k, w in ((-1, -u ** 3 / 2 + u ** 2 - u / 2), (0, 1.5 * u ** 3 - 2.5 * u ** 2 + 1), (1, -1.5 * u ** 3 + 2 * u ** 2 + u / 2), (2, (u ** 3 - u ** 2) / 2)):
        np.add.at(B, (np.arange(len(s)), np.clip(i + k, 0, 12)), w)
    return B


def malla(cam, giro, t, filas=420, cols=800):
    """La cinta, repartida según la pantalla: vértices, cuadros y sus atributos (espuma, luz y las dos coordenadas del dibujo, que sube por la pared)."""
    cerca = max(np.interp(t, T, _Y) - 0.6 * np.interp(t, T, _H) - cam[1], 14)
    x = cam[0] + cerca * np.tan(np.linspace(max(giro - 0.95, -1.35), min(giro + 0.95, 1.40), cols))
    s = np.concatenate([np.linspace(0, 10.3, filas - 24), np.linspace(10.35, 12, 24)])
    c = np.einsum("sk,kxj->sxj", _base(s), puntos(x, t))
    P = np.stack([np.broadcast_to(x, c.shape[:2]), c[..., 0], c[..., 1]], -1)
    dy, dz = np.gradient(c[..., 0], axis=0), np.gradient(c[..., 1], axis=0)
    l = np.hypot(dy, dz) + 1e-6
    w = np.cumsum(l, 0) - 26 * (t - EMPIEZA)              # el agua sube por la pared; ya rota, los bultos ruedan con ella
    n = np.stack([0 * l, -dz / l, dy / l], -1)
    esp = np.clip(c[..., 2], 0, 1)
    X = P[..., 0]
    ax, aw = 22 * (ruido(X / 19, w / 23, 3) - 0.5) + 7 * (ruido(X / 6, w / 7, 1) - 0.5), 26 * (ruido(X / 21 + 9, w / 17, 2) - 0.5) + 8 * (ruido(X / 7, w / 6 + 5, 0) - 0.5)
    # borbotones de surco redondeado: con el pliegue vivo que tenían, la pared parecía roca o hielo
    b = lambda e, k, vx: np.sqrt((2 * ruido((X + ax + vx * t) / e, (w + aw) / (1.5 * e) + k * 0.9 * t, k) - 1) ** 2 + 0.03)
    r_ = esc(t, 13.7, 14.4)                                # la cresta, lisa hasta que rompe del todo
    bulto = 5.5 * b(34, 0, 5) + (2.5 + 2 * r_) * b(13, 1, -4) + (0.6 + 1.8 * r_) * b(5, 2, 3) - 3.8 - 2 * r_
    romo = 0.35 + 0.65 * np.clip((3.2 - s[:, None]) / 2.4, 0, 1)      # los bultos de la cresta, bajos: altos hacían de ella una ladera de roca nevada
    # solo hierven la cresta y el pie; la cara es agua tirante, con pliegues largos que suben por ella
    sube = np.clip((s[:, None] - 6.2) / 2.6, 0, 1)
    hierve = np.maximum(sube * sube * (3 - 2 * sube), np.clip((3.2 - s[:, None]) / 2.4, 0, 1))
    lisa = 5 * (ruido(X / 38, w / 60, 1) - 0.5) + 4.5 * (ruido((X + ax) / 17, w / 75, 2) - 0.5) + 1.5 * (ruido((X + ax) / 6.5, w / 34, 3) - 0.5)
    k = esc(t, 14.5, 15.1)
    amp = np.interp(t, T, _H) / 134
    d = amp * (bulto * romo * hierve * esc(esp, 0.35, 0.85) + lisa)
    # de cerca un bulto de metros sería una montaña: mengua con la distancia, y su relieve pasa al dibujo
    lejos = np.sqrt((P[..., 0] - cam[0]) ** 2 + (P[..., 1] - cam[1]) ** 2 + (P[..., 2] - cam[2]) ** 2)
    d = d * (1 - k * (1 - np.clip(lejos / 90, 0.12, 1)))
    P = P + n * d[..., None]
    # el pie no es una raya: el agua llega a lenguas
    P[..., 1] -= 26 * (ruido(X / 27, 0 * X + 1.6 * t, 3) + 0.4 * ruido(X / 9, 0 * X + 2.3 * t, 1) - 0.7) * np.clip((4 - s[:, None]) / 3, 0, 1) * esc(t, 13.3, 14.3) * (1 - esc(t, 14.9, 15.2))
    cae = float(esc(t, 14.9, CUBRE[0] + 0.1))
    m, k = cam[1] + 14 - 8 * cae, 7.0 - 4.5 * cae         # nunca pasa de la barca: la pared se empina delante de ella
    P[..., 1] = m + k * np.logaddexp(0, (P[..., 1] - m) / k)
    hueco = np.clip((bulto + 3.8 + 2 * r_) / (9 + 3 * r_), 0, 1)
    # cuánta espuma: vetas en la cara y blanco en cresta y pie; al echarse encima de la barca, blanco entero
    llena = esc(t, 15.12, 15.45)
    lomo = 1 - 0.55 * np.clip((s[:, None] - 9.3) / 1.0, 0, 1)      # la espalda, que se ve por encima de la cresta, no es una ladera blanca
    esp = esp * lomo * (1 - 0.42 * (1 - hierve) * (1 - llena)) + llena * (1 - esp)
    i = np.arange(filas * cols).reshape(filas, cols)
    Q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    return (P.reshape(-1, 3).astype(np.float32), Q.astype(np.int32),
            {"espuma": esp.ravel(), "luz": np.clip(c[..., 3], 0, 1).ravel(), "du": X.ravel(), "dw": w.ravel(), "hueco": hueco.ravel(),
             "hierve": np.broadcast_to(hierve, X.shape).ravel()})


def perfil(x, t):
    """Pie, cresta y alto en cada x: con eso la bruma sabe dónde va la ola."""
    y, h, _, r = cresta(x, t)
    return y - 1.1 * h, y - 0.15 * h, h, r


def delante(X, Y, t):
    """Lo que la ola levanta el mar que tiene delante, y su espuma: (metros, 0 a 1)."""
    h = np.interp(t, T, _H)
    pie = np.interp(t, T, _Y) - h * (1.5 - 0.55 * esc(t, 13.35, 14.15))
    g = np.maximum(pie - Y, 0)
    return ((0.10 - 0.065 * esc(t, 14.1, 15.0)) * h * np.exp(-g / 55)).astype(np.float32), (np.exp(-g / 16) * esc(t, 13.0, 13.5)).astype(np.float32)


# --- rociones: cada ficha y cada gota nace a su hora, en su sitio y con su dibujo, y vuela sola
def _nacen():
    r = np.random.default_rng(362)
    n = 900
    tb = r.uniform(12.9, 15.65, n)
    dist = np.maximum(np.interp(tb, T, _Y) - 0.5 * np.interp(tb, T, _H) - BARCA[1], 25)
    x = BARCA[0] + dist * np.tan(r.uniform(-0.45, 1.25, n))
    cres = dict(tb=tb, x=x, s=r.uniform(7.6, 9.8, n), vida=r.uniform(0.6, 1.2, n), v=np.stack([r.normal(size=n) * 9, r.uniform(-30, 12, n), r.uniform(4, 34, n)], 1), lado=r.uniform(0.045, 0.13, n) * dist,
                f=1.5 * r.uniform(0.4, 0.9, n))
    # la espuma que hierve en la pared rota y viaja con ella: le quita el filo de piedra
    n = 1100
    tb = r.uniform(13.3, 15.6, n)
    dist = np.maximum(np.interp(tb, T, _Y) - 0.7 * np.interp(tb, T, _H) - BARCA[1], 25)
    cara = dict(tb=tb, x=BARCA[0] + dist * np.tan(r.uniform(-0.45, 1.25, n)), s=r.uniform(1.0, 8.8, n), vida=r.uniform(0.5, 1.0, n), v=np.stack([r.normal(size=n) * 7, r.uniform(-28, -6, n), r.uniform(-4, 22, n)], 1),
                lado=r.uniform(0.05, 0.12, n) * dist, f=0.20 * r.uniform(0.35, 0.85, n))
    # bruma por delante de la pared, apagada: con OLA_NIEBLA=700 tapa el aspecto de hielo, pero también el relieve
    q, n = np.random.default_rng(364), int(os.environ.get("OLA_NIEBLA", 0))
    tb = q.uniform(13.15, 15.2, n)
    dist = np.maximum(np.interp(tb, T, _Y) - 0.9 * np.interp(tb, T, _H) - BARCA[1], 25)
    niebla = dict(tb=tb, x=BARCA[0] + dist * np.tan(q.uniform(-0.45, 1.25, n)), s=q.uniform(1.0, 9.2, n), vida=q.uniform(0.6, 1.1, n), v=np.stack([q.normal(size=n) * 8, q.uniform(-42, -14, n), q.uniform(2, 26, n)], 1),
                  lado=q.uniform(0.15, 0.32, n) * dist, f=q.uniform(0.55, 1.0, n))
    # lo que salta por delante y cae sobre la barca
    n = 420
    tb = r.uniform(14.45, 15.6, n)
    d, a = r.uniform(30, 95, n), P0.GIRO + r.uniform(-0.8, 0.8, n)
    BARRE = dict(tb=tb, x=BARCA[0] + d * np.sin(a), s=np.zeros(n), vida=r.uniform(0.35, 0.8, n), v=np.stack([-55 * np.sin(a), -55 * np.cos(a), r.uniform(-6, 26, n)], 1),
                 lado=r.uniform(0.18, 0.42, n) * d, f=r.uniform(0.5, 1.0, n) * np.clip((tb - 14.4) / 0.5, 0.2, 1))
    en = np.stack([BARCA[0] + d * np.sin(a), BARCA[1] + d * np.cos(a), r.uniform(0, 0.75, n) * d], 1)
    # el choque: por cada letra, chorros que saltan por encima y por los huecos cuando la pared la alcanza
    C = []
    for i, l in enumerate(P0.LETRAS):
        m = 46
        w = l["ancho"] / 2 + 4
        xx = P0.sitio(l["x"])[0] + np.where(r.random(m) < 0.55, r.choice([-1, 1], m) * w, r.uniform(-w, w, m))
        C.append(dict(tb=(13.45 if i != 3 else 13.62) + r.uniform(0, 0.75, m), x=xx, s=r.uniform(3, 10, m), vida=r.uniform(0.7, 1.3, m), v=np.stack([r.normal(size=m) * 14, r.uniform(-45, -5, m), r.uniform(15, 62, m)], 1),
                      lado=1.4 * r.uniform(12, 36, m), f=0.35 * r.uniform(0.5, 1.0, m)))
    todo = {k: np.concatenate([c[k] for c in [cres, cara, niebla, *C, BARRE]]) for k in cres}
    entra, N, nn = len(cres["tb"]) + len(cara["tb"]), len(todo["tb"]) - len(niebla["tb"]), len(niebla["tb"])      # la bruma no cambia los sorteos de lo demás
    todo["semilla"], todo["giro"] = np.insert(r.random(N), [entra] * nn, q.random(nn)), np.insert(r.uniform(0, 6.28, N), [entra] * nn, q.uniform(0, 6.28, nn))
    y, h, _, _ = cresta(todo["x"], todo["tb"])
    p = np.einsum("nk,knj->nj", _base(todo["s"]), puntos(todo["x"], todo["tb"]))
    todo["p"] = np.stack([todo["x"], p[:, 0], p[:, 1]], 1)
    va = (np.interp(todo["tb"] + 0.05, T, _Y) - np.interp(todo["tb"] - 0.05, T, _Y)) / 0.1
    todo["v"][:, 1] += va
    todo["p"][-n:], todo["v"][-n:] = en, BARRE["v"]
    g = np.random.default_rng(363)
    k = g.integers(N, size=9000)
    k = k + (k >= entra) * nn
    lado = todo["lado"][k]
    todo["_k"] = k
    todo["gotas"] = dict(tb=todo["tb"][k] + g.uniform(-0.05, 0.25, len(k)), p=todo["p"][k] + g.normal(size=(len(k), 3)) * lado[:, None] * 0.35, v=todo["v"][k] * g.uniform(0.7, 1.5, (len(k), 1)) + g.normal(size=(len(k), 3)) * 8,
                         vida=g.uniform(0.5, 1.4, len(k)), r=lado * g.uniform(0.004, 0.016, len(k)))
    return _llegan(todo, len(todo["tb"]) - n)


def pie(x, t):
    """Por dónde va el borde de delante del agua."""
    y, h, _, _ = cresta(x, t)
    return y - 1.15 * h


def _llegan(todo, corta):
    """La espuma que trae el frente: hierve en su borde y viaja con él, y la que salta al dar en el islote y subir por la torre. Sustituye a la que nacía pegada a la cámara, sin tocar los sorteos de lo demás."""
    r = np.random.default_rng(365)
    n = 2600
    tb = r.uniform(14.45, 16.2, n)
    d = np.maximum(pie(np.full(n, BARCA[0] + 30), tb) - BARCA[1], 9)
    x = BARCA[0] + (d + 12) * np.tan(r.uniform(-0.40, 1.22, n))
    alto = r.uniform(0, 1, n) ** 1.6 * 34
    y = pie(x, tb) + 0.9 * alto - r.uniform(1, 13, n)
    va = (pie(x, tb + .05) - pie(x, tb - .05)) / .1
    lejos = np.hypot(x - BARCA[0], y - BARCA[1])
    borde = dict(tb=tb, p=np.stack([x, y, 1 + alto], 1), v=np.stack([r.normal(size=n) * 5, va + r.uniform(-14, 4, n), r.uniform(2, 20, n)], 1), vida=r.uniform(0.35, 0.8, n), lado=r.uniform(6, 15, n) * np.clip(lejos / 60, 0.45, 1.6),
                 f=r.uniform(0.25, 0.75, n) * np.clip((tb - 14.4) / 0.3, 0.2, 1))
    n = 260                                                # contra el islote y torre arriba
    a, tb = r.uniform(0, 6.28, n), r.uniform(14.84, 15.36, n)
    q = r.uniform(3, 15, n)
    torre = dict(tb=tb, p=np.stack([P0.FARO[0] + q * np.sin(a), P0.FARO[1] + q * np.cos(a), r.uniform(1, 9, n) + 75 * np.clip(tb - 14.95, 0, 1)], 1), v=np.stack([6 * np.sin(a), 5 * np.cos(a) - 18, r.uniform(25, 58, n)], 1),
                 vida=r.uniform(0.5, 0.95, n), lado=r.uniform(8, 18, n), f=r.uniform(0.6, 1.0, n))
    # el agua contra las letras: salta donde la superficie las corta, por delante y por los lados, todo el rato que asoman
    L_ = []
    for l in P0.LETRAS:
        n = 260
        tb = r.uniform(13.30, 14.35, n)
        x0, y0, _ = P0.sitio(l["x"])
        x = x0 + np.where(r.random(n) < 0.5, r.choice([-1, 1], n) * (l["ancho"] / 2 + r.uniform(0, 3, n)), r.uniform(-.5, .5, n) * l["ancho"])
        y = y0 - P0.HONDO / 2 - r.uniform(1, 7, n)
        z = np.empty(n)
        for j in range(n):
            c = (_base(np.linspace(0, 10.3, 60)) @ puntos(x[j:j + 1], tb[j])[:, 0])
            z[j] = max(c[c[:, 0] <= y[j], 1].max(initial=0), 0)      # hasta dónde tapa el agua, visto de frente
        k = np.clip(z / 30, 0.45, 1)
        L_.append(dict(tb=tb, p=np.stack([x, y, np.maximum(z, 0) + r.uniform(-1, 4, n)], 1), v=np.stack([(x - x0) * r.uniform(0, 1.2, n) + r.normal(size=n) * 5, r.uniform(-30, -6, n), r.uniform(14, 52, n) * k ** .5], 1),
                       vida=r.uniform(0.35, 0.8, n), lado=r.uniform(10, 27, n) * k ** .5, f=r.uniform(0.6, 1.2, n)))
    # la cresta echa pelusa: jirones pequeños que el viento arranca hacia atrás y le quitan la línea de monte
    n = 1900
    tb = r.uniform(12.95, 15.0, n)
    dist = np.maximum(np.interp(tb, T, _Y) - 0.3 * np.interp(tb, T, _H) - BARCA[1], 25)
    x = BARCA[0] + dist * np.tan(r.uniform(-0.45, 1.25, n))
    s_ = r.uniform(8.6, 10.3, n)
    c = np.array([_base(s_[j]) @ puntos(x[j:j + 1], tb[j])[:, 0] for j in range(n)])[:, 0]
    va = (np.interp(tb + .05, T, _Y) - np.interp(tb - .05, T, _Y)) / .1
    pelusa = dict(tb=tb, p=np.stack([x, c[:, 0], c[:, 1] + 1], 1), v=np.stack([r.normal(size=n) * 6, 0.75 * va + r.uniform(0, 30, n), r.uniform(6, 30, n)], 1), vida=r.uniform(0.35, 0.8, n), lado=r.uniform(0.03, 0.095, n) * dist, f=r.uniform(0.35, 0.9, n))
    borde["f"] = borde["f"] * (0.65 + 0.35 * np.clip((borde["tb"] - 14.95) / 0.25, 0, 1))      # antes de llegar, que deje ver el encaje de la pared
    nuevo = {k: np.concatenate([c_[k] for c_ in (borde, torre, *L_, pelusa)]) for k in borde}
    m = len(nuevo["tb"])
    nuevo["semilla"], nuevo["giro"] = r.random(m), r.uniform(0, 6.28, m)
    G = todo["gotas"]
    viejas = todo["_k"] < corta
    k = r.integers(m, size=8000)
    mas = dict(tb=nuevo["tb"][k] + r.uniform(-.05, .15, len(k)), p=nuevo["p"][k] + r.normal(size=(len(k), 3)) * 3, v=nuevo["v"][k] * r.uniform(.8, 1.5, (len(k), 1)) + r.normal(size=(len(k), 3)) * 8, vida=r.uniform(.4, .9, len(k)),
               r=nuevo["lado"][k] * r.uniform(.004, .014, len(k)))
    out = {k: np.concatenate([todo[k][:corta], nuevo[k]]) for k in nuevo}
    out["cerca"] = np.arange(corta + m) >= corta
    out["gotas"] = {k: np.concatenate([G[k][viejas], mas[k]]) for k in G}
    return out


NACEN = _nacen()


def fichas(cam, t):
    """x, y, z del centro, lado, giro, dibujo y fuerza de cada ficha viva."""
    N = NACEN
    a = t - N["tb"]
    u = a / N["vida"]
    k = (u > 0) & (u < 1)
    a, u = a[k], u[k]
    p = N["p"][k] + N["v"][k] * a[:, None]
    p[:, 2] -= 0.5 * 26 * a * a
    q = N["cerca"][k]                                      # la del frente llega hasta la barca
    f = 1.25 * N["f"][k] * np.minimum(u / 0.15, 1) * np.minimum((1 - u) / 0.5, 1) * np.clip((np.linalg.norm(p - cam, axis=1) - np.where(q, 6.5, 8)) / np.where(q, 9, 25), 0, 1)
    f = f * np.maximum(np.clip((np.linalg.norm(p - (P0.FARO + [0, 0, P0.LAMPARA_Z]), axis=1) - 14) / 40, 0, 1), 1 - luces(t))      # junto a la linterna encendida quemarían
    return np.concatenate([p, (N["lado"][k] * (0.6 + 0.9 * u))[:, None], (N["giro"][k] + 0.5 * a)[:, None], N["semilla"][k][:, None], f[:, None]], 1)


def gotas(cam, t):
    """x, y, z, radio y velocidad de cada gota viva."""
    N = NACEN["gotas"]
    a = t - N["tb"]
    k = (a > 0) & (a < N["vida"])
    a = a[k]
    p = N["p"][k] + N["v"][k] * a[:, None]
    p[:, 2] -= 0.5 * 26 * a * a
    q = (p[:, 2] > 0) & (np.linalg.norm(p - cam, axis=1) > 38)
    v = N["v"][k] - np.array([0, 0, 26.0]) * a[:, None]
    return np.concatenate([p, N["r"][k][:, None], v], 1)[q]


def pantalla(t):
    """Espuma sobre la cámara: 0 nada, 1 blanco sin huecos."""
    return float(np.clip((t - CUBRE[0]) / (CUBRE[1] - CUBRE[0]), 0, 1))


def luces(t):
    """Lo que queda encendido del faro, de 1 a 0."""
    return float(1 - esc(t, *APAGA))


# --- mandos: las letras se hunden de fuera adentro y la barca se levanta
HUNDE = np.array([13.22, 13.28, 13.36, 13.50, 13.40, 13.34, 13.28, 13.22, 13.16])


def mandos(m):
    """Lleva los mandos quietos del final a la ola."""
    t = reloj(m["t"])
    baja = np.clip(t - HUNDE, 0, None) ** 1.6 * 0.72
    alt = np.maximum(np.array(m["alturas"][:9]) - baja, -0.12)
    x, y, giro, alza, bal, z, rumbo = m["barca"]
    h = float(delante(np.float32(x), np.float32(y), t)[0])
    cabeceo = 2.0 * esc(t, 12.7, 13.8) + 7.0 * esc(t, 14.6, 15.6)
    tiembla = esc(t, 13.4, 15.2) * np.array([math.sin(11 * m["t"]) + 0.6 * math.sin(17.3 * m["t"] + 1), math.sin(9.1 * m["t"] + 2) + 0.6 * math.sin(19 * m["t"])]) * 0.35
    cerca = float(np.clip((np.interp(t, T, _Y) - 0.7 * np.interp(t, T, _H) - P0.FARO[1]) / 190, 0.04, 1)) ** 1.2
    m.update(alturas=[*alt, 1 - 88 * (1 - alt[3]) / 112], agua=[max(a, 0.62 * float(esc(t, 13.5, 13.9))) for a in m["agua"]], empuje=[0.0] * 9,
             barca=[x, y, giro + tiembla[1], alza + 0.6 * cabeceo + tiembla[0], bal - 5.0 * esc(t, 14.5, 15.6), z + h, rumbo], proa=cabeceo, templa=cerca * luces(t), luces=luces(t), alba=float(1 - 0.92 * esc(t, 12.6, 13.6)))
    return m


if __name__ == "__main__":
    import guion
    print("t     reloj cresta y  alto  m/s | pared a la barca | ojos sobre el mar | letras")
    for tv in np.arange(INICIO, FINAL + 1e-6, 0.25):
        m, t = guion.mandos(tv), reloj(tv)
        guion.pon(m)
        V = malla(P0.CAM, P0.GIRO, t)[0]
        d = np.linalg.norm(V - P0.CAM, axis=1).min()
        v = (np.interp(reloj(tv + .02), T, _Y) - np.interp(reloj(tv - .02), T, _Y)) / .04
        print(f"{tv:5.2f} {t:5.2f} {np.interp(t, T, _Y):7.0f} {np.interp(t, T, _H):6.0f} {v:5.0f} | {d:6.0f} | {P0.CAM[2] - delante(P0.CAM[0], P0.CAM[1], t)[0]:5.1f} | {np.round(m['alturas'], 2)} fichas {len(fichas(P0.CAM, t))} gotas {len(gotas(P0.CAM, t))} pantalla {pantalla(t):.2f}")
