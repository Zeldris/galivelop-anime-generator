"""Lo único que corre dentro de Blender: monta la Escena copiada en la Serie y saca una tanda.

`blender ... --python dentro.py -- <pedido.json>`. Arriba solo biblioteca estándar: `serie.py` importa `png_completo`.
"""
import json
import os
import random
import sys
import time

INICIO = time.monotonic()
FIRMA_PNG = b"\x89PNG\r\n\x1a\n"
FIN_PNG = b"\x00\x00\x00\x00IEND\xaeB`\x82"


def png_completo(ruta):
    try:
        with open(ruta, "rb") as f:
            if f.read(8) != FIRMA_PNG:
                return False
            f.seek(-len(FIN_PNG), os.SEEK_END)
            return f.read() == FIN_PNG
    except OSError:
        return False


def asegurar(ruta):
    """Lleva al disco un archivo o una carpeta: un apagón ya no lo deja vacío."""
    fd = os.open(ruta, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def comprobar_motor(bpy, motor):
    version = bpy.app.version_string.split()[0]
    if version != motor["version"]:
        sys.exit(f"gvag: Blender es {version} y gvag/motor.json fija {motor['version']}")
    import gpu

    # En segundo plano el módulo `gpu` no tiene contexto hasta pedirlo.
    gpu.init()
    controlador = gpu.platform.backend_type_get()
    if controlador.lower() != motor["controlador"]:
        sys.exit(f"gvag: el controlador gráfico es {controlador} y gvag/motor.json fija {motor['controlador']}")
    grafica = gpu.platform.renderer_get()
    if gpu.platform.device_type_get() == "SOFTWARE" or any(s in grafica.lower() for s in ("llvmpipe", "software")):
        sys.exit(f"gvag: la GPU no es la real, dibuja por software ({grafica})")


def sembrar(semilla):
    import numpy
    from mathutils import noise

    random.seed(semilla)
    numpy.random.seed(semilla)
    # Con 0, Blender toma la hora.
    noise.seed_set(semilla % (2**31 - 1) + 1)


def ajustar(escena, pedido):
    plano, valores = pedido["plano"], pedido["valores"]
    r = escena.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y = plano["size"]
    r.resolution_percentage = valores["porcentaje"]
    r.fps, r.fps_base = plano["fps"], 1.0
    escena.eevee.taa_render_samples = valores["muestras"]
    r.film_transparent = plano["background"] == "transparent"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA" if r.film_transparent else "RGB"
    r.image_settings.color_depth = "8"
    r.image_settings.compression = 15


def main(ruta_pedido):
    import bpy

    with open(ruta_pedido, encoding="utf-8") as f:
        pedido = json.load(f)
    comprobar_motor(bpy, pedido["motor"])
    serie, plano = pedido["serie"], pedido["plano"]
    sys.dont_write_bytecode = True
    sys.path.insert(0, os.path.join(serie, "escena"))
    sembrar(plano["semilla"])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    escena = bpy.context.scene
    escena.frame_start, escena.frame_end = 0, plano["frames"] - 1
    escena.view_settings.view_transform = "Standard"
    escena.render.engine = "BLENDER_EEVEE"
    import escena as modulo

    modulo.montar(dict(plano), pedido["nivel"])
    escena = bpy.context.scene
    ajustar(escena, pedido)
    with open(os.path.join(serie, "tandas.jsonl"), "a", encoding="utf-8") as tiempos:
        for n in pedido["fotogramas"]:
            antes = time.monotonic()
            # La misma semilla en cada fotograma: depende solo de n, se reanude donde se reanude. También antes de
            # `frame_set`, que corre los manejadores y drivers de la Escena.
            sembrar(plano["semilla"])
            escena.frame_set(n)
            sembrar(plano["semilla"])
            if hasattr(modulo, "fotograma"):
                modulo.fotograma(n)
            parcial = os.path.join(serie, f"{n:04d}.parcial.png")
            escena.render.filepath = parcial
            bpy.ops.render.render(write_still=True)
            if not png_completo(parcial):
                sys.exit(f"gvag: el fotograma {n} no salió entero en {parcial}")
            asegurar(parcial)
            os.replace(parcial, os.path.join(serie, f"{n:04d}.png"))
            tiempos.write(json.dumps({"n": n, "s": round(time.monotonic() - antes, 3)}) + "\n")
            tiempos.flush()
            if time.monotonic() - INICIO > pedido["tanda"]:
                break


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1])
