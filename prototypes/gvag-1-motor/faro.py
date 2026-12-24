"""PROTOTIPO (GVAG-1), para tirar: no es la Escena definitiva.

Faro de prueba. blender --background --factory-startup --python faro.py -- --look plano --engine eevee --frames 0,15 --out DIR"""
import argparse
import math
import random
import sys
import time

T0 = time.perf_counter()
import bpy
from mathutils import Vector, noise

ap = argparse.ArgumentParser()
ap.add_argument("--look", choices=["plano", "grabado", "realista"], default="plano")
ap.add_argument("--engine", choices=["eevee", "cycles"], default="eevee")
ap.add_argument("--frames", default="0")
ap.add_argument("--samples", type=int, default=0)
ap.add_argument("--out", required=True)
ap.add_argument("--suffix", default="")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
INK = A.look == "grabado"
TOON = A.look != "realista"


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(h, k=1.0):
    return tuple(min(1.0, lin(int(h[i:i + 2], 16) / 255) * k) for i in (1, 3, 5)) + (1.0,)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def math_node(N, L, op, a, b=None, c=None):
    n = N.new("ShaderNodeMath")
    n.operation = op
    for i, x in enumerate((a, b, c)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            L.new(x, n.inputs[i])
    return n.outputs[0]


# eje de las lineas, lineas por unidad y ondulacion de cada material; "win" = lineas en pantalla
HATCH = {"blanco": ((0, 0, 1), 11, 0.0), "azul": ((0, 0, 1), 11, 0.0), "azulhondo": ((0, 0, 1), 13, 0.0),
         "oscuro": ((0, 0, 1), 14, 0.0), "roca": ((0.35, 0.2, 1), 9, 1.6), "mar": ("win", 105, 1.1)}


def engrave(N, L, out, color, name, emit):
    """Tinta sobre papel: la linea engorda donde falta luz."""
    em = N.new("ShaderNodeEmission")
    L.new(em.outputs[0], out.inputs["Surface"])
    if emit or name not in HATCH:
        em.inputs["Color"].default_value = rgb(color)
        return
    axis, freq, wob = HATCH[name]
    dif = N.new("ShaderNodeBsdfDiffuse")
    dif.inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
    s2r = N.new("ShaderNodeShaderToRGB")
    bw = N.new("ShaderNodeRGBToBW")
    L.new(dif.outputs[0], s2r.inputs[0])
    L.new(s2r.outputs["Color"], bw.inputs[0])
    light = bw.outputs[0]
    geo = N.new("ShaderNodeNewGeometry")
    if axis == "win":
        tc = N.new("ShaderNodeTexCoord")
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(tc.outputs["Window"], sep.inputs[0])
        s = sep.outputs["Y"]
    else:
        dot = N.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = axis
        L.new(geo.outputs["Position"], dot.inputs[0])
        s = dot.outputs["Value"]
    s = math_node(N, L, "MULTIPLY", s, freq)
    if wob:
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 0.35 if axis == "win" else 0.9
        nz.inputs["Detail"].default_value = 2
        L.new(geo.outputs["Position"], nz.inputs["Vector"])
        s = math_node(N, L, "MULTIPLY_ADD", nz.outputs["Fac"], wob, s)
        if axis == "win":
            light = math_node(N, L, "MULTIPLY", light, math_node(N, L, "MULTIPLY_ADD", nz.outputs["Fac"], 1.3, 0.1))
    tri = math_node(N, L, "ABSOLUTE", math_node(N, L, "MULTIPLY_ADD", math_node(N, L, "FRACT", s), 2.0, -1.0))
    dark = math_node(N, L, "MINIMUM", math_node(N, L, "SUBTRACT", 0.92, light), 0.72)
    ink = math_node(N, L, "LESS_THAN", tri, dark)
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(ink, mix.inputs["Factor"])
    mix.inputs["A"].default_value = rgb(color)
    mix.inputs["B"].default_value = rgb("#13212b") if color != "#13212b" else rgb("#fbfcfd", 0.35)
    if name == "roca":
        mix.inputs["A"].default_value, mix.inputs["B"].default_value = rgb("#8fa3b0"), rgb("#13212b")
    L.new(mix.outputs["Result"], em.inputs["Color"])


def mat(name, color, rough=0.6, metal=0.0, emit=0.0, bump=0.0, bump_scale=1.0, tones=(0.45, 0.72, 1.0)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    if INK:
        engrave(N, L, out, color, name, emit)
    elif TOON:
        em = N.new("ShaderNodeEmission")
        if emit:
            em.inputs["Color"].default_value = rgb(color)
        else:
            dif = N.new("ShaderNodeBsdfDiffuse")
            dif.inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
            s2r = N.new("ShaderNodeShaderToRGB")
            ramp = N.new("ShaderNodeValToRGB")
            ramp.color_ramp.interpolation = "CONSTANT"
            e = ramp.color_ramp.elements
            e[0].position, e[0].color = 0.0, rgb(color, tones[0])
            e[1].position, e[1].color = 0.22, rgb(color, tones[1])
            e.new(0.55).color = rgb(color, tones[2])
            L.new(dif.outputs[0], s2r.inputs[0])
            L.new(s2r.outputs["Color"], ramp.inputs["Fac"])
            L.new(ramp.outputs["Color"], em.inputs["Color"])
        L.new(em.outputs[0], out.inputs["Surface"])
    else:
        p = N.new("ShaderNodeBsdfPrincipled")
        p.inputs["Base Color"].default_value = rgb(color)
        p.inputs["Roughness"].default_value = rough
        p.inputs["Metallic"].default_value = metal
        if emit:
            p.inputs["Emission Color"].default_value = rgb("#ffd9a0")
            p.inputs["Emission Strength"].default_value = emit
        if bump:
            tc = N.new("ShaderNodeNewGeometry")
            nz = N.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = bump_scale
            nz.inputs["Detail"].default_value = 6
            bp = N.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value = bump
            bp.inputs["Distance"].default_value = 0.25
            L.new(tc.outputs["Position"], nz.inputs["Vector"])
            L.new(nz.outputs["Fac"], bp.inputs["Height"])
            L.new(bp.outputs["Normal"], p.inputs["Normal"])
        L.new(p.outputs[0], out.inputs["Surface"])
    return m


white = mat("blanco", "#fbfcfd", 0.75, bump=0.15, bump_scale=9, tones=(0.55, 0.8, 1.0))
blue = mat("azul", "#1aa6df", 0.45)
deep = mat("azulhondo", "#0072a8", 0.3, 0.5)
dark = mat("oscuro", "#13212b", 0.45, 0.6)
rock = mat("roca", "#13212b", 0.9, bump=0.8, bump_scale=2.5, tones=(0.7, 1.5, 2.6)) if TOON else \
    mat("roca", "#3a4a55", 0.9, bump=0.8, bump_scale=2.5)
sea = mat("mar", "#0072a8", 0.12, bump=0.5, bump_scale=1.3, tones=(0.7, 0.85, 1.0))
lamp = mat("luz", "#fbfcfd", 0.3, emit=5.0)
foam = mat("espuma", "#fbfcfd", 0.8)


def add(o, m, smooth=False):
    o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.set_sharp_from_angle(angle=math.radians(35))
    return o


def cone(r1, r2, z0, z1, m, v=64, smooth=True):
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r1, radius2=r2, depth=z1 - z0, location=(0, 0, (z0 + z1) / 2))
    return add(bpy.context.object, m, smooth)


def box(loc, size, m, rz=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=(0, 0, rz))
    o = bpy.context.object
    o.scale = size
    return add(o, m)


def torus(R, r, z, m):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=64, location=(0, 0, z))
    return add(bpy.context.object, m, True)


