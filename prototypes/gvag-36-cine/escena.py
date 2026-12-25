"""PROTOTIPO (GVAG-36), para tirar: la intro desde una barca, «el nombre es la costa», en mármol.

blender.sh NOMBRE TOPE escena.py [--scale 50] [--samples 64] ...   Unidades: metros. Las medidas del plano, en plano.py.

Mandos para el vídeo: --time (segundos: mar, bruma, gaviotas), --alturas (diez valores, G A L I V E L O P y el punto: 0 hundida, 1 fuera),
--agua (cuánta agua le cae a cada una), --mira (a qué apunta la lámpara: número de pieza, «camara» o x,y,z), --abre (grados del haz),
--todo (luz general de la lámpara), --barca (x, y, giro, alza, balanceo; la altura la pone la ola)."""
import argparse
import math
import os
import random
import sys
import time

T0 = time.perf_counter()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix, Vector, kdtree

ap = argparse.ArgumentParser()
ap.add_argument("--name", default="fija")
ap.add_argument("--scale", type=int, default=50)
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--sin", default="", help="partes que se quitan, separadas por comas: volumen,espuma,brillo,trazado,foco")
ap.add_argument("--crop", default="", help="x0,y0,x1,y1 en píxeles de 1920x1080")
ap.add_argument("--time", type=float, default=4.0)
ap.add_argument("--alturas", default="1,1,1,1,1,1,1,1,1,1")
ap.add_argument("--agua", default=".35,.3,.4,.3,.35,.4,.3,.35,.4,.25")
ap.add_argument("--mira", default="9")
ap.add_argument("--abre", type=float, default=13.0)
ap.add_argument("--todo", type=float, default=1.0)
ap.add_argument("--dia", type=float, default=1.0, help="luz del cielo y del alba")
ap.add_argument("--barca", default="")
ap.add_argument("--logo", default="celeste", help="celeste o piedra")
ap.add_argument("--guarda", default="", help="guarda la Escena en este .blend y no renderiza")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
SIN = set(A.sin.split(","))
OUT, DAT = os.environ["GVAG_OUT"], os.environ["GVAG_DATOS"]
ALTURA, AGUA = [float(v) for v in A.alturas.split(",")], [float(v) for v in A.agua.split(",")]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
import mar
import plano as P0
from nodos import G, rgb

random.seed(36)
rng = np.random.default_rng(36)
if A.barca:
    b = [float(v) for v in A.barca.split(",")]
    P0.CAM[:2] = b[:2]
    P0.GIRO, P0.ALZA, P0.BALANCEO = (math.radians(v) for v in b[2:5])
E = lambda k, d: float(os.environ.get(k, d))
FARO, LAMP = Vector(P0.FARO), Vector((P0.FARO[0], P0.FARO[1], P0.LAMPARA_Z))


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
    return f"{DAT}/{a}/{a}_{kind}_2k.{'png' if kind == 'disp' else 'jpg'}"


def marmol():
    """Mármol blanco: las vetas son ruido en 3D, así que atraviesan la piedra; cada pieza las gira y las mueve."""
    g = G("marmol")
    P = g.obj()
    giro, tono, veta, agua = g.pieza()
    x, y, z = g.xyz(P)
    nivel = g.attr("nivel")                                # metros sobre el pie de la letra; la piedra del punto nunca toca el mar
    R = g.N.new("ShaderNodeVectorRotate")
    R.rotation_type = "EULER_XYZ"
    g.put(R.inputs["Vector"], P)
    g.put(R.inputs["Rotation"], g.join(g.mul(giro, 1.3), g.add(0.55, g.mul(giro, 0.9)), g.mul(giro, 5.0)))
    q = g.vec("ADD", R.outputs[0], g.join(g.mul(giro, 311.0), g.mul(giro, 97.0), 0.0))
    # la veta: láminas onduladas; donde el ruido cruza cero, una línea
    w1 = g.node("TexNoise", "Color", i0=q, Scale=0.045, Detail=5.0, Roughness=0.55)
    s1 = g.node("VectorMath", 0, _set=dict(operation="SCALE"), i0=w1, Scale=26.0)
    qq = g.vec("ADD", q, s1)
    def linea(v, sc, st, ancho):
        n = g.noise(v, sc, 4, 0.55, st)
        return g.ramp(g.math("ABSOLUTE", g.sub(n, 0.5)), ancho, 0.0)
    fuerza = g.ramp(g.noise(q, 0.05, 3), 0.34, 0.60)
    v1 = g.mul(linea(qq, 0.050, (1, 0.35, 0.35), 0.026), g.add(0.40, g.mul(fuerza, 0.60)))
    v2 = g.mul(linea(qq, 0.14, (1, 0.45, 0.45), 0.020), g.ramp(g.noise(q, 0.07, 3), 0.44, 0.66))
    nube = g.ramp(g.noise(qq, 0.032, 6, 0.62, (1, 0.4, 0.4)), 0.42, 0.74)
    vv = g.math("MULTIPLY", g.add(g.add(g.mul(v1, 1.05), g.mul(v2, 0.70)), g.mul(nube, 0.26)), g.add(0.55, g.mul(veta, 0.6)), clamp=True)
    c = g.mix(vv, rgb("#f2f0ec"), rgb("#454c56"))
    # la piedra de verdad: escaneos de mármol, solo su claroscuro
    p1, p2 = g.vec("MULTIPLY", P, (1 / 27,) * 3), g.vec("MULTIPLY", P, (1 / 11.0,) * 3)
    d1 = g.node("RGBToBW", 0, Color=g.image(tex("marble_cliff_05", "diff"), p1, False))
    d2 = g.node("RGBToBW", 0, Color=g.image(tex("marble_rock_02", "diff"), p2, False))
    raw = g.attr("bruto")
    k = g.mix(raw, g.join(*[g.ramp(d2, 0.10, 0.55, 0.62, 1.10)] * 3), g.join(*[g.ramp(d1, 0.08, 0.42, 0.45, 1.12)] * 3))
    c = g.mix(1.0, c, k, "MULTIPLY")
    t = g.add(0.80, g.mul(tono, 0.24))
    c = g.mix(1.0, c, g.join(t, t, g.add(0.02, t)), "MULTIPLY")
    c = g.mix(g.mul(g.ramp(g.noise(P, 0.06, 5, 0.7), 0.52, 0.75), 0.35), c, rgb("#b3a690"))        # pátina de óxido, muy poca
    crack = g.ramp(g.attr("grieta"), 0.12, 1.0)
    c = g.mix(g.mul(crack, 0.32), c, rgb("#2a2f33"))
    c = g.mix(g.mul(g.attr("surco"), 0.80), c, rgb("#1b2a35"))               # las paredes del grabado, en sombra
    # el mar en la piedra: algas, franja negra y mojado que sube en lenguas
    borde = g.add(nivel, g.mul(g.sub(g.noise(P, 0.22, 6, 0.7), 0.5), 9.0))
    lengua = g.add(nivel, g.mul(g.sub(g.noise(P, 1.0, 5, 0.6, (0.30, 0.30, 0.03)), 0.5), 60.0))
    c = g.mix(g.mul(g.ramp(borde, 11.0, 6.0), 0.86), c, g.mix(g.noise(P, 0.9, 5, 0.7), rgb("#10160f"), rgb("#3a4226")))
    chorro = g.ramp(g.noise(P, 1.0, 6, 0.60, (0.42, 0.42, 0.022), 0.4), g.sub(0.68, g.mul(agua, 0.22)), g.sub(0.76, g.mul(agua, 0.16)))
    mojado = g.math("MAXIMUM", g.ramp(lengua, 30.0, 14.0), g.math("MAXIMUM", g.mul(chorro, 0.9), g.ramp(agua, 0.6, 1.0)))
    c = g.mix(g.mul(mojado, g.ramp(agua, 0.6, 1.0, 0.52, 0.92)), c, g.mix(1.0, c, rgb("#5d676c"), "MULTIPLY"))
    # hilos de agua blanca que se descuelgan, y mantos si la pieza acaba de salir
    f1 = g.ramp(g.noise(P, 1.0, 5, 0.58, (0.75, 0.75, 0.016), 0.35), g.sub(0.71, g.mul(agua, 0.24)), g.sub(0.79, g.mul(agua, 0.18)))
    f1 = g.mul(f1, g.ramp(g.noise(P, 1.0, 6, 0.75, (3.2, 3.2, 0.30)), 0.34, 0.60))
    c = g.mix(g.mul(f1, 0.85), c, rgb("#e6eff2"))
    rough = g.add(g.ramp(mojado, 0, 1, 0.46, 0.18), g.mul(g.sub(g.noise(P, 1.1, 5, 0.7), 0.5), 0.30))
    h1 = g.mix(raw, g.image(tex("marble_rock_02", "disp"), p2), g.image(tex("marble_cliff_06", "disp"), p2))
    hgt = g.add(g.mul(h1, 0.8), g.mul(g.noise(P, 1.0, 9, 0.68), 0.35))
    # marcas de barrena: medias cañas verticales en algunos bancos de la cara, como en las canteras
    bar = g.mul(g.ramp(g.math("PINGPONG", g.add(x, g.mul(giro, 9.0)), 0.62), 0.0, 0.20, 1.0, 0.0), g.ramp(g.noise(P, 1.0, 1, 0.5, (0.09, 0.02, 0.10)), 0.62, 0.66))
    hgt = g.sub(hgt, g.mul(g.mul(bar, 0.40), g.sub(1.0, raw)))
    hgt = g.add(hgt, g.mul(f1, 0.4))
    return g.pbr(c, rough, g.bump(hgt, g.ramp(raw, 0, 1, 0.45, 0.8), 0.8), Specular_IOR_Level=0.5)


