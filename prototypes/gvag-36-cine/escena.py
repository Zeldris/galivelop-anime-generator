"""PROTOTIPO (GVAG-36), para tirar: imagen final de la intro, «el nombre es la costa».

blender.sh NOMBRE TOPE escena.py [--scale 50] [--samples 64] [--engine cycles]   (unidades: metros)"""
import argparse
import math
import os
import random
import sys
import time

T0 = time.perf_counter()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, kdtree

ap = argparse.ArgumentParser()
ap.add_argument("--name", default="fija")
ap.add_argument("--scale", type=int, default=50)
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--engine", default="eevee")
ap.add_argument("--sin", default="", help="partes que se quitan, separadas por comas: volumen,espuma,cielo,brillo")
ap.add_argument("--crop", default="", help="x0,y0,x1,y1 en píxeles de 1920x1080")
ap.add_argument("--time", type=float, default=4.0)
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
SIN = set(A.sin.split(","))
OUT, DAT = os.environ["GVAG_OUT"], os.environ["GVAG_DATOS"]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
from mar import malla
from nodos import G, rgb

random.seed(36)
rng = np.random.default_rng(36)

# --- encuadre
F, HOR = 1600.0, 772
CAM = Vector((0, -326, 13.0))


def arco(x, y=0.0):
    """El nombre va en arco, abrazando al mar; cada letra se gira a medias hacia la cámara: (x, y, giro)."""
    a = -0.55 * math.atan2(x, 300)
    return x, y - 13 * (x / 150) ** 2, a


FARO = Vector((-51.7, arco(-51.7)[1] + 1.5, 0))
ALTO = 1.16                                      # el faro, estirado desde z=8
LAMP = Vector((FARO.x, FARO.y, 8 + 101.5 * ALTO))
HIT = Vector((96, -112, 0))                      # donde el haz toca el agua
BALIZA = Vector((73.3, arco(73.3)[1] + 1.0, 0))
CELESTE, NOCHE, HONDO = "#1aa6df", "#0d171e", "#0072a8"


def mesh(name, V, Q, mat, smooth=None, attrs=None):
    me = bpy.data.meshes.new(name)
    if isinstance(V, np.ndarray):
        n, m = len(V), len(Q)
        me.vertices.add(n)
        me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(m * 4)
        me.loops.foreach_set("vertex_index", Q.astype(np.int32).ravel())
        me.polygons.add(m)
        me.polygons.foreach_set("loop_start", np.arange(0, m * 4, 4, dtype=np.int32))
        me.update(calc_edges=True)
    else:
        me.from_pydata(V, [], Q)
    for k, v in (attrs or {}).items():
        me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.asarray(v, np.float32))
    if mat:
        me.materials.append(mat)
    if smooth is not None:
        me.shade_smooth()
        if smooth < 180:
            me.set_sharp_from_angle(angle=math.radians(smooth))
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    return o


# --- materiales
def tex(a, kind):
    return f"{DAT}/{a}/{a}_{kind}_2k.{'png' if kind == 'disp' else 'jpg'}"   # a 2k: a esta distancia sobra, y la GPU comparte la memoria del equipo


def roca(name="roca", local=False, wet=1.0):
    g = G(name)
    P = g.pos()
    x, y, z = g.xyz(P)
    warp = g.vec("ADD", P, g.vec("SCALE", g.node("TexNoise", "Color", i0=P, Scale=0.05), None))
    p1, p2 = g.vec("MULTIPLY", P, (1 / 21,) * 3), g.vec("MULTIPLY", P, (1 / 8.3,) * 3)
    blend = g.ramp(g.noise(P, 0.045, 4, 0.6), 0.40, 0.60)
    c = g.mix(blend, g.image(tex("dark_rock", "diff"), p1, False), g.image(tex("dark_rock_02", "diff"), p1, False))
    c2 = g.image(tex("cliff_side", "diff"), p2, False)
    bw = g.node("RGBToBW", 0, Color=c2)
    c = g.mix(1.0, g.mix(0.65, c, rgb("#5d666b")), g.join(*[g.ramp(bw, 0.05, 0.42, 0.30, 2.1)] * 3), "MULTIPLY")
    tone = g.ramp(g.noise(P, 0.11, 5, 0.65, (1, 1, 2.2)), 0.3, 0.7, 0.6, 1.5)
    c = g.mix(1.0, c, g.join(tone, tone, tone), "MULTIPLY")
    crack = g.ramp(g.attr("grieta"), 0.1, 0.9)
    c = g.mix(g.mul(crack, 0.75), c, rgb("#06090b"))
    # chorreras: agua que baja por la pared, más densa abajo
    run = g.noise(P, 1.0, 6, 0.62, (0.55, 0.55, 0.035))
    streak = g.ramp(run, 0.50, 0.66)
    low = g.ramp(g.add(z, g.mul(g.noise(P, 0.12, 3), 12)), 26, 9)
    damp = g.math("MAXIMUM", g.mul(streak, 0.85), low)
    c = g.mix(g.mul(damp, 0.55), c, rgb("#0a0f12"))
    # arriba, donde no llega el mar: líquenes y hierba rala, apagados por la hora
    nz = g.xyz(g.geo("Normal"))[2]
    top = g.mul(g.ramp(nz, 0.45, 0.85), g.ramp(z, 38, 60))
    c = g.mix(g.mul(top, g.ramp(g.noise(P, 0.35, 5, 0.7), 0.35, 0.6)), c, rgb("#39423a"))
    # regueros blancos: el agua de la última ola, cayendo por las cornisas
    fall = g.mul(g.ramp(g.noise(P, 1.0, 4, 0.55, (0.8, 0.8, 0.022), 0.3), 0.61, 0.69), g.ramp(g.add(z, g.mul(g.noise(P, 0.07, 3), 34)), 46, 22))
    fall = g.mul(fall, g.ramp(g.noise(P, 1.0, 5, 0.7, (3.0, 3.0, 0.35)), 0.35, 0.6))
    c = g.mix(g.mul(fall, 0.7), c, rgb("#b9c8cf"))
    rough = g.add(g.ramp(damp, 0, 1, 0.54, 0.18), g.mul(g.sub(g.noise(P, 1.3, 5, 0.7), 0.5), 0.35))
    hgt = g.add(g.mul(g.mix(blend, g.image(tex("dark_rock", "disp"), p1), g.image(tex("dark_rock_02", "disp"), p1)), 1.0),
                g.mul(g.image(tex("cliff_side", "disp"), p2), 0.45))
    hgt = g.add(hgt, g.mul(g.noise(P, 1.1, 9, 0.68), 0.35))
    return g.pbr(c, rough, g.bump(hgt, 1.1, 0.8), Specular_IOR_Level=0.5)