BASE, TOP = 1.0, 6.6


def radius(z):
    return 1.15 + (0.72 - 1.15) * (z - BASE) / (TOP - BASE)


cone(radius(BASE), radius(TOP), BASE, TOP, white)
for z0, z1 in ((2.35, 3.15), (4.45, 5.25)):
    cone(radius(z0) + 0.012, radius(z1) + 0.012, z0, z1, blue)
cone(1.3, 1.25, BASE - 0.15, BASE + 0.18, dark)

# puerta y ventanas hacia la camara (-Y)
box((0, -radius(1.55) + 0.02, 1.62), (0.46, 0.14, 0.9), dark)
for z in (3.8, 5.8):
    box((0, -radius(z), z), (0.26, 0.14, 0.42), dark)

# balcon
cone(1.05, 1.05, TOP, TOP + 0.16, dark)
for i in range(20):
    a = i / 20 * math.tau
    box((math.cos(a) * 0.99, math.sin(a) * 0.99, TOP + 0.38), (0.045, 0.045, 0.45), dark, a)
torus(0.99, 0.04, TOP + 0.6, dark)

# linterna y cupula
cone(0.56, 0.56, TOP + 0.16, TOP + 0.45, white)
cone(0.5, 0.5, TOP + 0.45, TOP + 1.25, lamp)
for i in range(10):
    a = (i + 0.5) / 10 * math.tau
    box((math.cos(a) * 0.52, math.sin(a) * 0.52, TOP + 0.85), (0.05, 0.05, 0.8), dark, a)
