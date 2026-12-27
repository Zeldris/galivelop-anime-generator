"""PROTOTIPO (GVAG-36), para tirar: la intro desde una barca, «el nombre es la costa», en mármol.

blender.sh NOMBRE TOPE escena.py [--scale 50] [--samples 64] ...   Unidades: metros. Las medidas del plano, en plano.py.

Mandos para el vídeo: --time (segundos: mar, bruma, gaviotas), --alturas (diez valores, G A L I V E L O P y el punto: 0 hundida, 1 fuera),
--agua (cuánta agua le cae a cada una), --mira (a qué apunta la lámpara: número de pieza, «camara» o x,y,z), --abre (grados del haz),
--todo (luz general de la lámpara), --barca (x, y, giro, alza, balanceo; la altura la pone la ola).
Una serie: --serie 0,12.2,12 (de, a, por segundo) saca esos mandos de guion.py y hace todos los fotogramas en un solo proceso; lo fijo se monta una vez
y los que ya estén en la carpeta no se repiten. --guion 7.5 hace uno solo."""
import argparse
import math
import os
import sys
import time

T0 = time.perf_counter()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix, Vector

ap = argparse.ArgumentParser()
ap.add_argument("--name", default="fija")
ap.add_argument("--scale", type=float, default=50)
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
ap.add_argument("--serie", default="", help="de,a,fotogramas por segundo; los mandos, de guion.py")
ap.add_argument("--guion", default="", help="segundos sueltos de guion.py, separados por comas")
ap.add_argument("--logo", default="celeste", help="celeste o piedra")
ap.add_argument("--bruma", default="", help="con --guion: repite cada segundo con estos ajustes de bruma, tesela:capas:sombras separados por comas")
ap.add_argument("--minutos", type=float, default=0, help="con --serie: a partir de estos minutos no empieza otro fotograma y sale con código 10 si quedan; 0, sin tope")
ap.add_argument("--limpia", default="", help="quita el grano con OpenImageDenoise en el compositor: color (solo la imagen) o guia (además, normal y color de lo que se ve)")
ap.add_argument("--obturador", default="", help="desenfoque de movimiento: grados:pasos:fotogramas por segundo, p. ej. 180:8:24; reparte las muestras entre los pasos")
ap.add_argument("--guarda", default="", help="guarda la Escena en este .blend y no renderiza")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
SIN = set(A.sin.split(","))
OUT, DAT = os.environ["GVAG_OUT"], os.environ["GVAG_DATOS"]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
import aves
import mar
import ola
import plano as P0
import torre
from nodos import G, rgb

CAM0 = P0.CAM.copy()
E = lambda k, d: float(os.environ.get(k, d))


def mandos_fija():
    """Los mandos de la línea de órdenes, con la misma forma que los de guion.py."""
    m = dict(t=A.time, alturas=[float(v) for v in A.alturas.split(",")], agua=[float(v) for v in A.agua.split(",")], abre=A.abre, todo=A.todo, dia=A.dia, logo=1.0,
             barca=[float(v) for v in A.barca.split(",")] if A.barca else [*CAM0[:2], *(math.degrees(v) for v in (P0.GIRO, P0.ALZA, P0.BALANCEO))])
    m["empuje"] = [1.0 if ag >= 0.8 and 0.03 < h < 0.97 else 0.0 for ag, h in zip(m["agua"][:9], m["alturas"])]
    m["mira"] = A.mira if A.mira == "camara" else [float(v) for v in A.mira.split(",")]
    return m


# --- lo que cambia con el tiempo dentro de los materiales: nodos de valor que se ponen al día en cada fotograma
VIVO = {}


def vivo(g, k, f=1.0):
    n = g.N.new("ShaderNodeValue")
    VIVO.setdefault(k, []).append((n.outputs[0], f))
    return n.outputs[0]


def pon_vivo(k, v):
    for s, f in VIVO.get(k, ()):
        s.default_value = v * f


def cambia(o, me):
    """Malla nueva para un objeto de cada fotograma; la vieja se libera, que la memoria no puede crecer."""
    vieja, o.data = o.data, me.data
    bpy.data.objects.remove(me)
    bpy.data.meshes.remove(vieja)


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
    base = g.mix(g.ramp(g.noise(q, 0.055, 5, 0.6), 0.30, 0.70), rgb("#e9e5dc"), rgb("#cdc8be"))      # el blanco no es uno solo
    c = g.mix(vv, base, rgb("#454c56"))
    # la piedra de verdad: escaneos de mármol, solo su claroscuro
    p1, p2 = g.vec("MULTIPLY", P, (1 / 27,) * 3), g.vec("MULTIPLY", P, (1 / 11.0,) * 3)
    d1 = g.node("RGBToBW", 0, Color=g.image(tex("marble_cliff_05", "diff"), p1, False))
    d2 = g.node("RGBToBW", 0, Color=g.image(tex("marble_rock_02", "diff"), p2, False))
    raw = g.attr("bruto")
    k = g.mix(raw, g.join(*[g.ramp(d2, 0.10, 0.55, 0.62, 1.10)] * 3), g.join(*[g.ramp(d1, 0.08, 0.42, 0.45, 1.12)] * 3))
    c = g.mix(1.0, c, k, "MULTIPLY")
    t = g.add(0.74, g.mul(tono, 0.26))
    c = g.mix(1.0, c, g.join(t, t, g.add(0.02, t)), "MULTIPLY")
    c = g.mix(g.mul(g.ramp(g.noise(P, 0.06, 5, 0.7), 0.46, 0.72), 0.55), c, rgb("#a18d6e"))        # pátina de óxido
    lluvia = g.mul(g.ramp(g.noise(P, 1.0, 6, 0.66, (0.55, 0.55, 0.030)), 0.50, 0.72), g.ramp(g.noise(P, 0.05, 3), 0.38, 0.62))
    c = g.mix(g.mul(lluvia, 0.50), c, rgb("#5b5a55"))                         # churretes de años de lluvia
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
    rip = g.add(g.noise(P2, 0.55, 3, 0.5, (1.0, 2.0, 1)), g.add(g.mul(g.noise(P2, 3.2, 3, 0.6, (1, 1.7, 1)), g.ramp(far, 28, 7, 0.0, 0.25)),
                                                              g.mul(g.noise(P2, 14.0, 3, 0.6, (1, 1.5, 1)), g.ramp(far, 26, 6, 0.0, 0.05))))
    hgt = g.add(rip, g.mul(foam, 0.6))
    nrm = g.bump(hgt, 0.42, g.mul(g.ramp(far, 420, 30, 0.14, 1.0), 0.8))
    deep = g.mix(g.ramp(crest, 0.4, 2.4), rgb("#030d14"), rgb("#0c4152"))
    c = g.mix(foam, deep, rgb("#d3dee2"))
    rough = g.math("MAXIMUM", g.ramp(far, 5, 50, 0.24, E("MAR_ROMO", 0.50)), g.mul(foam, 0.85))
    return g.pbr(c, rough, nrm, IOR=1.333)


def granito(name, fila=0.0, ancho=1.15, claro="#a89f8e", oscuro="#6d675c"):
    """Granito de sillares, viejo y mojado. Las hiladas van en el plano de cada cara, así que los sillares doblan las esquinas; fila = 0, piedra lisa de marcos y cornisas."""
    g = G(name)
    P = g.pos()
    x, y, z = g.xyz(P)
    n = g.geo("True Normal")
    nx, ny, nz = g.xyz(n)
    grande, grano = g.noise(P, 0.16, 5, 0.62), g.noise(P, 5.5, 5, 0.75)
    c = g.mix(g.ramp(grande, 0.30, 0.70), rgb(claro), rgb(oscuro))
    c = g.mix(g.mul(g.ramp(g.noise(P, 0.45, 4, 0.6), 0.45, 0.75), 0.45), c, rgb("#8d7759"))      # ocres del liquen y del hierro
    k = g.ramp(grano, 0.25, 0.75, 0.78, 1.16)
    c = g.mix(1.0, c, g.join(k, k, k), "MULTIPLY")
    h = g.add(g.mul(grano, 0.35), g.add(g.mul(g.noise(P, 1.3, 6, 0.66), 0.5), g.mul(g.image(tex("dark_rock", "disp"), g.vec("MULTIPLY", P, (.3, .3, .3))), 0.35)))
    if fila:
        largo = g.math("SQRT", g.add(g.add(g.mul(nx, nx), g.mul(ny, ny)), 1e-5))
        a = g.math("DIVIDE", g.sub(g.mul(g.sub(y, FARO.y), nx), g.mul(g.sub(x, FARO.x), ny)), largo)
        tuerce = g.mul(g.sub(g.noise(P, 0.8, 3), 0.5), 0.05)
        q = g.join(g.add(a, g.add(tuerce, 40.0)), g.add(z, tuerce), 0.0)
        kw = dict(Scale=1.0, Mortar_Smooth=0.6, Brick_Width=ancho, Row_Height=fila)
        b1 = g.node("TexBrick", None, dict(offset=0.5, squash=0.72, squash_frequency=3), Vector=q, Color1=(0.62, 0.62, 0.62, 1), Color2=(1.18, 1.18, 1.18, 1), Mortar=(0.42, 0.42, 0.42, 1), Mortar_Size=0.022, **kw)
        c = g.mix(1.0, c, g.mix(0.85, (1, 1, 1, 1), b1.outputs["Color"]), "MULTIPLY")
        h = g.add(h, g.add(g.mul(g.sub(1.0, b1.outputs["Fac"]), 0.9), g.mul(g.node("RGBToBW", 0, Color=b1.outputs["Color"]), 0.5)))
    # churretes de lluvia bajo cornisas y alféizares, y el pie, verde y mojado
    ch = g.mul(g.ramp(g.noise(P, 1.0, 6, 0.65, (1.5, 1.5, 0.07)), 0.48, 0.72), g.ramp(g.noise(P, 0.22, 3), 0.35, 0.6))
    c = g.mix(g.mul(ch, 0.62), c, rgb("#2f302c"))
    pie = g.ramp(g.add(z, g.mul(g.sub(g.noise(P, 0.5, 5, 0.65), 0.5), 6)), 7.0, 1.5)
    c = g.mix(g.mul(pie, 0.75), c, rgb("#1c2219"))
    arriba = g.ramp(nz, 0.5, 0.9)
    c = g.mix(g.mul(arriba, 0.5), c, rgb("#4b4c40"))                          # musgo y polvo en lo que mira al cielo
    return g.pbr(c, g.math("MINIMUM", g.ramp(ch, 0, 1, 0.78, 0.45), g.ramp(pie, 0, 1, 1.0, 0.28)), g.bump(h, 0.07, 0.9), Specular_IOR_Level=0.35)