def mar_mat():
    g = G("mar")
    P = g.pos()
    shore, fold, crest, far, brk = (g.attr(k) for k in ("orilla", "pliegue", "cresta", "lejos", "rompe"))
    P2 = g.vec("MULTIPLY", P, (1, 1, 0))
    warp = g.vec("ADD", P2, g.vec("SCALE", g.node("TexNoise", "Color", i0=P2, Scale=0.09, Detail=4.0), None))
    for n in g.N:
        if n.type == "VECT_MATH" and n.operation == "SCALE":
            n.inputs["Scale"].default_value = 9.0
    lace = []
    for s, st in ((0.16, 1.0), (0.55, 1.0)):
        v = g.node("TexVoronoi", "Distance", dict(feature="DISTANCE_TO_EDGE"), Vector=warp, Scale=s)
        lace.append(g.ramp(v, 0.0, 0.30))
    n = g.noise(P2, 0.5, 8, 0.72)
    pat = g.add(g.mul(g.math("MULTIPLY", lace[0], g.add(0.35, g.mul(lace[1], 0.65))), 0.62), g.mul(n, 0.42))
    big = g.noise(P2, 0.035, 5, 0.6, (1, 1.7, 1))
    amount = g.math("MAXIMUM", g.ramp(g.add(shore, g.mul(g.sub(big, 0.5), 46)), 24, -6, 0, 0.98),
                    g.math("MAXIMUM", g.mul(brk, 0.86), g.add(g.mul(g.ramp(fold, 0.24, 0.62), 0.72), g.mul(g.ramp(big, 0.5, 0.75), 0.30))))
    foam = g.mul(g.ramp(g.sub(amount, pat), -0.04, 0.42), g.ramp(g.noise(P2, 1.3, 8, 0.8, (1, 1.6, 1)), 0.34, 0.60, 0.22, 1.0))
    film = g.mul(g.ramp(g.sub(amount, g.mul(pat, 0.6)), 0.0, 0.5), 0.35)
    foam = g.math("MAXIMUM", foam, film)
    if "espuma" in SIN:
        foam = 0.0
    near = g.ramp(far, 420, 30, 0.12, 1.0)
    # el rizo no baja del tamaño de un píxel: más fino, sus brillos salen como grano
    rip = g.add(g.noise(P2, 0.55, 2, 0.5, (1.0, 2.0, 1)), g.mul(g.noise(P2, 4.5, 3, 0.6, (1, 1.7, 1)), g.ramp(far, 70, 15, 0.0, 0.2)))
    hgt = g.add(rip, g.mul(foam, 0.5) if foam else 0.0)
    nrm = g.bump(hgt, 0.42, g.mul(near, 0.8))
    deep = g.mix(g.ramp(crest, 0.2, 2.2), rgb("#04141c"), rgb("#0b3a4a"))
    c = g.mix(foam, deep, rgb("#c9d6da"))
    rough = g.math("MAXIMUM", g.ramp(far, 30, 500, 0.13, 0.32), g.mul(foam, 0.85))
    return g.pbr(c, rough, nrm, IOR=1.333)


def torre_mat():
    g = G("torre")
    P = g.pos()
    x, y, z = g.xyz(P)
    streak = g.noise(P, 1.0, 6, 0.65, (0.9, 0.9, 0.05))
    blot = g.noise(P, 0.25, 6, 0.65)
    k = g.ramp(g.mul(streak, blot), 0.22, 0.42)
    c = g.mix(g.mul(k, 0.8), rgb("#b4b9b7"), rgb("#5a6160"))
    rust = g.mul(g.ramp(g.noise(P, 1.0, 5, 0.6, (1.3, 1.3, 0.03)), 0.6, 0.75), g.ramp(z, 70, 100))
    c = g.mix(g.mul(rust, 0.5), c, rgb("#5b4436"))
    course = g.math("PINGPONG", z, 0.8)
    h = g.add(g.mul(g.ramp(course, 0.0, 0.08), 0.35), g.noise(P, 1.2, 7, 0.65))
    return g.pbr(c, 0.72, g.bump(h, 0.22, 0.7))


