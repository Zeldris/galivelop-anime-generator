"""Las cuentas de la cámara del faro, sobre la lámina de 1920×1080. Solo biblioteca estándar.

La lente va desplazada: en vertical, según la toma, y de lado, según por dónde vaya la cámara, para que la linterna
quede fija en su píxel. La cámara mira a +y; las ternas son (x, y, z) de la Escena.
"""
import math

from tiempos import LINTERNA

ANCHO, ALTO = 1920, 1080  # la lámina en la que están medidos los píxeles
PX, HORIZONTE, OJO = 84.0, 880, 1.8  # px por unidad, y la fila del horizonte y la altura del ojo con que se midió
FILA_LAMPARA = 270  # la de la linterna en la lámina de la torre
DISTANCIA = 31.8
FOCAL = PX * DISTANCIA  # en px
PASEO = {"entrada": (5.7, 8.7), "cierre": (-5.7, -8.7)}  # de dónde a dónde va la cámara, de lado


def altura(y):
    """Altura en la Escena de una fila de la lámina."""
    return OJO + (HORIZONTE - y) / PX


LAMPARA = (0.0, 0.0, altura(FILA_LAMPARA))
# El eje del haz se mueve en este plano, que pasa por la linterna: lo que baja viene hacia quien mira y acaba en el agua
# de delante de la torre.
PLANO = tuple(i / math.hypot(1, 4.7 / LAMPARA[2]) for i in (0.0, 1.0, -4.7 / LAMPARA[2]))

CERCA = 0.95  # el haz se dibuja a esta parte de su distancia al ojo


def delante(ojo, punto):
    """El mismo píxel, más cerca: así el haz pasa por delante de la torre y se ve nacer en la lente."""
    return tuple(a + CERCA * (b - a) for a, b in zip(ojo, punto))


def desvio(toma, x):
    """Desplazamiento de la lente, en px, que deja la linterna fija en su sitio con la cámara en `x`."""
    return ANCHO / 2 - LINTERNA[toma][0] - FOCAL * x / DISTANCIA


def horizonte(toma):
    """Fila del horizonte en el cuadro: la que deja la linterna a la altura que pide la toma."""
    return HORIZONTE + LINTERNA[toma][1] - FILA_LAMPARA


def pie_del_agua(toma):
    """Px por debajo del horizonte en que empieza el mar: hasta el borde del cuadro y algo más."""
    return ALTO - horizonte(toma) + 35


def rayo(toma, x, px, py):
    """Hacia dónde mira el píxel, con la cámara en `x`."""
    return (px - ANCHO / 2 + desvio(toma, x), FOCAL, horizonte(toma) - py)


def _cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _por(a, b):
    return sum(i * j for i, j in zip(a, b))


def _unitario(a):
    largo = math.hypot(*a)
    return tuple(i / largo for i in a)


def cono(ojo, rayo, linterna, angulo, medio):
    """Eje y media abertura del cono que en pantalla ocupa justo `angulo` ± `medio`, vista la linterna en ese píxel.

    Cada borde es un plano por el ojo y la linterna; el eje va en `PLANO`, a igual distancia de los dos.
    """
    hacia = tuple(a - b for a, b in zip(LAMPARA, ojo))

    def borde(grados):
        a = math.radians(grados)
        return _unitario(_cruz(hacia, rayo(linterna[0] + 100 * math.cos(a), linterna[1] + 100 * math.sin(a))))

    uno, otro = borde(angulo - medio), borde(angulo + medio)  # el segundo, mirando hacia fuera
    eje = _unitario(_cruz(PLANO, tuple(a + b for a, b in zip(uno, otro))))
    if _por(eje, uno) < 0:
        eje = tuple(-i for i in eje)
    return eje, math.asin(_por(eje, uno))
