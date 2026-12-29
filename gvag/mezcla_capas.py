"""Con el Python de Blender, por su numpy: de las capas crudas y el Render salen las capas finales y sus medidas.

`blender ... --python mezcla_capas.py -- <pedido.json>`. Todo en los valores de 8 bits de los PNG (mezcla en sRGB) y
con escritura propia, para que ninguna gestión de color los cambie.
"""
import hashlib
import json
import os
import shutil
import struct
import sys
import time
import zlib

import numpy as np

INICIO = time.monotonic()


def leer(ruta):
    """(alto, ancho, 4) de 8 bits, de arriba abajo, tal cual está en el archivo."""
    import bpy

    imagen = bpy.data.images.load(ruta)
    imagen.colorspace_settings.name = "Non-Color"
    imagen.alpha_mode = "CHANNEL_PACKED"
    puntos = np.empty(len(imagen.pixels), np.float32)
    imagen.pixels.foreach_get(puntos)
    ancho, alto = imagen.size
    bpy.data.images.remove(imagen)
    return ocho(puntos.reshape(alto, ancho, 4)[::-1])


def ocho(x):
    return np.rint(np.clip(x, 0, 1) * 255).astype(np.uint8)


def uno(x):
    return x.astype(np.float32) / 255


def escribir_png(ruta, puntos):
    """`puntos`: (alto, ancho) gris o (alto, ancho, 4) RGBA, de 8 bits."""
    alto, ancho = puntos.shape[:2]
    filas = puntos.reshape(alto, -1)
    # Filtro «Up» en todas las filas: cada una, menos la de arriba.
    datos = np.empty((alto, filas.shape[1] + 1), np.uint8)
    datos[:, 0] = 2
    datos[0, 1:] = filas[0]
    datos[1:, 1:] = filas[1:] - filas[:-1]

    def trozo(tipo, cuerpo):
        return struct.pack(">I", len(cuerpo)) + tipo + cuerpo + struct.pack(">I", zlib.crc32(tipo + cuerpo))

    color = 0 if puntos.ndim == 2 else 6
    with open(ruta, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, color, 0, 0, 0))
                + trozo(b"sRGB", b"\0") + trozo(b"IDAT", zlib.compress(datos.tobytes(), 4)) + trozo(b"IEND", b""))


def sacar_haz(render, fondo):
    """El cono, por diferencia: el alfa más pequeño que lleva `fondo` al `render`, y su color.

    Un nivel de 8 bits no cuenta: junto al 0 o al 255 pediría un alfa enorme.
    """
    a, f = uno(render), uno(fondo)
    d, base = render.astype(np.int16) - fondo, fondo.astype(np.int16)
    sube = np.maximum(d - 1, 0) / np.maximum(255 - base, 1)
    baja = np.maximum(-d - 1, 0) / np.maximum(base, 1)
    alfa = (np.ceil(np.maximum(sube, baja).max(-1) * 255 - 1e-3) / 255).astype(np.float32)
    color = f + (a - f) / np.maximum(alfa, 1 / 255)[..., None]
    color[alfa <= 0] = 0
    return np.dstack([ocho(color), ocho(alfa)])


def ajustar_ola(render, fondo, ola, hueco):
    """La ola de Blender mezcla en luz lineal: sus bordes sobre la Escena se ajustan a la mezcla en sRGB."""
    salida = ola.copy()
    donde = (hueco[..., 3] == 0) & (ola[..., 3] > 0) & (ola[..., 3] < 255)
    a, f, c = uno(render[donde]), uno(fondo[donde]), uno(ola[donde][:, :3])
    d = c - f
    # Con el color casi igual que el fondo no hay quien distinga el alfa: se deja el de Blender.
    claro = np.abs(d).max(-1) > 2.5 / 255
    alfa = np.where(claro, ((a - f) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-9), uno(ola[donde][:, 3]))
    alfa = uno(ocho(alfa))
    color = f + (a - f) / np.maximum(alfa, 1 / 255)[:, None]
    color[alfa <= 0] = 0
    salida[donde] = np.column_stack([ocho(color), ocho(alfa)])
    return salida


def encima(abajo, color, alfa):
    return alfa[..., None] * color + (1 - alfa[..., None]) * abajo


def a_lineal(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def a_srgb(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 0) ** (1 / 2.4) - 0.055)