cone(0.72, 0.68, TOP + 1.25, TOP + 1.37, dark)
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.66, location=(0, 0, TOP + 1.36))
dome = bpy.context.object
import bmesh
bm = bmesh.new()
bm.from_mesh(dome.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context="VERTS")
bm.to_mesh(dome.data)
bm.free()
add(dome, deep, True)
cone(0.04, 0.04, TOP + 1.95, TOP + 2.45, dark, 16)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(0, 0, TOP + 2.08))
add(bpy.context.object, dark, True)

# rocas
noise.seed_set(7)
random.seed(7)


def outline(thick):
    """Contorno de tinta: una copia hinchada, vista por dentro, que no da sombra."""
    m = bpy.data.materials.new("contorno")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o, e = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = rgb("#13212b")
    nt.links.new(e.outputs[0], o.inputs["Surface"])
    m.use_backface_culling = True
    for src in [x for x in scene.objects if x.type == "MESH"]:
        c = src.copy()
        c.data = src.data.copy()
        c.data.materials.clear()
        c.data.materials.append(m)
        bm = bmesh.new()
        bm.from_mesh(c.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.normal_update()
        sc = src.scale
        for v in bm.verts:
            n = v.normal.copy()
            v.co += Vector((n.x / sc.x, n.y / sc.y, n.z / sc.z)) * thick
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(c.data)
        bm.free()
        c.visible_shadow = False
        scene.collection.objects.link(c)


def boulder(loc, scale, sub=4, amp=0.28):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1, location=loc)
    o = bpy.context.object
    off = Vector((random.random() * 9, random.random() * 9, random.random() * 9))
    for v in o.data.vertices:
        d = v.co.normalized()
        v.co = d * (1 + amp * noise.noise(d * 1.7 + off) * 2 + 0.08 * noise.noise(d * 6 + off))
    o.scale = scale
    return add(o, rock)


boulder((0, 0, 0.0), (2.7, 2.5, 1.1), 5, 0.2)
for x, y, s in ((2.7, -0.7, 0.8), (-2.6, -1.1, 0.65), (-3.0, 0.9, 1.0), (1.9, 1.9, 0.9), (3.6, 0.5, 0.4), (-1.3, -2.6, 0.35)):
    boulder((x, y, 0.05), (s, s, s * 0.65))

# espuma: trazos cortos sobre el agua
for i in range(46 if TOON else 0):
    a, d = random.random() * math.tau, 3.4 + random.random() * 9
    box((math.cos(a) * d, math.sin(a) * d, 0.012), (0.25 + random.random() * 0.7, 0.045, 0.012), foam)

if INK:
    outline(0.022)

bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, 0))
add(bpy.context.object, sea)

