"""Los bordes de la ola de la transición, en píxeles de la lámina de 1920×1080. Solo biblioteca estándar.

La ola son varias filas de agua, una delante de otra. La de más arriba lleva el borde de la Escena, y la última, abajo,
el del vídeo: un encaje de espuma. En `entrada` sube; en `cierre` baja y es lo mismo al revés. Siempre queda la Escena
por encima de la ola y el vídeo por debajo.
"""
import math
import random
from collections import namedtuple

from optica import ALTO, ANCHO
from tiempos import OLA_LLENA, suave

FILAS = (0.0, 0.34, 0.62)  # turno de la cresta de cada fila, de 0, la primera en subir, a 1, la última
ENCAJE = 1.0  # turno del borde de abajo
SENOS = ((24, 760, 2.1), (13, 330, -3.4), (5, 140, 5.2))  # alto en px, largo en px y radianes por segundo
VAIVEN = sum(alto for alto, _, _ in SENOS)
GARRA = (430, 330, 330)  # px de agua, como mucho, en la garra más larga de cada fila
FLECOS = 210  # px que cuelga el encaje por debajo de su línea
TAPADO = 230  # px por encima de esa línea hasta los que puede haber agujeros: ahí detrás ya tiene que estar el vídeo
FALDA = 90  # px que sigue cada fila por detrás de la siguiente
HOLGURA = 40  # px de más fuera del cuadro, para las gotas y la espuma del canto
LADOS = 560  # px de ola a cada lado del cuadro
DERIVA = 120  # px por segundo que corren las garras hacia la derecha

# `x`, en el agua, que deriva; `sube` y `baja`: ancho a cada lado de la punta; `vuelta`: radianes que se enrosca.
Garra = namedtuple("Garra", "x sube baja largo vuelta")


def garras(semilla, fila):
    """Las garras de una fila, seguidas y sin solaparse, de lado a lado."""
    azar = random.Random(semilla * 1000 + fila)
    lista, x = [], -LADOS - azar.uniform(0, 300)
    while x < ANCHO + LADOS:
        largo = GARRA[fila] * azar.uniform(0.5, 1)
        ancho = largo * azar.uniform(1.15, 1.5)
        sube = ancho * azar.uniform(0.56, 0.68)
        lista.append(Garra(x + sube, sube, ancho - sube, largo, azar.uniform(1.9, 2.6)))
        x += ancho
    return lista


def alzada(x, garra):
    """De 0, al pie de la garra, a 1, en la punta."""
    p = (garra.x - x) / garra.sube if x < garra.x else (x - garra.x) / garra.baja
    return max(0.0, 1 - math.sqrt(p * p + 0.0009)) ** 1.6


def linea(x, segundos, turno):
    """Lo que ondula un borde, en px."""
    return sum(alto * math.sin(x / largo * math.tau + ritmo * segundos + 9 * turno * (i + 1))
               for i, (alto, largo, ritmo) in enumerate(SENOS))


def pasada(ola, turno, baja=False):
    """Camino hecho hacia arriba, de 0 a 1, por el borde de ese `turno` cuando el tramo va por `ola`."""
    if baja:
        ola = 1 - ola
    return suave((ola - turno * OLA_LLENA[1]) / OLA_LLENA[0])


def cresta(x, ola, segundos, fila, baja=False):
    """Fila del píxel en que nacen las garras: de ahí para abajo, agua."""
    desde, hasta = ALTO + max(GARRA) + VAIVEN + HOLGURA, -2 * VAIVEN - HOLGURA - FALDA
    return desde + (hasta - desde) * pasada(ola, FILAS[fila], baja) + linea(x, segundos, FILAS[fila])


def encaje(x, ola, segundos, baja=False):
    """Fila del píxel en que acaba el agua entera; por debajo cuelgan los flecos y se ve el vídeo."""
    desde, hasta = ALTO + TAPADO + VAIVEN + HOLGURA, -FLECOS - VAIVEN - HOLGURA
    return desde + (hasta - desde) * pasada(ola, ENCAJE, baja) + linea(x, segundos, ENCAJE)
