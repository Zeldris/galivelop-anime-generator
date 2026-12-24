"""PROTOTIPO (GVAG-4), para tirar: `entrada` de P-m0jhh7, fotograma 60, en dos aspectos con el mismo encuadre.

blender --background --factory-startup --python entrada.py -- --look grabado --out DIR"""
import argparse
import math
import random
import sys
import time

T0 = time.perf_counter()
import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise

ap = argparse.ArgumentParser()
ap.add_argument("--look", choices=["grabado", "realista"], required=True)
ap.add_argument("--samples", type=int, default=0)
ap.add_argument("--scale", type=int, default=100)
ap.add_argument("--out", required=True)
ap.add_argument("--name", default="0060")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
INK = A.look == "grabado"
random.seed(7)
rng = np.random.default_rng(7)
noise.seed_set(7)

# --- encuadre: 84 px por unidad a la distancia del faro; horizonte en y=880, bajo la zona del texto
PX, HOR, CAMZ, DIST, F = 84.0, 880, 1.8, 31.8, 2667.0
LAMP = Vector((0, 0, CAMZ + (HOR - 270) / PX))
CAM = Vector((-(321 - 960) / PX, -DIST, CAMZ))
HIT = Vector((3.7, -4.7, 0))          # donde el haz toca el agua
HALF = math.radians(6.5)
TIME = 60 / 30


def Z(y):
    """Altura en la Escena de una fila de la lámina 2D."""
    return CAMZ + (HOR - y) / PX


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(h, k=1.0):
    return tuple(lin(int(h[i:i + 2], 16) / 255) * k for i in (1, 3, 5)) + (1.0,)


NIGHT, PAPER, INKC, SKYB, DEEP = "#0d171e", "#fbfcfd", "#13212b", "#1aa6df", "#0072a8"
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