# cielo: degradado por altura de la mirada
w = bpy.data.worlds.new("cielo")
scene.world = w
w.use_nodes = True
N, L = w.node_tree.nodes, w.node_tree.links
bg = N["Background"]
tc = N.new("ShaderNodeTexCoord")
sep = N.new("ShaderNodeSeparateXYZ")
ramp = N.new("ShaderNodeValToRGB")
e = ramp.color_ramp.elements
e[0].position, e[0].color = 0.0, rgb("#fbfcfd", 1.0 if TOON else 0.85)
e[1].position, e[1].color = 0.45, rgb("#1aa6df", 1.0 if TOON else 0.75)
e.new(0.12).color = rgb("#a9dcf2")
L.new(tc.outputs["Generated"], sep.inputs[0])
L.new(sep.outputs["Z"], ramp.inputs["Fac"])
L.new(ramp.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 1.0 if TOON else 0.8
if INK:  # el cielo se ve entero, pero casi no alumbra: la sombra tiene que ser sombra
    lp = N.new("ShaderNodeLightPath")
    L.new(math_node(N, L, "MULTIPLY_ADD", lp.outputs["Is Camera Ray"], 0.85, 0.15), bg.inputs["Strength"])
    win = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Window"], win.inputs[0])
    t = math_node(N, L, "ABSOLUTE", math_node(N, L, "MULTIPLY_ADD", math_node(
        N, L, "FRACT", math_node(N, L, "MULTIPLY", win.outputs["Y"], 105)), 2.0, -1.0))
    ink = math_node(N, L, "LESS_THAN", t, math_node(N, L, "MULTIPLY_ADD", win.outputs["Y"], 1.3, -0.95))
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(ink, mix.inputs["Factor"])
    mix.inputs["A"].default_value, mix.inputs["B"].default_value = rgb("#fbfcfd"), rgb("#1aa6df")
    L.new(mix.outputs["Result"], bg.inputs["Color"])

sun = bpy.data.lights.new("sol", "SUN")
sun.energy = 3.6 if TOON else 4.2
sun.angle = math.radians(1.5)
if not TOON:
    sun.color = (1.0, 0.9, 0.76)
so = bpy.data.objects.new("sol", sun)
so.rotation_euler = (math.radians(52), 0, math.radians(-48))
scene.collection.objects.link(so)

cam = bpy.data.cameras.new("cam")
cam.lens = 45
co = bpy.data.objects.new("cam", cam)
scene.collection.objects.link(co)
scene.camera = co
TARGET = Vector((0, 0, 4.35))


def seek(frame):
    u = frame / 59
    u = u * u * (3 - 2 * u)
    a = math.radians(-22 + 44 * u)
    co.location = Vector((math.sin(a) * 25, -math.cos(a) * 25, 7.0))
    co.rotation_euler = (TARGET - co.location).to_track_quat("-Z", "Y").to_euler()


R = scene.render
R.resolution_x, R.resolution_y, R.fps = 1920, 1080, 30
R.image_settings.file_format = "PNG"
R.image_settings.color_mode = "RGB"
R.image_settings.compression = 15
R.use_stamp = False
scene.view_settings.view_transform = "Standard" if TOON else "AgX"
if not TOON:
    scene.view_settings.look = "AgX - Medium High Contrast"
if A.engine == "eevee":
    R.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = A.samples or (16 if TOON else 64)
    scene.eevee.use_shadows = True
    if not TOON:
        scene.eevee.use_raytracing = True
else:
    R.engine = "CYCLES"
    c = scene.cycles
    c.device = "CPU"
    c.samples = A.samples or 48
    c.use_adaptive_sampling = True
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.seed = 0

import gpu
try:
    print("GPU", gpu.platform.backend_type_get(), "|", gpu.platform.renderer_get(), flush=True)
except Exception as ex:
    print("GPU sin contexto aun:", ex, flush=True)
print(f"MONTAJE {time.perf_counter() - T0:.2f}", flush=True)
seen = set()
for i, f in enumerate(int(x) for x in A.frames.split(",")):
    seek(f)
    R.filepath = f"{A.out}/{f:04d}{'_bis' if f in seen else A.suffix}.png"
    seen.add(f)
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"FOTOGRAMA {i} {f} {time.perf_counter() - t:.3f}", flush=True)
try:
    print("GPU", gpu.platform.backend_type_get(), "|", gpu.platform.renderer_get(), flush=True)
except Exception as ex:
    print("GPU desconocida:", ex)