def piedra_mat():
    g = G("piedra")
    p = g.vec("MULTIPLY", g.pos(), (1 / 9,) * 3)
    P = g.pos()
    x, y, z = g.xyz(P)
    a = g.math("MULTIPLY", g.math("ARCTAN2", g.sub(x, FARO.x), g.mul(g.sub(y, FARO.y), -1.0)), 8.0)
    br = g.node("TexBrick", None, dict(offset=0.5), Vector=g.join(a, z, 0.0), Color1=rgb("#c3c8c6"), Color2=rgb("#a3aaa9"), Mortar=rgb("#3b4143"),
                Scale=1.0, Mortar_Size=0.05, Brick_Width=2.6, Row_Height=1.15)
    d = g.image(tex("dark_rock", "disp"), p)
    c = g.mix(1.0, br.outputs["Color"], g.join(*[g.ramp(d, 0.2, 0.8, 0.6, 1.4)] * 3), "MULTIPLY")
    h = g.add(g.mul(g.sub(1.0, br.outputs["Fac"]), 0.6), g.mul(d, 0.6))
    return g.pbr(c, 0.6, g.bump(h, 0.35, 0.9))


M = {"roca": roca(), "torre": torre_mat(), "piedra": piedra_mat(),
     "hierro": G("hierro").pbr(rgb("#1c262c"), 0.45, Metallic=0.6),
     "acero": G("acero").pbr(rgb("#59656c"), 0.42, Metallic=0.7),
     "marco": G("marco").pbr(rgb("#8f9693"), 0.7),
     "ventana": G("ventana").emit(rgb("#ffc27a"), 9.0),
     "lente": G("lente").emit(rgb("#dff3ff"), 260.0),
     "cristal": G("cristal", blended=True).add_light(rgb("#bfe6f7"), 0.35)}
for n in M["roca"].node_tree.nodes:
    if n.type == "VECT_MATH" and n.operation == "SCALE":
        n.inputs["Scale"].default_value = 3.0

# --- letras
Z = np.load(os.environ["GVAG_ROCAS"])
shoreline = []
for i in range(9):
    if f"v{i}" not in Z:
        continue
    V = Z[f"v{i}"].copy()
    xc = (V[:, 0].min() + V[:, 0].max()) / 2
    x1, y1, a = arco(xc)
    dx, y = V[:, 0] - xc, V[:, 1].copy()
    V[:, 0], V[:, 1] = x1 + dx * math.cos(a) - y * math.sin(a), y1 + dx * math.sin(a) + y * math.cos(a)
    mesh(f"letra{i}", V, Z[f"q{i}"], M["roca"], 180, {"grieta": Z[f"c{i}"]})
    s = V[np.abs(V[:, 2] - 0.3) < 0.7][:, :2]
    shoreline.append(np.unique(np.round(s / 1.2), axis=0) * 1.2)


# --- rocas sueltas: escaneos de Poly Haven con nuestro material
def scan(a, tilt=0.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{DAT}/{a}/{a}_1k.gltf")
    new = [o for o in bpy.data.objects if o not in before]
    m = next(o for o in new if o.type == "MESH")
    me = m.data
    me.transform(m.matrix_world)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    c = (co.min(0) + co.max(0)) / 2
    me.transform(Matrix.Translation((-c[0], -c[1], -co[:, 2].min())))
    me.materials.clear()
    me.materials.append(M["roca"])
    for o in new:
        bpy.data.objects.remove(o)
    return me, co.max(0) - co.min(0)


SC = {k: scan(k) for k in ("namaqualand_cliff_01", "namaqualand_cliff_02")}


def put(k, x, y, z, size, rot, shore=True, sz=1.0):
    me, dim = SC[k]
    s = size / dim[0]
    o = bpy.data.objects.new("suelta", me)
    o.location, o.scale, o.rotation_euler = (x, y, z), (s, s, s * sz), (0, 0, math.radians(rot))
    scene.collection.objects.link(o)
    if shore:
        c, d = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        for u in np.arange(-0.42, 0.43, 0.06):
            for v in np.arange(-0.35, 0.36, 0.1):
                a, b = u * size, v * dim[1] * s
                shoreline.append(np.array([[x + a * c - b * d, y + a * d + b * c]]))
    return o


for x, dy, z, size, rot, k in ((-158, -17, -3.2, 26, 12, 1), (-112, -19, -3.6, 19, -20, 2), (-66, -18, -3.4, 15, 8, 1), (-14, -20, -4.0, 17, 190, 2),
                               (30, -18, -3.2, 14, -14, 1), (90, -19, -3.4, 18, 15, 2), (126, -20, -3.6, 15, 170, 1), (160, -14, -3.2, 27, -10, 2)):
    put(f"namaqualand_cliff_0{k}", x, arco(x)[1] + dy, z, size, rot)
# la costa que une las letras: un arrecife bajo, detrás y entre ellas
for i, x in enumerate(np.linspace(-168, 168, 13)):
    put(f"namaqualand_cliff_0{1 + i % 2}", x + rng.uniform(-5, 5), arco(x)[1] + rng.uniform(3, 14), -3.5, rng.uniform(26, 38), rng.uniform(-35, 35) + 180 * (i % 3 == 0),
        shore=False, sz=rng.uniform(0.55, 0.95))
put("namaqualand_cliff_02", -47, -218, -0.9, 21, 24)
put("namaqualand_cliff_01", -36, -214, -1.9, 8, -30)
put("namaqualand_cliff_01", 68, -184, -1.2, 13, 160)
for x, y, z, size, rot, k in ((-400, 260, -6, 120, 10, 2), (900, 950, -10, 330, 8, 2), (-700, 860, -12, 330, -12, 1), (1100, 1900, -20, 800, 0, 2)):
    put(f"namaqualand_cliff_0{k}", x, y, z, size, rot, shore=y < 100, sz=0.55 if x < 0 else 0.3)


# --- faro
def lathe(name, prof, m, at=FARO, seg=96, smooth=35):
    v = [(at.x + r * math.sin(i / seg * math.tau), at.y - r * math.cos(i / seg * math.tau), z) for r, z in prof for i in range(seg)]
    f = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(len(prof) - 1) for i in range(seg)]
    return mesh(name, v, f, m, smooth)