def hierro_mat():
    g = G("hierro")
    P = g.pos()
    r = g.ramp(g.noise(P, 1.6, 7, 0.72), 0.50, 0.68)
    return g.pbr(g.mix(r, rgb("#141c21"), rgb("#5a3420")), g.ramp(r, 0, 1, 0.30, 0.75), g.bump(g.noise(P, 6.0, 6, 0.7), 0.02, 0.8), Metallic=0.35)


M = {"marmol": marmol(), "roca": roca(), "torre": granito("torre", 0.46), "muro": granito("muro", 0.62, 1.5, "#8b8577", "#57534a"), "sillar": granito("sillar", 0.0, 1.0, "#b5ac9b", "#7f786b"), "hierro": hierro_mat(),
     "baranda": hierro_mat(), "vidrio": G("vidrio").pbr(rgb("#0a1118"), 0.12, Specular_IOR_Level=0.6), "cupula": G("cupula").pbr(rgb("#8d9694"), 0.42, Metallic=0.5),
     "ventana": G("ventana").emit(rgb("#ffb468"), 7.0), "lente": G("lente").emit(rgb("#e6f5ff"), 90.0),
     "cristal": G("cristal", blended=True).add_light(rgb("#bfe6f7"), 0.10)}

# --- letras y punto: una pieza cada una, con su altura
Z = np.load(os.environ["GVAG_ROCAS"])
shoreline, PIEZA, MW, OBJ, CORTE, BLOQUES = [], {}, {}, {}, {}, []
ISLOTE = []


def orilla(k, mw):
    """La línea de agua de una pieza, esté a la altura que esté: de ahí salen espuma y rociones."""
    if k not in CORTE:                                     # ordenada por altura, el corte es un trozo seguido
        V = Z[f"v{k}"]
        CORTE[k] = V[np.argsort(V[:, 2])]
    V, M3 = CORTE[k], np.array(mw.to_3x3())
    e, tz = M3[2, 2], mw.translation.z
    a, b = np.searchsorted(V[:, 2], [(-0.4 - tz) / e, (1.0 - tz) / e])
    W = V[a:b] @ M3.T + np.array(mw.translation)
    return np.unique(np.round(W[:, :2] / 1.2), axis=0) * 1.2


def crea(i, k, seco=False):
    if seco or k not in PIEZA:
        o = mesh(f"pieza{k}", Z[f"v{k}"], Z[f"q{k}"], M["marmol"], 180, {"grieta": Z[f"c{k}"], "bruto": Z[f"r{k}"], "surco": Z[f"s{k}"], "nivel": Z[f"v{k}"][:, 2] + (70 if k == 9 or seco else 0)})
        if not seco:
            PIEZA[k] = o.data
    else:
        o = bpy.data.objects.new(f"pieza{k}", PIEZA[k])
        scene.collection.objects.link(o)
    r = np.random.default_rng(50 + i)
    o.color = (r.random(), 0.0 if seco else r.random(), r.uniform(0.15, 0.95) if i != 9 else 1.0, 0.4)
    return o


def donde(x, y, z, a, esc=1.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((*((esc,) * 3 if np.isscalar(esc) else esc), 1))


for i, l in enumerate(P0.LETRAS):
    OBJ[i] = crea(i, i)
    x, y, a = P0.sitio(l["x"])
    r = np.random.default_rng(900 + i)
    for j in range(3):                                     # bloques de mármol caídos al pie, que suben con su letra
        u, e = r.uniform(-0.6, 0.6) * l["ancho"], r.uniform(0.35, 0.85)
        k = 10 + int(r.integers(4))
        mw = donde(x + u, y - P0.HONDO / 2 - r.uniform(2, 9), -3.2 * e - r.uniform(0.5, 2.0), r.uniform(0, 6.28), e)
        BLOQUES.append((i, crea(20 + 3 * i + j, k), mw, orilla(k, mw)))
OBJ[9], OBJ["calzo"] = crea(9, 9), crea(60, 10, True)


def coloca(altura, agua):
    """Cada letra a su altura; la piedra redonda y su calzo, con ellas."""
    for i, l in enumerate(P0.LETRAS):
        x, y, a = P0.sitio(l["x"])
        MW[i] = donde(x, y, -(1 - altura[i]) * 88.0, a)
        if i == 3:
            MW[9] = donde(x, y, P0.PUNTO_Z - (1 - altura[9]) * 112.0, a + math.radians(-7))    # el punto se vuelve un poco hacia la barca
            ca, sa = math.cos(a), math.sin(a)              # el calzo: lo que la sostiene
            OBJ["calzo"].matrix_world = donde(x - 0.4 * ca - 0.5 * sa, y - 0.4 * sa + 0.5 * ca, P0.BASE + P0.FUSTE - 1.0 - (1 - altura[3]) * 88.0, 0.25, (0.20, 0.36, 0.80))
    for i in range(10):
        OBJ[i].matrix_world = MW[i]
        OBJ[i].color[3] = agua[i]
    for i, o, mw, _ in BLOQUES:
        o.matrix_world = Matrix.Translation((0, 0, -20 * (1 - altura[i]))) @ mw
    if "logo" in OBJ:
        OBJ["logo"].matrix_world = MW[9]


def logo():
    """Las tres líneas del SVG, exactas, en el fondo del surco."""
    g = G("esmalte")
    P = g.obj()
    v = g.ramp(g.noise(P, 0.5, 6, 0.65), 0.25, 0.75, 0.80, 1.12)
    col = g.mix(1.0, rgb(os.environ.get("ESMALTE", "#000a10")), g.join(v, v, v), "MULTIPLY")
    p = g.node("BsdfPrincipled", None, Base_Color=col, Roughness=0.45, Specular_IOR_Level=0.04, Emission_Color=LUZ_AZUL, Emission_Strength=g.mul(v, vivo(g, "logo", float(os.environ.get("AZUL", "0.8")))),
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
    OBJ["logo"] = o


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
                ISLOTE.append((x + a * c - b * d, y + a * d + b * c))
    return o


# el islote del faro: roca negra alrededor de la plataforma, baja por donde se la ve
_r = np.random.default_rng(77)
for j_, (der, fondo, z, size, rot, k, sz) in enumerate(((-13, -5, -2.4, 14, 20, 2, .9), (-9, -12, -2.2, 12, 200, 1, .8), (0, -15, -2.0, 11, -30, 2, .7), (8, -13, -2.0, 13, 70, 1, .85), (14, -6, -2.0, 15, 120, 2, 1.0),
                                                        (-15, 6, -1.8, 15, 260, 1, 1.0), (18, 4, -2.0, 19, 10, 2, 1.15), (0, 13, -1.5, 22, 150, 1, 1.0), (24, -3, -2.6, 12, 300, 1, .9), (-20, -4, -2.6, 8, 40, 1, .8))):
    put(k, FARO.x + der * torre._der[0] + fondo * torre._fondo[0], FARO.y + der * torre._der[1] + fondo * torre._fondo[1], z, size, rot, sz)


# --- faro
def lathe(name, prof, m, at=FARO, seg=128, smooth=35):
    v = [(at.x + r * math.sin(i / seg * math.tau), at.y - r * math.cos(i / seg * math.tau), z) for r, z in prof for i in range(seg)]
    f = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(len(prof) - 1) for i in range(seg)]
    return mesh(name, v, f, m, smooth)


L0 = P0.LAMPARA_Z
_junta = {}
for n_, V_, F_, m_, canto in torre.piezas():              # una malla por material: son cientos de piezas
    V, F = _junta.setdefault((m_, canto), ([], []))
    F += [tuple(i + len(V) for i in f) for f in F_]
    V += [tuple(p) for p in V_]
for (m_, canto), (V, F) in _junta.items():
    o = mesh(f"torre_{m_}", V, F, M[m_], canto)
    o.visible_shadow = m_ != "baranda"                    # la reja partiría el haz en rayas que bailan
glass = lathe("cristal", [(torre.RL, torre.GAL), (torre.RL, torre.CRISTAL)], M["cristal"], seg=40)
lens = lathe("lente", [(0.05, L0 - 0.72)] + [(0.40 + 0.24 * math.sin((i + .5) / 16 * math.pi) + 0.04 * (i % 2), L0 - 0.70 + i * 0.0875) for i in range(17)] + [(0.05, L0 + 0.72)], M["lente"], seg=48)
glass.visible_shadow = lens.visible_shadow = False


# --- la costa: acantilados lejanos detrás del faro cuando la barca llega; desde el encuadre final quedan fuera, a la derecha
def acantilados():
    n, m, r = 1100, 130, ola.ruido
    u = np.linspace(0, 1, n)
    k = [(0, .12, .3, .55, .8, 1), (760, 560, 400, 330, 270, 190), (6, -100, -190, -290, -420, -640), (8, 46, 72, 96, 112, 90)]        # de la punta que se pierde a la izquierda al macizo de la derecha
    x, y, h = (np.interp(u, k[0], v) for v in k[1:])
    s = np.cumsum(np.hypot(np.gradient(x), np.gradient(y)))
    h = h * (0.62 + 0.55 * r(s / 90, 0 * s + 2.2) + 0.28 * r(s / 27, 0 * s + 6.1, 1) + 0.12 * r(s / 8, 0 * s + 1.7, 2) + 0.05 * r(s / 3, 0 * s + 4.7, 3))
    fx, fy = -np.gradient(y), np.gradient(x)
    l = np.hypot(fx, fy)
    fx, fy = -np.abs(fx / l), np.where(fx > 0, -1, 1) * fy / l                       # hacia el mar
    P = np.array([(-6, -.08), (0, .02), (5, .20), (9, .40), (13, .58), (19, .74), (30, .88), (48, .97), (80, 1.02), (130, .9), (200, .5)])
    j = np.linspace(0, 10, m)
    at, al = np.interp(j, range(11), P[:, 0]), np.interp(j, range(11), P[:, 1])
    S, J = np.meshgrid(s, j)
    Z0 = al[:, None] * h
    # el relieve se mide en metros a lo largo y a lo alto: con el alto en filas salían pliegues de cortina de arriba abajo
    a = 9 * (r(S / 40, Z0 / 33, 1) - .5)
    B = Z0 + 0.22 * S + a                                                            # los estratos, inclinados y algo torcidos
    capa = r(B / 9, S / 160, 2)
    risco = 1 - np.abs(2 * r((S + a) / 31, (Z0 + 0.5 * a) / 24, 3) - 1)
    d = 34 * (r(S / 85, Z0 / 95, 3) - .5) + 17 * (risco - .5) + 9 * (capa - .5) + 7 * (r(S / 9, Z0 / 8, 1) - .5) + 3.5 * (r(S / 3.7, Z0 / 3.1, 2) - .5)
    at = at[:, None] + d * np.clip(1.25 - al[:, None], .25, 1)
    zz = Z0 + (6 * (r(S / 13, at / 11, 0) - .5) + 2.5 * (r(S / 4.1, at / 4.7, 1) - .5)) * (al[:, None] > 0.1)
    V = np.stack([x - fx * at, y - fy * at, zz], -1).reshape(-1, 3)
    i = np.arange(m * n).reshape(m, n)
    o = mesh("costa", V, np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), M["roca"], 50)
    o.visible_shadow = False


