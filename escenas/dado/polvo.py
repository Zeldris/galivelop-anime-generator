"""Lo que levanta cada golpe: nubes de polvo y chinas que saltan. Todo queda puesto con claves, sin simular."""
import math

import bpy
import numpy as np

import roca
from nodos import Material

FLOJO = 4.0  # un golpe más suave que esto no levanta nada


def _material(denso, color):
    m = Material("polvo")
    nodos, lugar = m.arbol.nodes, m.sitio()
    dentro = m.nodo("ShaderNodeVectorMath", "Value", {"operation": "LENGTH"}, _0=lugar)
    forma = m.cuenta("POWER", m.rango(dentro, 1.0, 0.0), 1.6)
    info = nodos.new("ShaderNodeObjectInfo")
    # Cada nube mira a un trozo distinto del ruido.
    trozo = m.nodo("ShaderNodeVectorMath", 0, {"operation": "ADD"}, _0=lugar, _1=m.cuenta("MULTIPLY", info.outputs["Random"], 40.0))
    grumos = m.rango(m.ruido(trozo, 1.7, 5.0, 0.62), 0.38, 0.68)
    denso = m.cuenta("MULTIPLY", m.cuenta("MULTIPLY", forma, grumos), m.cuenta("MULTIPLY", info.outputs["Alpha"], denso))
    volumen = nodos.new("ShaderNodeVolumePrincipled")
    volumen.inputs["Color"].default_value = (*color, 1)
    volumen.inputs["Anisotropy"].default_value = 0.35
    m.poner(volumen.inputs["Density"], denso)
    salida = nodos["Material Output"]
    nodos.remove(m.bsdf)
    m.arbol.links.new(volumen.outputs["Volume"], salida.inputs["Volume"])
    return m.material


def _bola():
    import bmesh

    malla = bpy.data.meshes.new("nube")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
    bm.to_mesh(malla)
    bm.free()
    return malla


def _nubes(golpe, n0, fps, frames, malla, azar, semilla):
    for _ in range(4 + round(golpe.fuerza / 2.5)):
        a, sale = azar.uniform(0, 2 * math.pi), golpe.fuerza * azar.uniform(0.03, 0.10)
        x0, y0 = golpe.sitio[0] + 0.25 * math.cos(a), golpe.sitio[1] + 0.25 * math.sin(a)
        ancho, sube, tope = azar.uniform(0.3, 0.75), azar.uniform(0.05, 0.3), min(golpe.fuerza / 18, 1) * azar.uniform(0.5, 1)
        nube = bpy.data.objects.new("nube", malla)
        bpy.context.scene.collection.objects.link(nube)
        nube.rotation_euler = azar.uniform(0, 6.28, 3)
        nube.color = (1, 1, 1, 0)
        nube.keyframe_insert("color", frame=n0 - 0.01)
        for n in np.unique(np.concatenate([np.linspace(0, 6, 7), np.linspace(8, max(frames - n0, 9), 20)])):
            t = n / fps
            frena = 1 - math.exp(-5 * t)
            # Sale a ras de suelo, se frena enseguida y la arrastra un poco el viento.
            x, y = x0 + sale * frena * math.cos(a) + 0.22 * t, y0 + sale * frena * math.sin(a) + 0.06 * t
            r = 0.16 + ancho * (1 - math.exp(-3.2 * t)) + 0.12 * t
            nube.location = (x, y, roca.apoyo(x, y, semilla) + 0.05 + 0.25 * r + sube * (1 - math.exp(-2 * t)))
            nube.scale = (r, r, 0.62 * r)
            nube.color = (1, 1, 1, tope * min(t * fps / 1.5, 1) * math.exp(-2.3 * t) / (0.5 + 1.6 * r))
            for que in ("location", "scale", "color"):
                nube.keyframe_insert(que, frame=n0 + n)


def _chinas(golpe, n0, fps, gravedad, azar, semilla):
    formas = [m for m in bpy.data.meshes if m.name.startswith("piedra_")]
    for _ in range(round(golpe.fuerza * 1.3)):
        china = bpy.data.objects.new("china", formas[azar.integers(len(formas))])
        bpy.context.scene.collection.objects.link(china)
        tamano = float(np.clip(0.022 * math.exp(azar.normal(0, 0.5)), 0.009, 0.055))
        china.scale = (tamano,) * 3
        a, lado, sube = azar.uniform(0, 2 * math.pi), azar.uniform(0.8, 3.6), azar.uniform(0.25, 0.62) * golpe.fuerza
        x0, y0 = golpe.sitio[0] + 0.15 * math.cos(a), golpe.sitio[1] + 0.15 * math.sin(a)
        rueda, vuelo = azar.uniform(-14, 14, 3), 2 * sube / gravedad
        segundo = 0.45 * vuelo  # un bote más, bajo, y se queda
        for n in np.arange(0, math.ceil((vuelo + segundo) * fps) + 0.6, 0.5):
            t = min(n / fps, vuelo + segundo)
            if t < vuelo:
                alto, lejos = sube * t - gravedad * t * t / 2, lado * t
            else:
                u = t - vuelo
                alto, lejos = 0.45 * sube * u - gravedad * u * u / 2, lado * (vuelo + 0.4 * u)
            x, y = x0 + lejos * math.cos(a), y0 + lejos * math.sin(a)
            suelo = float(roca.altura(np.array([x]), np.array([y]), semilla)[0]) - roca.cero(semilla)
            china.location = (x, y, suelo + max(alto, 0) + 0.3 * tamano)
            china.rotation_euler = rueda * t
            china.keyframe_insert("location", frame=n0 + n)
            china.keyframe_insert("rotation_euler", frame=n0 + n)
        # Antes del golpe no está.
        for cuando, oculta in ((0, True), (math.ceil(n0), False)):
            china.hide_render = oculta
            china.keyframe_insert("hide_render", frame=cuando)


def levantar(golpes, fotograma_de, plano, semilla, denso, color, gravedad):
    azar = np.random.default_rng(plano["semilla"] + 900)
    malla = _bola()
    malla.materials.append(_material(denso, color))
    for golpe in golpes:
        if golpe.fuerza >= FLOJO:
            n0 = fotograma_de(golpe.t)
            _nubes(golpe, n0, plano["fps"], plano["frames"], malla, azar, semilla)
            _chinas(golpe, n0, plano["fps"], gravedad, azar, semilla)
