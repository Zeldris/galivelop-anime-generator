"""La caída del dado, sin Blender: un sólido que bota y rueda sobre un plano hasta pararse.

El d20 es igual a sí mismo al girarlo de cara a cara, así que se simula un dado sin números y luego se le ponen de modo que
quede arriba el pedido. El movimiento no se toca: solo se gira entero alrededor de la vertical para que el número acabe derecho.
"""
import math
import random
from dataclasses import dataclass

import d20

PASO = 1 / 1200
GRAVEDAD = 62.0
REBOTE, ROCE = 0.36, 0.55
INERCIA = 0.458  # de un icosaedro macizo de masa 1 y radio inscrito 1
DURA = 2.2
VENTANA = 0.03  # s: los contactos más juntos son un solo golpe
# La sacudida de la cámara: golpes que la mueven, cuánto sube por unidad de fuerza, fotogramas que dura, vaivén y apagado.
TIEMBLA_DESDE, SACUDIDA, SACUDE, VAIVEN, APAGA = 7, 0.0016, 6, 2.4, 0.7

PUNTAS = sorted({tuple(round(x, 9) for x in v) for c in d20.CARAS.values() for v in c.vertices})


@dataclass
class Golpe:
    t: float
    sitio: tuple
    fuerza: float  # velocidad con la que llega


@dataclass
class Caida:
    centros: list  # uno por PASO, con z = 1 al estar parado sobre una cara
    giros: list  # matrices 3x3
    golpes: list
    parada: float  # segundo desde el que ya no se mueve

    def en(self, t):
        k = min(round(t / PASO), len(self.centros) - 1)
        if k < 0:  # antes de empezar sigue llegando en línea recta, fuera de cuadro
            a, b = self.centros[:2]
            return tuple(x + k * (y - x) for x, y in zip(a, b)), self.giros[0]
        return self.centros[k], self.giros[k]