def medir(render, fondo, haz, hueco=None, mascara=None, ola=None):
    """Del montaje contra el Render: % de píxeles a más de 2 niveles en algún canal, y el máximo.

    Los bordes de la ola sobre el vídeo llevan el alfa de Blender: se montan como él, en luz lineal.
    """
    r = encima(uno(fondo), uno(haz[..., :3]), uno(haz[..., 3]))
    if ola is not None:
        r = encima(r, uno(hueco[..., :3]), uno(mascara))
        abajo, color, alfa = r, uno(ola[..., :3]), uno(ola[..., 3])
        r = encima(abajo, color, alfa)
        borde = (mascara > 0) & (alfa > 0) & (alfa < 1)
        r[borde] = a_srgb(encima(a_lineal(abajo[borde]), a_lineal(color[borde]), alfa[borde]))
    dif = np.abs(ocho(r).astype(np.int16) - render[..., :3].astype(np.int16)).max(-1)
    return {"pct": round(float((dif > 2).mean() * 100), 5), "max": int(dif.max())}


def _huella(puntos):
    return hashlib.sha1(puntos.tobytes()).hexdigest()


def leer_conos(ruta):
    """{n: si había cono}; vale la última, y una línea cortada no cuenta."""
    conos = {}
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            try:
                dato = json.loads(linea)
                conos[dato["n"]] = dato["cono"]
            except (ValueError, KeyError, TypeError):
                pass
    return conos


def mezclar(pedido, n):
    """Las capas finales del fotograma `n`, en disco, y su medida."""
    nombre, trabajo, destino = f"{n:04d}.png", pedido["trabajo"], pedido["destino"]

    def guardar(capa, puntos=None, copia=None):
        final = os.path.join(destino, capa, nombre)
        parcial = os.path.join(destino, capa, f"{n:04d}.parcial.png")
        if copia:
            shutil.copyfile(copia, parcial)
        else:
            escribir_png(parcial, puntos)
        dentro.asegurar(parcial)
        os.replace(parcial, final)

    render = leer(os.path.join(pedido["serie"], nombre))
    crudo = os.path.join(trabajo, "fondo", nombre)
    fondo = leer(crudo)
    rgb = fondo[..., :3]
    con_ola = pedido["ola"][0] <= n <= pedido["ola"][1]
    # Con la ola delante no se puede sacar por diferencia: se da por vacío, y si no lo es, el montaje no casa.
    haz = np.zeros_like(fondo) if con_ola else sacar_haz(render[..., :3], rgb)
    guardar("fondo", copia=crudo)
    guardar("haz", haz)
    medida = {"n": n, "cono": leer_conos(os.path.join(trabajo, "cono.jsonl"))[n], "haz_vacio": not haz[..., 3].any(),
              "huellas": {"fondo": _huella(rgb), "haz": _huella(haz)}}
    if not con_ola:
        medida.update(medir(render, rgb, haz))
        return medida
    ola, hueco, borde = (leer(os.path.join(trabajo, c, nombre)) for c in ("ola", "ola-mascara", "ola-borde"))
    mascara = hueco[..., 3]
    final = ajustar_ola(render[..., :3], rgb, ola, hueco)
    guardar("ola", final)
    guardar("ola-mascara", mascara)
    # Con el alfa de la `ola` entregada, no con el de Blender: si no, al teñir queda un filo sin teñir.
    canto = ocho(uno(borde[..., 0]) * uno(final[..., 3]))
    guardar("ola-borde", canto)
    medida.update(medir(render, rgb, haz, hueco, mascara, final))
    medida["cubre"] = round(float((final[..., 3] >= 253).mean()), 6)
    medida["ola_se_ve"] = bool(final[..., 3].any())
    medida["borde_vacio"] = not canto.any()
    medida["mascara"] = [int(mascara.min()), int(mascara.max()), round(float(mascara.mean()) / 255, 6)]
    medida["huellas"]["ola-mascara"] = _huella(mascara)
    return medida


def main(ruta_pedido):
    global dentro
    with open(ruta_pedido, encoding="utf-8") as f:
        pedido = json.load(f)
    sys.dont_write_bytecode = True
    sys.path.insert(0, pedido["serie"])
    import dentro  # la copia de la Serie

    with open(pedido["medidas"], "a+b") as medidas:
        # Una línea cortada no se pega con la siguiente.
        if medidas.tell() and (medidas.seek(-1, os.SEEK_END), medidas.read(1))[1] != b"\n":
            medidas.write(b"\n")
        for n in pedido["fotogramas"]:
            medidas.write((json.dumps(mezclar(pedido, n)) + "\n").encode())
            medidas.flush()
            os.fsync(medidas.fileno())
            if time.monotonic() - INICIO > pedido["tanda"]:
                break


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1])