class G:
    """Atajos para montar nodos."""

    def __init__(self, name, blended=False):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.N, self.L = self.m.node_tree.nodes, self.m.node_tree.links
        self.N.clear()
        self.out = self.N.new("ShaderNodeOutputMaterial")
        if blended:
            self.m.surface_render_method = "BLENDED"

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.L.new(v, sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.N.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for i, x in enumerate((a, b, c)):
            self.put(n.inputs[i], x)
        return n.outputs[0]

    def vec(self, op, a, b=None, out="Vector"):
        n = self.N.new("ShaderNodeVectorMath")
        n.operation = op
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return n.outputs[out]

    def mix(self, f, a, b, mode="MIX"):
        n = self.N.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", mode
        self.put(n.inputs[0], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def noise(self, v, scale, detail=3.0, rough=0.5, stretch=None):
        if stretch:
            v = self.vec("MULTIPLY", v, stretch)
        n = self.N.new("ShaderNodeTexNoise")
        self.put(n.inputs["Vector"], v)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        return n.outputs[0]

    def pos(self):
        return self.N.new("ShaderNodeNewGeometry").outputs["Position"]

    def xyz(self, v):
        n = self.N.new("ShaderNodeSeparateXYZ")
        self.put(n.inputs[0], v)
        return n.outputs

    def join(self, x, y, z):
        n = self.N.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def attr(self, name):
        n = self.N.new("ShaderNodeAttribute")
        n.attribute_name = name
        return n.outputs["Fac"]

    def light(self, normal=None):
        """Luz que recibe un blanco mate: (color, cantidad)."""
        d, s, b = (self.N.new("ShaderNode" + x) for x in ("BsdfDiffuse", "ShaderToRGB", "RGBToBW"))
        d.inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
        self.put(d.inputs["Normal"], normal)
        self.L.new(d.outputs[0], s.inputs[0])
        self.L.new(s.outputs[0], b.inputs[0])
        return s.outputs[0], b.outputs[0]

    def emit(self, color, strength=1.0):
        e = self.N.new("ShaderNodeEmission")
        self.put(e.inputs[0], color)
        self.put(e.inputs[1], strength)
        self.L.new(e.outputs[0], self.out.inputs[0])
        return self.m

    def add_light(self, color, strength):
        """Emision que se suma a lo que hay detras."""
        e, t, a = (self.N.new("ShaderNode" + x) for x in ("Emission", "BsdfTransparent", "AddShader"))
        self.put(e.inputs[0], color)
        self.put(e.inputs[1], strength)
        self.L.new(e.outputs[0], a.inputs[0])
        self.L.new(t.outputs[0], a.inputs[1])
        self.L.new(a.outputs[0], self.out.inputs[0])
        return self.m

    def pbr(self, color, rough, metal=0.0, height=None, bump=0.3, dist=0.05, **more):
        p = self.N.new("ShaderNodeBsdfPrincipled")
        self.put(p.inputs["Base Color"], color)
        self.put(p.inputs["Roughness"], rough)
        p.inputs["Metallic"].default_value = metal
        for k, v in more.items():
            self.put(p.inputs[k.replace("_", " ")], v)
        if height is not None:
            b = self.N.new("ShaderNodeBump")
            b.inputs["Strength"].default_value = bump
            b.inputs["Distance"].default_value = dist
            self.put(b.inputs["Height"], height)
            self.L.new(b.outputs[0], p.inputs["Normal"])
        self.L.new(p.outputs[0], self.out.inputs[0])
        return self.m

    def tri(self, s):
        return self.math("ABSOLUTE", self.math("MULTIPLY_ADD", self.math("FRACT", s), 2.0, -1.0))

    def engrave(self, s, gain=1.0, off=0.0, grain=0.25, albedo=PAPER, mortar=None, sharp=5.0, floor=0.0):
        """Linea clara sobre noche: engorda con la luz. `s` = coordenada que cruza las lineas."""
        P = self.pos()
        col, lum = self.light()
        n = self.noise(P, 7.0, 4, 0.65)
        lum = self.math("MULTIPLY_ADD", lum, gain, off)
        lum = self.math("ADD", lum, self.math("MULTIPLY", self.math("SUBTRACT", n, 0.5), grain))
        lum = self.math("MAXIMUM", lum, floor)
        line = self.math("MULTIPLY_ADD", self.math("SUBTRACT", lum, self.tri(s)), sharp, 0.5, clamp=True)
        if mortar is not None:
            line = self.math("MULTIPLY", line, mortar)
        lc = self.math("MINIMUM", self.math("MAXIMUM", lum, 0.0), 1.0)
        paper = self.mix(lc, rgb(albedo, 0.35), rgb(albedo))
        ink = self.mix(lc, rgb(NIGHT, 0.9), rgb("#4b5c66"))
        tint = self.vec("DIVIDE", col, self.join(*[self.math("MAXIMUM", self.math("DIVIDE", lum, gain), 0.05)] * 3))
        tint = self.vec("MINIMUM", tint, (1.0, 1.0, 1.0))
        return self.emit(self.mix(1.0, self.mix(line, ink, paper), tint, "MULTIPLY"))


def around(g, n):
    """Angulo alrededor de la torre, en numero de lineas."""
    x, y, _ = g.xyz(g.pos())
    return g.math("MULTIPLY", g.math("ARCTAN2", x, g.math("MULTIPLY", y, -1.0)), n / math.tau)


def bricks(g, per_turn, row):
    """1 en la piedra, 0 en la junta; y un valor por piedra."""
    x, y, z = g.xyz(g.pos())
    u = g.math("MULTIPLY", g.math("ARCTAN2", x, g.math("MULTIPLY", y, -1.0)), per_turn / math.tau)
    n = g.noise(g.pos(), 3.0, 2)
    v = g.math("ADD", g.math("DIVIDE", z, row), g.math("MULTIPLY", n, 0.12))
    r = g.math("FLOOR", v)
    u = g.math("ADD", u, g.math("MULTIPLY", g.math("MODULO", r, 2.0), 0.5))
    fu, fv = g.math("FRACT", u), g.math("FRACT", v)
    d = g.math("MINIMUM", g.math("MULTIPLY", g.math("MINIMUM", fu, g.math("SUBTRACT", 1.0, fu)), 1.6),
               g.math("MINIMUM", fv, g.math("SUBTRACT", 1.0, fv)))
    w = g.N.new("ShaderNodeTexWhiteNoise")
    g.put(w.inputs["Vector"], g.join(g.math("FLOOR", u), r, 3.0))
    return g.math("MULTIPLY_ADD", d, 14.0, -0.7 if INK else 0.0, clamp=True), w.outputs["Value"]


def materials():
    M = {}
    if INK:
        g = G("torre")
        wob = g.math("MULTIPLY", g.noise(g.pos(), 1.0, 3, 0.6, (6, 6, 1.2)), 1.3)
        M["torre"] = g.engrave(g.math("ADD", around(g, 118), wob), 1.25, -0.02, 0.5)
        g = G("piedra")
        joint, val = bricks(g, 26, 0.27)
        z = g.xyz(g.pos())[2]
        s = g.math("ADD", g.math("MULTIPLY", z, 24.0), g.math("MULTIPLY", g.noise(g.pos(), 4.0), 2.5))
        M["piedra"] = g.engrave(s, 0.80, g.math("MULTIPLY_ADD", val, 0.55, -0.22), 0.6, "#c9d3d9", joint)
        g = G("hierro")
        M["hierro"] = g.engrave(around(g, 70), 0.75, -0.03, 0.3, "#c9d3d9")
        g = G("cupula")
        M["cupula"] = g.engrave(around(g, 64), 0.6, 0.0, 0.3, "#c9d3d9")
        g = G("roca")
        geo = g.N.new("ShaderNodeNewGeometry")
        t = g.vec("NORMALIZE", g.vec("CROSS_PRODUCT", geo.outputs["True Normal"], (0.25, 0.35, 1.0)))
        s = g.math("MULTIPLY", g.vec("DOT_PRODUCT", geo.outputs["Position"], t, "Value"), 20.0)
        s = g.math("ADD", s, g.math("MULTIPLY", g.noise(geo.outputs["Position"], 2.2, 3), 2.2))
        M["roca"] = g.engrave(s, 1.25, -0.27, 1.0, "#eef3f6")
        g = G("mar")
        P = g.pos()
        foam = g.attr("espuma")
        # trazos largos y finos, en el mundo y no en la pantalla: no nadan con la camara
        a = g.noise(P, 1.0, 3, 0.55, (0.30, 2.6, 1))
        b = g.noise(P, 1.0, 2, 0.5, (0.11, 0.30, 1))
        col, _ = g.light()
        cr, _, cb = g.xyz(col)      # solo la luz del haz: la luna es blanca y el haz no
        lum = g.math("MULTIPLY", g.math("SUBTRACT", cb, cr), 2.6, clamp=True)
        near = g.attr("cerca")
        crest = g.attr("cresta")
        k = g.math("ADD", g.math("MULTIPLY", lum, 0.55), g.math("MULTIPLY_ADD", crest, 0.05, -0.015))
        k = g.math("ADD", k, g.math("MULTIPLY", g.math("SUBTRACT", b, 0.5), 0.42))
        k = g.math("MULTIPLY", k, near)
        ridge = g.math("ABSOLUTE", g.math("MULTIPLY_ADD", a, 2.0, -1.0))
        line = g.math("MULTIPLY_ADD", g.math("SUBTRACT", g.math("MULTIPLY", k, 0.5), ridge), 22.0, 0.35, clamp=True)
        blue = g.mix(g.math("MULTIPLY", lum, 0.9, clamp=True), rgb("#2f86ad"), rgb("#e6f6fd"))
        c = g.mix(line, g.mix(g.math("MULTIPLY", lum, 0.7, clamp=True), rgb("#0b151b"), rgb(DEEP)), blue)
        fn = g.noise(P, 1.0, 5, 0.72, (1.7, 4.2, 1))
        full = g.math("MULTIPLY_ADD", g.math("SUBTRACT", g.math("MULTIPLY", foam, 0.63), fn), 14.0, 0.0, clamp=True)
        ring = g.tri(g.math("ADD", g.math("MULTIPLY", foam, 4.2), g.math("MULTIPLY", fn, 3.4)))
        ring = g.math("MULTIPLY_ADD", g.math("SUBTRACT", g.math("MULTIPLY", foam, 0.62), ring), 9.0, 0.0, clamp=True)
        fm = g.math("MAXIMUM", full, ring)
        M["mar"] = g.emit(g.mix(fm, c, rgb(PAPER)))
        M["hueco"] = G("hueco").emit(rgb("#081015"))
        M["marco"] = G("marco").emit(rgb("#a9b8c0"))
        M["lente"] = G("lente").emit(rgb(PAPER))
        M["cristal"] = G("cristal", True).add_light(rgb("#bfe6f7"), 0.34)
    else:
        g = G("torre")
        P = g.pos()
        streak = g.noise(P, 1.0, 5, 0.65, (5, 5, 0.35))
        blot = g.noise(P, 1.6, 5, 0.6)
        k = g.math("MULTIPLY", g.math("SUBTRACT", g.math("MULTIPLY", streak, blot), 0.22), 3.2, clamp=True)
        M["torre"] = g.pbr(g.mix(k, rgb("#e9ebe8"), rgb("#8d9390")), 0.82, height=g.noise(P, 9.0, 6, 0.6), bump=0.35, dist=0.04)
        g = G("piedra")
        joint, val = bricks(g, 26, 0.27)
        P = g.pos()
        c = g.mix(val, rgb("#6d7270"), rgb("#9a9c96"))
        c = g.mix(g.math("MULTIPLY", g.noise(P, 6.0, 6, 0.7), 0.7), c, rgb("#4a504f"))
        h = g.math("ADD", g.math("MULTIPLY", joint, 0.7), g.math("MULTIPLY", g.noise(P, 10.0, 6, 0.65), 0.6))
        M["piedra"] = g.pbr(g.mix(joint, rgb("#33393b"), c), 0.9, height=h, bump=0.8, dist=0.05)
        M["hierro"] = G("hierro").pbr(rgb("#33434d"), 0.5, 0.3)
        g = G("cupula")
        M["cupula"] = g.pbr(rgb("#3d5866"), 0.45, 0.4, height=g.noise(g.pos(), 8.0, 4), bump=0.1)
        g = G("roca")
        P = g.pos()
        z = g.xyz(P)[2]
        n = g.noise(P, 1.8, 8, 0.65)
        c = g.mix(g.math("MULTIPLY_ADD", n, 2.4, -0.7, clamp=True), rgb("#4b524f"), rgb("#a5a79f"))
        wet = g.math("SUBTRACT", 1.0, g.math("MULTIPLY", g.math("SUBTRACT", z, g.math("MULTIPLY", n, 0.7)), 2.2, clamp=True), clamp=True)
        c = g.mix(wet, c, rgb("#1f2829"))
        M["roca"] = g.pbr(c, g.math("MULTIPLY_ADD", wet, -0.38, 0.9), height=g.noise(P, 4.5, 10, 0.68), bump=0.9, dist=0.10)
        g = G("mar")
        P = g.pos()
        foam = g.attr("espuma")
        near = g.attr("cerca")
        fn = g.math("ADD", g.math("MULTIPLY", g.noise(P, 1.0, 7, 0.72, (1.6, 2.6, 1)), 0.75), g.math("MULTIPLY", g.noise(P, 9.0, 4, 0.7), 0.25))
        fm = g.math("MULTIPLY", g.math("SUBTRACT", g.math("MULTIPLY", foam, 0.80), fn), 7.0, clamp=True)
        h = g.math("MULTIPLY", g.math("ADD", g.noise(P, 1.0, 6, 0.6, (1.7, 3.0, 1)), g.math("MULTIPLY", fm, 0.5)), near)
        M["mar"] = g.pbr(g.mix(fm, rgb("#062433"), rgb("#dfe8ea")), g.math("MULTIPLY_ADD", fm, 0.7, 0.16), height=h, bump=0.75, dist=0.20, IOR=1.33,
                          Emission_Color=rgb("#0a1a23"), Emission_Strength=g.math("POWER", g.math("SUBTRACT", 1.0, near, clamp=True), 2.0))
        M["hueco"] = G("hueco").pbr(rgb("#0a0f12"), 0.25)
        M["marco"] = G("marco").pbr(rgb("#a7aba8"), 0.8)
        M["lente"] = G("lente").emit(rgb("#eef8ff"), 14.0)
        M["cristal"] = G("cristal", True).add_light(rgb("#bfe6f7"), 0.10)
    return M


M = materials()


def mesh(name, verts, faces, m, smooth=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(m)
    if smooth is not None:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(smooth))
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    return o


def lathe(name, prof, m, seg=128, smooth=30):
    """Perfil [(radio, altura)] girado alrededor de la torre."""
    v = [(r * math.sin(i / seg * math.tau), -r * math.cos(i / seg * math.tau), z) for r, z in prof for i in range(seg)]
    f = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i)
         for j in range(len(prof) - 1) for i in range(seg)]
    return mesh(name, v, f, m, smooth)


