"""Las piedras y los bloques del golpe, sin Blender: cuerpos con aristas que saltan, botan, ruedan y se paran.

Todo se calcula una vez desde la semilla y se guarda por cuartos de fotograma, así que un fotograma suelto sale igual.
"""
import math
import random
from dataclasses import dataclass, field

import lugar

GRAVEDAD, PASO, FPS = 9.8, 1 / 240, 30
CUARTO = 2  # pasos por cuarto de fotograma
REBOTE, ROCE = 0.2, 0.75
FRENA = 2.6  # m/s² en el borde: lo que la arena resiste a que algo ruede
QUIETO = 50  # fotogramas después del golpe en los que todo tiene que estar parado

# Los bloques salen de la punta de la columna que cuelga sobre el hueco de la pared: su cara en el dibujo (u, v), en orden.
BLOQUES = [
    [(2332, 812), (2400, 835), (2478, 818), (2470, 905), (2452, 948), (2398, 930), (2330, 898)],
    [(2336, 700), (2408, 672), (2400, 835), (2332, 812)],
    [(2408, 672), (2452, 690), (2484, 745), (2478, 818), (2400, 835)],
]
HONDO = (0.24, 0.17, 0.20)
ASOMA = 2.0  # fotogramas después del golpe: el hueco se abre con los bloques aún dentro
SUELTA = (3.0, 5.0, 6.5)
# Buscados por tanteo: caen delante de la pared, separados y a la vista.
EMPUJE = ((-0.42337783, -1.41226583, 0.17001331), (-1.26048952, -2.59231375, 0.270881), (-0.77804963, -2.41706496, 0.09277727))
GIRA = ((1.80627728, -1.01786179, -0.79231014), (-1.42891812, -2.6155193, -0.11367685), (0.07995533, 0.76162889, 0.20198283))


@dataclass
class Cuerpo:
    puntas: list  # vértices respecto al centro
    radio: float
    sale: float  # fotogramas desde el golpe; antes no se ve
    clase: str
    poses: list = field(default_factory=list)  # (centro, cuaternión) cada cuarto de fotograma desde `sale`
    golpes: list = field(default_factory=list)  # (fotogramas desde el golpe, sitio, fuerza)
    parado: float = math.inf

    def en(self, n):
        """Centro y giro `n` fotogramas después del golpe; None si aún no ha salido."""
        if n < self.sale:
            return None
        k = (n - self.sale) * 4
        i = min(int(k), len(self.poses) - 1)
        j = min(i + 1, len(self.poses) - 1)
        (a, q), (b, r) = self.poses[i], self.poses[j]
        t = k - int(k)
        return tuple(x + t * (y - x) for x, y in zip(a, b)), (q if t < 0.5 else r)

    def vertices(self, n):
        pose = self.en(n)
        if pose is None:
            return []
        m = matriz(pose[1])
        return [tuple(c + x for c, x in zip(pose[0], girar(m, p))) for p in self.puntas]


def matriz(q):
    w, x, y, z = q
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
            (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
            (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))


def girar(m, p):
    return tuple(f[0] * p[0] + f[1] * p[1] + f[2] * p[2] for f in m)


