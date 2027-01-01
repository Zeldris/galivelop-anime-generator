"""El dado de hueso de Tarkor sobre la roca: cámara, luz y pose."""
import math

import bpy
from mathutils import Matrix, Vector

import caida
import hueso
import polvo
import remate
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
              "cielo": ((0.34, 0.25, 0.25), 0.55), "foco": None, "polvo": (44.0, (0.92, 0.66, 0.44))},
    "tormenta": {"luces": [(112, 32, 0.9, (1.0, 0.30, 0.15), 6), (20, 40, 0.22, (0.50, 0.45, 0.70), 25)],
                 "cielo": ((0.17, 0.075, 0.08), 0.26), "foco": (2600, (1.0, 0.47, 0.29)),
                 "polvo": (44.0, (0.88, 0.56, 0.41))},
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
    return camara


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


def _mover(dado, cae, plano):
    tiempos = plano["tiempos"]
    alto = hueso.alto_parado(dado, tiempos["numero"], tiempos["giro"])
    dado.rotation_mode = "QUATERNION"
    antes = None
    # Cuatro claves por fotograma: los botes caen entre dos y el desenfoque los necesita.
    for k in range(-4, 4 * tiempos["parada"] + 1):
        n = k / 4
        (x, y, z), giro = cae.en(cae.parada + (n - tiempos["parada"]) / plano["fps"])
        q = Matrix(giro).to_quaternion()
        if antes and q.dot(antes) < 0:
            q.negate()
        antes = q
        # El movimiento se calcula sobre un plano; el suelo sube y baja un poco fuera del centro.
        dado.location = (x, y, alto + z - 1 + roca.apoyo(x, y, SEMILLA_ROCA))
        dado.rotation_quaternion = q
        dado.keyframe_insert("location", frame=n)
        dado.keyframe_insert("rotation_quaternion", frame=n)
    _rectas(dado)


def _rectas(objeto):
    """Entre claves, línea recta: una curva suave redondearía los botes."""
    from bpy_extras import anim_utils

    datos = objeto.animation_data
    for curva in anim_utils.action_get_channelbag_for_slot(datos.action, datos.action_slot).fcurves:
        for clave in curva.keyframe_points:
            clave.interpolation = "LINEAR"


def _temblar(camara, cae, fotograma_de):
    """Cada golpe fuerte sacude la cámara un instante: es lo que da peso."""
    base = camara.location.copy()
    camara.keyframe_insert("location", frame=0)
    for golpe in cae.golpes:
        if golpe.fuerza < 7:
            continue
        for k in range(7):
            camara.location = base + Vector((0, 0, 0.0016 * golpe.fuerza * math.cos(2.4 * k) * math.exp(-0.7 * k) * (k < 6)))
            camara.keyframe_insert("location", frame=fotograma_de(golpe.t) + k)
    _rectas(camara)


def _suelo(x, y):
    import numpy as np

    return float(roca.altura(np.array([x]), np.array([y]), SEMILLA_ROCA)[0]) - roca.cero(SEMILLA_ROCA)


def montar(plano, nivel):
    escena, tiempos = bpy.context.scene, plano["tiempos"]
    roca.construir(SEMILLA_ROCA)
    dado = hueso.construir(SEMILLA_ROCA, tiempos["numero"])
    cae = caida.caer(tiempos["tirada"], tiempos["numero"], tiempos["giro"], tiempos["tercio"])

    def fotograma_de(t):
        return tiempos["parada"] + (t - cae.parada) * plano["fps"]

    _mover(dado, cae, plano)
    _temblar(_camara(escena), cae, fotograma_de)
    _luces(escena, tiempos["luz"])
    polvo.levantar(cae.golpes, fotograma_de, plano, SEMILLA_ROCA, *LUCES[tiempos["luz"]]["polvo"], caida.GRAVEDAD)
    if tiempos.get("remate"):
        alto = hueso.alto_parado(dado, tiempos["numero"], tiempos["giro"]) + roca.apoyo(0, 0, SEMILLA_ROCA)
        if tiempos["remate"] == "falla":
            remate.falla(dado, alto, plano, caida.GRAVEDAD, lambda x, y: _suelo(x, y))
        else:
            remate.acierta(dado, alto, plano)
    escena.render.use_motion_blur = True
    escena.render.motion_blur_shutter = 0.5
    escena.eevee.motion_blur_steps = 4
    escena.eevee.volumetric_tile_size = "4"
    escena.eevee.volumetric_samples = 96
    escena.eevee.volumetric_start, escena.eevee.volumetric_end = 4, 18
    escena.eevee.use_volumetric_shadows = True
    escena.eevee.use_shadows = True
    escena.eevee.use_raytracing = True