def por(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def vuelta(a):
    return tuple(zip(*a))


def _eje(eje, angulo):
    x, y, z = eje
    c, s = math.cos(angulo), math.sin(angulo)
    d = 1 - c
    return ((c + x * x * d, x * y * d - z * s, x * z * d + y * s), (y * x * d + z * s, c + y * y * d, y * z * d - x * s),
            (z * x * d - y * s, z * y * d + x * s, c + z * z * d))


def _derecha(m):
    """Quita el error que se va juntando: tres filas unitarias y perpendiculares."""
    a = m[0]
    n = math.sqrt(d20.punto(a, a))
    a = tuple(x / n for x in a)
    p = d20.punto(a, m[1])
    b = tuple(y - p * x for x, y in zip(a, m[1]))
    n = math.sqrt(d20.punto(b, b))
    b = tuple(x / n for x in b)
    return a, b, d20.cruz(a, b)


def _simular(tirada):
    """Tirada hacia +x desde x negativa; todo lo demás lo decide la semilla."""
    azar = random.Random(tirada)
    c = [-5.5, 0.0, azar.uniform(2.4, 3.8)]
    v = [azar.uniform(6.5, 10.5), azar.uniform(-0.6, 0.6), azar.uniform(-4, 1)]
    w = [azar.uniform(-4, 4), azar.uniform(5, 13), azar.uniform(-4, 4)]
    eje = [azar.gauss(0, 1) for _ in range(3)]
    n = math.sqrt(d20.punto(eje, eje))
    m = _eje([x / n for x in eje], azar.uniform(0, 2 * math.pi))
    centros, giros, golpes = [], [], []
    for paso in range(int(DURA / PASO)):
        centros.append(tuple(c))
        giros.append(m)
        v[2] -= GRAVEDAD * PASO
        brazos = [d20.girar(m, p) for p in PUNTAS]
        tocan = [r for r in brazos if c[2] + r[2] < 0]
        llegan = [v[2] + w[0] * r[1] - w[1] * r[0] for r in tocan]
        fuerte = -min(llegan, default=0)
        if fuerte > 1.5:
            nuevo = not golpes or paso * PASO - golpes[-1].t > VENTANA
            if nuevo or fuerte > golpes[-1].fuerza:
                r = tocan[llegan.index(-fuerte)]
                golpe = Golpe(paso * PASO, (c[0] + r[0], c[1] + r[1]), fuerte)
                if nuevo:
                    golpes.append(golpe)
                else:  # dentro de la ventana manda el contacto más fuerte
                    golpes[-1] = golpe
        juntos = [0.0] * len(tocan)
        for _ in range(6 if tocan else 0):
            for k, r in enumerate(tocan):
                u = (v[0] + w[1] * r[2] - w[2] * r[1], v[1] + w[2] * r[0] - w[0] * r[2], v[2] + w[0] * r[1] - w[1] * r[0])
                quiere = -REBOTE * llegan[k] if llegan[k] < -1.2 else 0.0
                j = (quiere - u[2]) / (1 + (r[0] ** 2 + r[1] ** 2) / INERCIA)
                j = max(juntos[k] + j, 0) - juntos[k]
                juntos[k] += j
                f = [0.0, 0.0, j]
                lado = math.hypot(u[0], u[1])
                if lado > 1e-9:
                    t = (u[0] / lado, u[1] / lado, 0)
                    b = d20.cruz(r, t)
                    roce = min(lado / (1 + d20.punto(b, b) / INERCIA), ROCE * juntos[k] / 2)
                    f[0], f[1] = -roce * t[0], -roce * t[1]
                g = d20.cruz(r, f)
                for i in range(3):
                    v[i] += f[i]
                    w[i] += g[i] / INERCIA
        if tocan:
            # La arena se come parte del giro y del empuje.
            for i in range(3):
                w[i] *= 1 - 3.0 * PASO
                v[i] *= 1 - 1.5 * PASO
            c[2] -= 0.25 * min(c[2] + r[2] for r in tocan)
        for i in range(3):
            c[i] += v[i] * PASO
        rapido = math.sqrt(d20.punto(w, w))
        if rapido > 1e-9:
            m = _derecha(por(_eje([x / rapido for x in w], rapido * PASO), m))
    return centros, giros, golpes


def _parada(centros, giros):
    """Desde qué paso no se separa de cómo acaba más de lo que se ve."""
    fin, arriba = centros[-1], giros[-1]
    for k in range(len(centros) - 1, -1, -1):
        lejos = math.dist(centros[k], fin)
        torcido = max(abs(a - b) for x, y in zip(giros[k], arriba) for a, b in zip(x, y))
        if lejos > 0.006 or torcido > 0.006:
            return k + 1
    return 0


def caer(tirada, numero, giro, tercio=0):
    """La caída que acaba en el origen con `numero` arriba. `tercio` elige entre las tres direcciones de llegada posibles."""
    centros, giros, golpes = _simular(tirada)
    fin = giros[-1]
    abajo = max(d20.CARAS, key=lambda n: d20.girar(fin, d20.CARAS[n].normal)[2])
    cara = d20.girar(fin, d20.CARAS[abajo].arriba)
    queda = math.degrees(math.atan2(-cara[0], cara[1]))
    a = math.radians(giro - queda + 120 * tercio)
    mundo = ((math.cos(a), -math.sin(a), 0), (math.sin(a), math.cos(a), 0), (0, 0, 1))
    numeros = por(vuelta(por(mundo, fin)), d20.pose(numero, giro))
    x0, y0 = centros[-1][:2]
    mover = lambda p: d20.girar(mundo, (p[0] - x0, p[1] - y0, p[2] if len(p) > 2 else 0))
    k = _parada(centros, giros)
    centros = [mover(p) for p in centros[:k]] + [(0.0, 0.0, 1.0)]
    giros = [por(por(mundo, m), numeros) for m in giros[:k]] + [d20.pose(numero, giro)]
    return Caida(centros, giros, [Golpe(g.t, mover(g.sitio)[:2], g.fuerza) for g in golpes if g.t < k * PASO], k * PASO)


def temblor(golpes, t, fps):
    """Cuánto sube la cámara en el instante `t`: la suma de las sacudidas que sigan vivas."""
    sube = 0.0
    for golpe in golpes:
        k = round((t - golpe.t) * fps, 6)  # fotogramas desde el golpe, sin el error del redondeo
        if golpe.fuerza >= TIEMBLA_DESDE and 0 <= k < SACUDE:
            sube += SACUDIDA * golpe.fuerza * math.cos(VAIVEN * k) * math.exp(-APAGA * k)
    return sube


def claves_temblor(golpes, fps):
    """Las claves de la cámara, (instante, subida), para unirlas con rectas."""
    instantes = set()
    for golpe in golpes:
        if golpe.fuerza >= TIEMBLA_DESDE:
            # Un cuarto de fotograma antes sigue en su sitio; luego, cada medio fotograma hasta que se apaga.
            instantes.add(golpe.t - 0.25 / fps)
            instantes.update(golpe.t + k / 2 / fps for k in range(2 * SACUDE + 1))
    return [(t, temblor(golpes, t, fps)) for t in sorted(instantes)]


def desde(caida):
    """Por dónde llega, en grados desde +x."""
    x, y = caida.centros[0][:2]
    return math.degrees(math.atan2(y, x)) % 360