def ring(R0, z, r, m, at=FARO):
    return lathe("aro", [(R0 + r * math.cos(a), z + r * math.sin(a)) for a in np.linspace(0, math.tau, 9)], m, at)


def strut(a, b, w, m):
    a, b = Vector(a), Vector(b)
    q = (b - a).to_track_quat("Z", "Y")
    v = [tuple(p + q @ Vector((sx * w, sy * w, 0))) for p in (a, b) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return mesh("barra", v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)], m)


def polar(r, a, z):
    return (FARO.x + r * math.sin(a), FARO.y - r * math.cos(a), z)


antes = set(bpy.data.objects)
lathe("zocalo", [(8.4, 3), (8.0, 14), (7.6, 27), (8.0, 27.2), (8.0, 28.4), (6.9, 28.8)], M["piedra"])
lathe("fuste", [(6.95, 28.6)] + [(6.9 - 2.5 * ((z - 28.8) / 67) ** 0.85, z) for z in np.linspace(28.8, 95.5, 24)] + [(4.7, 96.6), (5.3, 98), (6.5, 99.3)], M["torre"])
lathe("balcon", [(6.5, 99.2), (7.3, 99.4), (7.3, 100.2), (3.9, 100.2)], M["hierro"])
lathe("antepecho", [(3.95, 100.2), (3.9, 104.6), (4.7, 104.8), (4.7, 105.5), (3.6, 105.6)], M["torre"])
lathe("cupula", [(3.6, 113.0), (4.7, 113.0), (4.7, 113.6)] + [(4.3 * math.cos(a), 113.6 + 3.6 * math.sin(a)) for a in np.linspace(0, 1.42, 14)]
      + [(0.55, 117.6)] + [(1.0 * math.cos(a), 118.3 + 0.95 * math.sin(a)) for a in np.linspace(-1.2, 1.3, 12)] + [(0.14, 119.5), (0.05, 123.5)], M["hierro"])
for z in (101.4, 102.6):
    ring(7.05, z, 0.09, M["hierro"])
for i in range(28):
    strut(polar(7.05, i / 28 * math.tau, 100), polar(7.05, i / 28 * math.tau, 102.6), 0.07, M["hierro"])
for i in range(10):
    strut(polar(3.85, (i + .35) / 10 * math.tau, 105.4), polar(3.85, (i + .35) / 10 * math.tau, 113.1), 0.11, M["hierro"])
ring(3.85, 109.3, 0.09, M["hierro"])
glass = lathe("cristal", [(3.7, 105.5), (3.7, 113.1)], M["cristal"], seg=40)
lens = lathe("lente", [(0.05, 106.4)] + [((1.35 + 0.55 * math.sin((i + .5) / 16 * math.pi) + 0.12 * (i % 2)), 106.6 + i * 0.36) for i in range(17)] + [(0.05, 112.6)], M["lente"], seg=48)
glass.visible_shadow = lens.visible_shadow = False