acantilados()

# --- mar
gx, gy = np.arange(-260, 262, 2.0), np.arange(-330, 122, 2.0)
LEJOS = 60.0                                      # más allá, la orilla ya no cuenta


def distancia(p):
    """Distancia de cada casilla de la rejilla al más cercano de estos puntos, hasta LEJOS."""
    out = np.full((len(gy), len(gx)), LEJOS, np.float32)
    if len(p):
        i0, i1 = np.searchsorted(gx, [p[:, 0].min() - LEJOS, p[:, 0].max() + LEJOS])
        j0, j1 = np.searchsorted(gy, [p[:, 1].min() - LEJOS, p[:, 1].max() + LEJOS])
        px, py = p[:, 0].astype(np.float32), p[:, 1].astype(np.float32)
        dx2 = (gx[i0:i1, None].astype(np.float32) - px) ** 2
        for j in range(j0, j1):
            out[j, i0:i1] = np.sqrt((dx2 + (np.float32(gy[j]) - py) ** 2).min(1))
    return np.minimum(out, LEJOS)


ISLOTE = np.unique(np.round(np.array(ISLOTE), 1), axis=0)
D_ISLOTE, D_PIEZA, SH = distancia(ISLOTE), {}, None


def costa(altura):
    """Distancia a la piedra más cercana. La de una letra que empieza a asomar crece poco a poco, para que su espuma no salga de golpe."""
    global SH
    SH = D_ISLOTE.copy()
    for i in range(9):
        k = round(altura[i], 4)
        if k <= -0.02:
            continue
        if D_PIEZA.get(i, (None,))[0] != k:
            p = [orilla(i, MW[i])] + [q for n, _, _, q in BLOQUES if n == i and k > 0.97]
            D_PIEZA[i] = k, distancia(np.concatenate(p))
        np.minimum(SH, D_PIEZA[i][1] + 40 * (1 - min(max((k + 0.02) / 0.25, 0), 1)), out=SH)


def shore(X, Y):
    u, v = np.clip((X + 260) / 2, 0, len(gx) - 1.01), np.clip((Y + 330) / 2, 0, len(gy) - 1.01)
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    s = (SH[j, i] * (1 - a) + SH[j, i + 1] * a) * (1 - b) + (SH[j + 1, i] * (1 - a) + SH[j + 1, i + 1] * a) * b
    out = np.maximum(np.abs(X) - 260, 0) + np.maximum(Y - 120, 0) + np.maximum(-330 - Y, 0)
    cerca = np.clip(1 - np.hypot(X - FARO.x, Y - FARO.y) / 30, 0, 1)      # el islote, con menos espuma que el nombre
    return ((s + out) * (1 + 3.0 * cerca)).astype(np.float32)


frente = lambda X: -P0.CURVA * np.clip(X / (P0.LARGO / 2), -1.6, 1.6) ** 2 - P0.HONDO / 2
MAR = mar_mat()
CAM, FILAS = Vector(P0.CAM), (1150, 1100) if A.scale > 60 else (800, 640) if A.scale > 40 else (620, 480)


def ojos(b, t):
    """La cámara, donde diga la barca. Sin altura dada, la pone la ola que hay debajo."""
    global CAM
    P0.CAM[:2] = b[:2]
    P0.GIRO, P0.ALZA, P0.BALANCEO = (math.radians(v) for v in b[2:5])
    P0.CAM[2] = b[5] if len(b) > 5 else E("OJOS", 2.7) + float(mar.campo(*np.array([[[b[0]]], [[b[1]]]], np.float32), np.array([[0.4]], np.float32), t, shore, frente)[0][0, 0])
    CAM = Vector(P0.CAM)


def pon_mar(t, empuje):
    r, u, f = P0.ejes()                                    # el abanico cubre las esquinas de abajo, por mucho que se mire hacia arriba
    esq = [f + r * sx * 0.8 - u * 0.45 for sx in (-1, 1)]
    medio = max(abs(math.remainder(math.atan2(e[0], e[1]) - P0.GIRO, math.tau)) for e in esq) + 0.05
    V, Q, at = mar.malla(P0.CAM, P0.GIRO, t, shore, frente, rows=FILAS[0], cols=FILAS[1], medio=max(medio, math.radians(43)))
    for i, k in enumerate(empuje):                         # la letra que rompe la superficie levanta el agua
        if k > 0.01 and A.serie + A.guion:
            c, w = MW[i].translation, P0.LETRAS[i]["ancho"] / 2
            d = np.hypot(np.maximum(np.abs(V[:, 0] - c.x) - w * 0.6, 0), V[:, 1] - c.y)
            V[:, 2] += 5.0 * k * np.exp(-(d / 17) ** 2)
            at["rompe"] = np.maximum(at["rompe"], k * np.exp(-(d / 24) ** 2))
    if "mar" not in OBJ:
        OBJ["mar"] = mesh("mar", V, Q, MAR, 180, at)
        OBJ["mar"].visible_shadow = False
        return at
    me = OBJ["mar"].data
    me.vertices.foreach_set("co", V.ravel())
    for k, v in at.items():
        me.attributes[k].data.foreach_set("value", v)
    me.update()
    return at


