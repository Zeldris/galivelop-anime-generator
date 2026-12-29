"""Dentro de Blender: saca en crudo una capa de la Escena copiada en la Serie, con su propio `dentro.py`.

`blender ... --python dentro_capas.py -- <pedido.json>`. Cada tanda saca una sola capa: nada pasa de una a otra.
"""
import json
import os
import sys
import time

INICIO = time.monotonic()


def es_del_material(objeto, nombre):
    return any(m is not None and m.name == nombre for m in objeto.data.materials)


def lamina_del_cono(objeto):
    return objeto.type == "MESH" and not es_del_material(objeto, "halo")


def hay_cono(bpy):
    """Si alguna lámina del cono está a la vista; antes de `ocultar`."""
    haz = bpy.data.collections["haz"]
    return not haz.hide_render and any(lamina_del_cono(o) and not o.hide_render for o in haz.all_objects)


def apuntar_cono(ruta, n, cono):
    with open(ruta, "a+b") as f:
        # Una línea cortada no se pega con la siguiente.
        if f.tell() and (f.seek(-1, os.SEEK_END), f.read(1))[1] != b"\n":
            f.write(b"\n")
        f.write((json.dumps({"n": n, "cono": cono}) + "\n").encode())
        f.flush()
        os.fsync(f.fileno())


def ocultar(bpy, capa):
    """Después de `fotograma(n)`, que devuelve a la vista lo que es suyo. Las luces se quedan."""
    fondo, haz, ola = (bpy.data.collections[n] for n in ("fondo", "haz", "ola"))
    if capa == "fondo":
        ola.hide_render = True
        for o in haz.all_objects:
            if lamina_del_cono(o):
                o.hide_render = True
        return
    fondo.hide_render = haz.hide_render = True
    # El hueco del vídeo se conoce por su material: la torre tiene objetos que se llaman igual.
    for o in ola.all_objects:
        if o.type == "MESH" and es_del_material(o, "video") != (capa == "ola-mascara"):
            o.hide_render = True


def _emisiones(material):
    return [nodo for nodo in material.node_tree.nodes if nodo.type == "EMISSION"]


def _fijar(material, entrada, color):
    for enlace in list(entrada.links):
        material.node_tree.links.remove(enlace)
    entrada.default_value = color


def _mezcla_con_el_canto(entrada, colores):
    """El nodo que, a la entrada de una emisión, mezcla el color del canto sobre lo demás; o None."""
    for enlace in entrada.links:
        nodo = enlace.from_node
        if nodo.type == "MIX" and nodo.data_type == "RGBA" and nodo.blend_type == "MIX" and not nodo.inputs[7].links:
            b = tuple(nodo.inputs[7].default_value)
            if any(all(abs(x - y) < 1e-4 for x, y in zip(b, c)) for c in colores):
                return nodo
    return None


def pintar_borde(bpy):
    """Blanco lo que es canto, también el que va mezclado en otro material, y negro lo demás, sin cambiar el alfa."""
    valores = {}
    for o in bpy.data.collections["ola"].all_objects:
        if o.type != "MESH" or es_del_material(o, "video"):
            continue
        k = 1.0 if "canto" in o.name else 0.0
        for m in o.data.materials:
            if valores.setdefault(m.name, (m, k))[1] != k:
                sys.exit(f"gvag: el material {m.name} es a la vez del canto y de otra cosa de la ola")
    # Antes de pintar: el color que emiten los materiales del canto.
    colores = [tuple(nodo.inputs[0].default_value) for m, k in valores.values() if k
               for nodo in _emisiones(m) if not nodo.inputs[0].links]
    for material, k in valores.values():
        for nodo in _emisiones(material):
            mezcla = None if k else _mezcla_con_el_canto(nodo.inputs[0], colores)
            if mezcla is None:
                _fijar(material, nodo.inputs[0], (k, k, k, 1))
            else:
                _fijar(material, mezcla.inputs[6], (0.0, 0.0, 0.0, 1))
                _fijar(material, mezcla.inputs[7], (1.0, 1.0, 1.0, 1))


def main(ruta_pedido):
    import bpy

    with open(ruta_pedido, encoding="utf-8") as f:
        pedido = json.load(f)
    serie, plano, capa = pedido["serie"], pedido["plano"], pedido["capa"]
    sys.dont_write_bytecode = True
    sys.path[:0] = [os.path.join(serie, "escena"), serie]
    import dentro  # la copia de la Serie

    # Lo mismo que `dentro.main`, en el mismo orden: las capas tienen que casar con el Render.
    dentro.comprobar_motor(bpy, pedido["motor"])
    dentro.sembrar(plano["semilla"])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    escena = bpy.context.scene
    escena.frame_start, escena.frame_end = 0, plano["frames"] - 1
    escena.view_settings.view_transform = "Standard"
    escena.render.engine = "BLENDER_EEVEE"
    import escena as modulo

    modulo.montar(dict(plano), pedido["nivel"])
    escena = bpy.context.scene
    dentro.ajustar(escena, pedido)
    if capa != "fondo":
        escena.render.film_transparent = True
        escena.render.image_settings.color_mode = "RGBA"
    if capa == "ola-borde":
        escena.view_settings.view_transform = "Raw"
        pintar_borde(bpy)
    carpeta = os.path.join(pedido["trabajo"], capa)
    for n in pedido["fotogramas"]:
        dentro.sembrar(plano["semilla"])
        escena.frame_set(n)
        dentro.sembrar(plano["semilla"])
        if hasattr(modulo, "fotograma"):
            modulo.fotograma(n)
        cono = capa == "fondo" and hay_cono(bpy)
        ocultar(bpy, capa)
        parcial = os.path.join(carpeta, f"{n:04d}.parcial.png")
        escena.render.filepath = parcial
        bpy.ops.render.render(write_still=True)
        if not dentro.png_completo(parcial):
            sys.exit(f"gvag: el fotograma {n} de {capa} no salió entero en {parcial}")
        dentro.asegurar(parcial)
        if capa == "fondo":
            # Antes de dar el PNG por hecho: si se corta aquí, se repite el fotograma.
            apuntar_cono(os.path.join(pedido["trabajo"], "cono.jsonl"), n, cono)
            dentro.asegurar(pedido["trabajo"])
        os.replace(parcial, os.path.join(carpeta, f"{n:04d}.png"))
        if time.monotonic() - INICIO > pedido["tanda"]:
            break


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1])