def arch(z0, z1, hw, r, depth, ang, m):
    pts = [(-hw, z0), (hw, z0)] + [(hw * math.cos(a), z1 - hw + hw * math.sin(a)) for a in np.linspace(0, math.pi, 13)]
    c, s, n = math.cos(ang), math.sin(ang), len(pts)
    v = [(FARO.x + x * c + d * s, FARO.y + x * s - d * c, z) for d in (r - 1.2, r + depth) for x, z in pts]
    return mesh("hueco", v, [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m)


for z, a in ((36, 6), (52, 6), (68, 6), (84, 6)):
    r = 6.9 - 2.5 * ((z - 28.8) / 67) ** 0.85
    arch(z - .4, z + 3.4, 1.0, r, 0.22, math.radians(a), M["marco"])
    arch(z, z + 3.0, 0.62, r, 0.27, math.radians(a), M["ventana"])


for o in set(bpy.data.objects) - antes:
    o.data.transform(Matrix.Translation((0, 0, 8)) @ Matrix.Diagonal((1, 1, ALTO, 1)) @ Matrix.Translation((0, 0, -8)))


# --- baliza con el logotipo: la geometría del SVG, tal cual, en chapa
def logo():
    side, z0, thick = 31.0, 80.0, 1.5
    k = side / 128
    X = lambda x: BALIZA.x + (x - 64) * k
    H = lambda y: z0 + (128 - y) * k
    yf = BALIZA.y - 9.0
    def flat(n, c):
        g = G(n)
        a = g.node("OutputAOV", None)
        a.aov_name = n
        g.put(a.inputs["Value"], 1.0)
        return g.emit(tuple(max(v, 0.0) for v in c), 0.6)

    sq = [(0, 0), (100, 0), (128, 28), (128, 128), (0, 128)]
    v = [(X(x), y, H(yy)) for y in (yf, yf + thick) for x, yy in sq]
    mesh("placa", v, [(4, 3, 2, 1, 0)], flat("logo_azul", LOGO_AZUL))
    mesh("canto", v, [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)] + [(5, 6, 7, 8, 9)], M["acero"])
    white = flat("logo_blanco", LOGO_BLANCO)

    def stroke(pts, w=6.0):
        out = []
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            L = math.hypot(bx - ax, by - ay)
            nx, ny = -(by - ay) / L * w, (bx - ax) / L * w
            out.append([(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)])
        out += [[(px + w * math.cos(t), py + w * math.sin(t)) for t in np.linspace(0, math.tau, 40, endpoint=False)] for px, py in pts]
        for poly in out:
            n = len(poly)
            vv = [(X(x), yy, H(y)) for yy in (yf - 0.35, yf + 0.1) for x, y in poly]
            mesh("trazo", vv, [tuple(range(n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], white)

    # arco de la G: centro (40, 64) y radio 24, de (55.4, 45.6) por la izquierda hasta (64, 64)
    a0, a1 = math.atan2(45.6 - 64.0, 55.4 - 40.0), -math.tau
    arc = [(40 + 24 * math.cos(t), 64 + 24 * math.sin(t)) for t in np.linspace(a0, a1, 72)]
    stroke(arc)
    stroke([(50, 64), (80, 64)])
    stroke([(71, 40), (89.5, 88), (108, 40)])
    # torre de celosía que la sostiene
    legs = [(sx, sy) for sx in (-1, 1) for sy in (-1, 1)]
    w = lambda z: 6.2 - 2.6 * (z - 8) / 74
    P = lambda s, z: (BALIZA.x + s[0] * w(z), BALIZA.y - 2 + s[1] * w(z), z)
    zs = np.linspace(8, 82, 10)
    for s in legs:
        strut(P(s, 7), P(s, 100 if s[1] < 0 else 82), 0.34, M["acero"])
    for a, b in zip(zs, zs[1:]):
        for s, t in ((legs[0], legs[2]), (legs[1], legs[3]), (legs[0], legs[1]), (legs[2], legs[3])):
            strut(P(s, a), P(t, b), 0.16, M["acero"])
            strut(P(t, a), P(s, b), 0.16, M["acero"])
            strut(P(s, b), P(t, b), 0.2, M["acero"])


LOGO_AZUL, LOGO_BLANCO = (-0.11994, 0.40712, 1.23322, 1), (6.3311, 6.3311, 6.3311, 1)   # calibra.py: lo que AgX convierte en #1aa6df y blanco
logo()

# --- mar
pts = np.concatenate(shoreline)
pts = np.unique(np.round(pts, 1), axis=0)
kd = kdtree.KDTree(len(pts))
for i, p in enumerate(pts):
    kd.insert((p[0], p[1], 0), i)
kd.balance()
GY = -312
gx, gy = np.arange(-260, 262, 2.0), np.arange(GY, 122, 2.0)
SH = np.array([[kd.find((x, y, 0))[2] for x in gx] for y in gy], np.float32)


def shore(X, Y):
    u, v = np.clip((X + 260) / 2, 0, len(gx) - 1.01), np.clip((Y - GY) / 2, 0, len(gy) - 1.01)
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    s = (SH[j, i] * (1 - a) + SH[j, i + 1] * a) * (1 - b) + (SH[j + 1, i] * (1 - a) + SH[j + 1, i + 1] * a) * b
    out = np.maximum(np.abs(X) - 260, 0) + np.maximum(Y - 120, 0)
    return ((s + out) * np.where(Y < -140, 3.2, 1.0)).astype(np.float32)      # los escollos de delante, con poca espuma


V, Q, at = malla(tuple(CAM), F, HOR, shore, A.time)
sea = mesh("mar", V, Q, mar_mat(), 180, at)
sea.visible_shadow = False


# --- rompiente: rociones de espuma al pie de las letras
def rociones():
    g = G("rocion", blended=True)
    uv = g.node("UVMap", 0)
    P = g.pos()
    seed = g.attr("semilla")
    u, v, _ = g.xyz(uv)
    cu, cv = g.sub(u, 0.5), g.sub(v, 0.30)
    r_ = g.math("SQRT", g.add(g.mul(cu, cu), g.mul(g.mul(cv, cv), 0.75)))
    q = g.join(g.add(u, g.mul(seed, 37.0)), g.add(v, g.mul(seed, 11.0)), seed)
    n = g.noise(q, 3.2, 9, 0.70, (1.5, 0.8, 1), 0.5)
    a = g.ramp(g.sub(g.add(g.sub(0.62, g.mul(r_, 1.75)), g.mul(g.sub(n, 0.5), 1.5)), 0.12), 0.0, 0.62)
    a = g.mul(g.mul(a, g.ramp(r_, 0.5, 0.28)), g.mul(g.ramp(v, 0.0, 0.10), g.attr("fuerza")))
    sh = g.node("MixShader", 0, i0=0.5, i1=g.node("BsdfDiffuse", Color=rgb("#dfe9ee")), i2=g.node("BsdfTranslucent", Color=rgb("#dfe9ee")))
    g.L.new(g.node("MixShader", 0, i0=a, i1=g.node("BsdfTransparent"), i2=sh), g.out.inputs[0])
    front = pts[(pts[:, 1] > -45) & (pts[:, 1] < -9) & (np.abs(pts[:, 0]) < 175)]
    V, Q, UV, sem, fue, gotas = [], [], [], [], [], []
    for _ in range(44):
        x, y = front[rng.integers(len(front))]
        big = rng.random() ** 2.2
        H = 5 + 15 * big
        for _ in range(int(5 + 9 * big)):
            h_, w_ = H * rng.uniform(0.45, 1.0), H * rng.uniform(0.5, 1.1)
            cx, cy = x + rng.normal() * H * 0.35, y - 1.5 - rng.random() * 3.0
            b = len(V)
            tilt = rng.normal() * 0.22
            for a_, b_ in ((-.5, 0), (.5, 0), (.5, 1), (-.5, 1)):
                V.append((cx + a_ * w_ + b_ * h_ * tilt, cy + 0.15 * b_, -0.8 + b_ * h_))
            Q.append((b, b + 1, b + 2, b + 3))
            UV += [(0, 0), (1, 0), (1, 1), (0, 1)]
            sem += [rng.random()] * 4
            fue += [rng.uniform(0.35, 0.85)] * 4
        m = int(60 + 420 * big)
        t = rng.random((m, 3))
        gotas.append(np.stack([x + rng.normal(size=m) * H * 0.42, y - 2 - 4 * t[:, 0], H * 1.15 * t[:, 1] ** 1.7], 1))
    o = mesh("rociones", V, Q, g.m, None, {"semilla": sem, "fuerza": fue})
    o.data.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel())
    o.visible_shadow = False
    p = np.concatenate(gotas)[::2]
    k = rng.uniform(0.035, 0.11, len(p))[:, None]
    d = np.array([(-1, 0, 0), (0, 0, -1), (1, 0, 0), (0, 0, 1)])
    W = (p[:, None, :] + d[None] * k[:, None]).reshape(-1, 3)
    o = mesh("gotas", W, np.arange(len(W)).reshape(-1, 4), G("gota").pbr(rgb("#e8f1f5"), 0.5))
    o.visible_shadow = False


if "espuma" not in SIN:
    rociones()


def gaviotas():
    m = G("gaviota").pbr(rgb("#cfd6d9"), 0.8)
    for _ in range(17):
        c = Vector((rng.uniform(-95, 25), rng.uniform(-70, -5), rng.uniform(58, 138)))
        if rng.random() < 0.3:
            c.x += 115
            c.z = rng.uniform(62, 76)
        s, yaw, bank, flap = rng.uniform(1.6, 2.4), rng.uniform(0, 6.28), rng.normal() * 0.4, rng.uniform(-0.15, 0.55)
        half = [(0, .35, 0), (.55, .25, flap * .55), (1.25, -.05, flap * .75), (.55, -.12, flap * .55), (0, -.2, 0)]
        v = [(x * sx, y, z) for sx in (1, -1) for x, y, z in half] + [(0, .62, 0), (.1, .1, -.12), (-.1, .1, -.12), (0, -.62, 0.02), (0, .1, .1)]
        f = [(0, 1, 3, 4), (1, 2, 3), (5, 9, 8, 6), (6, 8, 7), (10, 11, 14), (10, 14, 12), (11, 13, 14), (12, 14, 13), (10, 12, 11), (11, 12, 13)]
        o = mesh("gaviota", v, f, m)
        o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(bank, 4, "Y") @ Matrix.Scale(s, 4)


gaviotas()


# --- luces
def lamp(kind, name, energy, color, loc=(0, 0, 0), aim=None, **kw):
    li = bpy.data.lights.new(name, kind)
    li.energy, li.color = energy, color
    for k, v in kw.items():
        setattr(li, k, v)
    o = bpy.data.objects.new(name, li)
    o.location = loc
    if aim is not None:
        o.rotation_euler = Vector(aim).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(o)
    return li


AX = (HIT - LAMP).normalized()
lamp("SUN", "luna", 12.5, (0.52, 0.77, 1.0), aim=(0.86, 0.38, -0.44), angle=math.radians(1.5), specular_factor=0.8)
lamp("SUN", "alba", 9.0, (1.0, 0.58, 0.30), aim=(-0.30, -0.94, -0.13), angle=math.radians(9), specular_factor=0.045)
lamp("SPOT", "haz", 6.0e7, (0.62, 0.87, 1.0), LAMP + AX * 7.5, AX, spot_size=math.radians(9), spot_blend=0.6, shadow_soft_size=0.4, volume_factor=0.17, specular_factor=0.5)
# la falda del haz: luz perdida de la óptica, que roza las caras de roca
lamp("SPOT", "falda", 1.3e6, (0.45, 0.80, 1.0), LAMP + Vector((3, -7.5, 0)), AX + Vector((0.1, 0.33, 0.10)), spot_size=math.radians(75), spot_blend=1.0, shadow_soft_size=0.8,
     volume_factor=0.1, specular_factor=0.03)
lamp("POINT", "linterna", 2.6e5, (0.66, 0.88, 1.0), LAMP + Vector((0, -8.0, 0)), shadow_soft_size=5.0, volume_factor=0.5, specular_factor=0.0)
# el reflejo de la linterna en el agua va aparte: una luz grande y sin sombra, porque el brillo de un punto en el rizo sale como grano
lamp("POINT", "reflejo", 1.6e5, (0.66, 0.88, 1.0), LAMP + Vector((0, -8.0, 0)), shadow_soft_size=12.0, use_shadow=False, volume_factor=0.0,
     diffuse_factor=0.0, specular_factor=1.0)
# el pie de cada L se recorta sobre lo que tiene detrás: focos escondidos que lavan de luz la base del faro y la celosía
for n, w, o, a in (("foco faro", 2.8e4, FARO, 1.0), ("foco baliza", 1.6e4, BALIZA, 0.5)):
    lamp("AREA", n, w, (0.70, 0.90, 1.0), Vector((o.x, o.y - 15, 12)), aim=(0, 1, 0.75), size=12 * a, volume_factor=0.0, specular_factor=0.0, use_shadow=False)
    solo = bpy.data.collections.new(n)      # solo alumbra lo que hay detrás del pie, nunca la roca
    for m in [m for m in scene.objects if m.type == "MESH" and m.data.materials and m.data.materials[0].name in ("torre", "piedra", "acero")]:
        solo.objects.link(m)
    bpy.data.objects[n].light_linking.receiver_collection = solo
lamp("AREA", "logo", 3.0e4, (0.10, 0.55, 1.0), BALIZA + Vector((0, -12, 94)), aim=(0, -1, -0.35), size=26)


def haz_malla(ang, power, gain, r0):
    """El núcleo del haz: cono que suma luz, más denso por el centro y cortado por jirones de bruma."""
    L, seg, rings, tan = (HIT - LAMP).length + 12, 160, 90, math.tan(math.radians(ang))
    q = Vector((0, 0, 1)).rotation_difference(AX)
    hs = [2.2 + (L - 2.2) * (j / rings) ** 1.5 for j in range(rings + 1)]
    v = [tuple(LAMP + q @ Vector(((r0 + h * tan) * math.cos(i / seg * math.tau), (r0 + h * tan) * math.sin(i / seg * math.tau), h))) for h in hs for i in range(seg)]
    f = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(rings) for i in range(seg)]
    g = G("haz", blended=True)
    g.m.use_backface_culling = True
    P = g.pos()
    d = g.vec("DISTANCE", P, tuple(LAMP), "Value")
    inc = g.math("MAXIMUM", g.vec("DOT_PRODUCT", g.geo("Normal"), g.geo("Incoming"), "Value"), 0.0)
    n = g.mul(g.ramp(g.noise(P, 0.055, 6, 0.62, (1, 1, 1.8)), 0.28, 0.72, 0.35, 1.35), g.ramp(g.noise(P, 0.016, 3), 0.3, 0.7, 0.55, 1.25))
    fall = g.math("DIVIDE", 1.0, g.add(1.0, g.mul(d, 1 / 38)))
    s = g.mul(g.mul(g.math("POWER", inc, power), n), g.mul(fall, HAZ * gain))
    z = g.xyz(P)[2]
    s = g.mul(s, g.ramp(z, -1, 10))
    c = g.mix(g.ramp(d, 0, 130), rgb("#e4f5ff"), rgb("#6cc6ee"))
    o = mesh("haz", v, f, g.add_light(c, s), 180)
    o.visible_shadow = False


