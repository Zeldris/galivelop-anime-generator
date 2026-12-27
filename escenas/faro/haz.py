"""El haz: el cono que se ve, el foco que alumbra de verdad y el halo de la linterna."""
import math

import bpy
from mathutils import Matrix, Vector

import optica
import tinta
from torre import LAMPARA, RADIO_LENTE

LARGO, NACE = 30.0, 0.8 * RADIO_LENTE  # desde la lámpara
PLANO = Vector(optica.PLANO)
SALIDA = 1.9  # el foco nace fuera del balcón

_cono = _halo = _foco = None


def construir(m, coleccion, lados=180, anillos=60):
    global _cono, _halo, _foco
    vertices, giro = [], []
    for j in range(anillos + 1):
        h = NACE + (LARGO - NACE) * j / anillos
        vertices += [(h * math.cos(i / lados * math.tau), h * math.sin(i / lados * math.tau), h) for i in range(lados)]
        giro += [abs(2 * i / lados - 1) for i in range(lados)]
    caras = [(j * lados + i, j * lados + (i + 1) % lados, (j + 1) * lados + (i + 1) % lados, (j + 1) * lados + i)
             for j in range(anillos) for i in range(lados)]
    _cono = tinta.malla("haz", vertices, caras, m["haz"], coleccion, 180)
    _cono.data.attributes.new("giro", "FLOAT", "POINT").data.foreach_set("value", giro)
    _halo = tinta.malla("halo", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], m["halo"], coleccion)
    _cono.visible_shadow = _halo.visible_shadow = False
    _foco = bpy.data.objects.new("foco", bpy.data.lights.new("foco", "SPOT"))
    _foco.data.color, _foco.data.spot_blend, _foco.data.shadow_soft_size = (0.62, 0.88, 1.0), 0.12, 0.05
    coleccion.objects.link(_foco)


def apuntar(m, ojo, rayo, linterna, v):
    """`ojo` y `rayo(x, y)` son los de la cámara de este fotograma; `v`, los valores de `tiempos`."""
    eje, medio = optica.cono(ojo, rayo, linterna, v.angulo, v.medio)
    eje, ojo = Vector(eje), Vector(ojo)
    giro = Matrix((PLANO.cross(eje), PLANO, eje)).transposed().to_4x4()
    abre = math.tan(medio)
    acerca = Matrix.Translation(optica.delante(ojo, (0, 0, 0))) @ Matrix.Scale(optica.CERCA, 4)
    _cono.matrix_world = acerca @ Matrix.Translation(LAMPARA) @ giro @ Matrix.Diagonal((abre, abre, 1, 1))
    _cono.hide_render = v.haz == 0
    tinta.poner(m["haz"], "intensidad", v.haz)

    hacia = (ojo - LAMPARA).normalized()
    _halo.matrix_world = (Matrix.Translation(LAMPARA + hacia * 1.3) @ hacia.to_track_quat("Z", "Y").to_matrix().to_4x4()
                          @ Matrix.Diagonal((1.2, 1.2, 1.2, 1)))
    tinta.poner(m["halo"], "intensidad", 0.45 * v.linterna)

    # Abierto lo justo para llegar al agua tan ancho como el cono que se ve.
    agua = min(LAMPARA.z / max(-eje.z, 1e-6), LARGO)
    _foco.matrix_world = (Matrix.Translation(LAMPARA + eje * SALIDA)
                          @ (-eje).to_track_quat("Z", "Y").to_matrix().to_4x4())
    _foco.data.spot_size = 2 * math.atan(abre * agua / (agua - SALIDA))
    _foco.data.energy = 5200 * v.haz
