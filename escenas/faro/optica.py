"""Las cuentas de la cámara del faro, sobre el encuadre del Plano. Solo biblioteca estándar.

`encuadrar` pone el tamaño del cuadro, la escala y la linterna de `encuadre.py`; sin llamarla, la lámina de 1920×1080.

La lente va desplazada: en vertical, según la toma, y de lado, según por dónde vaya la cámara, para que la linterna
quede fija en su píxel. La cámara mira a +y; las ternas son (x, y, z) de la Escena.
"""
import math

import encuadre

# La lámina en la que está medida la torre: px por unidad, la fila del horizonte y la altura del ojo.
PX_LAMINA, HORIZONTE, OJO = 84.0, 880, 1.8
FILA_LAMPARA = 270  # la de la linterna en esa lámina
DISTANCIA = 31.8

# Lo que pone `encuadrar`: el cuadro en px, px por unidad, la focal en px, el píxel de la linterna y el paseo.
ENCUADRE = None
ANCHO = ALTO = PX = FOCAL = 0
LINTERNA, PASEO = {}, {}


def encuadrar(size=encuadre.LAMINA, composicion="a"):
    global ENCUADRE, ANCHO, ALTO, PX, FOCAL
    ENCUADRE = encuadre.elegir(size, composicion)
    ANCHO, ALTO, PX = ENCUADRE.ancho, ENCUADRE.alto, ENCUADRE.px
    FOCAL = PX * DISTANCIA
    LINTERNA.update(ENCUADRE.linterna)
    PASEO.update(ENCUADRE.paseo)


encuadrar()


def altura(y):
    """Altura en la Escena de una fila de la lámina."""
    return OJO + (HORIZONTE - y) / PX_LAMINA


LAMPARA = (0.0, 0.0, altura(FILA_LAMPARA))
SALIDA = 1.9  # las luces de la linterna nacen fuera del balcón
# El eje del haz se mueve en este plano, que pasa por la linterna: lo que baja viene hacia quien mira y acaba en el agua
# de delante de la torre.
PLANO = tuple(i / math.hypot(1, 4.7 / LAMPARA[2]) for i in (0.0, 1.0, -4.7 / LAMPARA[2]))

RADIO_HAZ = 0.65  # de la lente: con esta parte de su radio, a cada lado, nace el haz
HOLGURA = 1.5  # px que deja el haz hasta la piedra y la cúpula, para no pisar su contorno


def desvio(toma, x):
    """Desplazamiento de la lente, en px, que deja la linterna fija en su sitio con la cámara en `x`."""
    return ANCHO / 2 - LINTERNA[toma][0] - FOCAL * x / DISTANCIA


def horizonte(toma):
    """Fila del horizonte en el cuadro: la que deja la linterna a la altura que pide la toma."""
    return LINTERNA[toma][1] + (HORIZONTE - FILA_LAMPARA) * PX / PX_LAMINA


def pie_del_agua(toma):
    """Px por debajo del horizonte en que empieza el mar: hasta el borde del cuadro y algo más."""
    agua = ALTO - horizonte(toma)
    return agua + max(35, 0.1 * agua)  # cuanto más agua, más suben sus olas en px


def rayo(toma, x, px, py):
    """Hacia dónde mira el píxel, con la cámara en `x`."""
    return (px - ANCHO / 2 + desvio(toma, x), FOCAL, horizonte(toma) - py)


def proyecta(toma, x, punto):
    """El píxel de un punto de la Escena, con la cámara en `x`."""
    lejos = punto[1] + DISTANCIA
    return (ANCHO / 2 - desvio(toma, x) + FOCAL * (punto[0] - x) / lejos,
            horizonte(toma) - FOCAL * (punto[2] - OJO) / lejos)


def en_plano(toma, x, px, py):
    """El punto de `PLANO` que se ve en ese píxel."""
    ojo, hacia = (x, -DISTANCIA, OJO), rayo(toma, x, px, py)
    lejos = _por(PLANO, tuple(a - b for a, b in zip(LAMPARA, ojo))) / _por(PLANO, hacia)
    return tuple(a + lejos * b for a, b in zip(ojo, hacia))


def eje_del_giro(giro, baja):
    """Hacia dónde sale la luz de un faro que gira: `giro`, visto desde arriba, 0 a la derecha y 90 al fondo; `baja`,
    lo que cae hacia el agua. En grados."""
    a, b = math.radians(giro), math.radians(baja)
    return math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), -math.sin(b)


def rayo_del_haz(linterna, angulo, medio, radio, s):
    """De dónde sale, en px, y hacia qué ángulo va el rayo `s` del haz: de -1, un borde, a 1, el otro.

    Nacen repartidos a lo ancho de la lente y se van abriendo: a lo lejos, los bordes van en `angulo` ± `medio`.
    """
    a = math.radians(angulo)
    return (linterna[0] - s * radio * math.sin(a), linterna[1] + s * radio * math.cos(a)), angulo + s * medio


def abertura(linterna, angulo, medio, radio, arriba, abajo):
    """(primero, último) de los rayos que salen por el cristal, o None si no sale ninguno.

    `arriba` y `abajo` son los píxeles de la cúpula y los de la torre desde la galería: entre los dos está la ventana.
    """
    lado = 1 if math.cos(math.radians(angulo)) > 0 else -1  # hacia la izquierda, el borde de arriba es el otro

    def pasa(t, puntos, signo):
        (x, y), hacia = rayo_del_haz(linterna, angulo, medio, radio, lado * t)
        c, s = math.cos(math.radians(hacia)), math.sin(math.radians(hacia))
        return all(signo * lado * ((py - y) * c - (px - x) * s) >= HOLGURA
                   for px, py in puntos if (px - x) * c + (py - y) * s > 0)

    def limite(puntos, signo):
        """Hasta qué rayo se llega desde el borde que está libre: el de abajo para la cúpula, el de arriba para la torre."""
        libre, tapado = -signo, signo
        if pasa(tapado, puntos, signo):
            return tapado
        if not pasa(libre, puntos, signo):
            return libre
        for _ in range(30):
            medio_camino = (libre + tapado) / 2
            if pasa(medio_camino, puntos, signo):
                libre = medio_camino
            else:
                tapado = medio_camino
        return libre

    alto, bajo = limite(arriba, -1), limite(abajo, 1)
    if alto >= bajo:
        return None
    return tuple(sorted((lado * alto, lado * bajo)))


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