HAZ = float(os.environ.get("HAZ", "2.3"))
haz_malla(2.3, 2.4, 0.75, 1.1)
haz_malla(4.6, 3.0, 0.55, 1.5)

# --- cielo
w = bpy.data.worlds.new("cielo")
scene.world = w
w.use_nodes = True
g = G(tree=w.node_tree)
bg = g.N["Background"]
SKY = os.environ.get("CIELO", "evening_road_01_puresky")
rot = math.radians(float(os.environ.get("CIELO_ROT", "31")))
mp = g.node("Mapping", 0, Vector=g.node("TexCoord", "Generated"), Rotation=(0, 0, rot))
env = g.N.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(f"{DAT}/{SKY}/{SKY}_8k.exr")
g.put(env.inputs[0], mp)
dx, dy, dz = g.xyz(g.node("TexCoord", "Generated"))
az, el = g.math("DIVIDE", g.sub(dx, 0.06), 0.42), g.math("DIVIDE", dz, 0.085)
warm = g.mul(g.math("EXPONENT", g.mul(g.mul(az, az), -1.0)), g.math("EXPONENT", g.mul(g.mul(el, el), -1.0)))
con = g.node("Gamma", 0, i0=env.outputs[0], i1=1.35)
g.put(bg.inputs[0], g.mix(1.0, con, g.mix(warm, (0.15, 0.32, 0.50, 1), (1.7, 0.80, 0.40, 1)), "MULTIPLY"))
sky = g.N["Background"].inputs[0].links[0].from_socket
dark = g.ramp(dz, 0.08, 0.50, 1.0, 0.42)
el2 = g.math("DIVIDE", dz, 0.045)
az2 = g.math("DIVIDE", g.sub(dx, 0.10), 0.30)
glow = g.mul(g.math("EXPONENT", g.mul(g.mul(el2, el2), -1.0)), g.math("EXPONENT", g.mul(g.mul(az2, az2), -1.0)))
g.put(bg.inputs[0], g.vec("ADD", g.vec("MULTIPLY", sky, g.join(dark, dark, dark)), g.vec("MULTIPLY", g.join(glow, glow, glow), (2.8, 1.10, 0.28))))
bg.inputs[1].default_value = float(os.environ.get("CIELO_EV", "0.25"))

