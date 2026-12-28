"""Dónde va cada cosa en pantalla según el tamaño del Plano. Solo biblioteca estándar.

El encuadre cambia la lente y dónde cae la linterna; la torre, las rocas y la cámara son las mismas. En los formatos
estrechos el muelle se corre en el mundo para que quepa junto al faro, y las gaviotas, en la pantalla.
"""
from typing import NamedTuple

from tiempos import LINTERNA

LAMINA = (1920, 1080)
FRANJA = 420  # px de abajo que, en vertical, tapan los botones de Shorts y Reels
PASEO = {"entrada": (5.7, 8.7), "cierre": (-5.7, -8.7)}  # de dónde a dónde va la cámara, de lado


class Encuadre(NamedTuple):
    ancho: int
    alto: int
    px: float  # por unidad de la Escena, a la distancia de la torre
    linterna: dict  # su píxel fijo, por toma
    texto: dict  # la caja (x0, y0, x1, y1) que se propone para el texto, por toma
    muelle: tuple = (0, 0)  # cuánto se corre en el mundo, en x y en y
    gaviotas: tuple = None  # (ancho, alto, baja, tamaño): x*ancho, y*alto + baja, envergadura*tamaño
    paseo: dict = PASEO


def _encuadre(size, px, entrada, cierre, texto_entrada, texto_cierre, muelle, gaviotas):
    return Encuadre(*size, px, {"entrada": entrada, "cierre": cierre},
                    {"entrada": texto_entrada, "cierre": texto_cierre}, muelle, gaviotas)


_VERTICAL, _CUADRADO = (1080, 1920), (1080, 1080)
_GAVIOTAS_V, _GAVIOTAS_C = (0.5, 1.47, 40, 0.7), (0.52, 1.1, 10, 0.7)

# Dos composiciones provisionales por formato nuevo: la persona elige una y la otra se borra de aquí.
# A: el faro grande y a un lado. B: el faro pequeño y más abajo, y en `cierre` la consola en primer plano.
ENCUADRES = {
    LAMINA: {"a": Encuadre(*LAMINA, 84.0, LINTERNA, {"entrada": (640, 270, 1800, 870), "cierre": (80, 160, 1200, 520)})},
    _VERTICAL: {
        "a": _encuadre(_VERTICAL, 74.0, (440, 700), (742, 720),
                       (90, 160, 990, 590), (90, 160, 990, 610), (5.2, -3.0), _GAVIOTAS_V),
        "b": _encuadre(_VERTICAL, 56.0, (540, 960), (795, 890),
                       (90, 200, 990, 890), (90, 200, 990, 820), (3.6, -8.0), _GAVIOTAS_V),
    },
    _CUADRADO: {
        "a": _encuadre(_CUADRADO, 60.0, (360, 445), (775, 445),
                       (60, 50, 1020, 360), (60, 50, 1020, 360), (2.9, -2.0), _GAVIOTAS_C),
        "b": _encuadre(_CUADRADO, 48.0, (700, 560), (840, 560),
                       (60, 60, 1020, 500), (60, 60, 1020, 480), (1.55, -7.0), _GAVIOTAS_C),
    },
}


def elegir(size, composicion="a"):
    suyas = ENCUADRES.get(tuple(size))
    if suyas is None:
        raise ValueError(f"no hay encuadre para {size[0]}×{size[1]}")
    if composicion not in suyas:
        raise ValueError(f"no hay composición {composicion!r} para {size[0]}×{size[1]}")
    return suyas[composicion]
