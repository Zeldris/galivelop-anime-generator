"""Las gaviotas: planean en círculos sobre el nombre y, cuando la ola se acerca, escapan de una en una hacia la barca. Sin Blender; sin argumentos, comprueba tamaños y distancias."""
import math

import numpy as np

import ola
import plano as P0

PRIMERA, REPARTO = ola.INICIO + 1.0, 1.55       # cuándo levanta la primera y cuánto tardan en irse todas
BARCA = P0.CAM.copy()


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
        lado = q.uniform(-10, 22) if cerca else q.uniform(-85, 75)
        a["meta"] = BARCA + [lado, 0, q.uniform(20, 32) if cerca else q.uniform(130, 185)]
        a["v"] = q.uniform(80, 88) if cerca else q.uniform(58, 68)
        if cerca:                                         # la que sale de más lejos aprieta: todas pasan antes que la ola
            a["v"] = max(a["v"], np.linalg.norm(a["meta"] - a["c"]) / (ola.INICIO + 4.55 - a["ts"]))
    return out


BANDADA = _bandada()


def _sitio(j, t):
    a = BANDADA[j]
    d = max(t - a["ts"], 0.0)
    ang = a["yaw"] + (min(t, a["ts"]) + 0.6 * (1 - math.exp(-d / 0.6))) * a["w"] / a["R"]
    p = a["c"] + [a["R"] * math.cos(ang), a["R"] * math.sin(ang), 2 * math.sin(0.7 * t + j)]
    if d > 0:
        a0 = a["yaw"] + a["ts"] * a["w"] / a["R"]
        u = a["meta"] - (a["c"] + [a["R"] * math.cos(a0), a["R"] * math.sin(a0), 0])
        s = a["v"] * (d - 0.55 * (1 - math.exp(-d / 0.55)))
        p = p + u / np.linalg.norm(u) * s + [0, 0, 9 * d * math.exp(-d / 0.5)]                       # levanta y se lanza
    return p


def ave(j, t):
    """(sitio, rumbo, cabeceo, alabeo, aleteo, escala) de la gaviota j; el rumbo, como giro alrededor de Z desde +Y."""
    a, e = BANDADA[j], 0.02
    v = (_sitio(j, t + e) - _sitio(j, t - e)) / (2 * e)
    w = (_sitio(j, t + 0.12) - _sitio(j, t)) / 0.12
    d = max(t - a["ts"], 0.0)
    k = 1 - math.exp(-d / 0.3)
    vira = math.remainder(math.atan2(w[1], w[0]) - math.atan2(v[1], v[0]), math.tau)
    alabeo = -0.35 * math.copysign(1, a["w"]) * (1 - k) - k * max(-0.7, min(0.7, 2.0 * vira))
    fase = 7 * t + j * 2.1 + 9 * (d - 0.3 * (1 - math.exp(-d / 0.3)))
    planea = 0.35 * (0.4 + 0.6 * math.sin(0.9 * t + j) ** 2)
    alas = 0.2 + (planea * (1 - k) + 0.80 * k) * math.sin(fase)
    sube = max(-0.35, min(0.5, math.atan2(v[2], math.hypot(v[0], v[1])))) * k
    return _sitio(j, t), math.atan2(-v[0], v[1]), sube, alabeo, alas, a["s"] * (1 + 0.8 * (1 - math.exp(-(d / 1.3) ** 2)))        # al huir crecen algo más de lo que pide la distancia: a 640 px no se verían


if __name__ == "__main__":
    import guion
    guion.comprueba_aves(True)
