"""El faro de noche: cámara, luna y cielo, y lo que `tiempos` da para cada fotograma."""
import math

import bpy
import numpy as np
from mathutils import Vector

import haz
import mar
import ola
import tiempos
import tinta
import torre

ANCHO, ALTO = 1920, 1080  # la lámina en la que están medidos los píxeles
DISTANCIA = 31.8
FOCAL = torre.PX * DISTANCIA  # en px
PASEO = {"entrada": (5.7, 8.7)}  # de dónde a dónde va la cámara, de lado

_plano = _materiales = _camara = None


def _desvio(x):
    """Desplazamiento de la lente, en px, que deja la linterna fija en su sitio con la cámara en `x`."""
    return ANCHO / 2 - tiempos.LINTERNA[_plano["tiempos"]["toma"]][0] - FOCAL * x / DISTANCIA


def _agua_a_la_vista(d, margen):
    vistas = [x + (px - ANCHO / 2 + _desvio(x)) * d / FOCAL
              for x in PASEO[_plano["tiempos"]["toma"]] for px in (-margen, ANCHO + margen)]
    return np.min(vistas, 0), np.max(vistas, 0)


def _luna(coleccion):
    sol = bpy.data.lights.new("luna", "SUN")
    sol.energy, sol.angle = 2.9, math.radians(1)
    luna = bpy.data.objects.new("luna", sol)
    luna.rotation_euler = Vector((0.75, 0.95, -0.55)).to_track_quat("-Z", "Y").to_euler()
    coleccion.objects.link(luna)


def _nueva_camara(coleccion):
    lente = bpy.data.cameras.new("camara")
    lente.sensor_width, lente.lens = 36, FOCAL * 36 / ANCHO
    lente.shift_y = (torre.HORIZONTE - ALTO / 2) / ANCHO
    lente.clip_end = 200000
    camara = bpy.data.objects.new("camara", lente)
    camara.rotation_euler = (math.pi / 2, 0, 0)
    coleccion.objects.link(camara)
    return camara


def montar(plano, nivel):
    global _plano, _materiales, _camara
    tiempos.comprobar(plano)
    _plano, _materiales = plano, tinta.materiales()
    escena = bpy.context.scene
    capas = {nombre: bpy.data.collections.new(nombre) for nombre in ("fondo", "haz", "ola")}
    for capa in capas.values():
        escena.collection.children.link(capa)
    torre.construir(_materiales, capas["fondo"], plano["semilla"])
    mar.construir(_materiales, capas["fondo"], FOCAL, DISTANCIA, _agua_a_la_vista, plano["semilla"])
    haz.construir(_materiales, capas["haz"])
    ola.construir(_materiales, capas["ola"], plano["semilla"])
    _luna(capas["fondo"])
    escena.camera = _camara = _nueva_camara(capas["fondo"])
    for objeto in capas["ola"].objects:
        objeto.parent = _camara
    escena.world = bpy.data.worlds.new("cielo")
    escena.world.use_nodes = True
    escena.world.node_tree.nodes["Background"].inputs["Color"].default_value = tinta.rgb(tinta.NOCHE)
    escena.eevee.use_shadows = True


def fotograma(n):
    v = tiempos.valores(_plano, n)
    toma = _plano["tiempos"]["toma"]
    desde, hasta = PASEO[toma]
    x = desde + (hasta - desde) * v.camara
    ojo, desvio = Vector((x, -DISTANCIA, torre.OJO)), _desvio(x)
    _camara.location = ojo
    _camara.data.shift_x = desvio / ANCHO

    def rayo(px, py):
        return Vector((px - ANCHO / 2 + desvio, FOCAL, torre.HORIZONTE - py))

    def en_camara(px, py, lejos):
        return (px - ANCHO / 2 + desvio) * lejos / FOCAL, (torre.HORIZONTE - py) * lejos / FOCAL, -lejos

    torre.encender(_materiales, v.linterna)
    haz.apuntar(_materiales, ojo, rayo, tiempos.LINTERNA[toma], v)
    mar.mover(_materiales, n / _plano["fps"])
    ola.mover(_materiales, en_camara, v, (n - _plano["tiempos"]["ola"][0]) / _plano["fps"], toma == "cierre")
