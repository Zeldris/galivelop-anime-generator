"""El dado de hueso de Tarkor sobre la roca: cámara, luz y pose."""
import math

import bpy
from mathutils import Vector

import hueso
import roca

# La roca es la misma en las tres caídas; cambia el dado, su giro y la luz.
SEMILLA_ROCA = 31
MIRA = Vector((0.12, 0.1, 0.95))
# A 50° la cámara mira de frente a la cara de delante, y su número manda sobre el de arriba.
ALZADO, LEJOS, LENTE = 59, 9.6, 58

# Luz: hacia dónde está (acimut desde +x y alto, en grados), fuerza, color y ángulo; el cielo de relleno; y un foco sobre el
# dado (fuerza y color) desde donde la primera luz. Viene de detrás: alumbra la cara de arriba y deja en sombra las de delante.
LUCES = {
    "tarde": {"luces": [(118, 25, 7.5, (1.0, 0.60, 0.29), 1.2), (40, 30, 0.35, (0.75, 0.62, 0.75), 30)],
              "cielo": ((0.34, 0.25, 0.25), 0.55), "foco": None},
    "tormenta": {"luces": [(112, 32, 0.9, (1.0, 0.30, 0.15), 6), (20, 40, 0.22, (0.50, 0.45, 0.70), 25)],
                 "cielo": ((0.17, 0.075, 0.08), 0.26), "foco": (2600, (1.0, 0.47, 0.29))},
}


def _camara(escena):
    lente = bpy.data.cameras.new("camara")
    lente.lens, lente.sensor_width = LENTE, 36
    a = math.radians(ALZADO)
    sitio = MIRA + LEJOS * Vector((0, -math.cos(a), math.sin(a)))
    camara = bpy.data.objects.new("camara", lente)
    camara.location = sitio
    camara.rotation_euler = (MIRA - sitio).to_track_quat("-Z", "Y").to_euler()
    lente.dof.use_dof = True
    lente.dof.focus_distance = LEJOS - 0.85
    lente.dof.aperture_fstop = 0.32
    escena.collection.objects.link(camara)
    escena.camera = camara


def _luces(escena, cual):
    datos = LUCES[cual]
    for acimut, alto, fuerza, color, angulo in datos["luces"]:
        luz = bpy.data.lights.new("luz", "SUN")
        luz.energy, luz.color, luz.angle = fuerza, color, math.radians(angulo)
        a, b = math.radians(acimut), math.radians(alto)
        hacia = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)))
        objeto = bpy.data.objects.new("luz", luz)
        objeto.rotation_euler = hacia.to_track_quat("Z", "Y").to_euler()
        escena.collection.objects.link(objeto)
    if datos["foco"]:
        foco = bpy.data.lights.new("foco", "SPOT")
        foco.energy, foco.color = datos["foco"]
        foco.spot_size, foco.spot_blend, foco.shadow_soft_size = math.radians(26), 1.0, 0.5
        a, b = (math.radians(g) for g in datos["luces"][0][:2])
        hacia = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)))
        objeto = bpy.data.objects.new("foco", foco)
        objeto.location = Vector((0, 0, 1)) + 10 * hacia
        objeto.rotation_euler = hacia.to_track_quat("Z", "Y").to_euler()
        escena.collection.objects.link(objeto)
    mundo = bpy.data.worlds.new("cielo")
    mundo.use_nodes = True
    fondo = mundo.node_tree.nodes["Background"]
    color, fuerza = datos["cielo"]
    fondo.inputs["Color"].default_value, fondo.inputs["Strength"].default_value = (*color, 1), fuerza
    escena.world = mundo


def montar(plano, nivel):
    escena, tiempos = bpy.context.scene, plano["tiempos"]
    roca.construir(SEMILLA_ROCA)
    hueso.posar(hueso.construir(SEMILLA_ROCA, tiempos["numero"]), tiempos["numero"], tiempos["giro"])
    _camara(escena)
    _luces(escena, tiempos["luz"])
    escena.eevee.use_shadows = True
    escena.eevee.use_raytracing = True