def roca():
    """Roca oscura del islote y los escollos."""
    g = G("roca")
    P = g.pos()
    z = g.xyz(P)[2]
    p1, p2 = g.vec("MULTIPLY", P, (1 / 9.0,) * 3), g.vec("MULTIPLY", P, (1 / 3.7,) * 3)
    c = g.mix(0.5, g.image(tex("dark_rock_02", "diff"), p1, False), rgb("#3f464a"))
    bw = g.node("RGBToBW", 0, Color=g.image(tex("cliff_side", "diff"), p2, False))
    c = g.mix(1.0, c, g.join(*[g.ramp(bw, 0.05, 0.42, 0.25, 1.7)] * 3), "MULTIPLY")
    alga = g.mul(g.ramp(g.add(z, g.mul(g.sub(g.noise(P, 0.7, 5, 0.7), 0.5), 3)), 2.6, 1.0), 0.7)
    c = g.mix(alga, c, rgb("#141a0d"))
    hilo = g.mul(g.ramp(g.noise(P, 1.0, 5, 0.6, (1.6, 1.6, 0.12), 0.4), 0.60, 0.70), g.ramp(z, 6.0, 1.0))
    c = g.mix(g.mul(hilo, 0.7), c, rgb("#b9c8cf"))
    hgt = g.add(g.mul(g.image(tex("dark_rock_02", "disp"), p1), 1.0), g.add(g.mul(g.image(tex("cliff_side", "disp"), p2), 0.5), g.mul(g.noise(P, 2.2, 9, 0.68), 0.3)))
    return g.pbr(c, g.ramp(g.noise(P, 0.8, 6, 0.7), 0.3, 0.7, 0.14, 0.42), g.bump(hgt, 0.5, 0.9))


def mar_mat():
    g = G("mar")
    P = g.pos()
    shore, fold, crest, far, brk = (g.attr(k) for k in ("orilla", "pliegue", "cresta", "lejos", "rompe"))
    P2 = g.vec("MULTIPLY", P, (1, 1, 0))
    w = g.node("VectorMath", 0, _set=dict(operation="SCALE"), i0=g.node("TexNoise", "Color", i0=P2, Scale=0.09, Detail=4.0), Scale=9.0)
    warp = g.vec("ADD", P2, w)
    lace = [g.ramp(g.node("TexVoronoi", "Distance", dict(feature="DISTANCE_TO_EDGE"), Vector=warp, Scale=s), 0.0, 0.30) for s in (0.16, 0.55, 1.9)]
    n = g.noise(P2, 0.5, 8, 0.72)
    pat = g.add(g.mul(g.math("MULTIPLY", lace[0], g.mul(g.add(0.35, g.mul(lace[1], 0.65)), g.add(0.6, g.mul(lace[2], 0.4)))), 0.62), g.mul(n, 0.42))
    big = g.noise(P2, 0.035, 5, 0.6, (1, 1.7, 1))
    amount = g.math("MAXIMUM", g.ramp(g.add(shore, g.mul(g.sub(big, 0.5), 40)), 22, -6, 0, 0.98),
                    g.math("MAXIMUM", g.mul(brk, 0.86), g.add(g.mul(g.ramp(fold, 0.24, 0.62), 0.72), g.mul(g.ramp(big, 0.5, 0.75), 0.26))))
    foam = g.mul(g.ramp(g.sub(amount, pat), -0.04, 0.42), g.ramp(g.noise(P2, 1.3, 8, 0.8, (1, 1.6, 1)), 0.34, 0.60, 0.22, 1.0))
    foam = g.math("MAXIMUM", foam, g.mul(g.ramp(g.sub(amount, g.mul(pat, 0.6)), 0.0, 0.5), 0.35))
    if "espuma" in SIN:
        foam = g.math("MULTIPLY", foam, 0.0)
    # el rizo no baja del tamaño de un píxel: más fino, sus brillos salen como grano
    rip = g.add(g.noise(P2, 0.55, 3, 0.5, (1.0, 2.0, 1)), g.add(g.mul(g.noise(P2, 3.2, 3, 0.6, (1, 1.7, 1)), g.ramp(far, 90, 15, 0.0, 0.25)),
                                                              g.mul(g.noise(P2, 14.0, 3, 0.6, (1, 1.5, 1)), g.ramp(far, 26, 6, 0.0, 0.05))))
    hgt = g.add(rip, g.mul(foam, 0.6))
    nrm = g.bump(hgt, 0.42, g.mul(g.ramp(far, 420, 30, 0.14, 1.0), 0.8))
    deep = g.mix(g.ramp(crest, 0.4, 2.4), rgb("#030d14"), rgb("#0c4152"))
    c = g.mix(foam, deep, rgb("#d3dee2"))
    rough = g.math("MAXIMUM", g.ramp(far, 15, 300, 0.12, 0.30), g.mul(foam, 0.85))
    return g.pbr(c, rough, nrm, IOR=1.333)