# --- la ola del final (ola.py): la cinta, sus rociones y la espuma que tapa la cámara. Nada de esto existe antes de su hora
def ola_mat():
    """Agua oscura y mojada, con la espuma en vetas y encaje que suben por la pared, y la luz a través de la cresta."""
    g = G("ola")
    esp, luz, hueco = g.attr("espuma"), g.attr("luz"), g.attr("hueco")
    P = g.join(g.attr("du"), g.attr("dw"), 0.0)
    tuerce = lambda sc, k, d=3.0: g.node("VectorMath", 0, _set=dict(operation="SCALE"), i0=g.vec("SUBTRACT", g.node("TexNoise", "Color", i0=P, Scale=sc, Detail=d), (0.5, 0.5, 0.5)), Scale=k)
    q = g.vec("ADD", g.vec("ADD", P, tuerce(0.018, 32.0)), tuerce(0.11, 3.0))
    c = g.vec("ADD", P, tuerce(0.05, 9.0))                                    # la espuma menuda, sin hebras: con la torsión de las vetas parecía pelo o mármol
    vetas = g.noise(q, 1.0, 9, 0.68, (0.13, 0.020, 1.0))                     # jirones largos, en el sentido en que corre el agua
    red = [g.ramp(g.node("TexVoronoi", "Distance", dict(feature="DISTANCE_TO_EDGE"), Vector=g.vec("MULTIPLY", q, (1.0, 0.34, 1.0)), Scale=s), 0.0, 0.32) for s in (0.11, 0.34, 1.1)]
    encaje = g.add(g.mul(red[0], g.add(0.4, g.mul(red[1], 0.6))), g.mul(red[2], 0.22))
    pat = g.add(g.mul(vetas, 1.05), g.mul(encaje, 0.38))
    fino = g.noise(c, 0.9, 9, 0.76, (1.0, 0.7, 1.0))
    medio = g.noise(c, 0.17, 6, 0.62, (1.0, 0.6, 1.0))
    poro = g.add(*[g.mul(g.ramp(g.node("TexVoronoi", "Distance", dict(feature="DISTANCE_TO_EDGE"), Vector=c, Scale=e_), 0.32, 0.02), k_) for e_, k_ in ((0.42, 0.55), (1.35, 0.45))])
    manga = g.mul(g.sub(g.noise(q, 1.0, 4, 0.6, (0.045, 0.010, 1.0)), 0.5), 0.9)          # la espuma se derrama de la cresta a lenguas, no en franja
    x = g.add(manga, g.add(g.sub(g.mul(esp, 1.20), pat), g.mul(g.sub(fino, 0.5), 0.55)))
    velo = g.ramp(x, -0.32, 0.30)                                            # burbujas bajo la superficie: aclaran el agua sin taparla
    foam = g.mul(g.ramp(x, 0.0, 0.42), g.ramp(fino, 0.25, 0.6, g.ramp(esp, 0.6, 1.0, 0.25, 0.8), 1.0))
    foam = g.mul(foam, g.add(0.55, g.mul(poro, g.ramp(esp, 0.6, 1.0, 0.55, 0.45))))
    agua = g.mix(g.mul(velo, 0.55), g.mix(luz, rgb("#020a10"), rgb("#0b3f4d")), rgb("#28535f"))
    # de cerca se ve lo que es: encaje, con agua oscura entre hebra y hebra, estirado por donde corre
    qe = g.vec("MULTIPLY", g.vec("ADD", P, g.vec("ADD", tuerce(0.05, 11.0, 5.0), tuerce(0.31, 2.2, 4.0))), (1.0, 0.55, 1.0))
    hebra = [g.ramp(g.node("TexVoronoi", "Distance", dict(feature="DISTANCE_TO_EDGE"), Vector=qe, Scale=e_), a_, 0.0) for e_, a_ in ((0.10, 0.30), (0.31, 0.30), (0.95, 0.34))]
    enc = g.math("MINIMUM", g.add(g.mul(hebra[0], 0.55), g.add(g.mul(hebra[1], 0.55), g.add(g.mul(hebra[2], 0.35), g.mul(g.ramp(medio, 0.42, 0.68), 0.75)))), 1.0)
    foam = g.mul(foam, g.sub(1.0, g.mul(vivo(g, "encaje"), g.sub(1.0, enc))))
    blanca = g.mix(g.ramp(g.add(g.mul(hueco, 0.16), g.add(g.mul(vetas, 0.24), g.add(g.mul(fino, 0.55), g.mul(medio, 0.50)))), 0.45, 0.95), rgb("#5f818f"), rgb("#e4edf0"))
    # la cara, tersa: ondas alargadas y rizo fino; la espuma, casi sin relieve
    hgt = g.add(g.mul(g.noise(q, 1.0, 4, 0.5, (0.10, 0.035, 1)), 2.2), g.add(g.mul(g.noise(c, 0.45, 4, 0.55), 0.35), g.mul(g.mul(foam, vivo(g, "ola_relieve")), g.add(g.mul(fino, 0.6), g.mul(medio, 1.6)))))
    pasa = g.mix(foam, g.mix(luz, g.mix(velo, (0, 0, 0, 1), rgb("#123b48")), rgb("#1f8fa0")), rgb("#8fb0bd", 0.5))
    p = g.node("BsdfPrincipled", None, Base_Color=g.mix(foam, agua, blanca), Roughness=g.ramp(foam, 0, 1, 0.13, 0.75), Normal=g.bump(hgt, 1.0, 0.75), IOR=1.333,
               Emission_Color=pasa, Emission_Strength=g.add(E("OLA_LUZ", 0.10), g.mul(foam, vivo(g, "hierve"))))
    g.L.new(p.outputs[0], g.out.inputs[0])
    return g.m


def velo_mat():
    """La espuma sobre la cámara: crece por manchas hasta no dejar huecos."""
    g = G("velo", blended=True)
    u, v, _ = g.xyz(g.node("UVMap", 0))
    z = vivo(g, "velo_zoom")
    P = g.join(g.mul(g.mul(g.sub(u, 0.5), 1.78), z), g.mul(g.sub(v, 0.35), z), vivo(g, "t", 0.5))
    w = g.node("VectorMath", 0, _set=dict(operation="SCALE"), i0=g.node("TexNoise", "Color", i0=P, Scale=1.6, Detail=5.0), Scale=0.5)
    q = g.vec("ADD", P, w)
    n = g.add(g.mul(g.noise(q, 2.2, 10, 0.68), 0.75), g.mul(v, 0.30))                          # de arriba abajo: por donde llega el frente
    a = g.ramp(g.add(n, g.sub(g.mul(vivo(g, "velo"), 1.15), 0.56)), 0.18, 0.62)
    burbuja = [g.ramp(g.node("TexVoronoi", "Distance", dict(feature="DISTANCE_TO_EDGE"), Vector=q, Scale=s), 0.0, 0.22) for s in (5.0, 13.0)]
    b = g.ramp(g.sub(g.add(g.mul(g.noise(q, 5.0, 12, 0.80), 1.5), -0.06), g.add(g.mul(burbuja[0], 0.01), g.mul(burbuja[1], 0.025))), 0.44, 0.88)
    luz = g.node("Emission", Color=g.mix(b, rgb("#b4cad4"), rgb("#ffffff")), Strength=g.ramp(b, 0, 1, 1.0, 3.6))
    g.L.new(g.node("MixShader", 0, i0=a, i1=g.node("BsdfTransparent"), i2=luz), g.out.inputs[0])
    return g.m


def pon_ola(t):
    V, Q, at = ola.malla(P0.CAM, P0.GIRO, t)
    vacia = [(0, 0, -50), (1, 0, -50), (0, 1, -50)], [(0, 1, 2)]
    if "ola" not in OBJ:
        OBJ["ola"] = mesh("ola", V, Q, ola_mat(), 180, at)
        for k, m in (("ola_fichas", rocion_mat(True)), ("ola_gotas", bpy.data.materials["gota"])):
            OBJ[k] = mesh(k, *vacia, m)
            OBJ[k].visible_shadow = False
        OBJ["velo"] = mesh("velo", np.array([(-.95, -.55, 0), (.95, -.55, 0), (.95, .55, 0), (-.95, .55, 0)]), np.array([[0, 1, 2, 3]]), velo_mat())
        OBJ["velo"].data.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([0, 0, 1, 0, 1, 1, 0, 1], np.float32))
        OBJ["velo"].visible_shadow = False
        lamp("SUN", "relleno", 0.0, (0.70, 0.86, 1.0), aim=(0.35, 0.80, -0.48), angle=math.radians(8), volume_factor=0.0, specular_factor=0.1, use_shadow=False)
    else:
        cambia(OBJ["ola"], mesh("ola", V, Q, OBJ["ola"].data.materials[0], 180, at))
    LUZ["relleno"].data.energy = E("RELLENO", 1.8) * float(0.25 * ola.esc(t, 12.4, 13.4) + 0.75 * ola.esc(t, 14.3, 15.0) + E("RELLENO_FIN", 0.5) * ola.esc(t, 15.0, 15.6))
    r, u, f = P0.ejes()
    F = ola.fichas(P0.CAM, t)
    F = F[np.argsort(-((F[:, :3] - P0.CAM) @ f), kind="stable")]
    c, s = np.cos(F[:, 4]) * F[:, 3] * 0.6, np.sin(F[:, 4]) * F[:, 3] * 0.6
    esq = [(-c + s, -s - c), (c + s, s - c), (c - s, s + c), (-c - s, -s + c)]
    V = np.stack([F[:, :3] + a[:, None] * r + b[:, None] * u for a, b in esq], 1).reshape(-1, 3)
    if len(F):
        cuadros("ola_fichas", V, len(F), {"semilla": np.repeat(F[:, 5], 4), "fuerza": np.repeat(F[:, 6], 4)})
    D = ola.gotas(P0.CAM, t)
    if len(D):
        w = D[:, 4:] / 48 / 2                              # cada gota, un trazo: lo que recorre con el obturador abierto
        w = np.stack([w @ r, w @ u], 1)
        l = np.linalg.norm(w, axis=1, keepdims=True) + 1e-6
        g_ = D[:, 3:4] * 0.45
        w = w / l * np.maximum(l * (0.8 if not A.obturador else 1 / float(A.obturador.split(":")[1])), g_)
        n = np.stack([-w[:, 1], w[:, 0]], 1) / np.linalg.norm(w, axis=1, keepdims=True) * g_ * 0.5
        cuadros("ola_gotas", np.stack([D[:, :3] + e_[:, :1] * r + e_[:, 1:] * u for e_ in (-w, -n, w, n)], 1).reshape(-1, 3), len(D), {})
    k = ola.pantalla(t)
    OBJ["velo"].hide_render = k <= 0
    OBJ["velo"].matrix_world = Matrix.Translation(CAM + 0.5 * Vector(f)) @ Matrix((Vector(r), Vector(u), -Vector(f))).transposed().to_4x4() @ Matrix.Scale(0.55, 4)
    pon_vivo("velo", k)
    pon_vivo("hierve", 0.25 * float(ola.esc(t, 14.5, 15.2)) + 1.6 * float(ola.esc(t, 15.15, 15.6)))
    pon_vivo("encaje", 0.62 + 0.23 * float(ola.esc(t, 13.8, 14.5) * (1 - ola.esc(t, 15.05, 15.3))))
    pon_vivo("ola_relieve", 0.15 + 0.45 * float(ola.esc(t, 13.9, 14.6)))      # de lejos, el relieve de la espuma parecía piedra
    pon_vivo("hierve_luz", 0.7 + 1.9 * float(ola.esc(t, 14.8, 15.7)))
    pon_vivo("velo_zoom", 2.6 * math.exp(-1.5 * max(t - ola.CUBRE[0], 0)))