def arch(y0, y1, hw, r, depth, ang, m, name):
    """Hueco con arco: prisma pegado a la torre, mirando al angulo `ang`."""
    z0, z1 = Z(y0), Z(y1)
    pts = [(-hw, z0), (hw, z0)] + [(hw * math.cos(a), z1 - hw + hw * math.sin(a)) for a in np.linspace(0, math.pi, 13)]
    c, s, n = math.cos(ang), math.sin(ang), len(pts)
    v = [(x * c + d * s, x * s - d * c, z) for d in (r - 0.3, r + depth) for x, z in pts]
    f = [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, v, f, m)


u = 1 / PX
solid = []
solid += [lathe("fuste", [(98 * u, Z(797)), (93 * u, Z(790)), (66 * u, Z(412)), (68 * u, Z(404)), (75 * u, Z(396)), (90 * u, Z(387))], M["torre"])]
solid += [lathe("zocalo", [(110 * u, Z(985)), (104 * u, Z(930)), (98 * u, Z(810)), (103 * u, Z(809)), (103 * u, Z(798)), (90 * u, Z(796))], M["piedra"])]
solid += [lathe("balcon", [(88 * u, Z(388)), (95 * u, Z(386)), (95 * u, Z(377)), (50 * u, Z(377))], M["hierro"])]
solid += [lathe("antepecho", [(50 * u, Z(377)), (50 * u, Z(326)), (61 * u, Z(324)), (61 * u, Z(314)), (48 * u, Z(312))], M["torre"])]
solid += [lathe("cupula", [(50 * u, Z(238)), (63 * u, Z(238)), (63 * u, Z(232))] +
                [(57 * u * math.cos(a), Z(232) + 40 * u * math.sin(a)) for a in np.linspace(0, 1.42, 14)] +
                [(7 * u, Z(188)), (5 * u, Z(184))] + [(14 * u * math.cos(a), Z(178) + 13 * u * math.sin(a)) for a in np.linspace(-1.2, 1.35, 12)] +
                [(3 * u, Z(163)), (0.5 * u, Z(150))], M["cupula"], 96)]
