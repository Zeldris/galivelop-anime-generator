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


def _sol(escena, hacia, fuerza, color, angulo, recibe, tapa):
    luz = bpy.data.lights.new("sol", "SUN")
    luz.energy, luz.color, luz.angle = fuerza, color, math.radians(angulo)
    luz.use_shadow = tapa is not None
    objeto = bpy.data.objects.new("sol", luz)
    objeto.rotation_euler = Vector(hacia).to_track_quat("Z", "Y").to_euler()
    objeto.light_linking.receiver_collection = recibe
    if tapa is not None:
        objeto.light_linking.blocker_collection = tapa
    escena.collection.objects.link(objeto)


def montar(plano, nivel):
    movimiento.comprobar(plano)
    escena, golpe = bpy.context.scene, plano["tiempos"]["golpe"]
    capa = relieve.Capa()
    tramos, cuerpos = lugar.grieta(plano["semilla"]), movimiento.todo(plano["semilla"])
    _camara(escena)
    dibujo, dentro = relieve.construir(capa, tramos, plano)
    sueltas = piedras.construir(cuerpos, capa, golpe)
    polvo.levantar(capa, tramos, [c for c in cuerpos if c.clase == "bloque"], plano)

    solo_dibujo, nuevas = _grupo("solo-dibujo", [dibujo]), _grupo("nuevas", sueltas)
    con_luz, todas = _grupo("con-luz", sueltas), _grupo("todas", [dibujo, *sueltas, *dentro])
    _sol(escena, relieve.SOL, relieve.SOL_RELIEVE * math.pi, (1, 1, 1), 4, solo_dibujo, nuevas)
    _sol(escena, relieve.SOL, 4.2, (1.0, 0.93, 0.84), 4, con_luz, todas)
    # El cielo claro de la izquierda, que en el dibujo llena las caras de delante.
    _sol(escena, (-0.6, -0.7, 0.45), 1.3, (1.0, 0.86, 0.76), 40, con_luz, None)
    mundo = bpy.data.worlds.new("cielo")
    mundo.use_nodes = True
    fondo = mundo.node_tree.nodes["Background"]
    fondo.inputs["Color"].default_value, fondo.inputs["Strength"].default_value = (1.0, 0.80, 0.68, 1), 0.34
    escena.world = mundo

    escena.render.filter_size = 1.0
    escena.render.use_motion_blur = True
    escena.render.motion_blur_shutter = 0.22  # con más, el trozo grande cae hecho una mancha
    escena.eevee.motion_blur_steps = 2
    escena.eevee.use_shadows = True
    # Con un solo rayo, la sombra de los bloques en la pared de la derecha sale con el borde a puntos.
    escena.eevee.shadow_ray_count, escena.eevee.shadow_step_count = 4, 16