# --- rompiente: rociones de espuma al pie de la piedra
def rocion_mat(ola_=False):
    """Con ola_, la espuma suelta de la ola: de cerca toma luces y sombras, que si no tapa la pared con una mancha lisa."""
    g = G("rocion_ola" if ola_ else "rocion", blended=True)
    uv = g.node("UVMap", 0)
    seed = g.attr("semilla")
    u, v, _ = g.xyz(uv)
    cu, cv = g.sub(u, 0.5), g.sub(v, 0.30)
    r_ = g.math("SQRT", g.add(g.mul(cu, cu), g.mul(g.mul(cv, cv), 0.75)))
    q = g.join(g.add(u, g.mul(seed, 37.0)), g.add(v, g.mul(seed, 11.0)), g.add(seed, vivo(g, "t", 0.15)))
    n = g.noise(q, 3.2, 9, 0.70, (1.5, 0.8, 1), 0.5)
    a = g.ramp(g.sub(g.add(g.sub(0.62, g.mul(r_, 1.75)), g.mul(g.sub(n, 0.5), 1.5)), 0.12), 0.0, 0.62)
    a = g.mul(g.mul(a, g.ramp(r_, 0.5, 0.28)), g.mul(g.ramp(v, 0.0, 0.10), g.attr("fuerza")))
    sh = g.node("MixShader", 0, i0=0.5, i1=g.node("BsdfDiffuse", Color=rgb("#dfe9ee")), i2=g.node("BsdfTranslucent", Color=rgb("#dfe9ee")))
    if ola_:
        k = g.ramp(g.add(g.mul(g.sub(g.noise(q, 4.5, 6, 0.62, None, 0.3), 0.5), 1.6), g.add(g.mul(v, 0.45), 0.28)), 0.15, 0.85)
        claro = g.node("Emission", Color=g.mix(k, rgb("#3a6479"), rgb("#eaf6fb")), Strength=g.mul(g.ramp(k, 0, 1, 0.25, 0.85), vivo(g, "hierve_luz")))
        sh = g.node("MixShader", 0, i0=vivo(g, "hierve"), i1=sh, i2=claro)
    g.L.new(g.node("MixShader", 0, i0=a, i1=g.node("BsdfTransparent"), i2=sh), g.out.inputs[0])
    return g.m


def focos():
    """De dónde sale cada roción: sitio, tamaño, dibujo y compás propios, que no cambian de un fotograma a otro."""
    r, out = np.random.default_rng(36), []
    for i in [None, *range(9)]:
        if i is None:
            p = ISLOTE[np.hypot(ISLOTE[:, 0] - FARO.x, ISLOTE[:, 1] - FARO.y) < 22]
            p = p[np.hypot(p[:, 0] - FARO.x, p[:, 1] - FARO.y) > torre.PLAT + 1]
        else:
            x, y, a = P0.sitio(P0.LETRAS[i]["x"])
            p = orilla(i, donde(x, y, 0.0, a))
            fr = frente(p[:, 0])
            p = p[(p[:, 1] < fr + 6) & (p[:, 1] > fr - 16)]
        for j in range(20 if i is None else 44):
            x, y = p[r.integers(len(p))]
            big = r.random() ** 2.2
            H = 1.0 + 2.6 * big if i is None else 4 + 15 * big
            n, m = int(5 + 9 * big), int(60 + 420 * big)
            lejos = 0.4 if i is None else 1.0
            fichas = np.stack([x + r.normal(size=n) * H * 0.35, y - (1.5 + r.random(n) * 3.0) * lejos, H * r.uniform(0.45, 1.0, n), H * r.uniform(0.5, 1.1, n), r.normal(size=n) * 0.22, r.random(n),
                               r.uniform(0.30, 0.8, n)], 1)
            t = r.random((m, 3))
            gotas = np.stack([x + r.normal(size=m) * H * 0.42, y - H * 0.25 * t[:, 0], H * 1.15 * t[:, 1] ** 1.0, r.uniform(0.035, 0.11, m) * (0.28 if i is None else 1.0), t[:, 2] * 0.35], 1)
            dura = 2 * math.sqrt(2 * H / 9.81) * r.uniform(0.9, 1.3)
            out.append((i, i is not None and j >= 10, dura, r.random(), fichas, gotas))      # los 34 últimos de cada letra, solo mientras sale
    return out


def rociones(t, altura, empuje):
    if "rociones" not in OBJ:
        OBJ["focos"] = focos()
        for k, m in (("rociones", rocion_mat()), ("gotas", G("gota").pbr(rgb("#e8f1f5"), 0.5))):
            OBJ[k] = mesh(k, [(0, 0, -50), (1, 0, -50), (0, 1, -50)], [(0, 1, 2)], m)
            OBJ[k].visible_shadow = False
    dcha = np.array([math.cos(P0.GIRO), -math.sin(P0.GIRO)])
    F, D = [], []
    for i, sale, dura, fase, fichas, gotas in OBJ["focos"]:
        k = 1.0 if i is None else empuje[i] if sale else min(max((altura[i] - 0.02) / 0.3, 0), 1)
        if k < 0.02:
            continue
        u = (t / dura + fase) % 1.0                        # la vida de cada uno: sube, se deshace y cae
        f = fichas.copy()
        sube = 0.25 + 0.75 * math.sin(math.pi * min(u * 1.25, 1.0)) ** 0.8
        f[:, 2] *= sube * (0.5 + 0.5 * k)
        f[:, 3] *= 0.8 + 0.4 * u
        f[:, 6] *= (1.25 if i is None else 2.1) * k * min(u / 0.12, 1.0) * min((1 - u) / 0.45, 1.0)
        F.append(f)
        g_ = gotas.copy()
        v = (u - gotas[:, 4]) / 0.65                       # tiro de cada gota
        g_[:, 2] *= 4 * v * (1 - v)
        D.append(g_[(v > 0) & (v < 1)][:int(len(g_) * k) + 1])
    F, D = np.concatenate(F), np.concatenate(D)
    F = F[np.argsort(-np.hypot(F[:, 0] - CAM.x, F[:, 1] - CAM.y), kind="stable")]       # de atrás adelante: la transparencia no se ordena sola
    a, b = np.array([-.5, .5, .5, -.5]), np.array([0, 0, 1, 1.0])
    k = a * F[:, 3:4] + b * F[:, 2:3] * F[:, 4:5]
    V = np.stack([F[:, 0:1] + k * dcha[0], F[:, 1:2] + k * dcha[1], -0.06 * F[:, 2:3] + b * F[:, 2:3]], -1).reshape(-1, 3)
    cuadros("rociones", V, len(F), {"semilla": np.repeat(F[:, 5], 4), "fuerza": np.repeat(F[:, 6], 4)})
    d = np.array([(-dcha[0], -dcha[1], 0), (0, 0, -1), (dcha[0], dcha[1], 0), (0, 0, 1)])
    cuadros("gotas", (D[:, None, :3] + d[None] * D[:, 3, None, None]).reshape(-1, 3), len(D), {})


def cuadros(k, V, n, at):
    """Cambia las fichas de un objeto por estas."""
    o = mesh(k, V, np.arange(4 * n).reshape(-1, 4), OBJ[k].data.materials[0], None, at)
    if at:
        o.data.uv_layers.new(name="UVMap").data.foreach_set("uv", np.tile(np.array([0, 0, 1, 0, 1, 1, 0, 1], np.float32), n))
    cambia(OBJ[k], o)


# --- el agua que suelta una pieza al salir: cortinas que cuelgan de cada saliente hasta el mar, sin simular nada
def cortina_mat():
    g = G("cortina", blended=True)
    u, v, _ = g.xyz(g.node("UVMap", 0))
    seed, largo = g.attr("semilla"), g.attr("largo")
    m_ = g.mul(g.sub(1.0, v), largo)                       # metros caídos: el agua acelera, así que la mancha se estira
    q = g.join(g.add(g.mul(u, 1.6), g.mul(seed, 91.0)), g.sub(g.mul(g.math("SQRT", g.add(m_, 0.5)), 2.2), vivo(g, "t", 6.0)), seed)
    n = g.noise(q, 2.1, 8, 0.68, (2.2, 0.42, 1), 0.3)
    borde = g.mul(g.ramp(u, 0.0, 0.35), g.ramp(u, 1.0, 0.65))
    a = g.mul(g.mul(g.ramp(n, g.ramp(v, 1.0, 0.0, 0.37, 0.53), 0.74), borde), g.mul(g.attr("fuerza"), g.ramp(v, 1.0, 0.93)))
    sh = g.node("MixShader", 0, i0=0.45, i1=g.node("BsdfDiffuse", Color=rgb("#dfeaef")), i2=g.node("BsdfTranslucent", Color=rgb("#dfeaef")))
    g.L.new(g.node("MixShader", 0, i0=a, i1=g.node("BsdfTransparent"), i2=sh), g.out.inputs[0])
    return g.m


