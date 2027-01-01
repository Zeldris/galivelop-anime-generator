"""El sitio del dibujo en tres dimensiones, sin Blender: cámara, suelo, peñasco y pared, y por dónde va la grieta.

Metros; la cámara está en (0, 0, OJO) y mira hacia +y. `u` y `v` son píxeles del dibujo (2688×1536).
"""
import math
import random
from dataclasses import dataclass

ANCHO, ALTO = 2688, 1536
OJO, FOCAL, CENTRO, HORIZONTE = 1.6, 1792, 1344, 564

# Peñasco: elipsoide (centro y radios). Pared: la columna, de frente, y el contrafuerte de la derecha, que se inclina.
PENASCO, RADIOS = (1.84, 4.35, 0.10), (0.52, 0.36, 0.33)
COLUMNA = 4.7
PIE_CONTRAFUERTE, INCLINA = 2.76, 0.3
LEJOS = 5.0

# El filo del suelo contra el vacío, (u, v): más arriba ya no hay suelo donde apoyarse.
FILO = [(300, 1420), (700, 1442), (760, 1400), (960, 1345), (1110, 1335), (1200, 1270), (1420, 1275), (1560, 1262),
        (1705, 1365), (1800, 1300), (1880, 1270), (2400, 1235)]
# Piedras grandes que ya están en el dibujo (u0, v0, u1, v1): ninguna nueva puede acabar encima.
DIBUJADAS = [(1110, 1255, 1365, 1510), (1400, 1240, 1605, 1385), (945, 1345, 1120, 1450), (740, 1385, 805, 1450)]

# La grieta en el dibujo: de dónde sale cada rama (rama y punto), su medio ancho al empezar y al acabar, en metros, y
# cuánto corre respecto a las demás: la que sube a la pared, más, para que el hueco pueda abrirse pronto.
RAMAS = [
    (None, 0.085, 0.045, 1, [(1330, 1560), (1420, 1492), (1530, 1470), (1605, 1415), (1735, 1398), (1835, 1342), (1915, 1318), (1975, 1262)]),
    ((0, 7), 0.045, 0.012, 1, [(1995, 1205), (2048, 1152), (2040, 1100), (2085, 1052)]),
    ((0, 6), 0.045, 0.012, 2.4, [(2050, 1335), (2190, 1300), (2310, 1272), (2395, 1215), (2385, 1120), (2420, 1010), (2400, 930)]),
    ((0, 3), 0.036, 0.008, 1, [(1655, 1365), (1628, 1322), (1668, 1290)]),
    ((0, 1), 0.040, 0.008, 1, [(1330, 1528), (1225, 1522), (1140, 1500), (1040, 1512)]),
    ((0, 4), 0.045, 0.010, 1, [(1830, 1440), (1960, 1452), (2080, 1500), (2230, 1492)]),
]
CORRE = 3.8  # fotogramas que tarda la grieta en llegar a su punta más lejana
ABRE = 2.5  # fotogramas que tarda en abrirse en cada punto


def rayo(u, v):
    return (u - CENTRO) / FOCAL, 1.0, (HORIZONTE - v) / FOCAL


def _penasco(x, z):
    """A qué distancia toca el rayo el peñasco, o infinito."""
    (cx, cy, cz), (rx, ry, rz) = PENASCO, RADIOS
    a = (x / rx) ** 2 + (1 / ry) ** 2 + (z / rz) ** 2
    b = -x * cx / rx ** 2 - cy / ry ** 2 + z * (OJO - cz) / rz ** 2
    c = (cx / rx) ** 2 + (cy / ry) ** 2 + ((OJO - cz) / rz) ** 2 - 1
    d = b * b - a * c
    return (-b - math.sqrt(d)) / a if d > 0 else math.inf


def fondo(u, v):
    """Distancia, a lo largo de y, a la que está lo que enseña el dibujo en (u, v)."""
    x, _, z = rayo(u, v)
    suelo = -OJO / z if z < 0 else math.inf
    if u < 330 and v < 1400:
        return LEJOS
    lado = x - INCLINA * z
    contrafuerte = (PIE_CONTRAFUERTE + INCLINA * OJO) / lado if lado > 0 else math.inf
    return min(suelo, _penasco(x, z), contrafuerte, COLUMNA)


