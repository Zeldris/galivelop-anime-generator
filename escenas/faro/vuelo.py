"""Por dónde va cada gaviota y cómo tiene las alas en cada fotograma. Solo biblioteca estándar.

Posiciones en píxeles de la lámina de 1920×1080, llevadas al encuadre; ángulos del ala en grados, hacia arriba. Todo sale de `n` y del tramo.
"""
import math
from collections import namedtuple

import optica
from tiempos import avance, suave

# `hombro`: del ala respecto al cuerpo; `codo`: de la punta respecto al resto del ala.
Gaviota = namedtuple("Gaviota", "x y envergadura hombro codo")

# Cada una: envergadura en px, segundos por aleteo, fase, planeo (centro y medio ancho, en partes del tramo) y por
# dónde pasa en cada `PASOS`. Entran por la izquierda y salen por arriba, antes de la torre.
BANDADA = (
    (150, 0.54, 0.00, (0.52, 0.16), ((-170, 380), (170, 410), (880, 300), (1130, -140))),
    (128, 0.47, 0.37, (0.30, 0.12), ((-310, 250), (150, 180), (720, 110), (930, -125))),
    (102, 0.43, 0.71, (0.70, 0.13), ((-230, 590), (330, 550), (1190, 390), (1238, -60))),
)
PASOS = (0.0, 0.24, 0.8, 1.0)  # partes del tramo: fuera, ya dentro, todavía dentro, fuera
BAJA = 0.4  # parte del aleteo en que el ala baja: más deprisa que sube
RETRASO = 0.13  # de la punta, en partes del aleteo
ENTRA_EN_PLANEO = 0.08  # partes del tramo que tarda en dejar de batir, y en volver


def ala(fase):
    """De 1, arriba, a -1, abajo, y vuelta: parada en los dos extremos."""
    fase %= 1.0
    if fase < BAJA:
        return math.cos(math.pi * fase / BAJA)
    return -math.cos(math.pi * (fase - BAJA) / (1 - BAJA))


def _por_donde(puntos, p):
    """Curva suave que pasa por cada punto en su `PASOS`."""
    def pendiente(i, eje):
        a, b = max(i - 1, 0), min(i + 1, len(PASOS) - 1)
        return (puntos[b][eje] - puntos[a][eje]) / (PASOS[b] - PASOS[a])

    i = next(i for i in range(1, len(PASOS)) if p <= PASOS[i]) - 1
    largo = PASOS[i + 1] - PASOS[i]
    t = (p - PASOS[i]) / largo
    pesos = (2 * t**3 - 3 * t**2 + 1, (t**3 - 2 * t**2 + t) * largo, -2 * t**3 + 3 * t**2, (t**3 - t**2) * largo)
    return [sum(w * v for w, v in zip(pesos, (puntos[i][e], pendiente(i, e), puntos[i + 1][e], pendiente(i + 1, e))))
            for e in (0, 1)]


def gaviotas(tramo, n, fps):
    """Las tres en el fotograma `n`, o ninguna fuera de su tramo (o si el Plano no lo tiene)."""
    if tramo is None or not tramo[0] <= n <= tramo[1]:
        return []
    p = avance(tramo, n)
    lista = []
    for envergadura, periodo, fase, (centro, ancho), puntos in BANDADA:
        planeo = (suave((p - centro + ancho) / ENTRA_EN_PLANEO) * suave((centro + ancho - p) / ENTRA_EN_PLANEO))
        bate = 1 - planeo
        giro = n / fps / periodo + fase
        hombro = 9 + bate * 32 * ala(giro)
        punta = -1 + bate * 42 * ala(giro - RETRASO)
        x, y = _por_donde(puntos, p)
        y += 0.05 * envergadura * bate * ala(giro - 0.08)  # el cuerpo sube cuando el ala baja
        mide = envergadura
        if optica.ENCUADRE.gaviotas:
            a_lo_ancho, a_lo_alto, baja, tamano = optica.ENCUADRE.gaviotas
            x, y, mide = x * a_lo_ancho, y * a_lo_alto + baja, envergadura * tamano
        lista.append(Gaviota(x, y, mide, hombro, punta - hombro))
    return lista