def caidas(i):
    """De qué salientes de la pieza i cuelga agua: x, y, z propias, medio ancho, cuánto cae, dibujo, fuerza y con cuánta agua se seca."""
    r, me = np.random.default_rng(700 + i), PIEZA[i]
    V, N = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", V)
    me.vertices.foreach_get("normal", N)
    V, N = V.reshape(-1, 3), N.reshape(-1, 3)
    delante, C = (V[:, 1] < -P0.HONDO / 2 + 9) & (V[:, 2] > (3 if i < 9 else -99)), []
    for sel, n, hw, fu in ((N[:, 2] < -0.55, 190, (1.0, 3.8), 2.2), (N[:, 2] > 0.5, 190, (0.6, 2.2), 1.9), (N[:, 1] < -0.7, 90, (0.25, 1.1), 1.2)):
        idx = np.flatnonzero(sel & delante)
        k = r.choice(idx, min(n, len(idx)), replace=False)
        n = len(k)
        C.append(np.stack([V[k, 0], np.minimum(V[k, 1], -P0.HONDO / 2 + 6) - 0.7, V[k, 2], r.uniform(*hw, n), r.uniform(0.5, 1.0, n), r.random(n), fu * r.uniform(0.5, 1.0, n), r.uniform(0.42, 0.90, n)], 1))
    return np.concatenate(C)


A_OLA = [False]                                          # si ya viene la ola: entonces el agua de las piezas la manda ella


def cortinas(altura, agua):
    if "cortinas" not in OBJ:
        OBJ["cortinas"] = mesh("cortinas", [(0, 0, -50), (1, 0, -50), (0, 1, -50)], [(0, 1, 2)], cortina_mat())
        OBJ["cortinas"].visible_shadow = False
    if A.serie or A.guion:                                 # el agua cuelga casi hasta que la piedra acaba de secarse, no solo al romper la superficie
        fin = guion.AGUA_FIN
        agua = np.array(agua) if A_OLA[0] else 0.42 + 0.58 * np.clip((np.array(agua) - fin) / (1 - fin), 0, 1) ** 0.4
    C = []
    for i in range(10):
        if agua[i] < 0.45 or altura[i] < 0.0:
            continue
        if ("caidas", i) not in OBJ:
            OBJ["caidas", i] = caidas(i)
        c = OBJ["caidas", i].copy()
        mw = np.array(MW[i])
        c[:, :3] = c[:, :3] @ mw[:3, :3].T + mw[:3, 3]
        c[:, 4] = np.maximum(c[:, 4] * c[:, 2], 2.0)
        c[:, 6] *= np.clip((c[:, 2] - 1.0) / 4, 0, 1) * np.clip((agua[i] - c[:, 7]) / 0.10, 0, 1)      # cada hilo se seca a su hora
        C.append(c[c[:, 6] > 0.01])
    C = np.concatenate(C) if C else np.zeros((0, 8))
    OBJ["cortinas"].hide_render = not len(C)
    if not len(C):
        return
    C = C[np.argsort(-np.linalg.norm(C[:, :3] - np.array(CAM), axis=1), kind="stable")]
    dcha = np.array([math.cos(P0.GIRO), -math.sin(P0.GIRO), 0])
    V = np.repeat(C[:, None, :3], 4, 1) + (np.array([-1, 1, 0.8, -0.8]) * C[:, 3:4])[..., None] * dcha
    V[:, :2, 2] -= C[:, 4:5]
    cuadros("cortinas", V.reshape(-1, 3), len(C), {k: np.repeat(C[:, j], 4) for k, j in (("semilla", 5), ("largo", 4), ("fuerza", 6))})


def proa():
    """La punta y las bordas de la barca, abajo y fuera de foco: dicen desde dónde se mira y hacia dónde va."""
    g = G("madera")
    P = g.obj()
    veta = g.noise(P, 1.0, 6, 0.6, (14, 1.2, 14))
    c = g.mix(veta, rgb("#16110d"), rgb("#4a3626"))
    m = g.pbr(c, g.ramp(veta, 0.2, 0.8, 0.16, 0.5), g.bump(veta, 0.02, 0.8))
    ts = np.concatenate([np.linspace(0, 1, 15), [1.3, 1.7, 2.1]])          # la borda sigue hasta detrás de quien mira, que va un poco a estribor
    linea = lambda t, s, out=0.0: Vector((-0.30 + s * (0.05 + out + 1.10 * min(t, 1.0) ** 0.62), 5.0 - 4.0 * t, -0.66 - 0.26 * min(t, 1.0) ** 0.8))
    V, Q = [], []
    for s in (-1, 1):
        for t in ts:                                       # regala: sección de tabla redondeada, y casco por debajo
            for o_, z_ in ((-0.06, -0.10), (-0.06, 0.0), (0.0, 0.025), (0.06, 0.0), (0.07, -0.09), (0.02, -0.14), (-0.10, -0.9)):
                V.append(tuple(linea(t, s, o_) + Vector((0, 0, z_))))
        b = len(V) - 7 * len(ts)
        for j in range(len(ts) - 1):
            Q += [(b + 7 * j + k, b + 7 * j + k + 1, b + 7 * j + k + 8, b + 7 * j + k + 7) for k in range(6)]
    n = len(V)                                             # la roda, que asoma sobre la regala
    for z in (-1.4, -0.57):
        V += [(-0.35, 4.90, z), (-0.25, 4.90, z), (-0.27, 5.12, z), (-0.33, 5.12, z)]
    Q += [(n, n + 1, n + 5, n + 4), (n + 1, n + 2, n + 6, n + 5), (n + 2, n + 3, n + 7, n + 6), (n + 3, n, n + 4, n + 7), (n + 4, n + 5, n + 6, n + 7)]
    OBJ["proa"] = mesh("proa", V, Q, m, 40)


def gaviotas(t):
    """La malla de todas; dónde está cada una y cómo aletea lo dice aves.py."""
    V, F_ = [], []
    for j in range(len(aves.BANDADA)):
        p, rumbo, sube, alabeo, flap, s = aves.ave(j, t)
        half = [(0, .35, 0), (.55, .25, flap * .55), (1.25, -.05, flap * .75), (.55, -.12, flap * .55), (0, -.2, 0)]
        v = [(x * sx, y, z) for sx in (1, -1) for x, y, z in half] + [(0, .62, 0), (.1, .1, -.12), (-.1, .1, -.12), (0, -.62, 0.02), (0, .1, .1)]
        f = [(0, 1, 3, 4), (1, 2, 3), (5, 9, 8, 6), (6, 8, 7), (10, 11, 14), (10, 14, 12), (11, 13, 14), (12, 14, 13), (10, 12, 11), (11, 12, 13)]
        mw = Matrix.Translation(Vector(p)) @ Matrix.Rotation(rumbo, 4, "Z") @ Matrix.Rotation(sube, 4, "X") @ Matrix.Rotation(alabeo, 4, "Y") @ Matrix.Scale(s, 4)
        F_ += [tuple(k + len(V) for k in q) for q in f]
        V += [tuple(mw @ Vector(q)) for q in v]
    if "gaviotas" not in OBJ:
        OBJ["gaviotas"] = mesh("gaviotas", V, F_, G("gaviota").pbr(rgb("#cfd6d9"), 0.8))
    else:
        cambia(OBJ["gaviotas"], mesh("gaviotas", V, F_, OBJ["gaviotas"].data.materials[0]))


if "proa" not in SIN:
    proa()


# --- luces
LUZ = {}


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
    LUZ[name] = o
    return li


az = math.radians(47)       # por dónde amanece
lamp("SUN", "luna", E("LUNA", 1.8), (0.50, 0.72, 1.0), aim=(0.12, -0.72, -0.66), angle=math.radians(1.2), specular_factor=0.25)
lamp("SUN", "alba", E("ALBA", 4.0), (1.0, 0.60, 0.34), aim=(-math.sin(az), -math.cos(az), -0.11), angle=math.radians(7), specular_factor=0.05)
lamp("SPOT", "haz", E("HAZ", 3.0e6), (0.78, 0.92, 1.0), LAMP, (0, 0, -1), spot_size=0.2, spot_blend=0.9, shadow_soft_size=0.35, volume_factor=E("HAZ_VOL", 9.0), specular_factor=0.4)
centro = Vector((-18, -30, 38)) - LAMP
lamp("SPOT", "falda", E("FALDA", 3.2e6), (0.72, 0.89, 1.0), LAMP + centro.normalized() * 2.6, centro, spot_size=math.radians(94), spot_blend=1.0, shadow_soft_size=0.6,
     volume_factor=0.12, specular_factor=0.15)
