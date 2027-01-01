"""El polvo: sale por la grieta a su paso, del hueco de la pared y de cada golpe de un bloque.

Son láminas de cara a la cámara, con claves y sin simular: un volumen de Eevee no llega a la finura del dibujo.
"""
import math

import bpy
import numpy as np

import lugar
import movimiento
from nodos import Material
from relieve import poner_claves

# La arena del dibujo al sol y a la sombra, en lineal.
AL_SOL, EN_SOMBRA = (0.72, 0.232, 0.090), (0.34, 0.066, 0.025)
HACIA_EL_SOL = (-0.10, 0.07, 0.0)  # en la lámina: cuánto se mira hacia el sol para saber qué lado alumbra


def _material():
    m = Material("polvo")
    nodos, enlaces = m.arbol.nodes, m.arbol.links
    nodos.remove(m.bsdf)
    info = nodos.new("ShaderNodeObjectInfo")
    sitio = m.sitio()
    suerte = m.cuenta("MULTIPLY", info.outputs["Random"], 60.0)
    movido = m.nodo("ShaderNodeVectorMath", 0, {"operation": "ADD"}, _0=sitio, _1=suerte)
    # Retorcido por otro ruido: jirones, no borrones.
    tuerce = m.nodo("ShaderNodeTexNoise", "Color", None, Vector=movido, Scale=1.3, Detail=3.0)
    tuerce = m.nodo("ShaderNodeVectorMath", 0, {"operation": "SCALE"}, _0=tuerce, Scale=0.9)
    movido = m.nodo("ShaderNodeVectorMath", 0, {"operation": "ADD"}, _0=movido, _1=tuerce)
    grumos = m.ruido(movido, 1.7, 9.0, 0.60)
    lado = m.ruido(m.nodo("ShaderNodeVectorMath", 0, {"operation": "ADD"}, _0=movido, _1=HACIA_EL_SOL), 1.7, 4.0, 0.60)

    lejos = m.nodo("ShaderNodeVectorMath", "Value", {"operation": "LENGTH"}, _0=sitio)
    # El ruido se come la forma desde fuera: el borde queda deshecho y el centro, desigual.
    forma = m.cuenta("SUBTRACT", m.cuenta("ADD", grumos, m.rango(lejos, 0.0, 1.0, 0.16, -0.42)), 0.38)
    densa = m.nodo("ShaderNodeMapRange", 0, {"interpolation_type": "SMOOTHSTEP"}, _0=forma, _1=0.0, _2=0.42)
    densa = m.cuenta("MULTIPLY", densa, m.nodo("ShaderNodeMapRange", 0, {"interpolation_type": "SMOOTHSTEP"}, _0=lejos, _1=1.0, _2=0.6))
    densa = m.cuenta("MULTIPLY", densa, _lejos_de_la_roca(m))
    tapa = m.nodo("ShaderNodeMath", 0, {"operation": "MULTIPLY", "use_clamp": True}, _0=densa, _1=info.outputs["Alpha"])

    da = m.rango(m.cuenta("SUBTRACT", grumos, lado), -0.07, 0.07)
    color = m.mezcla(da, EN_SOMBRA, AL_SOL)
    color = m.nodo("ShaderNodeVectorMath", 0, {"operation": "MULTIPLY"}, _0=color, _1=info.outputs["Color"])
    emite, nada, junta = nodos.new("ShaderNodeEmission"), nodos.new("ShaderNodeBsdfTransparent"), nodos.new("ShaderNodeMixShader")
    enlaces.new(color, emite.inputs["Color"])
    enlaces.new(tapa, junta.inputs[0])
    enlaces.new(nada.outputs[0], junta.inputs[1])
    enlaces.new(emite.outputs[0], junta.inputs[2])
    enlaces.new(junta.outputs[0], nodos["Material Output"].inputs["Surface"])
    m.material.surface_render_method = "BLENDED"
    m.material.use_transparent_shadow = True
    return m.material


def _lejos_de_la_roca(m):
    """De 0 a 1: al llegar al suelo, a la pared o al peñasco se desvanece, para que no se vea el corte de la lámina."""
    p = m.nodo("ShaderNodeNewGeometry", "Position")
    x, y, z = (m.nodo("ShaderNodeSeparateXYZ", k, None, _0=p) for k in range(3))
    suelo = m.rango(z, 0.0, 0.07)
    pared = m.rango(y, lugar.COLUMNA, lugar.COLUMNA - 0.06)
    lado = m.rango(m.cuenta("SUBTRACT", x, m.cuenta("MULTIPLY", z, lugar.INCLINA)), lugar.PIE_CONTRAFUERTE, lugar.PIE_CONTRAFUERTE - 0.10)
    desde = m.nodo("ShaderNodeVectorMath", 0, {"operation": "SUBTRACT"}, _0=p, _1=lugar.PENASCO)
    desde = m.nodo("ShaderNodeVectorMath", 0, {"operation": "DIVIDE"}, _0=desde, _1=lugar.RADIOS)
    penasco = m.rango(m.nodo("ShaderNodeVectorMath", "Value", {"operation": "LENGTH"}, _0=desde), 0.97, 1.20)
    return m.cuenta("MULTIPLY", m.cuenta("MULTIPLY", suelo, pared), m.cuenta("MULTIPLY", lado, penasco))