# --- bruma: volumen con el haz dentro
if "volumen" not in SIN:
    g = G("bruma")
    P = g.pos()
    z = g.xyz(P)[2]
    n = g.noise(P, 0.012, 5, 0.6, (1, 1, 2.6))
    low = g.math("EXPONENT", g.mul(z, -1 / 11.0))
    dens = g.add(0.00013, g.mul(low, g.ramp(n, 0.35, 0.75, 0.0004, 0.0075)))
    vol = g.node("VolumePrincipled", 0, Color=rgb("#b7d6e6"), Density=dens, Anisotropy=0.45)
    g.L.new(vol, g.out.inputs["Volume"])
    a, b = Vector((-520, -300, -3)), Vector((520, 420, 175))
    c = [(x, y, zz) for zz in (a.z, b.z) for x, y in ((a.x, a.y), (b.x, a.y), (b.x, b.y), (a.x, b.y))]
    mesh("bruma", c, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], g.m)

# --- cámara y render
cam = bpy.data.cameras.new("cam")
cam.sensor_width, cam.lens, cam.shift_y = 36, F * 36 / 1920, (HOR - 540) / 1920
cam.clip_start, cam.clip_end = 1, 60000
co = bpy.data.objects.new("cam", cam)
co.location, co.rotation_euler = CAM, (math.pi / 2, 0, 0)
scene.collection.objects.link(co)
scene.camera = co
R = scene.render
R.resolution_x, R.resolution_y, R.resolution_percentage, R.fps = 1920, 1080, A.scale, 24
if A.crop:
    x0, y0, x1, y1 = map(float, A.crop.split(","))
    R.use_border = R.use_crop_to_border = True
    R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = x0 / 1920, x1 / 1920, 1 - y1 / 1080, 1 - y0 / 1080
