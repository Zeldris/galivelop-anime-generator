"""El d20 sin Blender: caras, numeración, trazos de los números y pose con un número arriba.

La unidad es el radio de la esfera inscrita: la distancia del centro a cada cara.
"""
import math
from collections import namedtuple
from itertools import combinations

Cara = namedtuple("Cara", "vertices centro normal derecha arriba")

# Vecinas de cada número en un d20 corriente: las opuestas suman 21.
VECINAS = {1: (7, 13, 19), 2: (12, 18, 20), 3: (16, 17, 19), 4: (11, 14, 18), 5: (13, 15, 18), 6: (9, 14, 16),
           7: (1, 15, 17), 8: (10, 16, 20), 9: (6, 11, 19), 10: (8, 12, 17), 11: (4, 9, 13), 12: (2, 10, 15),
           13: (1, 5, 11), 14: (4, 6, 20), 15: (5, 7, 12), 16: (3, 6, 8), 17: (3, 7, 10), 18: (2, 4, 5),
           19: (1, 3, 9), 20: (2, 8, 14)}

# Cifras a golpe de cincel: rectas, en una caja de alto 1 centrada en 0.
CIFRAS = {
    "0": [[(0, .5), (.27, .17), (.24, -.25), (0, -.5), (-.26, -.2), (-.25, .2), (0, .5)]],
    "1": [[(-.16, .28), (.03, .5), (.01, -.5)]],
    "2": [[(-.25, .27), (-.02, .5), (.25, .27), (-.27, -.47), (.29, -.45)]],
    "3": [[(-.25, .46), (.26, .44), (-.04, .07), (.27, -.16), (.05, -.5), (-.28, -.34)]],
    "4": [[(.07, .5), (-.3, -.14), (.32, -.1)], [(.13, .17), (.1, -.5)]],
    "5": [[(.25, .47), (-.2, .48), (-.23, .08), (.14, .1), (.26, -.19), (.06, -.5), (-.27, -.38)]],
    "6": [[(.18, .5), (-.2, .04), (-.23, -.3), (0, -.5), (.25, -.27), (.1, -.02), (-.2, -.08)]],
    "7": [[(-.27, .44), (.28, .47), (-.07, -.5)]],
    "8": [[(0, .5), (.22, .27), (-.25, -.25), (0, -.5), (.26, -.25), (-.22, .27), (0, .5)]],
    "9": [[(.2, .08), (-.08, .02), (-.24, .28), (0, .5), (.23, .3), (.2, -.04), (-.16, -.5)]],
}


def punto(a, b):
    return sum(x * y for x, y in zip(a, b))


def cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unitario(a):
    largo = math.sqrt(punto(a, a))
    return tuple(x / largo for x in a)


def _triangulos():
    oro = (1 + math.sqrt(5)) / 2
    escala = math.sqrt(3) / oro ** 2  # la arista 2 tiene de radio inscrito oro² / √3
    puntos = [tuple(v * escala for v in p) for a in (-1, 1) for b in (-oro, oro)
              for p in ((0, a, b), (a, b, 0), (b, 0, a))]
    lado = 2 * escala
    return [t for t in combinations(puntos, 3) if all(abs(math.dist(p, q) - lado) < 1e-6 for p, q in combinations(t, 2))]


def _numerar(triangulos):
    """Reparte los números para que las caras que comparten arista sean las de VECINAS."""
    junto = [[j for j, b in enumerate(triangulos) if len(set(a) & set(b)) == 2] for a in triangulos]
    orden = [1]
    for numero in orden:
        orden += [v for v in VECINAS[numero] if v not in orden]

    def seguir(puestos):
        if len(puestos) == 20:
            return puestos
        numero = orden[len(puestos)]
        for cara in range(20):
            if cara not in puestos.values() and all(cara in junto[puestos[v]] for v in VECINAS[numero] if v in puestos):
                hecho = seguir({**puestos, numero: cara})
                if hecho:
                    return hecho
        return None

    return seguir({})


def _cara(vertices):
    centro = tuple(sum(c) / 3 for c in zip(*vertices))
    normal = _unitario(centro)
    arriba = _unitario(tuple(v - c for v, c in zip(vertices[0], centro)))
    return Cara(vertices, centro, normal, cruz(arriba, normal), arriba)


_TRIANGULOS = _triangulos()
CARAS = {numero: _cara(_TRIANGULOS[i]) for numero, i in sorted(_numerar(_TRIANGULOS).items())}
LADO = math.dist(*CARAS[1].vertices[:2])


def al_borde(p):
    """Lo que le falta a un punto de la cara (derecha, arriba) para llegar a la arista más cercana."""
    x, y = p
    return LADO / (2 * math.sqrt(3)) - max(-y, *(s * x * math.sqrt(3) / 2 + y / 2 for s in (-1, 1)))


def trazos(numero):
    """Líneas del número en (derecha, arriba), con el centro de la cara en el origen."""
    cifras = str(numero)
    alto, paso = (0.5, 0) if len(cifras) == 1 else (0.38, 0.27)
    salida = []
    for i, cifra in enumerate(cifras):
        x0 = (i - (len(cifras) - 1) / 2) * paso
        salida += [[(x0 + x * alto, y * alto - 0.05) for x, y in trazo] for trazo in CIFRAS[cifra]]
    if numero in (6, 9):  # sin raya debajo no se sabe cuál es
        salida.append([(-.12, -.3), (.12, -.3)])
    return salida


def pose(numero, giro=0):
    """Matriz 3x3 que deja el número arriba (+z) y derecho para quien mira hacia +y, girado `giro` grados."""
    cara, g = CARAS[numero], math.radians(giro)
    destino = ((math.cos(g), math.sin(g), 0), (-math.sin(g), math.cos(g), 0), (0, 0, 1))
    marco = (cara.derecha, cara.arriba, cara.normal)
    return tuple(tuple(sum(destino[k][f] * marco[k][c] for k in range(3)) for c in range(3)) for f in range(3))


def girar(matriz, v):
    return tuple(punto(fila, v) for fila in matriz)


def arriba(matriz):
    """El número que se lee: el de la cara que más mira hacia +z."""
    return max(CARAS, key=lambda n: girar(matriz, CARAS[n].normal)[2])
