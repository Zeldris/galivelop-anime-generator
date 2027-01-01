"""El polvo: sale por la grieta a su paso, del hueco de la pared y de cada golpe de un bloque. Nubes con claves, sin simular."""
import math

import bpy
import numpy as np

import lugar
import movimiento
from nodos import Material
from relieve import poner_claves

COLOR, DENSO = (0.93, 0.50, 0.26), 22.0


def _material():
    m = Material("polvo")
    nodos, sitio = m.arbol.nodes, m.sitio()
    dentro = m.nodo("ShaderNodeVectorMath", "Value", {"operation": "LENGTH"}, _0=sitio)
    forma = m.cuenta("POWER", m.rango(dentro, 1.0, 0.0), 1.5)
    info = nodos.new("ShaderNodeObjectInfo")
    trozo = m.nodo("ShaderNodeVectorMath", 0, {"operation": "ADD"}, _0=sitio, _1=m.cuenta("MULTIPLY", info.outputs["Random"], 40.0))
    grumos = m.rango(m.ruido(trozo, 1.9, 6.0, 0.64), 0.40, 0.66)
    denso = m.cuenta("MULTIPLY", m.cuenta("MULTIPLY", forma, grumos), m.cuenta("MULTIPLY", info.outputs["Alpha"], DENSO))
    volumen = nodos.new("ShaderNodeVolumePrincipled")
    volumen.inputs["Color"].default_value = (*COLOR, 1)
    volumen.inputs["Anisotropy"].default_value = 0.3
    m.poner(volumen.inputs["Density"], denso)
    nodos.remove(m.bsdf)
    m.arbol.links.new(volumen.outputs["Volume"], nodos["Material Output"].inputs["Volume"])
    return m.material


def _bola(material):
    import bmesh

    malla = bpy.data.meshes.new("nube")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
    bm.to_mesh(malla)
    bm.free()
    malla.materials.append(material)
    return malla


def _nube(malla, azar, n0, frames, sitio, va, ancho, sube, tope, dura, cae=0.0):
    """Una nube que sale con velocidad `va`, se frena, crece y se deshace en `dura` segundos."""
    nube = bpy.data.objects.new("nube", malla)
    bpy.context.scene.collection.objects.link(nube)
    nube.rotation_euler = azar.uniform(0, 6.28, 3)
    n = np.unique(np.concatenate([np.linspace(0, 8, 17), np.linspace(9, max(frames - n0, 10), 24)]))
    t = n / movimiento.FPS
    frena = (1 - np.exp(-5 * t)) / 5
    r = 0.03 + ancho * (1 - np.exp(-3.4 * t)) + 0.05 * t
    x, y = sitio[0] + va[0] * frena + 0.10 * t, sitio[1] + va[1] * frena
    z = np.maximum(sitio[2] + va[2] * frena + sube * (1 - np.exp(-1.6 * t)) - cae * t * t, 0.3 * r)
    fuerza = tope * np.minimum(t / 0.05, 1) * np.exp(-t / dura) * (0.12 / (0.05 + r)) ** 1.1
    for k, valores in enumerate((x, y, z)):
        poner_claves(nube, "location", k, n0 + n, valores)
    for k in range(3):
        poner_claves(nube, "scale", k, n0 + n, r * (1, 1, 0.75)[k])
    poner_claves(nube, "color", 3, n0 + n, fuerza)
    poner_claves(nube, "hide_render", 0, [0, math.ceil(n0)], [1, 0], seguido=False)
    return nube


def levantar(tramos, bloques, plano):
    golpe, frames = plano["tiempos"]["golpe"], plano["frames"]
    azar = np.random.default_rng(plano["semilla"] + 900)
    malla, nubes = _bola(_material()), []
    # La grieta respira a trozos: unos sitios echan mucho, otros nada.
    for a, b in tramos:
        if azar.random() > 0.30 * (a.ancho / 0.05) or a.p[1] < 2.6:
            continue
        mucho = azar.uniform(0.25, 1.0) ** 1.5
        va = (azar.normal(0, 0.35), azar.normal(0, 0.3), azar.uniform(0.4, 2.2) * mucho)
        sitio = (a.p[0], a.p[1], a.p[2] + 0.01)
        nubes.append(_nube(malla, azar, golpe + a.llega + 0.3, frames, sitio, va, azar.uniform(0.08, 0.26) * (0.5 + mucho), azar.uniform(0.02, 0.15), 0.9 * mucho, azar.uniform(0.25, 0.6)))
    # Del hueco cae polvo con los bloques.
    for cara, suelta in zip(movimiento.BLOQUES, movimiento.SUELTA):
        for _ in range(4):
            u, v = cara[azar.integers(len(cara))]
            x, y, z = lugar.punto(u, v, lugar.COLUMNA - 0.03)
            nubes.append(_nube(malla, azar, golpe + suelta, frames, (x, y, z), (azar.normal(-0.2, 0.3), azar.uniform(-1.4, -0.4), 0), azar.uniform(0.10, 0.2), 0, 0.55, 0.45, 0.9))
    for bloque in bloques:
        for cuando, (x, y, z), fuerza in bloque.golpes:
            if z > 0.02:
                continue
            for _ in range(2 + round(1.6 * fuerza)):
                rumbo, sale = azar.uniform(0, 2 * math.pi), fuerza * azar.uniform(0.15, 0.55)
                va = (sale * math.cos(rumbo), sale * math.sin(rumbo), 0.1 * fuerza)
                nubes.append(_nube(malla, azar, golpe + cuando, frames, (x, y, 0.03), va, azar.uniform(0.12, 0.3), azar.uniform(0.02, 0.14), min(fuerza / 4, 1) * azar.uniform(0.4, 1), azar.uniform(0.4, 0.9)))
    return nubes
