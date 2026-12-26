"""Las gaviotas: llegan de lejos mientras sale el nombre, planean por encima, a media distancia, y, cuando la ola se acerca, escapan de una en una hacia la barca. Sin Blender; sin argumentos, comprueba tamaños y distancias."""
import math

import numpy as np

import ola
import plano as P0

PRIMERA, REPARTO = ola.INICIO + 1.0, 1.55       # cuándo levanta la primera y cuánto tardan en irse todas
BARCA, EJES = P0.CAM.copy(), P0.ejes()
# dónde planean en el encuadre final: (x, y) del centro del círculo en un cuadro de 640x360, a cuántos metros y de qué radio. Las cuatro primeras, las serenas, están ya a los 13 s;
# todas, en el cielo por encima del nombre y a la mitad de distancia que en la v3b: se ven el doble
SERENAS = 4
CIELO = [(120, 44, 92, 11), (318, 40, 98, 12), (418, 82, 90, 11), (222, 62, 104, 12), (62, 30, 118, 12), (270, 38, 122, 12), (372, 36, 116, 11), (470, 58, 124, 12), (170, 38, 126, 13),
         (345, 78, 128, 12), (440, 38, 130, 13), (90, 62, 132, 12), (300, 66, 134, 11), (200, 40, 136, 13), (395, 50, 126, 12)]

TOCA = [3, 9, 2, 0, 12, 4, 7, 1, 5, 11, 6, 13, 8, 14, 10]            # el sitio de cada una por orden de huida: las que pasan bajas salen de los círculos bajos


def _cielo(x, y, lejos):
    d, u, f = EJES
    return BARCA + lejos * (f + (3 * x - 960) / P0.F * d - (3 * y - 540) / P0.F * u)




def _bandada():
    r, out = np.random.default_rng(37), []
    for j in range(15):
        c = np.array((r.uniform(-120, 60), r.uniform(-90, -20), r.uniform(70, 135)))
        s, yaw, R_, w = r.uniform(1.3, 1.9), r.uniform(0, 6.28), r.uniform(14, 40), r.uniform(8, 12) * (1 if r.random() < 0.5 else -1)
        out.append(dict(c=c, s=s, yaw=yaw, R=R_, w=w))
    q = np.random.default_rng(371)
    for n, j in enumerate(sorted(range(15), key=lambda j: -out[j]["c"][1] + q.uniform(-12, 12))):       # antes las que la ola tiene más cerca
        a = out[j]
        a["ts"] = PRIMERA + REPARTO * n / 14 + q.uniform(-0.06, 0.06)
        cerca = n in (0, 1, 2, 4, 6)                      # cinco de las primeras pasan bajas, sobre la barca; las demás se abren
        x, y, lejos, a["R2"] = CIELO[TOCA[n]]
        a["c2"] = _cielo(x, y, lejos)
        a["w2"] = math.copysign(q.uniform(6.0, 7.5), a["w"])
        serena = TOCA[n] < SERENAS
        a["llega"] = (7.6, 12.6) if serena else (10.0 + 0.10 * n, 14.6 + 0.06 * n)
        lado = q.uniform(-10, 22) if cerca else q.uniform(-85, 75)
        a["meta"] = BARCA + [lado, 0, q.uniform(6.5, 9.5) if cerca else q.uniform(40, 60)]
        a["v"] = q.uniform(40, 44) if cerca else q.uniform(36, 42)              # a media distancia, media velocidad: cruzan el cuadro al mismo paso
        if cerca:                                         # la que sale de más lejos aprieta: todas pasan antes que la ola
            a["v"] = max(a["v"], np.linalg.norm(a["meta"] - a["c2"]) / (ola.INICIO + 4.55 - a["ts"]))
    return out


BANDADA = _bandada()


def _sitio(j, t):
    a = BANDADA[j]
    d = max(t - a["ts"], 0.0)
    s = min(t, a["ts"]) + 0.6 * (1 - math.exp(-d / 0.6))
    gira = lambda c, R, w, s: c + [R * math.cos(a["yaw"] + s * w / R), R * math.sin(a["yaw"] + s * w / R), 0]
    k = float(ola.esc(t, *a["llega"]))                    # del círculo lejano, donde son motas, al suyo
    p = (1 - k) * gira(a["c"], a["R"], a["w"], s) + k * gira(a["c2"], a["R2"], a["w2"], s) + [0, 0, (2 - k) * math.sin(0.7 * t + j)]
    if d > 0:
        u = a["meta"] - gira(a["c2"], a["R2"], a["w2"], a["ts"])
        s = a["v"] * (d - 0.55 * (1 - math.exp(-d / 0.55)))
        p = p + u / np.linalg.norm(u) * s + [0, 0, 5 * d * math.exp(-d / 0.5)]                       # levanta y se lanza
    return p


def ave(j, t):
    """(sitio, rumbo, cabeceo, alabeo, aleteo, escala) de la gaviota j; el rumbo, como giro alrededor de Z desde +Y."""
    a, e = BANDADA[j], 0.02
    v = (_sitio(j, t + e) - _sitio(j, t - e)) / (2 * e)
    w = (_sitio(j, t + 0.12) - _sitio(j, t)) / 0.12
    d = max(t - a["ts"], 0.0)
    k = 1 - math.exp(-d / 0.3)
    vira = math.remainder(math.atan2(w[1], w[0]) - math.atan2(v[1], v[0]), math.tau)
    alabeo = -0.42 * math.copysign(1, a["w"]) * (1 - k) - k * max(-0.7, min(0.7, 2.0 * vira))
    fase = 7 * t + j * 2.1 + 9 * (d - 0.3 * (1 - math.exp(-d / 0.3)))
    planea = 0.35 * (0.4 + 0.6 * math.sin(0.9 * t + j) ** 2)
    alas = 0.2 + (planea * (1 - k) + 0.80 * k) * math.sin(fase)
    sube = max(-0.35, min(0.5, math.atan2(v[2], math.hypot(v[0], v[1])))) * k
    return _sitio(j, t), math.atan2(-v[0], v[1]), sube, alabeo, alas, a["s"] * (1 + 0.8 * (1 - math.exp(-(d / 1.3) ** 2)))        # al huir crecen algo más de lo que pide la distancia: a 640 px no se verían


if __name__ == "__main__":
    import guion
    guion.comprueba_aves(True)