lamp("SPOT", "rastro", 0.0, (0.72, 0.89, 1.0), LAMP, (0, 1, 0), spot_size=0.5, spot_blend=0.35, shadow_soft_size=0.6, volume_factor=0.0, specular_factor=0.1)
lamp("POINT", "linterna", E("LINTERNA", 9e3), (0.70, 0.90, 1.0), LAMP, shadow_soft_size=0.9, volume_factor=1.0, specular_factor=0.3)
# la luz que se derrama de la linterna sobre su propia torre y las rocas
lamp("POINT", "derrame", E("DERRAME", 6e4), (0.60, 0.82, 1.0), LAMP + Vector((-9, -9, 3)), shadow_soft_size=3.0, volume_factor=0.0, specular_factor=0.2)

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
sky = g.mix(1.0, con, g.mix(g.mul(bulto(0.36, 0.10), vivo(g, "tinte")), (0.05, 0.17, 0.42, 1), (1.7, 0.80, 0.42, 1)), "MULTIPLY")
dark = g.ramp(dz, 0.05, 0.55, 1.0, 0.30)
glow = g.mul(bulto(0.42, 0.055), vivo(g, "dia"))
g.put(bg.inputs[0], g.vec("ADD", g.vec("MULTIPLY", sky, g.join(dark, dark, dark)), g.vec("MULTIPLY", g.join(glow, glow, glow), (5.5, 2.1, 0.70))))
g.put(bg.inputs[1], vivo(g, "cielo", E("CIELO_EV", 0.24)))

# --- bruma: volumen con el haz dentro, y rocío de verdad donde rompe el mar
if "volumen" not in SIN:
    im = bpy.data.images.new("orilla", len(gx), len(gy), float_buffer=True, is_data=True)
    OBJ["orilla"] = im
    g = G("bruma")
    P = g.pos()
    x, y, z = g.xyz(P)
    P = g.vec("ADD", P, g.join(vivo(g, "t", 1.5), vivo(g, "t", 0.6), 0.0))
    n = g.mul(g.noise(P, 0.014, 5, 0.62, (1, 1, 2.6)), g.add(0.5, g.noise(P, 0.05, 4, 0.65, (1, 1, 1.8))))
    low = g.math("EXPONENT", g.mul(g.math("MAXIMUM", z, 0.0), -1 / 16.0))
    dens = g.add(g.mul(g.ramp(n, 0.30, 0.62, 0.25, 1.0), 0.0016), g.mul(low, g.ramp(n, 0.38, 0.72, 0.0002, 0.0036)))
    t = g.N.new("ShaderNodeTexImage")
    t.image, t.extension = im, "EXTEND"
    g.put(t.inputs[0], g.join(g.math("DIVIDE", g.add(x, 261), 2.0 * len(gx)), g.math("DIVIDE", g.add(y, 331), 2.0 * len(gy)), 0.0))
    pl = g.ramp(g.noise(P, 0.085, 5, 0.68, (1, 1, 0.55)), 0.44, 0.72)
    alto = g.math("EXPONENT", g.mul(g.math("MAXIMUM", z, 0.0), -1 / 8.0))
    dens = g.add(dens, g.mul(g.mul(g.mul(t.outputs[0], pl), alto), E("ROCIO", 0.06)))
    # la bruma de la ola: agua pulverizada sobre la cresta y al pie, que viaja con ella
    im = bpy.data.images.new("ola_perfil", 256, 1, float_buffer=True, is_data=True)
    OBJ["ola_perfil"] = im
    ti = g.N.new("ShaderNodeTexImage")
    ti.image, ti.extension = im, "EXTEND"
    g.put(ti.inputs[0], g.join(g.math("DIVIDE", g.add(x, 402), 804.0), 0.5, 0.0))
    yp, yc, hh = g.xyz(ti.outputs[0])
    cam_ = lambda a, b, d: g.math("EXPONENT", g.mul(g.math("POWER", g.math("DIVIDE", g.sub(a, b), d), 2.0), -1.0))
    Pv = g.join(x, g.sub(y, yc), g.sub(z, vivo(g, "t", 7.0)))
    jir = g.ramp(g.noise(Pv, 0.030, 6, 0.66, (1, 1, 1.2), 0.5), 0.40, 0.72)
    arriba = g.mul(cam_(z, g.mul(hh, 1.02), g.add(4.0, g.mul(hh, 0.13))), cam_(y, yc, g.add(4.0, g.mul(hh, 0.26))))
    abajo = g.mul(g.math("EXPONENT", g.mul(g.math("MAXIMUM", z, 0.0), -1 / 11.0)), cam_(y, g.sub(yp, 6.0), 20.0))
    dens = g.add(dens, g.mul(g.mul(g.add(g.mul(arriba, 1.7), g.mul(abajo, 1.8)), jir), vivo(g, "ola_bruma", E("OLA_BRUMA", 0.05))))
    cerca = g.ramp(g.vec("DISTANCE", g.pos(), g.join(vivo(g, "camx"), vivo(g, "camy"), vivo(g, "camz")), "Value"), 8, 90, 0.15, 1.0)
    # junto a la lámpara la luz es tan densa que el haz saldría macizo: menos bruma allí, y jirones en todo él
    dl = g.vec("DISTANCE", g.pos(), tuple(LAMP), "Value")
    jiron = g.ramp(g.noise(P, 0.042, 6, 0.70, (1, 1, 1.7), 0.6), 0.36, 0.68, 0.16, 1.45)
    dens = g.mul(dens, g.mul(g.mul(g.ramp(dl, 4, 120, E("CERCA", 0.12), 1.0), g.ramp(dl, 90, 225, 1.0, 0.16)), g.mix(g.ramp(z, 14, 34), (1.0,) * 4, g.join(jiron, jiron, jiron))))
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
scene.collection.objects.link(co)
scene.camera = co
R = scene.render
R.resolution_x, R.resolution_y, R.resolution_percentage, R.fps = round(19.2 * A.scale), round(10.8 * A.scale), 100, 24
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
e.volumetric_tile_size, e.volumetric_samples, e.volumetric_shadow_samples = os.environ.get("VOL_TESELA", "4"), int(E("VOL_CAPAS", 256 if A.scale <= 40 else 160)), 16 if A.scale <= 40 else 32
e.shadow_pool_size = "1024"
scene.world.use_sun_shadow = False

BRILLO, E_BORRA = None, os.environ.get("BORRA_TIPO", "Fast Gaussian")
if True:
    t = bpy.data.node_groups.new("comp", "CompositorNodeTree")
    t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = t
    rl, gl, out, su = t.nodes.new("CompositorNodeRLayers"), t.nodes.new("CompositorNodeGlare"), t.nodes.new("NodeGroupOutput"), t.nodes.new("ShaderNodeMix")
    su.data_type, su.blend_type = "RGBA", "ADD"            # el velo del destello: luz blanca sumada a todo el cuadro
    su.inputs[0].default_value = 1.0
    VELA = su.inputs[7]
    for k, v in (("Type", "Bloom"), ("Threshold", 1.3), ("Strength", 0.22), ("Size", 0.42), ("Quality", "High")):
        gl.inputs[k].default_value = v
    BRILLO = gl.inputs["Strength"]
    LIMPIA = rl.outputs[0]
    if A.limpia:
        capa = scene.view_layers[0]
        d = t.nodes.new("CompositorNodeDenoise")
        t.links.new(rl.outputs[0], d.inputs["Image"])
        d.inputs["HDR"].default_value, d.inputs["Quality"].default_value = True, "High"
        d.inputs["Prefilter"].default_value = "Fast"
        if A.limpia == "guia":
            capa.use_pass_normal = capa.use_pass_diffuse_color = True
            t.links.new(rl.outputs["Normal"], d.inputs["Normal"])
            t.links.new(rl.outputs["Diffuse Color"], d.inputs["Albedo"])
        LIMPIA = d.outputs[0]
    if "brillo" in SIN:
        BRILLO = None
        t.nodes.remove(gl)
        t.links.new(LIMPIA, su.inputs[6])
    else:
        t.links.new(LIMPIA, gl.inputs[0])
        t.links.new(gl.outputs[0], su.inputs[6])
    t.links.new(su.outputs[2], out.inputs[0])
    BORRA = t.nodes.new("CompositorNodeBlur")              # el ojo deslumbrado: desenfoca la imagen entera, antes del velo
    BORRA.inputs["Type"].default_value = E_BORRA
    t.links.new(su.inputs[6].links[0].from_socket, BORRA.inputs["Image"])
    otra = t.nodes.new("CompositorNodeBlur")               # dos pasadas: con una, los destellos del mar conservan un punto nítido en el centro
    otra.inputs["Type"].default_value = E_BORRA
    t.links.new(BORRA.outputs[0], otra.inputs["Image"])
    t.links.new(otra.outputs[0], su.inputs[6])
    BORRAS = BORRA, otra


def rinde_movido(t, camino):
    """Desenfoque de movimiento: la Escena entera en varios instantes de la exposición, sumados en luz lineal. EEVEE no puede hacerlo solo: aquí las mallas se rehacen en cada instante."""
    grados, pasos, fps = (float(v) for v in A.obturador.split(":"))
    n, suma, f = int(pasos), 0, R.image_settings
    e.taa_render_samples = math.ceil(A.samples / n)
    for i in range(n):
        pon(guion.mandos(t + ((i + 0.5) / n - 0.5) * grados / 360 / fps))
        f.file_format, f.color_depth, R.filepath = "OPEN_EXR", "16", f"{OUT}/paso.exr"
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(R.filepath)
        px = np.empty(len(im.pixels), np.float32)
        im.pixels.foreach_get(px)
        suma = suma + px / n
        ancho, alto = im.size
        bpy.data.images.remove(im)
    os.remove(R.filepath)
    im = bpy.data.images.new("suma", ancho, alto, float_buffer=True)
    im.pixels.foreach_set(suma)
    f.file_format, f.color_mode = "PNG", "RGB"
    im.save_render(camino, scene=scene)
    bpy.data.images.remove(im)