for y in (337, 356):
    solid += [lathe("baranda", [(92 * u + 0.022 * math.cos(a), Z(y) + 0.022 * math.sin(a)) for a in np.linspace(0, math.tau, 9)], M["hierro"])]


def bar(r, ang, y0, y1, w):
    c, s = math.cos(ang), math.sin(ang)
    v = [((r + b) * s + a * c, -(r + b) * c + a * s, z) for z in (Z(y0), Z(y1)) for a, b in ((-w, -w), (w, -w), (w, w), (-w, w))]
    return mesh("barra", v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], M["hierro"])


solid += [bar(92 * u, i / 22 * math.tau, 378, 337, 0.018) for i in range(22)]
solid += [bar(52 * u, (i + 0.35) / 10 * math.tau, 314, 238, 0.022) for i in range(10)]
solid += [lathe("aro", [(53 * u + 0.018 * math.cos(a), Z(276) + 0.018 * math.sin(a)) for a in np.linspace(0, math.tau, 7)], M["hierro"])]
FACE = math.radians(2)
for y0, y1 in ((488, 432), (632, 575)):
    r = (66 + 27 * ((y0 + y1) / 2 - 412) / 378) * u
    solid += [arch(y0 + 6, y1 - 5, 0.185, r, 0.03, FACE, M["marco"], "marco"), arch(y0, y1, 0.125, r, 0.05, FACE, M["hueco"], "ventana")]
