#!/usr/bin/env python3
"""Blender de mentira: corre el `dentro.py` de verdad con `bpy`, `gpu`, `numpy` y `mathutils` falsos.

GVAG_FALSO elige el fallo; GVAG_REGISTRO apunta lo que se le pide.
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

    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))

    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 6 if velo else 2, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(fila * alto)) + trozo(b"IEND", b""))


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
if MODO == "nada":
    sys.exit(0)
if MODO == "error":
    print("Error: fallo de prueba en la Escena")
    sys.exit(3)

escena = Nada()
# Como un manejador `frame_change` o un driver con azar.
escena.frame_set = lambda n: apuntar(tipo="azar", n=n, valor=random.random())
fsync = os.fsync


def fsync_apuntado(fd):
    apuntar(tipo="fsync", ruta=os.readlink(f"/proc/self/fd/{fd}"))
    fsync(fd)


os.fsync = fsync_apuntado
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
    apuntar(tipo="render", ruta=ruta, version=sys.modules["escena"].VERSION)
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
gpu = types.ModuleType("gpu")
gpu.init = lambda: None
gpu.platform = Nada(backend_type_get=lambda: "VULKAN", device_type_get=lambda: "AMD",
                    renderer_get=lambda: os.environ.get("GVAG_GPU", "AMD de prueba"))
numpy = types.ModuleType("numpy")
numpy.random = Nada(seed=lambda s: None)
mathutils = types.ModuleType("mathutils")
mathutils.noise = Nada(seed_set=lambda s: None)
sys.modules.update(bpy=bpy, gpu=gpu, numpy=numpy, mathutils=mathutils)
sys.argv = [guion, "--", sys.argv[-1]]
runpy.run_path(guion, run_name="__main__")