def _lamina(material):
    malla = bpy.data.meshes.new("nube")
    malla.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    malla.materials.append(material)
    return malla


def _nube(malla, azar, capa, n0, frames, sitio, va, ancho, sube, tope, dura, cae=0.0, chata=1.0, claro=0.0, brio=1.0):
    """Una nube que sale con velocidad `va`, se frena, crece (más deprisa con `brio`) y se deshace en `dura` segundos."""
    nube = bpy.data.objects.new("nube", malla)
    bpy.context.scene.collection.objects.link(nube)
    nube.visible_shadow = False
    n = np.unique(np.concatenate([np.linspace(0, 8, 17), np.linspace(9, max(frames - n0, 10), 24)]))
    t = n / movimiento.FPS
    frena = (1 - np.exp(-5 * t)) / 5
    r = 0.03 + ancho * (1 - np.exp(-3.4 * brio * t)) + 0.07 * t
    x, y = sitio[0] + va[0] * frena + 0.10 * t, sitio[1] + va[1] * frena
    z = sitio[2] + va[2] * frena + sube * (1 - np.exp(-1.6 * brio * t)) - cae * t * t
    z = np.maximum(z, 0.35 * r * chata)
    fuerza = tope * np.minimum(t * brio / 0.07, 1) * np.exp(-t / dura) * np.clip((frames / movimiento.FPS + 0.4 - n0 / movimiento.FPS - t) / 0.5, 0, 1)
    for k, valores in enumerate((x, y, z)):
        poner_claves(nube, "location", k, n0 + n, valores)
    for k in range(2):
        poner_claves(nube, "scale", k, n0 + n, r * (1, chata)[k])
    nube.rotation_euler = (math.pi / 2, 0, -math.atan2(sitio[0], sitio[1]))
    # Con la luz que el dibujo tiene en ese sitio; cuanto más alta, más sol.
    sol = float(capa.sol(*lugar.en_dibujo(sitio)))
    sol = max(sol, min(sitio[2] / 1.2, 0.7), claro)
    for k, rojo in enumerate((1.0, 1.35, 1.5)):
        nube.color[k] = ((0.46 + 0.54 * sol) * azar.uniform(0.9, 1.08)) ** rojo * (1 if claro == 0 else (1, 0.93, 0.88)[k])  # la arena que levantan los bloques, algo más roja
    poner_claves(nube, "color", 3, n0 + n, fuerza)
    poner_claves(nube, "hide_render", 0, [0, math.ceil(n0) - 0.5], [1, 0], seguido=False)
    return nube


def levantar(capa, tramos, bloques, plano):
    golpe, frames = plano["tiempos"]["golpe"], plano["frames"]
    azar = np.random.default_rng(plano["semilla"] + 900)
    malla, nubes = _lamina(_material()), []
    # La grieta respira a trozos: unos sitios echan mucho, otros nada.
    for a, b in tramos:
        if azar.random() > 0.42 * (a.ancho / 0.05) or a.p[1] < 2.3:
            continue
        mucho = azar.uniform(0.2, 1.0) ** 1.6
        va = (azar.normal(0.1, 0.35), azar.normal(0, 0.2), azar.uniform(0.3, 1.9) * mucho)
        nubes.append(_nube(malla, azar, capa, golpe + a.llega + 0.3, frames, (a.p[0], a.p[1], a.p[2] + 0.01), va, azar.uniform(0.10, 0.34) * (0.5 + mucho),
                           azar.uniform(0.02, 0.15), 0.55 * mucho ** 0.5, azar.uniform(0.3, 0.75), chata=azar.uniform(0.5, 1.1)))
    for bloque in bloques:
        # Del hueco cae un hilo de polvo con cada trozo.
        x, y, z = bloque.poses[0][0]
        for _ in range(2):
            nubes.append(_nube(malla, azar, capa, golpe + bloque.suelta, frames, (x + azar.normal(0, 0.05), lugar.COLUMNA - 0.08, z - 0.04),
                               (azar.normal(-0.15, 0.2), azar.uniform(-0.9, -0.3), 0), azar.uniform(0.08, 0.18), 0, 0.34, 0.35, 1.1, chata=azar.uniform(1.0, 1.7)))
        peso = min((bloque.radio / 0.16) ** 1.5, 1.6)
        for cuando, (x, y, z), fuerza in bloque.golpes:
            if z > 0.02:
                continue
            # Una nube baja que se abre a los dos lados: cada jirón, a su paso; los que corren más son los más bajos.
            golpea = min(fuerza / 3.5, 1.2) * peso
            for k in range(1 + round(6 * golpea)):
                lado = (1 if k % 2 else -0.6) * azar.uniform(0.1, 1.0)  # a la izquierda, menos: allí está la grieta
                va = (lado * 3.2 * golpea ** 0.5, azar.uniform(-0.9, 0.2), 0.42 * (1.2 - abs(lado)) * fuerza)
                nubes.append(_nube(malla, azar, capa, golpe + cuando, frames, (x + 0.5 * bloque.radio * lado, y - 0.05, 0.03), va,
                                   azar.uniform(0.22, 0.44) * golpea ** 0.5, azar.uniform(0.06, 0.22), min(0.4 + 0.4 * golpea, 0.9) * azar.uniform(0.6, 1.0),
                                   azar.uniform(0.35, 0.85), chata=azar.uniform(0.6, 0.95), claro=0.36, brio=2.6))
    return nubes
