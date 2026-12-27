"""El haz que se ve, el foco que alumbra de verdad y el halo de la linterna.

El haz es una lámina en `optica.PLANO`: nace en la lente, a lo ancho de ella, y solo lleva los rayos que salen por el
cristal, entre la cúpula y la galería. El foco alumbra lo mismo que se ve.
"""
import math

import bpy
from mathutils import Matrix, Vector

import bruma
import optica
import tiempos
import tinta
import torre
from torre import LAMPARA

LARGO = 30.0  # desde la lente
SALIDA = 1.9  # el foco nace fuera del balcón
FOCO_MINIMO = math.radians(1)  # Blender no los hace más estrechos
RAYOS, PASOS = 180, 60

_haz = _halo = _foco = _ventana = None


def construir(m, coleccion, toma, semilla, haz):
    global _haz, _halo, _foco, _ventana
    _ventana = torre.ventana(toma)
    ancho = RAYOS + 1
    caras = [(j * ancho + i, j * ancho + i + 1, (j + 1) * ancho + i + 1, (j + 1) * ancho + i)
             for j in range(PASOS) for i in range(RAYOS)]
    _haz = tinta.malla("haz", [(0, 0, 0)] * (ancho * (PASOS + 1)), caras, m["haz"], coleccion)
    for nombre in ("giro", "lejos"):
        _haz.data.attributes.new(nombre, "FLOAT", "POINT")
    _halo = tinta.malla("halo", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], m["halo"], coleccion)
    _haz.visible_shadow = _halo.visible_shadow = False
    if "baja" in haz:
        bruma.construir(m, coleccion, semilla)
    _foco = bpy.data.objects.new("foco", bpy.data.lights.new("foco", "SPOT"))
    _foco.data.color, _foco.data.spot_blend, _foco.data.shadow_soft_size = (0.62, 0.88, 1.0), 0.12, 0.05
    coleccion.objects.link(_foco)


def rayos(toma, x, v, primero, ultimo):
    """Los rayos de la lámina entre esos dos: (donde nace, otro punto suyo, giro).

    Cada uno guarda su `giro`: el recorte no mueve los trazos.
    """
    linterna, lista = tiempos.LINTERNA[toma], []
    for i in range(RAYOS + 1):
        s = primero + (ultimo - primero) * i / RAYOS
        (px, py), hacia = optica.rayo_del_haz(linterna, v.angulo, v.medio, torre.radio_del_haz(), s)
        c, d = math.cos(math.radians(hacia)), math.sin(math.radians(hacia))
        nace, otro = (optica.en_plano(toma, x, px + k * c, py + k * d) for k in (0, 100))
        lista.append((nace, otro, math.acos(-min(max(s, -1.0), 1.0)) / math.pi))
    return lista


def foco(toma, x, v, primero, ultimo):
    """(eje, abertura, energía) del foco, abierto lo justo para llegar al agua tan ancho como lo que se ve."""
    ojo = (x, -optica.DISTANCIA, optica.OJO)
    eje, medio = optica.cono(ojo, lambda px, py: optica.rayo(toma, x, px, py), tiempos.LINTERNA[toma],
                             v.angulo + v.medio * (primero + ultimo) / 2, v.medio * (ultimo - primero) / 2)
    agua = min(optica.LAMPARA[2] / max(-eje[2], 1e-6), LARGO)
    abre = 2 * math.atan(math.tan(medio) * agua / (agua - SALIDA))
    return eje, max(abre, FOCO_MINIMO), 5200 * v.haz * min(abre / FOCO_MINIMO, 1.0)


def _extender(toma, x, v, primero, ultimo):
    """Pone la lámina entre esos dos rayos, por filas, de la lente hacia fuera."""
    lista, sitios, giros, lejos = [], [], [], []
    for nace, otro, giro in rayos(toma, x, v, primero, ultimo):
        nace = Vector(nace)
        lista.append((nace, (Vector(otro) - nace).normalized(), giro))
    for j in range(PASOS + 1):
        h = LARGO * j / PASOS
        for nace, hacia, giro in lista:
            sitios.extend(nace + h * hacia)
            giros.append(giro)
            lejos.append(h)
    _haz.data.vertices.foreach_set("co", sitios)
    _haz.data.attributes["giro"].data.foreach_set("value", giros)
    _haz.data.attributes["lejos"].data.foreach_set("value", lejos)
    _haz.data.update()


def _alumbrar(toma, x, v, primero, ultimo):
    eje, abre, energia = foco(toma, x, v, primero, ultimo)
    eje = Vector(eje)
    _foco.matrix_world = (Matrix.Translation(LAMPARA + eje * SALIDA)
                          @ (-eje).to_track_quat("Z", "Y").to_matrix().to_4x4())
    _foco.data.spot_size = abre
    _foco.data.energy = energia


def _por_el_cristal(m, toma, x, v):
    """La lámina de `cierre`, recortada por la cúpula y la galería."""
    arriba, abajo = ([optica.proyecta(toma, x, p) for p in puntos] for puntos in _ventana)
    sale = optica.abertura(tiempos.LINTERNA[toma], v.angulo, v.medio, torre.radio_del_haz(), arriba, abajo)
    _haz.hide_render = sale is None or v.haz == 0
    _foco.data.energy = 0.0
    if not _haz.hide_render:
        _extender(toma, x, v, *sale)
        _alumbrar(toma, x, v, *sale)
    tinta.poner(m["haz"], "intensidad", v.haz)


def apuntar(m, toma, x, v, segundos):
    """Con la cámara en `x`; `v`, los valores de `tiempos`."""
    if v.baja is None:
        _por_el_cristal(m, toma, x, v)
    else:
        _haz.hide_render, _foco.data.energy = True, 0.0
        bruma.apuntar(toma, x, v, segundos)

    hacia = (Vector((x, -optica.DISTANCIA, optica.OJO)) - LAMPARA).normalized()
    _halo.matrix_world = (Matrix.Translation(LAMPARA + hacia * 1.3) @ hacia.to_track_quat("Z", "Y").to_matrix().to_4x4()
                          @ Matrix.Diagonal((1.2, 1.2, 1.2, 1)))
    tinta.poner(m["halo"], "intensidad", 0.45 * v.linterna)
