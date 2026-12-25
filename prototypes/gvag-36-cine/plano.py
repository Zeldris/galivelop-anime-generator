"""El plano: medidas del nombre, dónde va cada letra, la cámara y el faro. Sin Blender: lo usan tallar.py y escena.py. Metros."""
import json
import math
import os

import numpy as np

D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "contornos.json")))
K, KZ, BASE, HONDO = 0.04, 0.0465, 12.0, 29.0       # metros por unidad a lo ancho y a lo alto, línea base sobre el agua, grueso
TRACK, PUNTO_R, FUSTE = 118, 16.0, 52.5           # aire entre letras (unidades), radio del punto, altura del fuste de la I
AIRE = [0, 0, 0, 10, 215, 25, 15, 5, 45]             # aire de más antes de cada letra: el punto necesita sitio frente a la V
CURVA = 34.0                                      # el nombre va en bahía: los extremos se adelantan esto

_x, LETRAS = 0.0, []
for _i, _l in enumerate(D["letras"]):
    _xs = [p[0] for r in _l["contornos"] for p in r]
    _x += AIRE[_i]
    LETRAS.append(dict(c=_l["c"], xc=_l["x"] + _x + (min(_xs) + max(_xs)) / 2, m=(min(_xs) + max(_xs)) / 2, ancho=(max(_xs) - min(_xs)) * K, contornos=_l["contornos"]))
    _x += TRACK
_a, _b = LETRAS[0]["xc"] * K - LETRAS[0]["ancho"] / 2, LETRAS[-1]["xc"] * K + LETRAS[-1]["ancho"] / 2
LARGO = _b - _a
for _l in LETRAS:
    _l["x"] = _l["xc"] * K - (_a + _b) / 2


def sitio(x):
    """Punto de la bahía y giro de lo que va ahí: (x, y, giro)."""
    u = x / (LARGO / 2)
    return x, -CURVA * u * u, -0.75 * math.atan(2 * CURVA * u / (LARGO / 2))


def anillos(i):
    """Contorno de la letra en su sitio propio: x centrada, z desde el agua."""
    l = LETRAS[i]
    rs = [[((x - l["m"]) * K, z * KZ + BASE) for x, z in r] for r in l["contornos"]]
    if i == 3:
        rs = [[(x, min(z, BASE + FUSTE)) for x, z in r] for r in rs]
    return rs


PANZA = 1.6                                       # lo que se estrecha la piedra redonda del centro a la cara
HUECO = 5.4                                       # aire entre el fuste y la piedra: se apoya en dos calzos y el cielo pasa por debajo
PUNTO_Z = BASE + FUSTE + PUNTO_R + HUECO          # centro de la piedra redonda

# --- logotipo: los tres trazos del SVG, en sus unidades (128 de lado, grueso 12)
_a0 = math.atan2(45.6 - 64.0, 55.4 - 40.0)
TRAZOS = [[(40 + 24 * math.cos(t), 64 + 24 * math.sin(t)) for t in np.linspace(_a0, -math.tau, 97)],
          [(50, 64), (80, 64)], [(71, 40), (89.5, 88), (108, 40)]]
KL = 1.42 * PUNTO_R / 104.0                       # metros por unidad del logotipo: 104 de ancho entre x=10 y x=114


def logo_m(x, y):
    """Del SVG a la cara de la piedra (x, z), centrado en el dibujo."""
    return (x - 62) * KL, (64 - y) * KL


# --- cámara: los ojos de alguien que va en una barca. GIRO a la derecha, ALZA hacia arriba, BALANCEO de la barca
F = 1200.0                                        # focal en píxeles, a 1920x1080
CAM, GIRO, ALZA, BALANCEO = np.array([-124.0, -294.0, 3.0]), math.radians(28), math.radians(12), math.radians(1.0)
FARO = np.array([-65.5, -257.0, 0.0])
LAMPARA_Z = 41.0


def ejes():
    """Derecha, arriba y adelante de la cámara, en el mundo."""
    sg, cg, sa, ca = math.sin(GIRO), math.cos(GIRO), math.sin(ALZA), math.cos(ALZA)
    d, u, f = np.array([cg, -sg, 0]), np.array([-sg * sa, -cg * sa, ca]), np.array([sg * ca, cg * ca, sa])
    c, s = math.cos(BALANCEO), math.sin(BALANCEO)
    return d * c + u * s, u * c - d * s, f


def pantalla(p):
    d = np.asarray(p, float) - CAM
    r, u, f = ejes()
    return np.stack([960 + F * (d @ r) / (d @ f), 540 - F * (d @ u) / (d @ f), d @ f], -1)


if __name__ == "__main__":
    print("largo", round(LARGO, 1))
    ant = None
    for i, l in enumerate(LETRAS):
        x, y, a = sitio(l["x"])
        w = l["ancho"] / 2
        q = [(x + s * w * math.cos(a) + HONDO / 2 * math.sin(a), y + s * w * math.sin(a) - HONDO / 2 * math.cos(a), z) for s in (-1, 1) for z in (0, BASE + 76.8)]
        s = pantalla(q)
        print(l["c"], "x", s[[0, 2], 0].round(), "arriba", s[[1, 3], 1].round(), "agua", s[[0, 2], 1].round(), "hondo", s[[0, 2], 2].round(), "giro", round(math.degrees(a)))
        if i == 3:
            c = pantalla([(x + s_ * PUNTO_R, y - HONDO / 2, PUNTO_Z + t) for s_, t in ((-1, 0), (1, 0), (0, 1), (0, -1))])
            print("  punto", c[:, :2].round().tolist())
    for z in (6, LAMPARA_Z - 5, LAMPARA_Z, LAMPARA_Z + 5):
        print("faro", z, pantalla(FARO + [0, 0, z]).round(), "radio 2.6 =", round(2.6 * F / pantalla(FARO)[2]))
