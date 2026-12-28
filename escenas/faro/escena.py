"""El faro: cámara, sol y cielo, y lo que `tiempos` da para cada fotograma."""
import math

import bpy
import numpy as np
from mathutils import Vector

import bruma
import dia
import haz
import mar
import muelle
import ola
import optica
import tiempos
import tinta
import torre

_plano = _materiales = _camara = _sol = None


def _agua_a_la_vista(d, margen):
    toma = _plano["tiempos"]["toma"]
    vistas = [x + (px - optica.ANCHO / 2 + optica.desvio(toma, x)) * d / optica.FOCAL
              for x in optica.PASEO[toma] for px in (-margen, optica.ANCHO + margen)]
    return np.min(vistas, 0), np.max(vistas, 0)


def _nuevo_sol(coleccion):
    """Uno solo: de día es el sol, y de noche, la luna."""
    luz = bpy.data.lights.new("sol", "SUN")
    luz.angle = math.radians(1)
    sol = bpy.data.objects.new("sol", luz)
    coleccion.objects.link(sol)
    return sol


def _nueva_camara(coleccion, toma):
    lente = bpy.data.cameras.new("camara")
    lente.sensor_fit = "HORIZONTAL"  # en vertical, Blender mediría la lente sobre el alto
    lente.sensor_width, lente.lens = 36, optica.FOCAL * 36 / optica.ANCHO
    lente.shift_y = (optica.horizonte(toma) - optica.ALTO / 2) / optica.ANCHO
    lente.clip_end = 200000
    camara = bpy.data.objects.new("camara", lente)
    camara.rotation_euler = (math.pi / 2, 0, 0)
    coleccion.objects.link(camara)
    return camara


def montar(plano, nivel):
    global _plano, _materiales, _camara, _sol
    tiempos.comprobar(plano)
    optica.encuadrar(plano["size"], plano["tiempos"].get("composicion", "a"))
    _plano, _materiales = plano, tinta.materiales()
    escena = bpy.context.scene
    capas = {nombre: bpy.data.collections.new(nombre) for nombre in ("fondo", "haz", "ola")}
    for capa in capas.values():
        escena.collection.children.link(capa)
    torre.construir(_materiales, capas["fondo"], plano["semilla"], plano["tiempos"]["toma"])
    mar.construir(_materiales, capas["fondo"], plano["tiempos"]["toma"], _agua_a_la_vista, plano["semilla"],
                  muelle.hincados(plano["tiempos"]["toma"]))
    haz.construir(_materiales, capas["haz"], plano["tiempos"]["toma"], plano["semilla"], plano["tiempos"]["haz"])
    ola.construir(_materiales, capas["ola"], plano["semilla"], plano["tiempos"]["toma"] == "entrada")
    _sol = _nuevo_sol(capas["fondo"])
    escena.camera = _camara = _nueva_camara(capas["fondo"], plano["tiempos"]["toma"])
    if plano["tiempos"]["toma"] == "cierre":
        muelle.construir(_materiales, capas["fondo"], _camara)
    for objeto in capas["ola"].objects:
        objeto.parent = _camara
    escena.world = tinta.cielo()
    escena.eevee.use_shadows = True


def fotograma(n):
    v = tiempos.valores(_plano, n)
    toma = _plano["tiempos"]["toma"]
    desde, hasta = optica.PASEO[toma]
    x = desde + (hasta - desde) * v.camara
    ojo, desvio = (x, -optica.DISTANCIA, optica.OJO), optica.desvio(toma, x)
    horizonte = optica.horizonte(toma)
    _camara.location = ojo
    _camara.data.shift_x = desvio / optica.ANCHO

    def en_camara(px, py, lejos):
        return (px - optica.ANCHO / 2 + desvio) * lejos / optica.FOCAL, (horizonte - py) * lejos / optica.FOCAL, -lejos

    tinta.anochecer([*_materiales.values(), bpy.context.scene.world], v.noche)
    hacia, _sol.data.energy = dia.sol(v.noche)
    _sol.rotation_euler = Vector(hacia).to_track_quat("-Z", "Y").to_euler()
    torre.encender(_materiales, v.linterna)
    haz.apuntar(_materiales, toma, x, v, n / _plano["fps"])
    mar.mover(_materiales, n / _plano["fps"])
    if v.baja is not None:
        tinta.poner(_materiales["mar"], "penumbra", 1.0)
        mar.alumbrar(bruma.en_el_agua(x, v, mar.reja(), n / _plano["fps"]))
    if toma == "cierre":
        muelle.mover(_plano["tiempos"].get("gaviotas"), n, _plano["fps"], en_camara)
    ola.mover(_materiales, en_camara, v, (n - _plano["tiempos"]["ola"][0]) / _plano["fps"], toma == "cierre")
