"""El dado de hueso de Tarkor sobre la roca: cámara, luz y pose."""
import math

import bpy
from mathutils import Vector

import hueso
import roca

# La roca es la misma en las tres caídas; cambia el dado, su giro y la luz.
SEMILLA_ROCA = 31
MIRA = Vector((0.12, 0.1, 0.95))
ALZADO, LEJOS, LENTE = 50, 9.6, 52

# Luz: hacia dónde está (acimut desde +x y alto, en grados), fuerza, color y ángulo; y el cielo de relleno.
LUCES = {
    "tarde": {"luces": [(158, 17, 7.5, (1.0, 0.60, 0.29), 1.2), (40, 30, 0.35, (0.75, 0.62, 0.75), 30)],
              "cielo": ((0.34, 0.25, 0.25), 0.55)},
    "tormenta": {"luces": [(148, 24, 2.3, (1.0, 0.24, 0.10), 9), (25, 38, 0.55, (0.62, 0.42, 0.52), 25)],
                 "cielo": ((0.20, 0.075, 0.07), 0.42)},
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