def torre_mat(name="torre", hilada=0.42, claro="#c4c8c4", oscuro="#59605f"):
    g = G(name)
    P = g.pos()
    x, y, z = g.xyz(P)
    a = g.mul(g.math("ARCTAN2", g.sub(x, FARO.x), g.mul(g.sub(y, FARO.y), -1.0)), 3.2)
    br = g.node("TexBrick", None, dict(offset=0.5), Vector=g.join(a, z, 0.0), Color1=(1, 1, 1, 1), Color2=(0.74, 0.76, 0.76, 1), Mortar=(0.30, 0.32, 0.33, 1),
                Scale=1.0, Mortar_Size=0.012, Mortar_Smooth=0.4, Brick_Width=1.05, Row_Height=hilada)
    streak = g.noise(P, 1.0, 6, 0.65, (2.4, 2.4, 0.14))
    k = g.ramp(g.mul(streak, g.noise(P, 0.6, 6, 0.65)), 0.20, 0.40)
    c = g.mix(g.mul(k, 0.85), rgb(claro), rgb(oscuro))
    c = g.mix(0.75, c, g.mix(1.0, c, br.outputs["Color"], "MULTIPLY"))
    rust = g.mul(g.ramp(g.noise(P, 1.0, 5, 0.6, (3.6, 3.6, 0.09)), 0.58, 0.72), g.ramp(z, 22, 35))
    c = g.mix(g.mul(rust, 0.65), c, rgb("#5e3f2a"))
    c = g.mix(g.mul(g.ramp(g.add(z, g.mul(g.noise(P, 0.8, 5), 5)), 13, 7), 0.7), c, rgb("#1d241c"))       # verdín abajo
    h = g.add(g.mul(g.sub(1.0, br.outputs["Fac"]), 0.5), g.add(g.mul(g.noise(P, 3.0, 8, 0.68), 0.55), g.mul(g.image(tex("dark_rock", "disp"), g.vec("MULTIPLY", P, (.3, .3, .3))), 0.4)))
    return g.pbr(c, g.ramp(k, 0, 1, 0.62, 0.34), g.bump(h, 0.09, 0.9))


def hierro_mat():
    g = G("hierro")
    P = g.pos()
    r = g.ramp(g.noise(P, 1.6, 7, 0.72), 0.50, 0.68)
    return g.pbr(g.mix(r, rgb("#141c21"), rgb("#5a3420")), g.ramp(r, 0, 1, 0.30, 0.75), g.bump(g.noise(P, 6.0, 6, 0.7), 0.02, 0.8), Metallic=0.35)


M = {"marmol": marmol(), "roca": roca(), "torre": torre_mat(), "piedra": torre_mat("piedra", 0.62, "#7d8483", "#343b3b"), "hierro": hierro_mat(),
     "ventana": G("ventana").emit(rgb("#ffb468"), 7.0), "lente": G("lente").emit(rgb("#e6f5ff"), 90.0),
     "cristal": G("cristal", blended=True).add_light(rgb("#bfe6f7"), 0.10)}

# --- letras y punto: una pieza cada una, con su altura
Z = np.load(os.environ["GVAG_ROCAS"])
shoreline, PIEZA, MW = [], {}, {}


def orilla(V, mw):
    """La línea de agua de una pieza, esté a la altura que esté: de ahí salen espuma y rociones."""
    W = V @ np.array(mw.to_3x3()).T + np.array(mw.translation)
    s = W[np.abs(W[:, 2] - 0.3) < 0.7][:, :2]
    if len(s):
        shoreline.append(np.unique(np.round(s / 1.2), axis=0) * 1.2)


def coloca(i, k, x, y, z, a, esc=1.0, seco=False):
    mw = Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((*((esc,) * 3 if np.isscalar(esc) else esc), 1))
    if seco or k not in PIEZA:
        o = mesh(f"pieza{k}", Z[f"v{k}"], Z[f"q{k}"], M["marmol"], 180, {"grieta": Z[f"c{k}"], "bruto": Z[f"r{k}"], "surco": Z[f"s{k}"], "nivel": Z[f"v{k}"][:, 2] + (70 if k == 9 or seco else 0)})
        if not seco:
            PIEZA[k] = o.data
    else:
        o = bpy.data.objects.new(f"pieza{k}", PIEZA[k])
        scene.collection.objects.link(o)
    o.matrix_world = mw
    r = np.random.default_rng(50 + i)
    o.color = (r.random(), 0.0 if seco else r.random(), r.uniform(0.15, 0.95) if i != 9 else 1.0, AGUA[i] if i < 10 else 0.4)
    orilla(Z[f"v{k}"], mw)
    return mw


for i, l in enumerate(P0.LETRAS):
    x, y, a = P0.sitio(l["x"])
    MW[i] = coloca(i, i, x, y, -(1 - ALTURA[i]) * 88.0, a)
    if i == 3:
        MW[9] = coloca(9, 9, x, y, P0.PUNTO_Z - (1 - ALTURA[9]) * 112.0, a + math.radians(-7))    # el punto se vuelve un poco hacia la barca
        for j, (u, v, e, z) in enumerate(((-0.4, 0.5, (0.20, 0.36, 0.80), 0.0),)):       # calzos: lo que la sostiene
            ca, sa = math.cos(a), math.sin(a)
            coloca(60 + j, 10 + j, x + u * ca - v * sa, y + u * sa + v * ca, P0.BASE + P0.FUSTE - 1.0 + z - (1 - ALTURA[3]) * 88.0, 0.25 - 0.6 * j, e, True)


