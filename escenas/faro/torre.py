"""La torre, su linterna y las rocas, con las medidas de la lámina 2D: 84 px por unidad y el horizonte en y = 880."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import tinta

PX, HORIZONTE, OJO = 84.0, 880, 1.8


def altura(y):
    """Altura en la Escena de una fila de la lámina."""
    return OJO + (HORIZONTE - y) / PX


LAMPARA = Vector((0, 0, altura(270)))
FRENTE = math.radians(2)  # hacia dónde miran puerta y ventanas

#         x     y     z    sx   sy   sz
ROCAS = ((0.0, 0.2, 0.0, 2.3, 2.0, 1.32), (-3.0, 0.5, 0.35, 1.75, 1.5, 1.65), (2.75, 0.9, 0.3, 1.75, 1.5, 1.55),
         (-1.75, -1.55, 0.2, 1.45, 1.15, 1.05), (0.75, -1.9, 0.1, 1.25, 1.0, 0.85), (2.5, -1.35, 0.05, 1.35, 1.0, 0.85),
         (-3.6, -1.5, 0.0, 1.15, 0.9, 0.8), (-0.5, -2.75, -0.05, 0.75, 0.6, 0.5), (4.25, 0.0, 0.0, 0.95, 0.8, 0.6),
         (2.0, -3.0, -0.08, 0.7, 0.55, 0.42), (3.75, -2.0, -0.1, 0.6, 0.5, 0.42), (-2.6, -3.0, -0.1, 0.6, 0.5, 0.4),
         (2.95, -4.25, -0.05, 0.85, 0.65, 0.55), (4.35, -4.0, -0.1, 0.55, 0.45, 0.38))
GRANDES = 7  # las primeras, con más caras
PIE, CUELLO = (93, 790), (66, 412)  # radio y fila del fuste, abajo y arriba

_luz = None


def _torno(nombre, perfil, material, coleccion, lados=128, suave=30):
    """Perfil [(radio, altura)] girado alrededor de la torre."""
    vueltas = [i / lados * math.tau for i in range(lados)]
    vertices = [(r * math.sin(a), -r * math.cos(a), z) for r, z in perfil for a in vueltas]
    caras = [(j * lados + i, j * lados + (i + 1) % lados, (j + 1) * lados + (i + 1) % lados, (j + 1) * lados + i)
             for j in range(len(perfil) - 1) for i in range(lados)]
    return tinta.malla(nombre, vertices, caras, material, coleccion, suave)


def _lamina(*puntos):
    """Perfil medido en la lámina: radio en px y fila."""
    return [(r / PX, altura(y)) for r, y in puntos]


def _aro(radio, y, grueso, lados=8):
    giros = np.linspace(0, math.tau, lados + 1)
    return [(radio / PX + grueso * math.cos(a), altura(y) + grueso * math.sin(a)) for a in giros]


def _hueco(nombre, y0, y1, medio, radio, sale, material, coleccion):
    """Hueco con arco: prisma pegado a la torre."""
    z0, z1 = altura(y0), altura(y1)
    arco = [(medio * math.cos(a), z1 - medio + medio * math.sin(a)) for a in np.linspace(0, math.pi, 13)]
    puntos = [(-medio, z0), (medio, z0)] + arco
    c, s, n = math.cos(FRENTE), math.sin(FRENTE), len(puntos)
    vertices = [(x * c + d * s, x * s - d * c, z) for d in (radio - 0.3, radio + sale) for x, z in puntos]
    caras = [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    tinta.malla(nombre, vertices, caras, material, coleccion)


def _barra(radio, giro, y0, y1, w, material, coleccion):
    c, s, r = math.cos(giro), math.sin(giro), radio / PX
    esquinas = ((-w, -w), (w, -w), (w, w), (-w, w))
    vertices = [((r + b) * s + a * c, -(r + b) * c + a * s, altura(y)) for y in (y0, y1) for a, b in esquinas]
    caras = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    tinta.malla("barra", vertices, caras, material, coleccion)


def _torre(m, coleccion):
    """Pone la torre y devuelve las piezas que llevan contorno."""
    bola = [(14 * math.cos(a), 178 - 13 * math.sin(a)) for a in np.linspace(-1.2, 1.35, 12)]
    casco = [(57 * math.cos(a), 232 - 40 * math.sin(a)) for a in np.linspace(0, 1.42, 14)]
    piezas = [
        _torno("fuste", _lamina((98, 797), PIE, CUELLO, (68, 404), (75, 396), (90, 387)), m["torre"], coleccion),
        _torno("zocalo", _lamina((110, 985), (104, 930), (98, 810), (103, 809), (103, 798), (90, 796)), m["piedra"],
               coleccion),
        _torno("balcon", _lamina((88, 388), (95, 386), (95, 377), (50, 377)), m["hierro"], coleccion),
        _torno("antepecho", _lamina((50, 377), (50, 326), (61, 324), (61, 314), (48, 312)), m["torre"], coleccion),
        _torno("cupula", _lamina((50, 238), (63, 238), (63, 232), *casco, (7, 188), (5, 184), *bola, (3, 163),
                                 (0.5, 150)), m["cupula"], coleccion, 96),
    ]
    for y in (337, 356):
        _torno("baranda", _aro(92, y, 0.022), m["hierro"], coleccion)
    _torno("aro", _aro(53, 276, 0.018), m["hierro"], coleccion)
    for i in range(22):
        _barra(92, i / 22 * math.tau, 378, 337, 0.018, m["hierro"], coleccion)
    for i in range(10):
        _barra(52, (i + 0.35) / 10 * math.tau, 314, 238, 0.022, m["hierro"], coleccion)
    for y0, y1 in ((488, 432), (632, 575)):
        radio = np.interp((y0 + y1) / 2, (CUELLO[1], PIE[1]), (CUELLO[0], PIE[0])) / PX
        _hueco("marco", y0 + 6, y1 - 5, 0.185, radio, 0.03, m["marco"], coleccion)
        _hueco("ventana", y0, y1, 0.125, radio, 0.05, m["hueco"], coleccion)
    _hueco("marco", 945, 829, 0.33, 101 / PX, 0.05, m["marco"], coleccion)
    _hueco("puerta", 945, 838, 0.24, 101 / PX, 0.08, m["hueco"], coleccion)
    return piezas


def _linterna(m, coleccion):
    global _luz
    bola = [(0.27 * math.cos(a), LAMPARA.z + 0.27 * math.sin(a)) for a in np.linspace(-1.57, 1.57, 20)]
    for objeto in (_torno("cristal", _lamina((50, 314), (50, 238)), m["cristal"], coleccion, suave=40),
                   _torno("lente", bola, m["lente"], coleccion, 64)):
        objeto.visible_shadow = False
    _luz = bpy.data.lights.new("linterna", "POINT")
    _luz.color, _luz.shadow_soft_size = (0.85, 0.95, 1.0), 0.25
    objeto = bpy.data.objects.new("linterna", _luz)
    objeto.location = LAMPARA
    coleccion.objects.link(objeto)


def _roca(puntos, medidas, material, coleccion):
    """Casco de puntos al azar, para que salgan caras planas."""
    x, y, z, *lados = medidas
    bm = bmesh.new()
    for p in puntos * lados:
        bm.verts.new(p)
    casco = bmesh.ops.convex_hull(bm, input=bm.verts)
    dentro = [v for v in casco["geom_interior"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.delete(bm, geom=dentro, context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(14), verts=bm.verts, edges=bm.edges)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.025, segments=2, affect="EDGES", profile=0.6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    datos = bpy.data.meshes.new("roca")
    bm.to_mesh(datos)
    bm.free()
    datos.materials.append(material)
    objeto = bpy.data.objects.new("roca", datos)
    objeto.location = (x, y, z)
    coleccion.objects.link(objeto)
    return objeto


def _contorno(objeto, material, coleccion, grueso=0.022):
    """Copia hinchada y vista por dentro, sin sombra: deja una línea clara alrededor."""
    copia = objeto.copy()
    copia.name = "contorno"
    copia.data = objeto.data.copy()
    copia.data.materials.clear()
    copia.data.materials.append(material)
    bm = bmesh.new()
    bm.from_mesh(copia.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * grueso
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(copia.data)
    bm.free()
    copia.visible_shadow = False
    coleccion.objects.link(copia)


def construir(m, coleccion, semilla):
    azar = np.random.default_rng(semilla)
    piezas = _torre(m, coleccion)
    _linterna(m, coleccion)
    for i, medidas in enumerate(ROCAS):
        puntos = azar.normal(size=(90 if i < GRANDES else 45, 3))
        puntos /= np.linalg.norm(puntos, axis=1)[:, None]
        puntos *= azar.uniform(0.84, 1.06, (len(puntos), 1))
        piezas.append(_roca(puntos, medidas, m["roca"], coleccion))
    for pieza in piezas:
        _contorno(pieza, m["contorno"], coleccion)


def encender(m, x):
    """De 0, apagada, a 1."""
    tinta.poner(m["lente"], "linterna", x)
    tinta.poner(m["cristal"], "linterna", x)
    _luz.energy = 60 * x
