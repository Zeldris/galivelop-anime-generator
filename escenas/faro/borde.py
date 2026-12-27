"""La forma y el paso de la ola de la transición. Solo biblioteca estándar; las cuentas valen también con matrices.

Es una sola ola grande que cruza el cuadro. Se mide en alturas de ola: `c` corre a lo largo de la cresta, `y` sube y `z`
viene hacia quien mira. A la derecha, el hombro, aún sin romper; en el centro, el labio que se enrosca; a la izquierda,
la espuma ya rota. Entra por la izquierda, crece hasta tapar el cuadro y se va por la derecha; `entrada` la usa en
espejo, para que venga hacia la torre. Por delante tiene lo que había y, por detrás, lo que viene.
"""
import math

from optica import ALTO, ANCHO

GIRO = math.radians(33)  # se mira desde el lado del hombro, para ver dentro del tubo
COS, SEN = math.cos(GIRO), math.sin(GIRO)
LEJOS = 4.6  # del ojo a la cresta, en alturas de ola
OJO = 0.42  # altura del ojo
BASE = ALTO + 45  # fila en la que queda el pie de la ola
HOMBRO, ROTO, COLA = 2.05, -1.55, -2.75  # `c` en que muere el hombro, en que la pared empieza a bajar y en que acaba
LLENA = (0.47, 0.55)  # parte del tramo en que la ola tapa el cuadro ella sola

# Por dónde va: (parte del tramo, columna de `c` = 0, px que mide una altura de ola, cuánto ha roto el labio).
PASO = ((0.0, -1400, 640, -0.35), (0.12, -720, 700, -0.2), (0.30, 520, 900, 0.1), (0.47, 1080, 1720, 0.45),
        (0.55, 1660, 1800, 0.7), (0.72, 2850, 1600, 0.9), (1.0, 6300, 1450, 1.1))


def suave(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def paso(ola):
    """(columna, escala, rotura) cuando el tramo va por `ola`: curva sin tirones por los puntos de `PASO`."""
    ola = min(max(ola, 0.0), 1.0)
    i = next(i for i in range(1, len(PASO)) if ola <= PASO[i][0])
    a, b = PASO[i - 1], PASO[i]
    ancho = b[0] - a[0]
    t = (ola - a[0]) / ancho

    def pendiente(j, k):
        """La del punto `j`: media armónica de las de sus lados, y así la curva no se pasa de largo."""
        lados = [(PASO[m + 1][k] - PASO[m][k]) / (PASO[m + 1][0] - PASO[m][0]) for m in (j - 1, j) if 0 <= m < len(PASO) - 1]
        if len(lados) == 1:
            return lados[0]
        return 2 * lados[0] * lados[1] / (lados[0] + lados[1]) if lados[0] * lados[1] > 0 else 0.0

    def curva(k):
        m, n = pendiente(i - 1, k) * ancho, pendiente(i, k) * ancho
        return ((2 * t ** 3 - 3 * t * t + 1) * a[k] + (t ** 3 - 2 * t * t + t) * m
                + (3 * t * t - 2 * t ** 3) * b[k] + (t ** 3 - t * t) * n)

    return curva(1), curva(2), curva(3)


def proyecta(c, y, z, columna, escala):
    """(columna, fila, cercanía) de un punto de la ola; `cercanía` vale 1 en la cresta y crece hacia quien mira."""
    cerca = LEJOS / (LEJOS - c * SEN - z * COS)
    return columna + escala * (c * COS - z * SEN) * cerca, BASE - escala * OJO - escala * (y - OJO) * cerca, cerca


def alto_pared(c, ola):
    """Altura de la cresta: entera en el centro, muere en el hombro y, por detrás, bajo la espuma."""
    if c > 0:
        return 1 - suave(c / HOMBRO) ** 0.9 + 0.05 * math.sin(c * 5.1) * suave(c / 0.4) * suave((HOMBRO - c) / 0.5)
    return (1 + 0.04 * math.sin(c * 4.3)) * suave((c - ROTO + 0.75) / 0.8) * cae(ola)


def alto_espuma(c, ola):
    """Altura de la espuma rota: nace donde cae el labio, pasa de la cresta y se deshace por la cola."""
    sube = suave((-0.12 - c) / 1.0) ** 0.8
    baja = suave((c - COLA) / 1.35)
    return 1.1 * sube * baja * cae(ola)


def pie_espuma(c):
    """Cuánto viene hacia quien mira el pie de la espuma. Donde ella tapa, lo bastante para caer por debajo del cuadro:
    si no, entre los dos asoma lo que hay al otro lado. En la punta de la cola se recoge."""
    justo = (0.25 - c * SEN) / COS  # a la distancia de la cresta, que es donde el suelo queda en `BASE`
    entra, cola = suave((-0.4 - c) / 0.6), suave((c - COLA) / 0.6)
    return 0.7 + max(justo - 0.7, 0) * entra * (0.3 + 0.7 * cola)


def cae(ola):
    """Con la ola ya pasada, el agua se desploma."""
    return 1 - 0.42 * suave((ola - 0.55) / 0.45)


def rotura(c, rota):
    """De 0, sin romper, a 1, con el labio ya caído."""
    return suave((0.62 + rota - c) / 1.25)


def frontera(ola):
    """Columna que separa lo que viene, a la izquierda, de lo que había: cruza el cuadro con la ola tapándolo entero."""
    a, b = LLENA
    return -60 + (ANCHO + 120) * min(max((ola - a) / (b - a), 0.0), 1.0)


def cima(columna, ola):
    """Fila más alta del agua en esa columna; ALTO o más, si no la hay."""
    sitio, escala, _ = paso(ola)
    alta, antes = float("inf"), None
    for i in range(121):
        c = COLA + (HOMBRO - COLA) * i / 120
        x, y, _ = proyecta(c, max(alto_pared(c, ola), alto_espuma(c, ola)), 0.0, sitio, escala)
        if antes and antes[0] <= columna <= x:
            alta = min(alta, antes[1] + (y - antes[1]) * (columna - antes[0]) / max(x - antes[0], 1e-9))
        antes = x, y
    return alta
