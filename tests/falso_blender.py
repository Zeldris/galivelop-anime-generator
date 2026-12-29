#!/usr/bin/env python3
"""Blender de mentira: corre el `dentro.py` de verdad con `bpy`, `gpu`, `numpy` y `mathutils` falsos.

`dentro_capas.py` también corre de verdad, con las colecciones de una Escena de capas. `mezcla_capas.py` pide el numpy
de Blender: aquí se hace de él, con capas finales y medidas de mentira.
GVAG_FALSO y GVAG_MEZCLA eligen el fallo; GVAG_REGISTRO apunta lo que se le pide.
"""
import json
import os
import random
import runpy
import signal
import struct
import sys
import time
import types
import zlib

MODO = os.environ.get("GVAG_FALSO", "")
guion = sys.argv[sys.argv.index("--python") + 1]
pedido = json.load(open(sys.argv[-1], encoding="utf-8"))


def png():
    """Rojo liso del tamaño pedido; transparente del todo si el Plano lo es."""
    ancho, alto = (v * pedido["valores"]["porcentaje"] // 100 for v in pedido["plano"]["size"])
    velo = pedido["plano"]["background"] == "transparent"
    fila = b"\0" + (b"\xff\0\0\0" if velo else b"\xff\0\0") * ancho

    return png_de(ancho, alto, 6 if velo else 2, fila * alto)


def png_de(ancho, alto, color, filas):
    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))

    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, color, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(filas)) + trozo(b"IEND", b""))


def apuntar(**dato):
    if os.environ.get("GVAG_REGISTRO"):
        with open(os.environ["GVAG_REGISTRO"], "a", encoding="utf-8") as f:
            f.write(json.dumps(dato) + "\n")


class Nada(types.SimpleNamespace):
    def __getattr__(self, nombre):
        valor = Nada()
        setattr(self, nombre, valor)
        return valor


apuntar(tipo="tanda", pid=os.getpid(), guion=guion, pedido=pedido, argv=sys.argv[1:],
        pantalla=[k for k in ("DISPLAY", "WAYLAND_DISPLAY") if k in os.environ],
        usuario=os.environ.get("BLENDER_USER_RESOURCES"),
        bloqueadas=len(signal.pthread_sigmask(signal.SIG_BLOCK, [])))


def conos():
    with open(os.path.join(pedido["trabajo"], "cono.jsonl"), encoding="utf-8") as f:
        return {d["n"]: d["cono"] for d in map(json.loads, f)}