R.image_settings.file_format, R.image_settings.color_mode, R.image_settings.compression = "PNG", "RGB", 15
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
if A.engine == "cycles":
    R.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = A.samples, True
    scene.cycles.volume_step_rate = 3
else:
    R.engine = "BLENDER_EEVEE"
    e = scene.eevee
    e.taa_render_samples = A.samples
    e.use_raytracing = True
    e.clamp_surface_direct, e.clamp_surface_indirect = 3.0, 3.0
    e.ray_tracing_options.resolution_scale = "2"
    if "trazado" in SIN:
        e.use_raytracing = False
    if "destellos" in SIN:
        for o in bpy.data.objects:
            if o.type == "LIGHT":
                o.data.specular_factor = 0.0
    e.use_volumetric_shadows = True
    e.volumetric_start, e.volumetric_end = 20, 1200
    e.volumetric_tile_size, e.volumetric_samples, e.volumetric_shadow_samples = "4", 128, 32
    e.shadow_pool_size = "1024"
    scene.world.use_sun_shadow = False

for n in ("logo_azul", "logo_blanco"):
    a = scene.view_layers[0].aovs.add()
    a.name, a.type = n, "VALUE"
if "brillo" not in SIN:
    t = bpy.data.node_groups.new("comp", "CompositorNodeTree")
    t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = t
    rl, gl, out = t.nodes.new("CompositorNodeRLayers"), t.nodes.new("CompositorNodeGlare"), t.nodes.new("NodeGroupOutput")
    for k, v in (("Type", "Bloom"), ("Threshold", 1.2), ("Strength", 0.35), ("Size", 0.55), ("Quality", "High")):
        try:
            gl.inputs[k].default_value = v
        except Exception as ex:
            print("AVISO glare", k, ex, [s.name for s in gl.inputs])
    t.links.new(rl.outputs[0], gl.inputs[0])
    last = gl.outputs[0]
    for n, c in (("logo_azul", LOGO_AZUL), ("logo_blanco", LOGO_BLANCO)):
        # con vectores y no con colores: el rojo que pide AgX es negativo y un color lo recorta a cero
        k, b, c2 = (t.nodes.new("ShaderNodeVectorMath") for _ in range(3))
        inv = t.nodes.new("ShaderNodeMath")
        inv.operation, inv.inputs[0].default_value = "SUBTRACT", 1.0
        t.links.new(rl.outputs[n], inv.inputs[1])
        k.operation = b.operation = "SCALE"
        t.links.new(last, k.inputs[0])
        t.links.new(inv.outputs[0], k.inputs["Scale"])
        b.inputs[0].default_value = c[:3]
        t.links.new(rl.outputs[n], b.inputs["Scale"])
        t.links.new(k.outputs[0], c2.inputs[0])
        t.links.new(b.outputs[0], c2.inputs[1])
        last = c2.outputs[0]
    t.links.new(last, out.inputs[0])
print("PLIEGUE", np.percentile(at["pliegue"], [50, 80, 90, 95, 99]).round(2), "ALTURA", np.percentile(at["cresta"], [1, 50, 99]).round(2))
print(f"MONTAJE {time.perf_counter() - T0:.2f}", flush=True)
R.filepath = f"{OUT}/{A.name}.png"
t1 = time.perf_counter()
bpy.ops.render.render(write_still=True)
print(f"FOTOGRAMA 0 {time.perf_counter() - t1:.3f}", flush=True)