def pon(m):
    """Deja la Escena en un momento: lo que se mueve, y nada más."""
    t, alt = m["t"], m["alturas"]
    coloca(alt, m["agua"])
    costa(alt)
    ojos(m["barca"], t)
    at = pon_mar(t, m["empuje"])
    if "espuma" not in SIN:
        rociones(t, alt, m["empuje"])
    A_OLA[0] = t > ola.INICIO
    cortinas(alt, m["agua"])
    gaviotas(t)
    if t > ola.INICIO:
        pon_ola(ola.reloj(t))
    if "ola_perfil" in OBJ:
        im, px = OBJ["ola_perfil"], np.ones((256, 4), np.float32)
        px[:, 0], px[:, 1], px[:, 2], _ = ola.perfil(np.linspace(-400, 400, 256), ola.reloj(max(t, ola.INICIO)))
        im.pixels.foreach_set(px.ravel())
        im.update()
        im.gl_free()
        pon_vivo("ola_bruma", float(ola.esc(ola.reloj(t), 12.8, 13.5) * (1 - 0.6 * ola.esc(ola.reloj(t), 14.4, 14.9))) if t > ola.INICIO else 0.0)
    for k, v in (("t", t), ("dia", m["dia"]), ("cielo", 0.4 + 0.6 * m["dia"]), ("tinte", 0.2 + 0.8 * m["dia"]), ("logo", m["logo"]), ("camx", CAM.x), ("camy", CAM.y), ("camz", CAM.z)):
        pon_vivo(k, v)
    if "orilla" in OBJ:
        im = OBJ["orilla"]
        px = np.ones((len(gy), len(gx), 4), np.float32)
        px[..., :3] = np.exp(-SH / 4.5)[..., None]
        im.pixels.foreach_set(px.ravel())
        im.update()
        im.gl_free()
    # el haz
    if m["mira"] == "camara":
        diana = CAM.copy()
    elif len(m["mira"]) == 3:
        diana = Vector(m["mira"])
    else:
        i = int(m["mira"][0])
        diana = MW[i] @ Vector((0, -P0.HONDO / 2, 0 if i == 9 else 88 - 44 * alt[i]))         # el centro de lo que ya asoma
    ax = (diana - LAMP).normalized()
    o = LUZ["haz"]
    o.location, o.rotation_euler, o.data.spot_size = LAMP + ax * E("NACE", 0.9), ax.to_track_quat("-Z", "Y").to_euler(), math.radians(m["abre"] * E("ABRE", 1.14))
    # de cerca el haz quema: se templa según lo lejos que cae. Y al que le da de lleno en los ojos, lo deslumbra
    cae = min(LAMP.z / max(-ax.z, 1e-3), 230) / 230
    o.data.energy = E("HAZ", 3.0e6) * max(cae ** 1.3, 0.12)
    k = float(ola.esc(ola.reloj(t), 14.2, 14.9)) if t > ola.INICIO else 0.0      # sobre la pared que se acerca, el borde del haz se deshace
    o.data.energy *= 1 - 0.88 * k
    o.data.volume_factor = E("HAZ_VOL", 9.0) / (1 - 0.88 * k)              # en el aire se ve igual; sobre el agua ya no deja mancha
    o.data.spot_blend, o.data.shadow_soft_size = 0.9 + 0.1 * k, 0.35 + 2.5 * k
    ciega = m["ciega"] if "ciega" in m else math.exp(-(math.degrees(ax.angle(CAM - LAMP)) / 6.5) ** 2)
    VELA.default_value = (m.get("vela", 0.0),) * 3 + (1,)
    for b in BORRAS:
        b.inputs["Size"].default_value = (E("BORRA", 0.022) * R.resolution_x * R.resolution_percentage / 100 * m.get("borra", 0.0),) * 2
    LENTE.default_value = 90.0 * (1 + 60 * ciega) * m.get("luces", 1.0)
    VENTANA.default_value = 7.0 * m.get("luces", 1.0)
    scene.view_settings.exposure = E("EXPO", 0.0) + (3.2 if "ciega" in m else 2.8) * ciega - 0.8 * m.get("pupila", 0.0)
    izq, der, k = m.get("rastro", (0, 1, 0))
    o, q = LUZ["rastro"], math.radians((izq + der) / 2)
    o.rotation_euler = Vector((math.sin(q), math.cos(q), -0.02)).to_track_quat("-Z", "Y").to_euler()
    o.data.spot_size, o.data.energy = math.radians(max(der - izq, 2.0)), E("RASTRO", 1.1e6) * k
    for k in ("rastro", "derrame", "linterna"):            # con la pared encima no caben tantas sombras en la memoria de EEVEE
        LUZ[k].data.use_shadow = LUZ[k].data.energy > 0 and not (t > ola.INICIO and ola.reloj(t) > 14.4)
    if BRILLO:
        BRILLO.default_value = 0.22 + 1.2 * ciega
    LUZ["alba"].data.energy, LUZ["falda"].data.energy = E("ALBA", 4.0) * m["dia"], E("FALDA", 3.2e6) * m["todo"]
    if "alba" in m:                                        # la pared tapa el alba
        LUZ["alba"].data.energy *= m["alba"]
        pon_vivo("dia", m["dia"] * m["alba"])
        pon_vivo("tinte", m["alba"])
    if "templa" in m:                                      # la ola se echa encima de la linterna: de cerca quemaría
        LUZ["falda"].data.energy *= 1 - 0.96 * float(ola.esc(ola.reloj(t), 14.45, 14.9))      # y a un palmo de la linterna dejaría en la pared una mancha de borde duro
        for k, w in (("haz", None), ("falda", None), ("rastro", None), ("linterna", E("LINTERNA", 9e3)), ("derrame", E("DERRAME", 6e4))):
            LUZ[k].data.energy = (LUZ[k].data.energy if w is None else w) * m["templa"]
    r, u, f = (Vector(v) for v in P0.ejes())
    co.matrix_world = Matrix.Translation(CAM) @ Matrix((r, u, -f)).transposed().to_4x4()
    if "proa" in OBJ:
        rumbo = math.radians(m["barca"][6]) if len(m["barca"]) > 6 else P0.GIRO - math.radians(E("RUMBO", 9))
        OBJ["proa"].matrix_world = Matrix.Translation(CAM) @ Matrix.Rotation(-rumbo, 4, "Z") @ Matrix.Rotation(math.radians(m.get("proa", 0.0)), 4, "X") @ Matrix.Rotation(-P0.BALANCEO * 2, 4, "Y")
    return at


LENTE, VENTANA = (next(n for n in M[k].node_tree.nodes if n.type == "EMISSION").inputs["Strength"] for k in ("lente", "ventana"))
if A.serie or A.guion:
    import guion
    if A.serie:
        de, a, fps = (float(v) for v in A.serie.split(","))
        TOMAS = [(f"{A.name}_{n:04d}", n / fps) for n in range(math.ceil(de * fps - 1e-6), math.floor(a * fps + 1e-6) + 1)]
    else:
        TOMAS = [(f"{A.name}_{float(v):05.2f}{b and '_' + b.replace(':', '-')}", float(v)) for v in A.guion.split(",") for b in A.bruma.split(",")]
    print(f"MONTAJE {time.perf_counter() - T0:.2f}", flush=True)
    quedan = lambda: sum(not os.path.exists(f"{OUT}/{n}.png") for n, _ in TOMAS)
    for nombre, t in TOMAS:
        if A.minutos and time.perf_counter() - T0 > 60 * A.minutos:
            break
        if os.path.exists(f"{OUT}/{nombre}.png"):
            continue
        t1 = time.perf_counter()
        pon(guion.mandos(t))
        if A.bruma:
            a, b, c = nombre.rsplit("_", 1)[1].split("-")
            e.volumetric_tile_size, e.volumetric_samples, e.volumetric_shadow_samples = a, int(b), int(c)
        t2 = time.perf_counter()
        R.filepath = f"{OUT}/{nombre}.parte.png"           # con su nombre solo cuando está entero: uno cortado no cuenta como hecho
        if A.obturador:
            rinde_movido(t, R.filepath)
            R.filepath = f"{OUT}/{nombre}.parte.png"
        else:
            bpy.ops.render.render(write_still=True)
        with open(R.filepath, "rb") as f:                  # en el disco de verdad antes de darlo por hecho
            os.fsync(f.fileno())
        os.replace(R.filepath, f"{OUT}/{nombre}.png")
        rss = int(next(ln for ln in open("/proc/self/status") if ln.startswith("VmRSS")).split()[1]) // 1024
        print(f"FOTOGRAMA {t:.2f} pone {t2 - t1:.2f} rinde {time.perf_counter() - t2:.2f} rss {rss} mallas {len(bpy.data.meshes)}", flush=True)
    print(f"QUEDAN {quedan()} de {len(TOMAS)}", flush=True)
    sys.exit(10 if quedan() else 0)

at = pon(mandos_fija())
print("PLIEGUE", np.percentile(at["pliegue"], [50, 80, 90, 95, 99]).round(2), "ALTURA", np.percentile(at["cresta"], [1, 50, 99]).round(2), "OJOS", round(CAM.z, 2))
print(f"MONTAJE {time.perf_counter() - T0:.2f}", flush=True)
if A.guarda:
    bpy.ops.wm.save_as_mainfile(filepath=A.guarda)
    sys.exit(0)
R.filepath = f"{OUT}/{A.name}.png"
t1 = time.perf_counter()
bpy.ops.render.render(write_still=True)
print(f"FOTOGRAMA 0 {time.perf_counter() - t1:.3f}", flush=True)
