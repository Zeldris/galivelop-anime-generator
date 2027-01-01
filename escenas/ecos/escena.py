"""Los ecos del grito: el primer plano de la Hondonada se rompe. Sustituye a la capa 4 del dibujo."""
import math

import bpy
from mathutils import Vector

import lugar
import movimiento
import piedras
import polvo
import relieve


def _camara(escena):
    lente = bpy.data.cameras.new("camara")
    lente.sensor_width, lente.lens = 36, 36 * lugar.FOCAL / lugar.ANCHO
    lente.shift_y = (lugar.HORIZONTE - lugar.ALTO / 2) / lugar.ANCHO
    lente.clip_start = 0.1
    camara = bpy.data.objects.new("camara", lente)
    camara.location, camara.rotation_euler = (0, 0, lugar.OJO), (math.pi / 2, 0, 0)
    escena.collection.objects.link(camara)
    escena.camera = camara


def _grupo(nombre, objetos):
    grupo = bpy.data.collections.new(nombre)
    for objeto in objetos:
        grupo.objects.link(objeto)
    return grupo


def _sol(escena, hacia, fuerza, color, angulo, recibe, tapa, volumen=1.0):
    luz = bpy.data.lights.new("sol", "SUN")
    luz.energy, luz.color, luz.angle, luz.volume_factor = fuerza, color, math.radians(angulo), volumen
    luz.use_shadow = tapa is not None
    objeto = bpy.data.objects.new("sol", luz)
    objeto.rotation_euler = Vector(hacia).to_track_quat("Z", "Y").to_euler()
    objeto.light_linking.receiver_collection = recibe
    if tapa is not None:
        objeto.light_linking.blocker_collection = tapa
    escena.collection.objects.link(objeto)


def montar(plano, nivel):
    escena, golpe = bpy.context.scene, plano["tiempos"]["golpe"]
    capa = relieve.Capa()
    tramos, cuerpos = lugar.grieta(plano["semilla"]), movimiento.todo(plano["semilla"])
    _camara(escena)
    dibujo, dentro = relieve.construir(capa, tramos, plano)
    sueltas = piedras.construir(cuerpos, capa, golpe)
    nubes = polvo.levantar(tramos, [c for c in cuerpos if c.clase == "bloque"], plano)

    solo_dibujo, nuevas = _grupo("solo-dibujo", [dibujo]), _grupo("nuevas", sueltas)
    con_luz, todas = _grupo("con-luz", [*sueltas, *dentro, *nubes]), _grupo("todas", [dibujo, *sueltas, *dentro])
    _sol(escena, relieve.SOL, relieve.SOL_RELIEVE * math.pi, (1, 1, 1), 2, solo_dibujo, nuevas, 0)
    _sol(escena, relieve.SOL, 4.2, (1.0, 0.93, 0.84), 2, con_luz, todas, 1.8)
    # El cielo claro de la izquierda, que en el dibujo llena las caras de delante.
    _sol(escena, (-0.6, -0.7, 0.45), 1.3, (1.0, 0.86, 0.76), 40, con_luz, None, 1.0)
    mundo = bpy.data.worlds.new("cielo")
    mundo.use_nodes = True
    fondo = mundo.node_tree.nodes["Background"]
    fondo.inputs["Color"].default_value, fondo.inputs["Strength"].default_value = (1.0, 0.80, 0.68, 1), 0.34
    escena.world = mundo

    escena.render.filter_size = 1.0
    escena.render.use_motion_blur = True
    escena.render.motion_blur_shutter = 0.5
    escena.eevee.motion_blur_steps = 2
    escena.eevee.use_shadows = True
    escena.eevee.volumetric_tile_size = "8" if nivel == "previo" else "4"
    escena.eevee.volumetric_samples = 96
    escena.eevee.volumetric_start, escena.eevee.volumetric_end = 1.5, 7
    escena.eevee.use_volumetric_shadows = True