def logo():
    """Las tres líneas del SVG, exactas, en el fondo del surco."""
    g = G("esmalte")
    P = g.obj()
    v = g.ramp(g.noise(P, 0.5, 6, 0.65), 0.25, 0.75, 0.80, 1.12)
    col = g.mix(1.0, rgb(os.environ.get("ESMALTE", "#000a10")), g.join(v, v, v), "MULTIPLY")
    p = g.node("BsdfPrincipled", None, Base_Color=col, Roughness=0.45, Specular_IOR_Level=0.04, Emission_Color=LUZ_AZUL, Emission_Strength=g.mul(v, float(os.environ.get("AZUL", "0.8"))),
               Normal=g.bump(g.noise(P, 2.0, 5, 0.6), 0.05, 0.6))
    g.L.new(p.outputs[0], g.out.inputs[0])
    y0, k = -13.5 + 1.8, 6.12 * P0.KL
    V, Q = [], []
    for t in P0.TRAZOS:
        q = [P0.logo_m(*p_) for p_ in t]
        L, D_ = [], []
        for j, (px, pz) in enumerate(q):
            a, b = q[max(j - 1, 0)], q[min(j + 1, len(q) - 1)]
            if 0 < j < len(q) - 1 and len(q) == 3:                       # el pico de la V: dos tiras y un disco
                L.append(None)
                continue
            d = math.hypot(b[0] - a[0], b[1] - a[1])
            L.append(((px - (b[1] - a[1]) / d * k, pz + (b[0] - a[0]) / d * k), (px + (b[1] - a[1]) / d * k, pz - (b[0] - a[0]) / d * k)))
        tiras = [q] if len(q) != 3 else [q[:2], q[1:]]
        for s in tiras:
            for (ax, az), (bx, bz) in ((s[j], s[j + 1]) for j in range(len(s) - 1)):
                d = math.hypot(bx - ax, bz - az)
                nx, nz = -(bz - az) / d * k, (bx - ax) / d * k
                n = len(V)
                V += [(ax + nx, y0, az + nz), (ax - nx, y0, az - nz), (bx - nx, y0, bz - nz), (bx + nx, y0, bz + nz)]
                Q.append((n, n + 1, n + 2, n + 3))
        for px, pz in ([q[0], q[-1]] if len(q) != 3 else q) + (q[1:-1:6] if len(q) > 3 else []):
            n = len(V)
            V += [(px + k * math.cos(t_), y0 + 0.004, pz + k * math.sin(t_)) for t_ in np.linspace(0, math.tau, 48, endpoint=False)]
            Q.append(tuple(range(n, n + 48)))
    o = mesh("logotipo", V, Q, g.m)
    o.data.validate()
    o.matrix_world = MW[9]


LUZ_AZUL = tuple(float(v) for v in os.environ.get("CELESTE", "0,.48,.95").split(",")) + (1,)      # lo que AgX devuelve cerca de #1aa6df
if A.logo == "celeste":
    logo()


# --- rocas sueltas: escaneos de Poly Haven con nuestro material
def scan(a):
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


SC = {k: scan(f"namaqualand_cliff_0{k}") for k in (1, 2)}


def put(k, x, y, z, size, rot, sz=1.0, shore=True):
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


# bloques de mármol caídos al pie de cada letra que ya está fuera
for i, l in enumerate(P0.LETRAS):
    if ALTURA[i] < 0.95:
        continue
    x, y, a = P0.sitio(l["x"])
    r = np.random.default_rng(900 + i)
    for j in range(3):
        u, e = r.uniform(-0.6, 0.6) * l["ancho"], r.uniform(0.35, 0.85)
        coloca(20 + 3 * i + j, 10 + int(r.integers(4)), x + u, y - P0.HONDO / 2 - r.uniform(2, 9), -3.2 * e - r.uniform(0.5, 2.0), r.uniform(0, 6.28), e)

# el islote del faro: pie de roca negra, bajo hacia el nombre y alto hacia fuera
for dx, dy, z, size, rot, k, sz in ((0, 1, -1.6, 17, 20, 2, 1.0), (4, -4, -1.8, 13, 200, 1, 1.0), (10, 2, -1.5, 19, -30, 2, 1.25), (-5.5, -3, -1.5, 7.5, 70, 1, 0.8), (3, 6, -1.0, 15, 120, 1, 1.0),
                                    (17, -5, -2.0, 15, 10, 1, 1.1)):
    put(k, FARO.x + dx, FARO.y + dy, z, size, rot, sz)


# --- faro
def lathe(name, prof, m, at=FARO, seg=128, smooth=35):
    v = [(at.x + r * math.sin(i / seg * math.tau), at.y - r * math.cos(i / seg * math.tau), z) for r, z in prof for i in range(seg)]
    f = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(len(prof) - 1) for i in range(seg)]
    return mesh(name, v, f, m, smooth)


def ring(R0, z, r, m):
    return lathe("aro", [(R0 + r * math.cos(a), z + r * math.sin(a)) for a in np.linspace(0, math.tau, 9)], m)


def strut(a, b, w, m):
    a, b = Vector(a), Vector(b)
    q = (b - a).to_track_quat("Z", "Y")
    v = [tuple(p + q @ Vector((sx * w, sy * w, 0))) for p in (a, b) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return mesh("barra", v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)], m)


def polar(r, a, z):
    return (FARO.x + r * math.sin(a), FARO.y - r * math.cos(a), z)


L0 = P0.LAMPARA_Z
fuste = lambda z: 3.35 - 1.25 * ((z - 9.6) / (L0 - 14.4)) ** 0.85
top = L0 - 4.8
lathe("zocalo", [(4.5, 1), (4.3, 5), (4.0, 9.0), (4.25, 9.1), (4.25, 9.6), (3.4, 9.8)], M["piedra"])
lathe("fuste", [(3.35, 9.6)] + [(fuste(z), z) for z in np.linspace(9.6, top, 24)] + [(2.25, top + .3), (2.5, top + .8), (2.62, top + .85), (2.62, top + 1.1), (3.1, top + 1.5)], M["torre"])
for i in range(16):     # ménsulas bajo el balcón
    a = (i + .5) / 16 * math.tau
    strut(polar(2.2, a, top + .1), polar(3.3, a, top + 1.45), 0.11, M["hierro"])
b = top + 1.5
lathe("balcon", [(3.0, b - .02), (3.65, b), (3.65, b + .25), (1.9, b + .25)], M["hierro"])
lathe("antepecho", [(1.95, b + .2), (1.93, L0 - 1.55), (2.2, L0 - 1.5), (2.2, L0 - 1.3), (1.8, L0 - 1.25)], M["torre"])
lathe("cupula", [(1.8, L0 + 1.35), (2.3, L0 + 1.35), (2.3, L0 + 1.6)] + [(2.1 * math.cos(a), L0 + 1.6 + 1.5 * math.sin(a)) for a in np.linspace(0, 1.42, 14)]
      + [(0.28, L0 + 3.3)] + [(0.45 * math.cos(a), L0 + 3.6 + 0.4 * math.sin(a)) for a in np.linspace(-1.2, 1.3, 12)] + [(0.05, L0 + 4.1), (0.02, L0 + 5.6)], M["hierro"])