solid += [arch(945, 829, 0.33, 101 * u, 0.05, FACE, M["marco"], "marco"), arch(945, 838, 0.24, 101 * u, 0.08, FACE, M["hueco"], "puerta")]
glass = lathe("cristal", [(50 * u, Z(314)), (50 * u, Z(238))], M["cristal"], 40)
lens = lathe("lente", [(0.02, Z(306))] + [((0.21 + 0.10 * math.sin((i + 0.5) / 16 * math.pi) + 0.018 * (i % 2)), Z(302 - i * 3.6)) for i in range(17)] + [(0.02, Z(241))]
             if not INK else [(0.27 * math.cos(a), LAMP.z + 0.27 * math.sin(a)) for a in np.linspace(-1.57, 1.57, 20)], M["lente"], 64)
for o in (glass, lens):
    o.visible_shadow = False

# --- rocas: cascos de puntos al azar, para que salgan caras planas
#        x     y     z    sx   sy   sz
ROCKS = [(0.0, 0.2, 0.0, 2.3, 2.0, 1.32), (-3.0, 0.5, 0.35, 1.75, 1.5, 1.65), (2.75, 0.9, 0.3, 1.75, 1.5, 1.55),
         (-1.75, -1.55, 0.2, 1.45, 1.15, 1.05), (0.75, -1.9, 0.1, 1.25, 1.0, 0.85), (2.5, -1.35, 0.05, 1.35, 1.0, 0.85),
         (-3.6, -1.5, 0.0, 1.15, 0.9, 0.8), (-0.5, -2.75, -0.05, 0.75, 0.6, 0.5), (4.25, 0.0, 0.0, 0.95, 0.8, 0.6),
         (2.0, -3.0, -0.08, 0.7, 0.55, 0.42), (3.75, -2.0, -0.1, 0.6, 0.5, 0.42), (-2.6, -3.0, -0.1, 0.6, 0.5, 0.4),
         (2.95, -4.25, -0.05, 0.85, 0.65, 0.55), (4.35, -4.0, -0.1, 0.55, 0.45, 0.38)]