def punto(u, v, y=None):
    x, _, z = rayo(u, v)
    y = fondo(u, v) if y is None else y
    return x * y, y, OJO + z * y


def en_dibujo(p):
    return CENTRO + FOCAL * p[0] / p[1], HORIZONTE + FOCAL * (OJO - p[2]) / p[1]


def filo(u):
    if u <= FILO[0][0]:
        return FILO[0][1]
    for (a, va), (b, vb) in zip(FILO, FILO[1:]):
        if u <= b:
            return va + (vb - va) * (u - a) / (b - a)
    return FILO[-1][1]


@dataclass
class Nudo:
    p: tuple  # sitio sobre la superficie
    ancho: float  # medio ancho de la grieta ya abierta
    llega: float  # fotogramas desde el golpe


def _quebrar(puntos, azar):
    """Parte cada tramo varias veces, moviendo el medio hacia un lado: línea de rotura, no curva."""
    for vuelta in range(4):
        salida = [puntos[0]]
        for (ua, va), (ub, vb) in zip(puntos, puntos[1:]):
            d = azar.uniform(-0.17, 0.17) * 0.9 ** vuelta
            salida += [((ua + ub) / 2 - d * (vb - va), (va + vb) / 2 + d * (ub - ua) * 0.6), (ub, vb)]
        puntos = salida
    return puntos


def grieta(semilla):
    """Tramos (Nudo, Nudo) de toda la grieta. Cada rama arranca cuando la madre llega a ese punto."""
    azar = random.Random(semilla * 7 + 3)
    ramas = []
    for origen, ancho_a, ancho_b, corre, puntos in RAMAS:
        antes, sale = 0.0, None
        if origen:
            sale, antes = ramas[origen[0]][1][origen[1]]
            puntos = [sale, *puntos]
        linea = _quebrar(puntos, azar)
        sitios, recorrido = [punto(u, v) for u, v in linea], [antes]
        for a, b in zip(sitios, sitios[1:]):
            recorrido.append(recorrido[-1] + min(math.dist(a, b), 0.3) / corre)
        n = len(linea) - 1
        anchos = [(ancho_a + (ancho_b - ancho_a) * k / n) * azar.uniform(0.62, 1.2) for k in range(n)] + [ancho_b * 0.3]
        ramas.append(([*zip(sitios, anchos, recorrido)], [(linea[k], recorrido[k]) for k in range(0, n + 1, 16)]))
    largo = max(r for nudos, _ in ramas for _, _, r in nudos)
    tramos = []
    for nudos, _ in ramas:
        nudos = [Nudo(p, w, CORRE * r / largo) for p, w, r in nudos]
        tramos += zip(nudos, nudos[1:])
    return tramos


def llega_a_lo_alto(tramos):
    """Fotogramas del golpe a que la grieta alcance su punto más alto en la pared."""
    return max((nudo for tramo in tramos for nudo in tramo if nudo.p[1] > COLUMNA - 0.01), key=lambda nudo: nudo.p[2]).llega


def abierta(desde):
    """Parte del ancho que ya se ha abierto, `desde` fotogramas después de llegar la rotura."""
    t = min(max(desde / ABRE, 0.0), 1.0)
    return 1 - (1 - t) ** 2


def a_la_grieta(p, tramos):
    """Distancia al borde de la grieta abierta; negativa, encima del hueco."""
    cerca = math.inf
    for a, b in tramos:
        ab = [y - x for x, y in zip(a.p, b.p)]
        t = sum((q - x) * d for q, x, d in zip(p, a.p, ab)) / (sum(d * d for d in ab) or 1)
        t = min(max(t, 0), 1)
        d = math.dist(p, [x + t * y for x, y in zip(a.p, ab)]) - (a.ancho + t * (b.ancho - a.ancho))
        cerca = min(cerca, d)
    return cerca