for i in range(12):     # nervios de la cúpula
    a = i / 12 * math.tau
    for t0, t1 in zip(np.linspace(0, 1.35, 7), np.linspace(0, 1.35, 7)[1:]):
        strut(polar(2.12 * math.cos(t0), a, L0 + 1.62 + 1.5 * math.sin(t0)), polar(2.12 * math.cos(t1), a, L0 + 1.62 + 1.5 * math.sin(t1)), 0.035, M["hierro"])
for z in (.65, 1.0, 1.35):
    ring(3.55, b + z, 0.035 if z < 1.3 else 0.05, M["hierro"])
for i in range(36):
    a = i / 36 * math.tau
    strut(polar(3.55, a, b + .2), polar(3.55, a, b + 1.35), 0.045 if i % 4 == 0 else 0.022, M["hierro"])
for i in range(10):
    a, a2 = (i + .35) / 10 * math.tau, (i + 1.35) / 10 * math.tau
    strut(polar(1.92, a, L0 - 1.3), polar(1.92, a, L0 + 1.4), 0.05, M["hierro"])
    strut(polar(1.92, a, L0 + .1), polar(1.92, a2, L0 + .1), 0.03, M["hierro"])
glass = lathe("cristal", [(1.86, L0 - 1.3), (1.86, L0 + 1.35)], M["cristal"], seg=40)
lens = lathe("lente", [(0.05, L0 - 1.05)] + [(0.62 + 0.32 * math.sin((i + .5) / 16 * math.pi) + 0.06 * (i % 2), L0 - 1.0 + i * 0.125) for i in range(17)] + [(0.05, L0 + 1.05)], M["lente"], seg=48)
glass.visible_shadow = lens.visible_shadow = False