def boulder(i, spec):
    x, y, z, sx, sy, sz = spec
    p = rng.normal(size=((90 if i < 7 else 45) if INK else (40 if i < 7 else 24), 3))
    p /= np.linalg.norm(p, axis=1)[:, None]
    p *= rng.uniform(0.84, 1.06, (len(p), 1))
    bm = bmesh.new()
    for q in p:
        bm.verts.new((q[0] * sx, q[1] * sy, q[2] * sz))
    h = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[g for g in h["geom_interior"] if isinstance(g, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(14), verts=bm.verts, edges=bm.edges)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.025 if INK else 0.04, segments=2, affect="EDGES", profile=0.6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("roca")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("roca", me)
    scene.collection.objects.link(o)
    o.location = (x, y, z)
    if not INK:
        r = o.modifiers.new("malla", "REMESH")
        r.mode, r.voxel_size = "VOXEL", 0.05
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        o.modifiers.clear()
        o.data = me
        off = Vector(rng.uniform(0, 50, 3))
        normals = [v.normal.copy() for v in me.vertices]   # antes de mover nada: si no, se recalculan en cada vuelta
        for v, nv in zip(me.vertices, normals):
            q = v.co + off
            strata = noise.noise(Vector((q.x * 0.8, q.y * 0.8, q.z * 3.5)))
            v.co += nv * (0.10 * noise.noise(q * 1.5) + 0.09 * strata - 0.10 * abs(noise.noise(q * 2.3)) + 0.05 * noise.noise(q * 5) + 0.02 * noise.noise(q * 11))
        me.shade_smooth()
    me.materials.clear()
    me.materials.append(M["roca"])
    return o


solid += [boulder(i, s) for i, s in enumerate(ROCKS)]


def outline(objs, thick):
    """Contorno claro, como en la lamina: copia hinchada y vista por dentro, sin sombra."""
    m = G("contorno").emit(rgb("#c4d0d7"))
    m.use_backface_culling = True
    for src in objs:
        c = src.copy()
        c.data = src.data.copy()
        c.data.materials.clear()
        c.data.materials.append(m)
        bm = bmesh.new()
        bm.from_mesh(c.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.normal_update()
        for v in bm.verts:
            v.co += v.normal * thick
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(c.data)
        bm.free()
        c.visible_shadow = False
        scene.collection.objects.link(c)


if INK:
    outline([o for o in solid if o.name.split(".")[0] in ("fuste", "zocalo", "balcon", "antepecho", "cupula", "roca")], 0.022)


# --- mar: malla repartida segun la pantalla, con olas en movimiento (funcion del tiempo)
def sea(t):
    rows, cols = 520, 760
    sy = np.concatenate([np.linspace(235, 1.0, rows - 12), np.geomspace(0.9, 0.05, 12)])
    d = F * CAMZ / sy
    sx = np.linspace(-1100, 1100, cols)
    X = CAM.x + sx[None, :] * d[:, None] / F
    Y = np.repeat((CAM.y + d)[:, None], cols, 1)
    cell = np.abs(np.gradient(d))[:, None]
    H = np.zeros_like(X)
    r = np.random.default_rng(3)
    for lam in np.geomspace(0.45, 11, 46):
        a = r.normal(-1.25, 0.55)
        k = math.tau / lam
        att = np.clip(lam / (4 * cell) - 0.5, 0, 1)
        H += att * 0.0052 * lam ** 0.8 * np.sin(k * (X * math.cos(a) + Y * math.sin(a)) - math.sqrt(9.8 * k) * t * 0.7 + r.uniform(0, 6.28))
    near = np.full_like(X, 9.0)
    for x, y, z, ax, ay, az in ROCKS:
        w = math.sqrt(max(0.05, 1 - (z / az) ** 2))
        e = np.sqrt(((X - x) / (ax * w)) ** 2 + ((Y - y) / (ay * w)) ** 2)
        near = np.minimum(near, (e - 1) * min(ax, ay) * w)
    foam = np.clip(1 - near / 1.05, 0, 1) ** 1.3
    crest = np.clip(H / 0.12, -1, 1)
    H = H * (1 + 0.6 * foam) + 0.10 * foam ** 2
    v = np.stack([X, Y, H], -1).reshape(-1, 3)
    i = np.arange(rows * cols).reshape(rows, cols)
    f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    o = mesh("mar", v.tolist(), f.tolist(), M["mar"], 180)
    for name, val in (("espuma", foam), ("cresta", crest), ("cerca", np.clip(1.4 - np.repeat(d[:, None], cols, 1) / 90, 0.0, 1))):
        o.data.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", val.astype(np.float32).ravel())
    o.visible_shadow = False
    return o


sea(TIME)

# --- haz: cono que se suma; mas denso por el centro, como un volumen
AX = (HIT - LAMP).normalized()
LEN = (HIT - LAMP).length + 4


def beam():
    seg, rings = 180, 60
    q = Vector((0, 0, 1)).rotation_difference(AX)
    v = []
    for j in range(rings + 1):
        h = 0.30 + (LEN - 0.30) * j / rings
        r = 0.10 + h * math.tan(HALF)
        v += [tuple(LAMP + q @ Vector((r * math.cos(i / seg * math.tau), r * math.sin(i / seg * math.tau), h))) for i in range(seg)]
    f = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(rings) for i in range(seg)]
    g = G("haz", True)
    g.m.use_backface_culling = True
    P = g.pos()
    dist = g.vec("DISTANCE", P, tuple(LAMP), "Value")
    k = g.math("DIVIDE", dist, 12.0, clamp=True)
    lw = g.N.new("ShaderNodeNewGeometry")
    inc = g.vec("DOT_PRODUCT", lw.outputs["Normal"], lw.outputs["Incoming"], "Value")
    rp = g.N.new("ShaderNodeValToRGB")
    g.L.new(k, rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].color, e[1].color = rgb("#eaf7ff"), rgb(SKYB)
    e.new(0.3).color = rgb("#7fd0f3")
    fall = g.N.new("ShaderNodeValToRGB")
    g.L.new(k, fall.inputs[0])
    e = fall.color_ramp.elements
    top, mid, end = (0.85, 0.42, 0.16) if INK else (0.75, 0.17, 0.05)
    e[0].color, e[1].color = (top,) * 3 + (1,), (end,) * 3 + (1,)
    e.new(0.25).color = (mid,) * 3 + (1,)
    if INK:   # borde nitido y rayos finos que salen de la lampara
        soft = g.math("MULTIPLY", inc, 6.0, clamp=True)
        ang = g.attr("giro")
        ray = g.tri(g.math("MULTIPLY", ang, 90.0))
        ray = g.math("MULTIPLY_ADD", g.math("MULTIPLY_ADD", ray, 3.0, -0.8, clamp=True), 0.45, 0.55)
        s = g.math("MULTIPLY", g.math("MULTIPLY", soft, ray), fall.outputs[0])
    else:
        soft = g.math("POWER", g.math("MAXIMUM", inc, 0.0), 1.6)
        dust = g.math("MULTIPLY_ADD", g.noise(P, 0.9, 4, 0.6), 0.5, 0.75)
        s = g.math("MULTIPLY", g.math("MULTIPLY", soft, dust), fall.outputs[0])
    o = mesh("haz", v, f, g.add_light(rp.outputs[0], s), 180)
    o.data.attributes.new("giro", "FLOAT", "POINT").data.foreach_set("value", [abs(2 * i / seg - 1) for _ in range(rings + 1) for i in range(seg)])
    o.visible_shadow = False


beam()


def halo(radius, strength):
    c = LAMP + (CAM - LAMP).normalized() * 1.3
    q = (CAM - LAMP).to_track_quat("Z", "Y")
    o = mesh("halo", [tuple(c + q @ Vector((x * radius, y * radius, 0))) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], None)
    g = G("halo", True)
    r = g.math("DIVIDE", g.vec("DISTANCE", g.pos(), tuple(c), "Value"), radius)
    s = g.math("POWER", g.math("SUBTRACT", 1.0, r, clamp=True), 3.2)
    o.data.materials.clear()
    o.data.materials.append(g.add_light(rgb("#a8def7"), g.math("MULTIPLY", s, strength)))
    o.visible_shadow = False


halo(1.5 if INK else 2.2, 0.45 if INK else 0.26)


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


L0 = (HIT - LAMP).length
start = 1.9   # la luz nace fuera del balcon, con el cono abierto lo justo para llegar igual al agua
spot = 2 * math.atan(math.tan(HALF) * (L0 + 0.9) / (L0 - start))
if INK:
    lamp("SUN", "luna", 2.9, (1, 1, 1), aim=(0.75, 0.95, -0.55), angle=math.radians(1))
    lamp("SPOT", "foco", 5200, (0.62, 0.88, 1.0), LAMP + AX * start, AX, spot_size=spot, spot_blend=0.12, shadow_soft_size=0.05)
    lamp("POINT", "linterna", 60, (0.85, 0.95, 1.0), LAMP, shadow_soft_size=0.25)
else:
    lamp("SUN", "luna", 1.7, (0.66, 0.82, 1.0), aim=(0.75, 0.95, -0.55), angle=math.radians(2))
    lamp("SUN", "contra", 0.9, (0.45, 0.72, 1.0), aim=(-0.62, -0.7, -0.30), angle=math.radians(9), specular_factor=0.16)
    lamp("SPOT", "foco", 2600, (0.70, 0.90, 1.0), LAMP + AX * start, AX, spot_size=spot, spot_blend=0.35, shadow_soft_size=0.1)
    lamp("POINT", "linterna", 85, (0.80, 0.93, 1.0), LAMP, shadow_soft_size=0.25)

w = bpy.data.worlds.new("cielo")
scene.world = w
w.use_nodes = True
N, L = w.node_tree.nodes, w.node_tree.links
bg = N["Background"]
if INK:
    bg.inputs[0].default_value = rgb(NIGHT)
else:
    tc, sep, ramp = (N.new("ShaderNode" + x) for x in ("TexCoord", "SeparateXYZ", "ValToRGB"))
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, rgb("#132833")
    e[1].position, e[1].color = 0.35, rgb("#0b151c")
    e.new(0.07).color = rgb("#11212c")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    L.new(sep.outputs["Z"], ramp.inputs[0])
    L.new(ramp.outputs[0], bg.inputs[0])

cam = bpy.data.cameras.new("cam")
cam.sensor_width, cam.lens = 36, F * 36 / 1920
cam.shift_y = (HOR - 540) / 1920
cam.clip_end = 200000
co = bpy.data.objects.new("cam", cam)
co.location, co.rotation_euler = CAM, (math.pi / 2, 0, 0)
scene.collection.objects.link(co)
scene.camera = co

R = scene.render
R.resolution_x, R.resolution_y, R.resolution_percentage, R.fps = 1920, 1080, A.scale, 30
R.image_settings.file_format, R.image_settings.color_mode, R.image_settings.compression = "PNG", "RGB", 15
R.engine = "BLENDER_EEVEE"
scene.view_settings.view_transform = "Standard"
scene.eevee.taa_render_samples = A.samples or (32 if INK else 96)
scene.eevee.use_shadows = True
scene.eevee.use_raytracing = not INK
print(f"MONTAJE {time.perf_counter() - T0:.2f}", flush=True)
R.filepath = f"{A.out}/{A.name}.png"
t = time.perf_counter()
bpy.ops.render.render(write_still=True)
print(f"FOTOGRAMA 0 60 {time.perf_counter() - t:.3f}", flush=True)