def cruz(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def _avanzar(q, w):
    a, b, c, d = q
    x, y, z = (k * PASO / 2 for k in w)
    q = (a - b * x - c * y - d * z, b + a * x + y * d - z * c, c + a * y + z * b - x * d, d + a * z + x * c - y * b)
    n = math.sqrt(sum(k * k for k in q))
    return tuple(k / n for k in q)


ARRIBA = (0.0, 0.0, 1.0)
_LADO = math.hypot(1, lugar.INCLINA)
CONTRAFUERTE = (-1 / _LADO, 0.0, lugar.INCLINA / _LADO)


def choques(p):
    """(cuánto se mete, normal) de un punto en el suelo, el contrafuerte y el peñasco."""
    x, y, z = p
    if z < 0:
        yield -z, ARRIBA
    dentro = (x - lugar.PIE_CONTRAFUERTE - lugar.INCLINA * z) / _LADO
    if dentro > 0:
        yield dentro, CONTRAFUERTE
    (cx, cy, cz), (rx, ry, rz) = lugar.PENASCO, lugar.RADIOS
    e = ((x - cx) / rx, (y - cy) / ry, (z - cz) / rz)
    lejos = math.sqrt(sum(k * k for k in e))
    if 0 < lejos < 1:
        g = (e[0] / rx, e[1] / ry, e[2] / rz)
        n = math.sqrt(sum(k * k for k in g))
        yield (1 - lejos) * lejos / n, tuple(k / n for k in g)


def _apoyar(c, q, puntas):
    m = matriz(q)
    return (c[0], c[1], -min(girar(m, p)[2] for p in puntas))


def _asentada(cuerpo, q):
    """Con tres puntas abajo, o casi: de canto no se queda."""
    m = matriz(q)
    altos = sorted(girar(m, p)[2] for p in cuerpo.puntas)
    return altos[2] - altos[0] < 0.0012 + 0.12 * cuerpo.radio


def simular(cuerpo, c, v, w, q=(1.0, 0.0, 0.0, 0.0), suelta=0.0, enterrada=False):
    """`suelta`: fotogramas que sigue quieto tras aparecer. `enterrada`: sale de la grieta; no toca el suelo hasta asomar."""
    c, v, w = list(c), list(v), list(w)
    inercia = 0.4 * (0.85 * cuerpo.radio) ** 2
    espera = round(suelta * 4) * CUARTO
    dentro = enterrada
    pasos = round((QUIETO - cuerpo.sale) * 4) * CUARTO
    for paso in range(pasos + 1):
        if paso % CUARTO == 0:
            cuerpo.poses.append((tuple(c), q))
        if paso < espera:
            continue
        v[2] -= GRAVEDAD * PASO
        tocan = []
        # Casi todo el tiempo está en el aire o solo tiene debajo el suelo: lo demás no se mira.
        solo_suelo = c[0] < lugar.PIE_CONTRAFUERTE - cuerpo.radio and math.dist(c, lugar.PENASCO) > 0.55 + cuerpo.radio
        if c[2] < cuerpo.radio or not solo_suelo:
            m = matriz(q)
            brazos = [girar(m, p) for p in cuerpo.puntas]
            if dentro:
                dentro = v[2] > 0 and min(r[2] for r in brazos) + c[2] < 0
            if dentro:
                pass
            elif solo_suelo:
                tocan = [(-c[2] - r[2], ARRIBA, r) for r in brazos if c[2] + r[2] < 0]
            else:
                tocan = [(hondo, n, r) for r in brazos for hondo, n in choques([a + b for a, b in zip(c, r)])]
        peor = {}
        for hondo, n, r in tocan:
            vp = [a + b for a, b in zip(v, cruz(w, r))]
            vn = sum(a * b for a, b in zip(vp, n))
            if vn < 0:
                if vn < -0.9 and (not cuerpo.golpes or cuerpo.sale + paso * PASO * FPS - cuerpo.golpes[-1][0] > 2):
                    cuerpo.golpes.append((cuerpo.sale + paso * PASO * FPS, (c[0] + r[0], c[1] + r[1], max(c[2] + r[2], 0)), -vn))
                rn = cruz(r, n)
                j = -(1 + (REBOTE if vn < -0.25 else 0)) * vn / (1 + sum(k * k for k in rn) / inercia)
                roza = [a - vn * b for a, b in zip(vp, n)]
                rapido = math.sqrt(sum(k * k for k in roza))
                impulso = [j * k for k in n]
                if rapido > 1e-6:
                    t = [k / rapido for k in roza]
                    rt = cruz(r, t)
                    f = min(ROCE * j, rapido / (1 + sum(k * k for k in rt) / inercia))
                    impulso = [a - f * b for a, b in zip(impulso, t)]
                v = [a + b for a, b in zip(v, impulso)]
                w = [a + b / inercia for a, b in zip(w, cruz(r, impulso))]
            if hondo > peor.get(n, 0):
                peor[n] = hondo
        for n, hondo in peor.items():
            c = [a + hondo * b for a, b in zip(c, n)]
        if tocan:  # la arena frena lo que rueda
            rapido = math.hypot(*w)
            frena = max(1 - FRENA / cuerpo.radio * PASO / rapido, 0) * 0.998 if rapido > 1e-9 else 0
            w = [k * frena for k in w]
        c = [a + b * PASO for a, b in zip(c, v)]
        q = _avanzar(q, w)
        # Desde hace seis fotogramas solo tiembla en el sitio: se da por parado entonces.
        if paso % CUARTO == 0 and paso - espera > 24 * CUARTO and not dentro and c[2] < cuerpo.radio:
            antes, giro = cuerpo.poses[-24]
            if math.dist(antes, c) < 0.003 and 1 - abs(sum(a * b for a, b in zip(giro, q))) < 6e-4 and _asentada(cuerpo, giro):
                del cuerpo.poses[-23:]
                c, q = antes, giro
                break
    else:
        return False
    cuerpo.poses.append((_apoyar(c, q, cuerpo.puntas), q))
    cuerpo.parado = cuerpo.sale + (len(cuerpo.poses) - 1) / 4
    return True


def _puntas(radio, azar, cuantas):
    """Puntos de una piedra partida: repartidos por un elipsoide aplastado, con saltos de tamaño."""
    eje = (azar.uniform(0.8, 1.0), azar.uniform(0.6, 0.9), azar.uniform(0.4, 0.68))
    salida, paso = [], math.pi * (3 - math.sqrt(5))
    for k in range(cuantas):
        z = 1 - 2 * (k + 0.5) / cuantas
        a, r = k * paso + azar.uniform(-0.5, 0.5), math.sqrt(1 - z * z)
        largo = radio * azar.uniform(0.78, 1.0)
        salida.append((largo * eje[0] * r * math.cos(a), largo * eje[1] * r * math.sin(a), largo * eje[2] * z))
    return salida


def _giro_al_azar(azar):
    q = [azar.gauss(0, 1) for _ in range(4)]
    n = math.sqrt(sum(k * k for k in q))
    return tuple(k / n for k in q)


def sobre_suelo(cuerpo, tramos, otras):
    """¿Acaba en un sitio donde el dibujo tiene suelo libre?"""
    c = cuerpo.poses[-1][0]
    if c[1] < 1.2:
        return True  # pasa bajo la cámara y ya no se ve
    u, v = lugar.en_dibujo((c[0], c[1], 0))
    if v < lugar.filo(u) + 14 + lugar.FOCAL * cuerpo.radio / c[1] * 0.5 or any(a < u < b and x < v < y for a, x, b, y in lugar.DIBUJADAS):
        return False
    if lugar.a_la_grieta((c[0], c[1], 0), tramos) < cuerpo.radio * 0.6:
        return False
    return all(math.dist(c, o.poses[-1][0]) > 0.8 * (cuerpo.radio + o.radio) for o in otras if cuerpo.radio > 0.012)


def bloque(k, empuje, gira):
    """El bloque k, ya caído; None si no se para a tiempo."""
    cara = BLOQUES[k]
    delante = [lugar.punto(u, v, lugar.COLUMNA) for u, v in cara]
    medio = [sum(x) / len(delante) for x in zip(*delante)]
    # Por detrás se parte sin regla: cada punta, a su hondura.
    azar, detras = random.Random(40 + k), []
    for x, _, z in delante:
        mengua = azar.uniform(0.45, 0.85)
        detras.append((medio[0] + mengua * (x - medio[0]), lugar.COLUMNA + HONDO[k] * azar.uniform(0.5, 1.1), medio[2] + mengua * (z - medio[2])))
    centro = (medio[0], lugar.COLUMNA + HONDO[k] * 0.45, medio[2])
    puntas = [tuple(a - b for a, b in zip(p, centro)) for p in delante + detras]
    cuerpo = Cuerpo(puntas, max(math.hypot(*p) for p in puntas), ASOMA, "bloque")
    return cuerpo if simular(cuerpo, centro, empuje, gira, suelta=SUELTA[k] - ASOMA) else None


def _bloques():
    salida = [bloque(k, EMPUJE[k], GIRA[k]) for k in range(len(BLOQUES))]
    if None in salida:
        raise ValueError(f"el bloque {salida.index(None)} no se para a tiempo")
    return salida


def _saltan(tramos, azar, otras):
    suelo = [(a, b) for a, b in tramos if a.p[2] < 1e-6 and a.p[1] < 4.1 and a.ancho > 0.012]
    pesos = [math.dist(a.p, b.p) * a.ancho for a, b in suelo]
    salida = []
    for k in range(190):
        grande = k < 62
        for _ in range(60):
            a, b = azar.choices(suelo, pesos)[0]
            if grande:
                radio = min(max(0.030 * math.exp(azar.gauss(0, 0.55)), 0.014), 0.095)
                sube = azar.uniform(1.2, 2.2) if azar.random() < 0.55 else azar.uniform(2.2, 4.1)
                sube *= 1 - 3.5 * max(radio - 0.05, 0)
            else:
                radio, sube = azar.uniform(0.005, 0.013), azar.triangular(0.8, 4.4, 1.6)
            lado, rumbo = azar.uniform(0.1, 1.15) * (0.6 if radio > 0.05 else 1), azar.uniform(0, 2 * math.pi)
            t = azar.random()
            sitio = [x + t * (y - x) for x, y in zip(a.p, b.p)]
            sitio[2] = -radio * 1.1
            sale = a.llega + azar.uniform(0.3, 1.2) + azar.choice((0, 0, 0, 1.5))
            piedra = Cuerpo(_puntas(radio, azar, 15 if grande else 8), radio, sale, "piedra" if grande else "china")
            giro = [azar.gauss(0, min(9, 0.35 / radio)) for _ in range(3)]
            ok = simular(piedra, sitio, (lado * math.cos(rumbo), lado * math.sin(rumbo) - 0.25, sube), giro, _giro_al_azar(azar), enterrada=True)
            if ok and sobre_suelo(piedra, tramos, otras + salida):
                salida.append(piedra)
                break
    return salida


def _esquirlas(bloques, tramos, azar, otras):
    """Lo que se parte de cada bloque al dar en el suelo."""
    salida = []
    for bloque in bloques:
        cuando, sitio, fuerza = max((g for g in bloque.golpes if g[1][2] < 0.02), key=lambda g: g[2])
        for _ in range(13):
            for _ in range(60):
                radio = min(max(0.020 * math.exp(azar.gauss(0, 0.6)), 0.008), 0.055)
                rumbo, lado = azar.uniform(0, 2 * math.pi), azar.uniform(0.3, 1.5)
                trozo = Cuerpo(_puntas(radio, azar, 12), radio, cuando, "esquirla")
                donde = (sitio[0] + 0.05 * math.cos(rumbo), sitio[1] + 0.05 * math.sin(rumbo), radio * 1.05)
                if any(True for _ in choques(donde)):
                    continue
                ok = simular(trozo, donde, (lado * math.cos(rumbo), lado * math.sin(rumbo) - 0.2, azar.uniform(0.4, 0.55) * fuerza),
                             [azar.gauss(0, 7) for _ in range(3)], _giro_al_azar(azar))
                if ok and sobre_suelo(trozo, tramos, otras + salida):
                    salida.append(trozo)
                    break
    return salida


def todo(semilla):
    """Todos los cuerpos del golpe, con los bloques delante."""
    azar = random.Random(semilla * 1000 + 17)
    tramos = lugar.grieta(semilla)
    bloques = _bloques()
    cuerpos = bloques + _esquirlas(bloques, tramos, azar, bloques)
    return cuerpos + _saltan(tramos, azar, cuerpos)