def arch(z0, z1, hw, r, depth, ang, m, r0=1.0):
    pts = [(-hw, z0), (hw, z0)] + [(hw * math.cos(a), z1 - hw + hw * math.sin(a)) for a in np.linspace(0, math.pi, 13)]
    c, s, n = math.cos(ang), math.sin(ang), len(pts)
    v = [(FARO.x + x * c + d * s, FARO.y + x * s - d * c, z) for d in (r - r0, r + depth) for x, z in pts]
    return mesh("hueco", v, [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m)


hacia = math.atan2(P0.CAM[0] - FARO.x, -(P0.CAM[1] - FARO.y))        # ventanas y puerta, algo vueltas hacia la barca
for z, da in ((14, -.25), (20.5, .15), (27, -.25), (33, .15)):
    r = fuste(z + 1)
    arch(z - .22, z + 1.95, 0.62, r, 0.10, hacia + da, M["piedra"])
    arch(z, z + 1.7, 0.38, r, 0.13, hacia + da, M["ventana"])
    strut(polar(r + .15, hacia + da, z), polar(r + .15, hacia + da, z + 1.7), 0.03, M["hierro"])
arch(5.2, 8.6, 0.95, 4.25, 0.16, hacia + .1, M["torre"])
arch(5.2, 8.3, 0.66, 4.25, 0.20, hacia + .1, M["hierro"])

# --- mar
pts = np.unique(np.round(np.concatenate(shoreline), 1), axis=0)
kd = kdtree.KDTree(len(pts))
for i, p in enumerate(pts):
    kd.insert((p[0], p[1], 0), i)
kd.balance()
gx, gy = np.arange(-260, 262, 2.0), np.arange(-330, 122, 2.0)
SH = np.array([[kd.find((x, y, 0))[2] for x in gx] for y in gy], np.float32)


def shore(X, Y):
    u, v = np.clip((X + 260) / 2, 0, len(gx) - 1.01), np.clip((Y + 330) / 2, 0, len(gy) - 1.01)
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    s = (SH[j, i] * (1 - a) + SH[j, i + 1] * a) * (1 - b) + (SH[j + 1, i] * (1 - a) + SH[j + 1, i + 1] * a) * b
    out = np.maximum(np.abs(X) - 260, 0) + np.maximum(Y - 120, 0) + np.maximum(-330 - Y, 0)
    cerca = np.clip(1 - np.hypot(X - FARO.x, Y - FARO.y) / 30, 0, 1)      # el islote, con menos espuma que el nombre
    return ((s + out) * (1 + 3.0 * cerca)).astype(np.float32)


frente = lambda X: -P0.CURVA * np.clip(X / (P0.LARGO / 2), -1.6, 1.6) ** 2 - P0.HONDO / 2
h0 = mar.campo(*np.array([[[P0.CAM[0]]], [[P0.CAM[1]]]], np.float32), np.array([[0.4]], np.float32), A.time, shore, frente)[0][0, 0]
P0.CAM[2] = float(os.environ.get("OJOS", "2.7")) + float(h0)       # la barca sube y baja con la ola
CAM = Vector(P0.CAM)
V, Q, at = mar.malla(P0.CAM, P0.GIRO, A.time, shore, frente, rows=1150 if A.scale > 60 else 800, cols=1100 if A.scale > 60 else 640)
sea = mesh("mar", V, Q, mar_mat(), 180, at)
sea.visible_shadow = False


# --- rompiente: rociones de espuma al pie de la piedra
def rociones():
    g = G("rocion", blended=True)
    uv = g.node("UVMap", 0)
    seed = g.attr("semilla")
    u, v, _ = g.xyz(uv)
    cu, cv = g.sub(u, 0.5), g.sub(v, 0.30)
    r_ = g.math("SQRT", g.add(g.mul(cu, cu), g.mul(g.mul(cv, cv), 0.75)))
    q = g.join(g.add(u, g.mul(seed, 37.0)), g.add(v, g.mul(seed, 11.0)), g.add(seed, A.time * 0.15))
    n = g.noise(q, 3.2, 9, 0.70, (1.5, 0.8, 1), 0.5)
    a = g.ramp(g.sub(g.add(g.sub(0.62, g.mul(r_, 1.75)), g.mul(g.sub(n, 0.5), 1.5)), 0.12), 0.0, 0.62)
    a = g.mul(g.mul(a, g.ramp(r_, 0.5, 0.28)), g.mul(g.ramp(v, 0.0, 0.10), g.attr("fuerza")))
    sh = g.node("MixShader", 0, i0=0.5, i1=g.node("BsdfDiffuse", Color=rgb("#dfe9ee")), i2=g.node("BsdfTranslucent", Color=rgb("#dfe9ee")))
    g.L.new(g.node("MixShader", 0, i0=a, i1=g.node("BsdfTransparent"), i2=sh), g.out.inputs[0])
    fr = frente(pts[:, 0])
    front = pts[(pts[:, 1] < fr + 6) & (pts[:, 1] > fr - 16) & (np.abs(pts[:, 0]) < 200)]
    isla = pts[np.hypot(pts[:, 0] - FARO.x, pts[:, 1] - FARO.y) < 16]
    dcha = np.array([math.cos(P0.GIRO), -math.sin(P0.GIRO)])
    C, gotas = [], []
    saliendo = [i for i in range(9) if AGUA[i] >= 0.8 and 0.03 < ALTURA[i] < 0.97]      # la que está saliendo revienta el agua a su pie
    for j in range(66 + 34 * len(saliendo)):
        lejos = j < 54 or j >= 66
        F_ = front if lejos else isla
        if j >= 66:
            c_ = MW[saliendo[(j - 66) // 34]].translation
            F_ = front[np.hypot(front[:, 0] - c_.x, front[:, 1] - c_.y) < 26]
        if not len(F_):
            continue
        x, y = F_[rng.integers(len(F_))]
        big = rng.random() ** 2.2
        H = (4 + 15 * big) if lejos else (1.0 + 2.6 * big)
        for _ in range(int(5 + 9 * big)):
            h_, w_ = H * rng.uniform(0.45, 1.0), H * rng.uniform(0.5, 1.1)
            C.append((x + rng.normal() * H * 0.35, y - (1.5 + rng.random() * 3.0) * (1 if lejos else 0.4), h_, w_, rng.normal() * 0.22, rng.random(), rng.uniform(0.30, 0.8)))
        m = int(60 + 420 * big)
        t = rng.random((m, 3))
        gotas.append(np.stack([x + rng.normal(size=m) * H * 0.42, y - H * 0.25 * t[:, 0], H * 1.15 * t[:, 1] ** 1.7, np.full(m, 1.0 if lejos else 0.28)], 1))
    C.sort(key=lambda c: -math.hypot(c[0] - CAM.x, c[1] - CAM.y))          # de atrás adelante: la transparencia no se ordena sola
    V, Q, UV, sem, fue = [], [], [], [], []
    for cx, cy, h_, w_, tilt, se, fu in C:
        n = len(V)
        for a_, b_ in ((-.5, 0), (.5, 0), (.5, 1), (-.5, 1)):
            k = a_ * w_ + b_ * h_ * tilt
            V.append((cx + k * dcha[0], cy + k * dcha[1], -0.06 * h_ + b_ * h_))
        Q.append((n, n + 1, n + 2, n + 3))
        UV += [(0, 0), (1, 0), (1, 1), (0, 1)]
        sem += [se] * 4
        fue += [fu] * 4
    o = mesh("rociones", V, Q, g.m, None, {"semilla": sem, "fuerza": fue})
    o.data.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel())
    o.visible_shadow = False
    p = np.concatenate(gotas)
    k = (rng.uniform(0.035, 0.11, len(p)) * p[:, 3])[:, None]
    d = np.array([(-dcha[0], -dcha[1], 0), (0, 0, -1), (dcha[0], dcha[1], 0), (0, 0, 1)])
    W = (p[:, None, :3] + d[None] * k[:, None]).reshape(-1, 3)
    mesh("gotas", W, np.arange(len(W)).reshape(-1, 4), G("gota").pbr(rgb("#e8f1f5"), 0.5)).visible_shadow = False


if "espuma" not in SIN:
    rociones()


# --- el agua que suelta una pieza al salir: cortinas que cuelgan de cada saliente hasta el mar, sin simular nada
def cortinas():
    g = G("cortina", blended=True)
    u, v, _ = g.xyz(g.node("UVMap", 0))
    seed, largo = g.attr("semilla"), g.attr("largo")
    m_ = g.mul(g.sub(1.0, v), largo)                       # metros caídos: el agua acelera, así que la mancha se estira
    q = g.join(g.add(g.mul(u, 1.6), g.mul(seed, 91.0)), g.sub(g.mul(g.math("SQRT", g.add(m_, 0.5)), 2.2), A.time * 6.0), seed)
    n = g.noise(q, 2.1, 8, 0.68, (2.2, 0.42, 1), 0.3)
    borde = g.mul(g.ramp(u, 0.0, 0.35), g.ramp(u, 1.0, 0.65))
    a = g.mul(g.mul(g.ramp(n, g.ramp(v, 1.0, 0.0, 0.36, 0.52), 0.70), borde), g.mul(g.attr("fuerza"), g.ramp(v, 1.0, 0.93)))
    sh = g.node("MixShader", 0, i0=0.45, i1=g.node("BsdfDiffuse", Color=rgb("#dfeaef")), i2=g.node("BsdfTranslucent", Color=rgb("#dfeaef")))
    g.L.new(g.node("MixShader", 0, i0=a, i1=g.node("BsdfTransparent"), i2=sh), g.out.inputs[0])
    C = []
    for i, ag in enumerate(AGUA):
        if ag < 0.55 or ALTURA[i] < 0.03:
            continue
        me, mw = PIEZA[i], MW[i]
        V, N = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", V)
        me.vertices.foreach_get("normal", N)
        V, N = V.reshape(-1, 3), N.reshape(-1, 3)
        zw = V[:, 2] + mw.translation.z
        delante = (V[:, 1] < -P0.HONDO / 2 + 9) & (zw > 3)
        for sel, cuantas, hw, fu in (((N[:, 2] < -0.55) & delante, 150, (1.0, 3.6), 1.5), ((N[:, 2] > 0.5) & delante, 170, (0.6, 2.2), 1.2), ((N[:, 1] < -0.7) & delante, 60, (0.25, 1.1), 0.9)):
            idx = np.flatnonzero(sel)
            for k in rng.choice(idx, min(int(cuantas * ag), len(idx)), replace=False):
                p = mw @ Vector((V[k, 0], min(V[k, 1], -P0.HONDO / 2 + 6) - 0.7, V[k, 2]))
                C.append((p, rng.uniform(*hw), max(p.z * rng.uniform(0.5, 1.0), 2.0), rng.random(), fu * rng.uniform(0.5, 1.0) * min(1, ag * 1.2)))
    if not C:
        return
    C.sort(key=lambda c: -(c[0] - CAM).length)
    dcha = Vector((math.cos(P0.GIRO), -math.sin(P0.GIRO), 0))
    V, Q, UV, at_ = [], [], [], {"semilla": [], "largo": [], "fuerza": []}
    for p, w_, l_, se, fu in C:
        n = len(V)
        V += [tuple(p - dcha * w_ - Vector((0, 0, l_))), tuple(p + dcha * w_ - Vector((0, 0, l_))), tuple(p + dcha * w_ * 0.8), tuple(p - dcha * w_ * 0.8)]
        Q.append((n, n + 1, n + 2, n + 3))
        UV += [(0, 0), (1, 0), (1, 1), (0, 1)]
        for k, x in (("semilla", se), ("largo", l_), ("fuerza", fu)):
            at_[k] += [x] * 4
    o = mesh("cortinas", V, Q, g.m, None, at_)
    o.data.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel())
    o.visible_shadow = False


cortinas()


def proa():
    """La punta de la barca, abajo y fuera de foco: solo dice desde dónde se mira."""
    g = G("madera")
    P = g.obj()
    veta = g.noise(P, 1.0, 6, 0.6, (14, 1.2, 14))
    c = g.mix(veta, rgb("#16110d"), rgb("#4a3626"))
    m = g.pbr(c, g.ramp(veta, 0.2, 0.8, 0.16, 0.5), g.bump(veta, 0.02, 0.8))
    rumbo = P0.GIRO - math.radians(E("RUMBO", 9))
    ts = np.linspace(0, 1, 15)
    linea = lambda t, s, out=0.0: Vector((s * (0.05 + out + 1.05 * t ** 0.62), 3.9 - 3.0 * t, -0.62 - 0.40 * t ** 0.8))
    V, Q = [], []
    for s in (-1, 1):
        for t in ts:                                       # regala: sección de tabla redondeada, y casco por debajo
            for o_, z_ in ((-0.06, -0.10), (-0.06, 0.0), (0.0, 0.025), (0.06, 0.0), (0.07, -0.09), (0.02, -0.14), (-0.10, -0.9)):
                V.append(tuple(linea(t, s, o_) + Vector((0, 0, z_))))
        b = len(V) - 7 * len(ts)
        for j in range(len(ts) - 1):
            Q += [(b + 7 * j + k, b + 7 * j + k + 1, b + 7 * j + k + 8, b + 7 * j + k + 7) for k in range(6)]
    n = len(V)                                             # la roda, que asoma sobre la regala
    for z in (-1.4, -0.54):
        V += [(-0.05, 3.80, z), (0.05, 3.80, z), (0.03, 4.02, z), (-0.03, 4.02, z)]
    Q += [(n, n + 1, n + 5, n + 4), (n + 1, n + 2, n + 6, n + 5), (n + 2, n + 3, n + 7, n + 6), (n + 3, n, n + 4, n + 7), (n + 4, n + 5, n + 6, n + 7)]
    o = mesh("proa", V, Q, m, 40)
    o.matrix_world = Matrix.Translation(CAM) @ Matrix.Rotation(-rumbo, 4, "Z") @ Matrix.Rotation(-P0.BALANCEO * 2, 4, "Y")


def gaviotas():
    m = G("gaviota").pbr(rgb("#cfd6d9"), 0.8)
    for j in range(15):
        c = Vector((rng.uniform(-120, 60), rng.uniform(-90, -20), rng.uniform(70, 135)))
        s, yaw, bank, flap = rng.uniform(1.3, 1.9), rng.uniform(0, 6.28), rng.normal() * 0.4, 0.2 + 0.35 * math.sin(7 * A.time + j * 2.1)
        half = [(0, .35, 0), (.55, .25, flap * .55), (1.25, -.05, flap * .75), (.55, -.12, flap * .55), (0, -.2, 0)]
        v = [(x * sx, y, z) for sx in (1, -1) for x, y, z in half] + [(0, .62, 0), (.1, .1, -.12), (-.1, .1, -.12), (0, -.62, 0.02), (0, .1, .1)]
        f = [(0, 1, 3, 4), (1, 2, 3), (5, 9, 8, 6), (6, 8, 7), (10, 11, 14), (10, 14, 12), (11, 13, 14), (12, 14, 13), (10, 12, 11), (11, 12, 13)]
        o = mesh("gaviota", v, f, m)
        o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(bank, 4, "Y") @ Matrix.Scale(s, 4)


gaviotas()
if "proa" not in SIN:
    proa()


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


if A.mira == "camara":
    DIANA = CAM.copy()
elif "," in A.mira:
    DIANA = Vector([float(v) for v in A.mira.split(",")])
else:
    i = int(A.mira)
    DIANA = MW[i] @ Vector((0, -P0.HONDO / 2, 0 if i == 9 else 88 - 44 * ALTURA[i]))         # el centro de lo que ya asoma
AX = (DIANA - LAMP).normalized()
az = math.radians(47)       # por dónde amanece
lamp("SUN", "luna", E("LUNA", 1.8), (0.50, 0.72, 1.0), aim=(0.12, -0.72, -0.66), angle=math.radians(1.2), specular_factor=0.25)
lamp("SUN", "alba", E("ALBA", 4.0) * A.dia, (1.0, 0.60, 0.34), aim=(-math.sin(az), -math.cos(az), -0.11), angle=math.radians(7), specular_factor=0.05)
lamp("SPOT", "haz", E("HAZ", 2.4e6), (0.78, 0.92, 1.0), LAMP + AX * 2.6, AX, spot_size=math.radians(A.abre), spot_blend=0.55, shadow_soft_size=0.35, volume_factor=E("HAZ_VOL", 18.0), specular_factor=0.4)
centro = Vector((-18, -30, 38)) - LAMP
lamp("SPOT", "falda", E("FALDA", 3.2e6) * A.todo, (0.72, 0.89, 1.0), LAMP + centro.normalized() * 2.6, centro, spot_size=math.radians(94), spot_blend=1.0, shadow_soft_size=0.6,
     volume_factor=0.12, specular_factor=0.15)
lamp("POINT", "linterna", E("LINTERNA", 9e3), (0.70, 0.90, 1.0), LAMP, shadow_soft_size=0.9, volume_factor=1.0, specular_factor=0.3)
# la luz que se derrama de la linterna sobre su propia torre y las rocas
lamp("POINT", "derrame", E("DERRAME", 9e4), (0.60, 0.82, 1.0), LAMP + Vector((-9, -9, 3)), shadow_soft_size=3.0, volume_factor=0.0, specular_factor=0.2)

# --- cielo
w = bpy.data.worlds.new("cielo")
scene.world = w
w.use_nodes = True
g = G(tree=w.node_tree)
bg = g.N["Background"]
rot = math.radians(E("CIELO_ROT", 59))
gen = g.node("TexCoord", "Generated")
env = g.N.new("ShaderNodeTexEnvironment")
src = f"{DAT}/evening_road_01_puresky/evening_road_01_puresky"
if not os.path.exists(src + "_4k_blender.exr"):         # a 4k: la GPU comparte la memoria del equipo
    im = bpy.data.images.load(src + "_8k.exr")
    im.scale(4096, 2048)
    im.file_format = "OPEN_EXR"
    im.save(filepath=src + "_4k_blender.exr")
    bpy.data.images.remove(im)
env.image = bpy.data.images.load(src + "_4k_blender.exr")
g.put(env.inputs[0], g.node("Mapping", 0, Vector=gen, Rotation=(0, 0, rot)))
dx, dy, dz = g.xyz(gen)
lado = g.sub(g.mul(dx, math.cos(az)), g.mul(dy, math.sin(az)))           # 0 hacia el alba
del_ = g.ramp(g.add(g.mul(dx, math.sin(az)), g.mul(dy, math.cos(az))), 0.0, 0.4)
def bulto(anch, alt, up=0.0):
    a, e = g.math("DIVIDE", lado, anch), g.math("DIVIDE", g.sub(dz, up), alt)
    return g.mul(del_, g.mul(g.math("EXPONENT", g.mul(g.mul(a, a), -1.0)), g.math("EXPONENT", g.mul(g.mul(e, e), -1.0))))
con = g.node("Gamma", 0, i0=env.outputs[0], i1=1.45)
gris = g.node("RGBToBW", 0, Color=con)
con = g.mix(0.8, con, g.join(gris, gris, gris))
sky = g.mix(1.0, con, g.mix(bulto(0.36, 0.10), (0.05, 0.17, 0.42, 1), (1.7, 0.80, 0.42, 1)), "MULTIPLY")
dark = g.ramp(dz, 0.05, 0.55, 1.0, 0.30)
glow = g.mul(bulto(0.42, 0.055), A.dia)
g.put(bg.inputs[0], g.vec("ADD", g.vec("MULTIPLY", sky, g.join(dark, dark, dark)), g.vec("MULTIPLY", g.join(glow, glow, glow), (5.5, 2.1, 0.70))))
bg.inputs[1].default_value = E("CIELO_EV", 0.24)

# --- bruma: volumen con el haz dentro, y rocío de verdad donde rompe el mar
if "volumen" not in SIN:
    im = bpy.data.images.new("orilla", len(gx), len(gy), float_buffer=True, is_data=True)
    px = np.ones((len(gy), len(gx), 4), np.float32)
    px[..., :3] = np.exp(-SH / 4.5)[..., None]
    im.pixels.foreach_set(px.ravel())
    im.pack()
    g = G("bruma")
    P = g.pos()
    x, y, z = g.xyz(P)
    P = g.vec("ADD", P, (A.time * 1.5, A.time * 0.6, 0))
    n = g.mul(g.noise(P, 0.014, 5, 0.62, (1, 1, 2.6)), g.add(0.5, g.noise(P, 0.05, 4, 0.65, (1, 1, 1.8))))
    low = g.math("EXPONENT", g.mul(g.math("MAXIMUM", z, 0.0), -1 / 16.0))
    dens = g.add(g.mul(g.ramp(n, 0.30, 0.62, 0.25, 1.0), 0.0016), g.mul(low, g.ramp(n, 0.38, 0.72, 0.0002, 0.0036)))
    t = g.N.new("ShaderNodeTexImage")
    t.image, t.extension = im, "EXTEND"
    g.put(t.inputs[0], g.join(g.math("DIVIDE", g.add(x, 261), 2.0 * len(gx)), g.math("DIVIDE", g.add(y, 331), 2.0 * len(gy)), 0.0))
    pl = g.ramp(g.noise(P, 0.085, 5, 0.68, (1, 1, 0.55)), 0.44, 0.72)
    alto = g.math("EXPONENT", g.mul(g.math("MAXIMUM", z, 0.0), -1 / 8.0))
    dens = g.add(dens, g.mul(g.mul(g.mul(t.outputs[0], pl), alto), E("ROCIO", 0.06)))
    cerca = g.ramp(g.vec("DISTANCE", g.pos(), tuple(CAM), "Value"), 8, 90, 0.15, 1.0)
    # junto a la lámpara la luz es tan densa que el haz saldría macizo: menos bruma allí, y jirones en todo él
    dl = g.vec("DISTANCE", g.pos(), tuple(LAMP), "Value")
    jiron = g.ramp(g.noise(P, 0.042, 6, 0.70, (1, 1, 1.7), 0.6), 0.36, 0.66, 0.30, 1.35)
    dens = g.mul(dens, g.mul(g.mul(g.ramp(dl, 4, 120, E("CERCA", 0.12), 1.0), g.ramp(dl, 140, 225, 1.0, 0.22)), g.mix(g.ramp(z, 14, 34), (1.0,) * 4, g.join(jiron, jiron, jiron))))
    vol = g.node("VolumePrincipled", 0, Color=rgb("#c3dbe8"), Density=g.mul(g.mul(dens, cerca), E("BRUMA", 0.8)), Anisotropy=0.0)
    g.L.new(vol, g.out.inputs["Volume"])
    a, b = Vector((-700, -420, -3)), Vector((700, 620, 170))
    c = [(x, y, zz) for zz in (a.z, b.z) for x, y in ((a.x, a.y), (b.x, a.y), (b.x, b.y), (a.x, b.y))]
    mesh("bruma", c, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], g.m)

