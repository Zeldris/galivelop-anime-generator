"""La Torre de Hércules, su linterna y las rocas. La lámpara, donde dice `optica.py`.

Las medidas y el reparto salen de funciones sin Blender, que se prueban solas.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import optica
import tinta

LAMPARA = Vector(optica.LAMPARA)
Z_LAMPARA = optica.LAMPARA[2]

#         x     y     z    sx   sy   sz
ROCAS = ((0.0, 0.1, 0.0, 3.5, 3.1, 1.2), (-3.2, 0.4, 0.05, 1.6, 1.4, 1.15), (3.1, 0.7, 0.05, 1.7, 1.4, 1.1),
         (-1.9, -2.3, 0.05, 1.5, 1.05, 0.9), (0.7, -2.6, 0.0, 1.5, 1.0, 0.8), (2.6, -1.9, 0.0, 1.4, 1.0, 0.85),
         (-3.8, -1.5, 0.0, 1.15, 0.9, 0.7), (-0.6, -3.5, -0.05, 0.75, 0.6, 0.45), (4.4, -0.2, 0.0, 0.95, 0.8, 0.55),
         (2.0, -3.4, -0.08, 0.7, 0.55, 0.4), (3.9, -2.1, -0.1, 0.6, 0.5, 0.4), (-2.7, -3.4, -0.1, 0.6, 0.5, 0.4),
         (2.95, -4.25, -0.05, 0.85, 0.65, 0.5), (4.35, -4.0, -0.1, 0.55, 0.45, 0.38))
# Cuánto gira la torre en cada toma, sin las rocas. En `cierre` el haz va a la izquierda y se ve desde el otro lado: el
# pináculo queda a la derecha de la linterna. Media vuelta deja las caras igual de escorzadas.
VUELTA = {"entrada": 0.0, "cierre": math.pi}
GRANDES = 7  # las primeras, con más caras

# Las proporciones, medidas en las fotos en lados del cuerpo cuadrado y desde su pie (ver GVAG-38). El tamaño de la
# torre sale de ellas y de la altura de la lámpara, no al revés.
CUERPO_ALTO, SEGUNDO_ALTO, TERCERO_ALTO = 2.80, 0.80, 0.36
LAMPARA_SOBRE_GALERIA = 0.145
PIE_Z = 1.65  # lo alto de la plataforma
LADO = (Z_LAMPARA - PIE_Z) / (CUERPO_ALTO + SEGUNDO_ALTO + TERCERO_ALTO + LAMPARA_SOBRE_GALERIA)


def _z(lados):
    return PIE_Z + lados * LADO


GIRO = math.radians(48)  # de la cara 0; en `entrada` el sol coge la 3, a -42°, y en `cierre`, con la vuelta, la 1
MEDIO = LADO / 2  # medio lado del cuerpo cuadrado
TERRAZA_1, TERRAZA_2 = _z(CUERPO_ALTO), _z(CUERPO_ALTO + SEGUNDO_ALTO)
SUELO_GALERIA = _z(CUERPO_ALTO + SEGUNDO_ALTO + TERCERO_ALTO)
CORNISA_Z = TERRAZA_1 - 0.05 * LADO  # donde acaba la cara lisa del cuerpo
SEGUNDO, TERCERO, GALERIA_R = 0.39 * LADO, 0.225 * LADO, 0.26 * LADO  # apotemas
PLATAFORMA_R = 32.40 / 11.75 / 2 * LADO
BARANDA_ALTO = 0.06 * LADO
RADIO_LINTERNA, RADIO_LENTE = 0.15 * LADO, 0.06 * LADO
# La banda: una hélice de un solo hilo. En cada cara sube un cuarto de `PASO` hacia la derecha; `BANDA_Z`, en la cara 3.
PASO = 0.52 * LADO
SUBIDA = PASO / 4
BANDA_Z = _z(0.16) - 3 * SUBIDA
BANDA_ALTO, BANDA_SALE, FILO = 0.035, 0.022, 0.014
VENTANA_W, VENTANA_H, DINTEL_H = 0.145 * LADO, 0.25 * LADO, 0.03
DINTEL_VUELO = 0.012 * LADO  # lo que sobresale por cada lado
COLUMNAS = (0.31, 0.67)  # partes de la cara
# Las ventanas caben entre estas alturas; la que nace por debajo del suelo se corta en él, como en la real.
VENTANAS_DE, VENTANAS_A = _z(0.012), _z(2.62)
# Por cara, de arriba abajo: 1, abierta; 0, ciega. La cara 3 tiene una fila menos.
ABIERTAS = (((1, 0), (1, 1), (0, 1), (0, 1), (1, 1)), ((0, 0), (0, 1), (0, 0), (0, 1), (0, 1)),
            ((0, 0), (0, 1), (0, 0), (0, 1), (0, 1)), ((0, 0), (0, 0), (0, 1), (0, 1)))
PINACULO = (-0.26 * LADO, 0.09 * LADO)  # pegado al tercer cuerpo, algo por detrás de la linterna
PINACULO_BASE, PINACULO_PUNTA, PINACULO_Z = 0.068 * LADO, 0.033 * LADO, _z(4.57)
PINACULO_PERFIL = ((PINACULO_BASE, TERRAZA_2 - 0.05), (PINACULO_BASE, TERRAZA_2),
                   (PINACULO_PUNTA, PINACULO_Z - 0.05), (PINACULO_PUNTA * 0.6, PINACULO_Z - 0.015), (0.0, PINACULO_Z))
PARARRAYOS = _z(4.70)
GARITA, GARITA_R = (-0.17 * LADO, -0.25 * LADO), 0.085 * LADO  # delante, pegada al tercer cuerpo

CASETA, CASETA_R = (-1.02 * LADO, -0.15 * LADO), 0.24 * LADO  # en la plataforma, a la izquierda, separada de la torre
CASETA_PERFIL = ((CASETA_R, PIE_Z - 0.02), (CASETA_R, PIE_Z + 0.17 * LADO), (CASETA_R * 1.14, PIE_Z + 0.18 * LADO),
                 (CASETA_R * 1.14, PIE_Z + 0.20 * LADO), (0.0, PIE_Z + 0.27 * LADO))

# Prismas: (altura, apotema de las caras, apotema de las esquinas). Cuadrado si el segundo es √2 veces el primero.
_RAIZ = math.sqrt(2)


def _cuadrado(z, a):
    return z, a, a * _RAIZ


def _octogono(z, a):
    return z, a, a


def _alero(forma, z, a, alto, vuelo):
    """Cornisa fina de dos escalones que acaba en `z`."""
    return (forma(z - alto, a), forma(z - alto * 0.8, a + vuelo * 0.35), forma(z - alto * 0.5, a + vuelo * 0.45),
            forma(z - alto * 0.42, a + vuelo), forma(z, a + vuelo))


PLATAFORMA = (_octogono(0.3, PLATAFORMA_R), _octogono(PIE_Z - 0.07, PLATAFORMA_R),
              _octogono(PIE_Z - 0.06, PLATAFORMA_R + 0.03), _octogono(PIE_Z, PLATAFORMA_R + 0.03))
CUERPO = (_cuadrado(PIE_Z - 0.2, MEDIO), *_alero(_cuadrado, TERRAZA_1, MEDIO, 0.05 * LADO, 0.075 * LADO))
CUERPO_2 = (_octogono(TERRAZA_1 - 0.02, SEGUNDO), *_alero(_octogono, TERRAZA_2, SEGUNDO, 0.075 * LADO, 0.05 * LADO))
CUERPO_3 = (_octogono(TERRAZA_2 - 0.02, TERCERO), *_alero(_octogono, SUELO_GALERIA - 0.03, TERCERO, 0.05 * LADO, 0.02 * LADO))
GALERIA = (_octogono(SUELO_GALERIA - 0.03, GALERIA_R), _octogono(SUELO_GALERIA, GALERIA_R))
PRISMAS = (CUERPO, CUERPO_2, CUERPO_3, GALERIA)
FALDON_A = TERRAZA_1 + 0.43 * LADO  # hasta donde suben las cuñas de las esquinas
# (radio, altura) de lo redondo.
CRISTAL_Z = SUELO_GALERIA + 0.235 * LADO
_R = RADIO_LINTERNA
CUPULA = ((_R, CRISTAL_Z), (_R + 0.025, CRISTAL_Z), (_R + 0.025, CRISTAL_Z + 0.025),
          *((_R * math.cos(a), CRISTAL_Z + 0.025 + 0.095 * LADO * math.sin(a)) for a in (1.4 * i / 9 for i in range(10))),
          (0.028, CRISTAL_Z + 0.115 * LADO), (0.028, CRISTAL_Z + 0.125 * LADO), (0.045, CRISTAL_Z + 0.142 * LADO),
          (0.028, CRISTAL_Z + 0.16 * LADO), (0.0, CRISTAL_Z + 0.175 * LADO))
TECHO = ((_R - 0.01, CRISTAL_Z - 0.006), (_R - 0.01, CRISTAL_Z - 0.002))  # por dentro; fino, para no estrechar la salida de la luz
_G, _GZ = GARITA_R, TERRAZA_2 + 0.16 * LADO
GARITA_PERFIL = ((_G, TERRAZA_2 - 0.02), (_G, _GZ), (_G * 1.32, _GZ + 0.02), (_G * 1.32, _GZ + 0.045),
                 *((_G * 1.02 * math.cos(a), _GZ + 0.045 + 0.065 * LADO * math.sin(a)) for a in (1.35 * i / 7 for i in range(8))),
                 (0.03, _GZ + 0.045 + 0.078 * LADO), (0.0, _GZ + 0.045 + 0.10 * LADO))

_luz = None


def anillo(z, a, d, giro=GIRO):
    """Los 8 vértices de un prisma a la altura `z`, en sentido contrario al reloj visto desde arriba."""
    v = d * _RAIZ - a  # medio ancho de la cara
    puntos = []
    for i in range(4):
        c, s = math.cos(giro + i * math.pi / 2), math.sin(giro + i * math.pi / 2)
        puntos += [(a * s + u * c, -a * c + u * s, z) for u in (-v, v)]
    return puntos


def en_cara(cara, u, lejos, z):
    """El punto a `u` del centro de la cara (hacia la derecha de quien la mira) y a `lejos` del eje."""
    c, s = math.cos(GIRO + cara * math.pi / 2), math.sin(GIRO + cara * math.pi / 2)
    return lejos * s + u * c, -lejos * c + u * s, z


def banda_z(cara, t, k):
    """Altura del centro de la línea `k` de la banda en la cara, a la parte `t` de su ancho."""
    return BANDA_Z + SUBIDA * (cara + t) + PASO * k


def tramos_de_banda():
    """(cara, t0, t1, k): lo que de cada línea cae en la cara lisa del cuerpo."""
    lista = []
    for cara in range(4):
        for k in range(-4, 8):
            z = banda_z(cara, 0.0, k)
            t0, t1 = max((PIE_Z + 0.1 - z) / SUBIDA, 0.0), min((CORNISA_Z - 0.12 - z) / SUBIDA, 1.0)
            if t1 - t0 > 0.02:
                lista.append((cara, t0, t1, k))
    return lista


def ventanas():
    """(cara, u, z del centro, alto, abierta): filas de 2, entre línea y línea de la banda."""
    lista = []
    for cara in range(4):
        for columna, t in enumerate(COLUMNAS):
            suyas = []
            for k in range(-4, 8):
                z = banda_z(cara, t, k) + (PASO - DINTEL_H) / 2
                abajo, arriba = max(z - VENTANA_H / 2, VENTANAS_DE), z + VENTANA_H / 2
                if arriba - abajo > 0.6 * VENTANA_H and arriba < VENTANAS_A:
                    suyas.append(((abajo + arriba) / 2, arriba - abajo))
            lista += [(cara, (2 * t - 1) * MEDIO, z, alto, bool(ABIERTAS[cara][len(suyas) - 1 - fila][columna]))
                      for fila, (z, alto) in enumerate(suyas)]
    return lista


def faldon(pasos=10):
    """Los anillos del paso de cuadrado a octógono: las caras se abren abajo y en cada esquina hay una cuña de piedra.

    Por cuadrante: los dos cantos de la cara, y en la esquina el pie de la cuña, su lomo y el otro pie.
    """
    fuera, canto = MEDIO * 1.03, SEGUNDO * math.tan(math.pi / 8)
    anillos = []
    for j in range(pasos + 1):
        t = j / pasos
        cara = SEGUNDO + (fuera - SEGUNDO) * max(1 - 1.5 * t, 0.0) ** 2
        lomo = SEGUNDO / _RAIZ + (fuera - SEGUNDO / _RAIZ) * (1 - t) ** 1.6
        centro = SEGUNDO / _RAIZ
        puntos = []
        for i in range(4):
            c, s = math.cos(GIRO + i * math.pi / 2), math.sin(GIRO + i * math.pi / 2)
            pie = (canto + (centro - canto) * t, cara + (centro - cara) * t)
            # (a lo largo de la cara, lejos del eje); la esquina siguiente es la de la derecha.
            for u, lejos in ((-canto, cara), (canto, cara), pie, (lomo, lomo), pie[::-1]):
                puntos.append((lejos * s + u * c, -lejos * c + u * s, TERRAZA_1 - 0.01 + t * (FALDON_A - TERRAZA_1)))
        anillos.append(puntos)
    return anillos


def _circulo(radio, z, centro=(0.0, 0.0), lados=32):
    return [(centro[0] + radio * math.sin(i / lados * math.tau), centro[1] - radio * math.cos(i / lados * math.tau), z)
            for i in range(lados)]


def pinaculo():
    """Los puntos de su silueta."""
    return [p for r, z in PINACULO_PERFIL for p in _circulo(r, z, PINACULO)] + [(*PINACULO, PARARRAYOS)]


def silueta():
    """Puntos que abarcan toda la torre, sin la plataforma."""
    prismas = [p for prisma in PRISMAS for nivel in prisma for p in anillo(*nivel)]
    return prismas + [p for r, z in CUPULA for p in _circulo(r, z)] + pinaculo() + [p for a in faldon() for p in a]


def girado(toma, p):
    """El punto de la torre, donde queda en esa toma."""
    c, s = math.cos(VUELTA[toma]), math.sin(VUELTA[toma])
    return p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2]


def radio_del_haz():
    """Medio ancho del haz al nacer, en px: cabe en la lente."""
    return optica.RADIO_HAZ * RADIO_LENTE * optica.PX


def ventana(toma):
    """Lo que tapa la luz: (por arriba, por abajo). Entre los dos solo hay cristal."""
    arriba = [p for r, z in (*CUPULA, *TECHO) for p in _circulo(r, z)]
    abajo = [p for prisma in PRISMAS for nivel in prisma for p in anillo(*nivel)]
    abajo += [p for r, z in GARITA_PERFIL for p in _circulo(r, z, GARITA)] + [p for a in faldon() for p in a]
    return [girado(toma, p) for p in arriba], [girado(toma, p) for p in abajo]


def _malla_de_anillos(nombre, anillos, material, coleccion, suave, tapas=True):
    """Sin `tapas` donde el perfil es cerrado (saldría un disco) o la pieza es de cristal."""
    n = len(anillos[0])
    vertices = [p for a in anillos for p in a]
    caras = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
             for j in range(len(anillos) - 1) for i in range(n)]
    if tapas:
        caras += [tuple(range(n - 1, -1, -1)), tuple(range((len(anillos) - 1) * n, len(anillos) * n))]
    return tinta.malla(nombre, vertices, caras, material, coleccion, suave)


def _torno(nombre, perfil, material, coleccion, lados=64, suave=30, centro=(0.0, 0.0), tapas=True):
    """Perfil [(radio, altura)] girado alrededor de un eje vertical."""
    return _malla_de_anillos(nombre, [_circulo(r, z, centro, lados) for r, z in perfil], material, coleccion, suave, tapas)


def _bloque(nombre, cara, atras, delante, material, coleccion):
    """Cuatro (u, lejos, z) detrás y cuatro delante: abajo izquierda, abajo derecha, arriba derecha, arriba izquierda."""
    vertices = [en_cara(cara, *p) for p in (*atras, *delante)]
    caras = [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    return tinta.malla(nombre, vertices, caras, material, coleccion)


def _caja(nombre, cara, plano, u, z, ancho, alto, sale, material, coleccion):
    """Caja pegada a una cara cuya apotema es `plano`."""
    esquinas = ((u - ancho / 2, z - alto / 2), (u + ancho / 2, z - alto / 2), (u + ancho / 2, z + alto / 2),
                (u - ancho / 2, z + alto / 2))
    atras, delante = ([(x, lejos, y) for x, y in esquinas] for lejos in (plano - 0.02, plano + sale))
    _bloque(nombre, cara, atras, delante, material, coleccion)


def _ventana(cara, plano, u, z, ancho, alto, abierta, m, coleccion):
    """El marco, perfilado por fuera y por dentro. La abierta tiene el hueco abajo y es ciega arriba."""
    dentro = 0.24 * ancho
    _caja("perfil", cara, plano, u, z, ancho + 0.018, alto + 0.018, 0.006, m["filo"], coleccion)
    _caja("marco", cara, plano, u, z, ancho, alto, 0.014, m["marco"], coleccion)
    _caja("perfil", cara, plano, u, z, ancho - dentro, alto - dentro, 0.017, m["filo"], coleccion)
    _caja("vano", cara, plano, u, z, ancho - dentro - 0.024, alto - dentro - 0.024, 0.020, m["sillar"], coleccion)
    if abierta:
        hueco = 0.62 * (alto - dentro)
        _caja("hueco", cara, plano, u, z - (alto - dentro - hueco) / 2, ancho - dentro, hueco, 0.024, m["hueco"], coleccion)
    _caja("dintel", cara, plano, u, z + alto / 2 + DINTEL_H / 2, ancho + 2 * DINTEL_VUELO, DINTEL_H, 0.045, m["sillar"], coleccion)
    _caja("filo", cara, plano, u, z + alto / 2 - FILO / 2, ancho + 2 * DINTEL_VUELO, FILO, 0.032, m["filo"], coleccion)


def _banda(m, coleccion):
    """La línea en relieve, y por debajo su filo de tinta. En las esquinas los tramos cierran a inglete."""
    for cara, t0, t1, k in tramos_de_banda():
        for abajo, arriba, sale, material in ((-BANDA_ALTO / 2, BANDA_ALTO / 2, BANDA_SALE, m["sillar"]),
                                              (-BANDA_ALTO / 2 - FILO, -BANDA_ALTO / 2, BANDA_SALE / 2, m["filo"])):
            atras, delante = ([((2 * t - 1) * lejos, lejos, banda_z(cara, t, k) + dz)
                               for t, dz in ((t0, abajo), (t1, abajo), (t1, arriba), (t0, arriba))]
                              for lejos in (MEDIO - 0.01, MEDIO + sale))
            _bloque("banda", cara, atras, delante, material, coleccion)


def _barra(radio, giro, z0, z1, w, material, coleccion):
    c, s = math.cos(giro), math.sin(giro)
    vertices = [((radio + b) * s + a * c, -(radio + b) * c + a * s, z)
                for z in (z0, z1) for a, b in ((-w, -w), (w, -w), (w, w), (-w, w))]
    caras = [(4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3), (7, 6, 5, 4), (0, 1, 2, 3)]
    tinta.malla("barra", vertices, caras, material, coleccion)


def _puerta(m, coleccion):
    """La de la caseta, en su cara de la izquierda."""
    a, medio = CASETA_R / _RAIZ, 0.045 * LADO
    c = 1 / _RAIZ
    planta = [(CASETA[0] - (lejos - u) * c, CASETA[1] - (lejos + u) * c)
              for u, lejos in ((-medio, a - 0.02), (-medio, a + 0.008), (medio, a + 0.008), (medio, a - 0.02))]
    vertices = [(x, y, z) for z in (PIE_Z, PIE_Z + 0.13 * LADO) for x, y in planta]
    caras = [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
    tinta.malla("puerta", vertices, caras, m["hueco"], coleccion)


def _aro(radio, z, grueso, lados=8):
    return [(radio + grueso * math.cos(a), z + grueso * math.sin(a))
            for a in (math.tau * i / lados for i in range(lados + 1))]


def _torre(m, coleccion):
    """Pone la torre y devuelve las piezas que llevan contorno."""
    piezas = [_malla_de_anillos(nombre, [anillo(*nivel) for nivel in prisma], m[material], coleccion, 30)
              for nombre, prisma, material in (("plataforma", PLATAFORMA, "sillar"), ("cuerpo", CUERPO, "sillar"),
                                               ("segundo", CUERPO_2, "sillar"), ("tercero", CUERPO_3, "sillar"),
                                               ("galeria", GALERIA, "sillar"))]
    piezas.append(_malla_de_anillos("faldon", faldon(), m["sillar"], coleccion, 25))
    _banda(m, coleccion)
    for cara, u, z, alto, abierta in ventanas():
        _ventana(cara, MEDIO, u, z, VENTANA_W, alto, abierta, m, coleccion)
    for cara, abierta in enumerate((True, False, True, False)):
        _ventana(cara, SEGUNDO, 0.0, TERRAZA_1 + 0.40 * LADO, 0.13 * LADO, 0.23 * LADO, abierta, m, coleccion)
        _ventana(cara, TERCERO, 0.0, TERRAZA_2 + 0.17 * LADO, 0.09 * LADO, 0.15 * LADO, not abierta, m, coleccion)
    piezas.append(_torno("cupula", CUPULA, m["cupula"], coleccion))
    # El techo por dentro, liso: el rayado de la cúpula se juntaría en el centro.
    _torno("techo", TECHO, m["hierro"], coleccion)
    piezas.append(_torno("pinaculo", PINACULO_PERFIL, m["sillar"], coleccion, 24, centro=PINACULO))
    _torno("pararrayos", ((0.009, PINACULO_Z - 0.03), (0.009, PARARRAYOS)), m["hierro"], coleccion, 8, centro=PINACULO)
    piezas.append(_torno("garita", GARITA_PERFIL, m["sillar"], coleccion, 24, centro=GARITA))
    piezas.append(_torno("caseta", CASETA_PERFIL, m["sillar"], coleccion, 4, centro=CASETA))
    _puerta(m, coleccion)
    baranda = GALERIA_R - 0.01
    _torno("baranda", _aro(baranda, SUELO_GALERIA + BARANDA_ALTO, 0.010), m["hierro"], coleccion, tapas=False)
    for i in range(16):
        _barra(baranda, (i + 0.5) / 16 * math.tau, SUELO_GALERIA, SUELO_GALERIA + BARANDA_ALTO, 0.007, m["hierro"], coleccion)
    for i in range(10):
        _barra(RADIO_LINTERNA, (i + 0.35) / 10 * math.tau, SUELO_GALERIA, CRISTAL_Z, 0.009, m["hierro"], coleccion)
    return piezas


def _linterna(m, coleccion):
    global _luz
    bola = [(RADIO_LENTE * math.cos(a), Z_LAMPARA + RADIO_LENTE * math.sin(a))
            for a in (math.pi * (i / 19 - 0.5) for i in range(20))]
    cristal = ((RADIO_LINTERNA, SUELO_GALERIA), (RADIO_LINTERNA, CRISTAL_Z))
    for objeto in (_torno("cristal", cristal, m["cristal"], coleccion, suave=40, tapas=False),
                   _torno("lente", bola, m["lente"], coleccion)):
        objeto.visible_shadow = False
    _luz = bpy.data.lights.new("linterna", "POINT")
    _luz.color, _luz.shadow_soft_size = (0.85, 0.95, 1.0), RADIO_LENTE
    objeto = bpy.data.objects.new("linterna", _luz)
    objeto.location = LAMPARA
    coleccion.objects.link(objeto)


def _roca(puntos, medidas, material, coleccion):
    """Casco de puntos al azar, para que salgan caras planas."""
    x, y, z, *lados = medidas
    bm = bmesh.new()
    for p in puntos * lados:
        bm.verts.new(p)
    casco = bmesh.ops.convex_hull(bm, input=bm.verts)
    dentro = [v for v in casco["geom_interior"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.delete(bm, geom=dentro, context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(14), verts=bm.verts, edges=bm.edges)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.025, segments=2, affect="EDGES", profile=0.6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    datos = bpy.data.meshes.new("roca")
    bm.to_mesh(datos)
    bm.free()
    datos.materials.append(material)
    objeto = bpy.data.objects.new("roca", datos)
    objeto.location = (x, y, z)
    coleccion.objects.link(objeto)
    return objeto


def _contorno(objeto, material, coleccion, grueso=0.022):
    """Copia hinchada y vista por dentro, sin sombra: deja una línea clara alrededor."""
    copia = objeto.copy()
    copia.name = "contorno"
    copia.data = objeto.data.copy()
    copia.data.materials.clear()
    copia.data.materials.append(material)
    bm = bmesh.new()
    bm.from_mesh(copia.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * grueso
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(copia.data)
    bm.free()
    copia.visible_shadow = False
    coleccion.objects.link(copia)
    return copia


def construir(m, coleccion, semilla, toma):
    azar = np.random.default_rng(semilla)
    antes = set(coleccion.objects)
    piezas = _torre(m, coleccion)
    _linterna(m, coleccion)
    for objeto in set(coleccion.objects) - antes:
        objeto.rotation_euler.z = VUELTA[toma]  # todas las piezas tienen el origen en el eje de la torre
    torre = len(piezas)
    for i, medidas in enumerate(ROCAS):
        puntos = azar.normal(size=(90 if i < GRANDES else 45, 3))
        puntos /= np.linalg.norm(puntos, axis=1)[:, None]
        puntos *= azar.uniform(0.84, 1.06, (len(puntos), 1))
        piezas.append(_roca(puntos, medidas, m["roca"], coleccion))
    for i, pieza in enumerate(piezas):
        _contorno(pieza, m["contorno"], coleccion, 0.017 if i < torre else 0.022)


def encender(m, x):
    """De 0, apagada, a 1."""
    tinta.poner(m["lente"], "linterna", x)
    tinta.poner(m["cristal"], "linterna", x)
    _luz.energy = 60 * x