def mezcla():
    """Haz y ola vacíos, la máscara de negra a blanca en el segundo fotograma de la ola y un fondo distinto por `n`."""
    ancho, alto = (v * pedido["valores"]["porcentaje"] // 100 for v in pedido["plano"]["size"])
    primero, ultimo = pedido["ola"]
    modo = os.environ.get("GVAG_MEZCLA", "")

    def guardar(capa, color, valor):
        fila = b"\0" + bytes([valor]) * ({0: 1, 6: 4}[color] * ancho)
        with open(os.path.join(pedido["destino"], capa, f"{n:04d}.png"), "wb") as f:
            f.write(png_de(ancho, alto, color, fila * alto))

    for hechos, n in enumerate(pedido["fotogramas"]):
        if modo.startswith("muere:") and hechos >= int(modo.split(":")[1]):
            os._exit(11)
        with open(os.path.join(pedido["trabajo"], "fondo", f"{n:04d}.png"), "rb") as f:
            crudo = f.read()
        with open(os.path.join(pedido["destino"], "fondo", f"{n:04d}.png"), "wb") as f:
            f.write(crudo)
        guardar("haz", 6, int(os.environ.get("GVAG_HAZ", "0")))  # como otra mezcla: otros píxeles
        mal = modo == "mal" and n == 1
        medida = {"n": n, "cono": conos()[n], "haz_vacio": True, "huellas": {"fondo": f"f{n}", "haz": "vacio"},
                  "pct": 1.5 if mal else 0.0, "max": 40 if mal else 1}
        if primero <= n <= ultimo:
            blanca = 255 if n > primero else 0
            guardar("ola", 6, 0)
            guardar("ola-mascara", 0, blanca)
            guardar("ola-borde", 0, 0)
            medida.update(cubre=1.0, ola_se_ve=False, borde_vacio=True, mascara=[blanca, blanca, blanca / 255])
            medida["huellas"]["ola-mascara"] = str(blanca)
        with open(pedido["medidas"], "a", encoding="utf-8") as f:
            f.write(json.dumps(medida) + "\n")
        apuntar(tipo="mezcla", n=n)


CANTO, OTRO = (0.1, 0.6, 0.8, 1), (0.9, 0.9, 0.9, 1)


def entrada(valor=None, de=None):
    """Una entrada de nodo: con un valor, o enlazada a la salida del nodo `de`."""
    e = Nada(links=[], default_value=valor)
    if de is not None:
        e.links.append(Nada(from_node=de, socket=e))
    return e


def mezcla_de(b):
    """Como la de `tinta.mezcla`: el factor y A, enlazados; B, un color fijo."""
    inputs = [entrada() for _ in range(8)]
    for i in (0, 6):
        inputs[i] = entrada(de=Nada(type="VALTORGB"))
    inputs[7] = entrada(b)
    return Nada(type="MIX", data_type="RGBA", blend_type="MIX", inputs=inputs)


class Objeto:
    def __init__(self, nombre, material=None, tipo="MESH", color=None):
        if color is None:
            color = entrada(de=Nada(type="VALTORGB"))
        emision = Nada(type="EMISSION", inputs=[color])
        arbol = Nada(nodes=[emision], links=Nada(remove=lambda enlace: enlace.socket.links.remove(enlace)))
        self.name, self.type, self.hide_render = nombre, tipo, False
        self.data = Nada(materials=[] if material is None else [Nada(name=material, node_tree=arbol)])


# Como el faro: el hueco no se llama «hueco», que la torre tiene objetos con ese nombre.
colecciones = {nombre: Nada(all_objects=objetos, hide_render=False) for nombre, objetos in (
    ("fondo", [Objeto("hueco", "piedra")]),
    ("haz", [Objeto("haz", "haz"), Objeto("halo", "halo"), Objeto("foco", tipo="LIGHT")]),
    ("ola", [Objeto("agua", "agua", color=entrada(de=mezcla_de(CANTO))),
             Objeto("espuma", "espuma", color=entrada(de=mezcla_de(OTRO))),
             Objeto("agua_canto", "agua_canto", color=entrada(CANTO)), Objeto("hueco.001", "video")]))}
SIN_CONO = [int(n) for n in os.environ.get("GVAG_SIN_CONO", "").split(",") if n]


def color_de(objeto):
    """Lo que emite: un color; con una mezcla, (A, B, si el factor sigue enlazado); enlazado a otra cosa, None."""
    e = objeto.data.materials[0].node_tree.nodes[0].inputs[0]
    if not e.links:
        return e.default_value
    nodo = e.links[0].from_node
    if nodo.type != "MIX":
        return None
    a, b = nodo.inputs[6], nodo.inputs[7]
    return {"a": None if a.links else a.default_value, "b": b.default_value, "factor": bool(nodo.inputs[0].links)}


def capa_vista():
    """Lo que sale en el render de `dentro_capas`."""
    objetos = [o for c in colecciones.values() if not c.hide_render for o in c.all_objects if not o.hide_render]
    return {"visibles": sorted(o.name for o in objetos), "transparente": escena.render.film_transparent,
            "colores": {o.name: color_de(o) for o in objetos if o.data.materials}}


if MODO == "nada":
    sys.exit(0)
if MODO == "error":
    print("Error: fallo de prueba en la Escena")
    sys.exit(3)

escena = Nada()
# Como un manejador `frame_change` o un driver con azar.
def frame_set(n):
    apuntar(tipo="azar", n=n, valor=random.random())
    # Como `fotograma(n)` del faro: devuelve las láminas a la vista, o no, según el fotograma.
    for o in colecciones["haz"].all_objects:
        o.hide_render = o.name == "haz" and n in SIN_CONO


escena.frame_set = frame_set
fsync = os.fsync


def fsync_apuntado(fd):
    apuntar(tipo="fsync", ruta=os.readlink(f"/proc/self/fd/{fd}"))
    fsync(fd)


os.fsync = fsync_apuntado
reemplazar = os.replace


def reemplazar_y_cortar(origen, destino):
    reemplazar(origen, destino)
    if MODO.startswith("corta:") and str(destino).endswith(MODO.split(":", 1)[1]):
        os._exit(11)


os.replace = reemplazar_y_cortar
hechos = 0


def render(write_still):
    global hechos
    if MODO.startswith("muere:") and hechos >= int(MODO.split(":")[1]):
        os._exit(11)
    if MODO == "lento":
        time.sleep(0.3)
    if MODO == "cuelga" and hechos:
        time.sleep(60)
    ruta = escena.render.filepath
    if not ruta.endswith(".png"):
        ruta += ".png"
    with open(ruta, "wb") as f:
        f.write(png())
    capas = capa_vista() if guion.endswith("dentro_capas.py") else {}
    apuntar(tipo="render", ruta=ruta, version=sys.modules["escena"].VERSION, **capas)
    hechos += 1
    if MODO == "editar":
        with open(os.environ["GVAG_EDITAR"], "w", encoding="utf-8") as f:
            f.write("VERSION = 'editada'\n\n\ndef montar(plano, nivel):\n    pass\n")


bpy = types.ModuleType("bpy")
bpy.app = Nada(version_string=os.environ.get("GVAG_VERSION", pedido["motor"]["version"]) + " LTS")
bpy.context = Nada(scene=escena)
bpy.ops = Nada()
bpy.ops.wm.read_factory_settings = lambda use_empty: None
bpy.ops.render.render = render
bpy.data = Nada(collections=colecciones)
gpu = types.ModuleType("gpu")
gpu.init = lambda: None
gpu.platform = Nada(backend_type_get=lambda: "VULKAN", device_type_get=lambda: "AMD",
                    renderer_get=lambda: os.environ.get("GVAG_GPU", "AMD de prueba"))
numpy = types.ModuleType("numpy")
numpy.random = Nada(seed=lambda s: None)
mathutils = types.ModuleType("mathutils")
mathutils.noise = Nada(seed_set=lambda s: None)
sys.modules.update(bpy=bpy, gpu=gpu, numpy=numpy, mathutils=mathutils)
if guion.endswith("mezcla_capas.py"):
    mezcla()
    sys.exit(0)
sys.argv = [guion, "--", sys.argv[-1]]
runpy.run_path(guion, run_name="__main__")