# --- cámara y render
cam = bpy.data.cameras.new("cam")
cam.sensor_width, cam.lens = 36, P0.F * 36 / 1920
cam.clip_start, cam.clip_end = 0.3, 60000
if "foco" not in SIN:
    cam.dof.use_dof, cam.dof.focus_distance, cam.dof.aperture_fstop = True, 270, 0.7
co = bpy.data.objects.new("cam", cam)
r, u, f = (Vector(v) for v in P0.ejes())
co.matrix_world = Matrix.Translation(CAM) @ Matrix((r, u, -f)).transposed().to_4x4()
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
scene.view_settings.exposure = E("EXPO", 0.0)
R.engine = "BLENDER_EEVEE"
e = scene.eevee
e.taa_render_samples = A.samples
e.use_raytracing = "trazado" not in SIN
e.clamp_surface_direct, e.clamp_surface_indirect = 3.0, 3.0
e.ray_tracing_options.resolution_scale = "2"
e.use_volumetric_shadows = True
e.volumetric_start, e.volumetric_end = 4, 900
e.volumetric_tile_size, e.volumetric_samples, e.volumetric_shadow_samples = "4", 160, 32
e.shadow_pool_size = "1024"
scene.world.use_sun_shadow = False

if "brillo" not in SIN:
    t = bpy.data.node_groups.new("comp", "CompositorNodeTree")
    t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = t
    rl, gl, out = t.nodes.new("CompositorNodeRLayers"), t.nodes.new("CompositorNodeGlare"), t.nodes.new("NodeGroupOutput")
    for k, v in (("Type", "Bloom"), ("Threshold", 1.3), ("Strength", 0.22), ("Size", 0.42), ("Quality", "High")):
        gl.inputs[k].default_value = v
    t.links.new(rl.outputs[0], gl.inputs[0])
    t.links.new(gl.outputs[0], out.inputs[0])
print("PLIEGUE", np.percentile(at["pliegue"], [50, 80, 90, 95, 99]).round(2), "ALTURA", np.percentile(at["cresta"], [1, 50, 99]).round(2), "OJOS", round(CAM.z, 2))
print(f"MONTAJE {time.perf_counter() - T0:.2f}", flush=True)
if A.guarda:
    bpy.ops.wm.save_as_mainfile(filepath=A.guarda)
    sys.exit(0)
R.filepath = f"{OUT}/{A.name}.png"
t1 = time.perf_counter()
bpy.ops.render.render(write_still=True)
print(f"FOTOGRAMA 0 {time.perf_counter() - t1:.3f}", flush=True)
