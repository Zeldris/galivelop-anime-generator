"""El primer plano del dibujo hecho relieve, la zanja de la grieta y el hueco que dejan los bloques."""
import hashlib
import os

import bpy
import numpy as np

import lugar
import movimiento
from nodos import Material
from ruido import fractal, suave

CAPA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "capa-4.png")
CAPA_SHA = "4d15ac8663a678b0701f5006a6326233693a2510ebea08acf97c2a1ea4984325"
# Hacia el sol, como dicen las sombras del dibujo: bajo, desde la izquierda y por detrás.
SOL = np.array([-0.74, 0.58, 0.44])
SOL = SOL / np.linalg.norm(SOL)
SOL_RELIEVE = 10.0  # el sol que solo mide la sombra sobre el dibujo; tapa a la luz del cielo
PLACAS = 95
FUERA = 40  # píxeles de más por cada lado, para que el borde del cuadro no se transparente


class Capa:
    """El dibujo: la imagen para los materiales y sus colores, en lineal, para las cuentas."""

    def __init__(self):
        try:
            with open(CAPA, "rb") as f:
                huella = hashlib.sha256(f.read()).hexdigest()
        except FileNotFoundError:
            raise SystemExit("ecos: falta escenas/ecos/capa-4.png (no va en git; ver docs/tasks/GVAG-49.md)")
        if huella != CAPA_SHA:
            raise SystemExit(f"ecos: escenas/ecos/capa-4.png no es el dibujo aprobado (sha256 {huella[:12]}…)")
        self.imagen = bpy.data.images.load(CAPA)
        self.imagen.alpha_mode = "CHANNEL_PACKED"
        datos = np.empty(lugar.ANCHO * lugar.ALTO * 4, np.float32)
        self.imagen.pixels.foreach_get(datos)
        color = datos.reshape(lugar.ALTO, lugar.ANCHO, 4)[::-1, :, :3]
        self.color = np.where(color < 0.04045, color / 12.92, ((color + 0.055) / 1.055) ** 2.4)
        luz = self.color @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        # Dónde le da el sol al dibujo, sin el grano: media por cuadros de 16 píxeles.
        cuadros = luz.reshape(lugar.ALTO // 16, 16, lugar.ANCHO // 16, 16).mean((1, 3))
        self._sol = suave(0.045, 0.115, cuadros)

    def sol(self, u, v):
        u, v = np.clip(np.asarray(u) / 16 - 0.5, 0, 166.99), np.clip(np.asarray(v) / 16 - 0.5, 0, 94.99)
        i, j = v.astype(int), u.astype(int)
        a, b = v - i, u - j
        s = self._sol
        return (1 - a) * ((1 - b) * s[i, j] + b * s[i, j + 1]) + a * ((1 - b) * s[i + 1, j] + b * s[i + 1, j + 1])

    def parche(self):
        """Un trozo de roca del peñasco, en espejo para repetirse sin costura, con el color medio del suelo al sol."""
        trozo = self.color[1096:1208, 1968:2096]
        ancho = trozo.reshape(-1, 3).mean(0)
        suelo = self.color[1440:1530, 1400:1700].reshape(-1, 3).mean(0)
        trozo = np.clip((trozo / ancho) ** 1.15 * suelo, 0, 1)
        trozo = np.concatenate([trozo, trozo[::-1]], 0)
        trozo = np.concatenate([trozo, trozo[:, ::-1]], 1)
        alto, largo = trozo.shape[:2]
        imagen = bpy.data.images.new("parche", largo, alto, float_buffer=True)
        imagen.colorspace_settings.name = "Linear Rec.709"
        imagen.pixels.foreach_set(np.concatenate([trozo, np.ones((alto, largo, 1))], 2).astype(np.float32).ravel())
        imagen.pack()
        return imagen


def reloj(m, frames):
    """Un nodo que vale el número de fotograma."""
    nodo = m.arbol.nodes.new("ShaderNodeValue")
    poner_claves(m.arbol, nodo.outputs[0].path_from_id("default_value"), 0, [0, frames], [0, frames])
    return nodo.outputs[0]


def poner_claves(dueno, camino, indice, cuando, valores, seguido=True):
    """Claves de golpe: una a una, con cientos de piedras, tarda minutos."""
    from bpy_extras import anim_utils

    datos = dueno.animation_data_create()
    if not datos.action:
        datos.action = bpy.data.actions.new(dueno.name)
        datos.action_slot = datos.action.slots.new(dueno.id_type, dueno.name)
    curva = anim_utils.action_ensure_channelbag_for_slot(datos.action, datos.action_slot).fcurves.new(camino, index=indice)
    curva.keyframe_points.add(len(cuando))
    curva.keyframe_points.foreach_set("co", np.stack([cuando, valores], 1).astype(np.float32).ravel())
    for clave in curva.keyframe_points:
        clave.interpolation = "LINEAR" if seguido else "CONSTANT"
    curva.update()


def _normales(p):
    n = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0))
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-12
    return n * np.where((n * (p - [0, 0, lugar.OJO])).sum(2, keepdims=True) > 0, -1, 1)


def _rejilla(u0, v0, u1, v1, paso):
    u, v = np.meshgrid(np.arange(u0, u1 + paso, paso, float), np.arange(v0, v1 + paso, paso, float))
    y = np.array([lugar.fondo(a, b) for a, b in zip(u.ravel(), v.ravel())]).reshape(u.shape)
    return u, v, _a_sitio(u, v, y)


def _a_sitio(u, v, y):
    return np.stack([(u - lugar.CENTRO) / lugar.FOCAL * y, y, lugar.OJO + (lugar.HORIZONTE - v) / lugar.FOCAL * y], 2)


def _malla(nombre, u, v, p, atributos, material, vale=None):
    alto, ancho = u.shape
    k = np.arange(alto * ancho).reshape(alto, ancho)
    caras = np.stack([k[1:, :-1], k[1:, 1:], k[:-1, 1:], k[:-1, :-1]], 2).reshape(-1, 4)
    if vale is not None:
        caras = caras[vale.ravel()[caras].any(1)]
    usados, caras = np.unique(caras, return_inverse=True)
    caras = caras.reshape(-1, 4)
    malla = bpy.data.meshes.new(nombre)
    malla.vertices.add(len(usados))
    malla.vertices.foreach_set("co", p.reshape(-1, 3)[usados].astype(np.float32).ravel())
    malla.loops.add(caras.size)
    malla.loops.foreach_set("vertex_index", caras.astype(np.int32).ravel())
    malla.polygons.add(len(caras))
    malla.polygons.foreach_set("loop_start", np.arange(0, caras.size, 4, dtype=np.int32))
    malla.update(calc_edges=True)
    uv = np.stack([u / lugar.ANCHO, 1 - v / lugar.ALTO], 2).reshape(-1, 2)[usados][caras.ravel()]
    malla.uv_layers.new(name="dibujo").data.foreach_set("uv", uv.astype(np.float32).ravel())
    for clave, valor in atributos.items():
        vector = valor.ndim == 3
        capa = malla.attributes.new(clave, "FLOAT_VECTOR" if vector else "FLOAT", "POINT")
        capa.data.foreach_set("vector" if vector else "value", valor.reshape((-1, 3) if vector else -1)[usados].astype(np.float32).ravel())
    malla.shade_smooth()
    malla.materials.append(material)
    objeto = bpy.data.objects.new(nombre, malla)
    bpy.context.scene.collection.objects.link(objeto)
    return objeto, usados


def _a_grieta(p, tramos):
    """Distancia al eje de la grieta, medio ancho allí, fotograma en que llega y cuánto queda por detrás, para cada punto."""
    q = p.reshape(-1, 3)
    cerca, ancho, llega, detras = np.full(len(q), 9.0), np.full(len(q), 0.01), np.full(len(q), 99.0), np.zeros(len(q))
    nota = np.full(len(q), 1e9)
    for a, b in tramos:
        pa, ab = np.array(a.p), np.array(b.p) - a.p
        junto = np.flatnonzero(np.abs(q - pa).max(1) < 0.45 + np.abs(ab).max())
        t = np.clip((q[junto] - pa) @ ab / max(ab @ ab, 1e-12), 0, 1)
        d = np.linalg.norm(q[junto] - pa - t[:, None] * ab, axis=1)
        w = a.ancho + t * (b.ancho - a.ancho)
        gana = d / w < nota[junto]
        k = junto[gana]
        nota[k], cerca[k], ancho[k] = (d / w)[gana], d[gana], w[gana]
        llega[k] = a.llega + t[gana] * (b.llega - a.llega)
        detras[k] = q[k, 1] - pa[1] - t[gana] * ab[1]
    return [x.reshape(p.shape[:2]) for x in (cerca, ancho, llega, detras)]


def _levantar(p, normal, cerca, ancho, detras, semilla):
    """Cuánto se mueve cada punto cuando la costra se parte en placas junto a la grieta, y las juntas entre placas."""
    banda = cerca < 0.34
    q = p[banda]
    azar = np.random.default_rng(semilla + 40)
    centros = q[azar.choice(len(q), PLACAS, replace=False)]
    d = np.stack([np.linalg.norm(q - c, axis=1) for c in centros], 1)
    d += 0.02 * fractal(q * 14, 3, semilla)[:, None] * np.sin(np.arange(PLACAS))
    orden = np.argpartition(d, 1, axis=1)[:, :2]
    d1, d2 = np.take_along_axis(d, orden, 1).T
    suya = orden[:, 0]
    sube, ladea = azar.uniform(0.1, 1.0, PLACAS) ** 1.6, azar.normal(0, 0.07, (PLACAS, 3))
    w = np.clip(ancho[banda] / 0.08, 0.15, 1)
    alcance = 0.05 + 0.20 * w
    cae = suave(1.0, 0.1, (cerca[banda] - ancho[banda]) / alcance)
    # El borde de este lado apenas sube: si no, taparía el hueco.
    cae = cae * (0.22 + 0.78 * suave(-0.02, 0.03, detras[banda]))
    alto = cae * (0.034 * w * sube[suya] + ((q - centros[suya]) * ladea[suya]).sum(1))
    mueve, junta = np.zeros_like(p), np.zeros(p.shape[:2])
    mueve[banda] = normal[banda] * np.maximum(alto, 0)[:, None]
    junta[banda] = suave(0.014, 0.003, d2 - d1) * suave(0.02, 0.35, cae)
    return mueve, junta


def _a_hueco(u, v):
    """Distancia al borde del hueco de los bloques, en metros sobre la pared; negativa dentro."""
    q = np.stack([u.ravel(), v.ravel()], 1)
    mejor = np.full(len(q), 1e9)
    for cara in movimiento.BLOQUES:
        c = np.array(cara, float)
        lados = np.roll(c, -1, 0) - c
        fuera = np.stack([lados[:, 1], -lados[:, 0]], 1) / np.linalg.norm(lados, axis=1)[:, None]
        mejor = np.minimum(mejor, np.max([(q - a) @ n for a, n in zip(c, fuera)], 0))
    # Un poco de más, para que entre bloque y bloque no quede pared.
    return mejor.reshape(u.shape) * lugar.COLUMNA / lugar.FOCAL - 0.012


def _abre(m, ahora, golpe, llega):
    t = m.nodo("ShaderNodeMath", 0, {"operation": "DIVIDE", "use_clamp": True},
               _0=m.cuenta("SUBTRACT", m.cuenta("SUBTRACT", ahora, golpe), llega), _1=lugar.ABRE)
    resta = m.cuenta("SUBTRACT", 1.0, t)
    return m.cuenta("SUBTRACT", 1.0, m.cuenta("MULTIPLY", resta, resta))


def _vector(m, nombre):
    return m.nodo("ShaderNodeAttribute", "Vector", {"attribute_name": nombre})


def _material_dibujo(capa, golpe, frames):
    """El dibujo tal cual, menos donde cae la sombra de algo nuevo y donde se rompe."""
    m = Material("dibujo")
    nodos, enlaces = m.arbol.nodes, m.arbol.links
    nodos.remove(m.bsdf)
    textura = nodos.new("ShaderNodeTexImage")
    textura.image, textura.extension = capa.imagen, "EXTEND"
    ahora = reloj(m, frames)
    abre = _abre(m, ahora, golpe, m.atributo("llega"))
    cerca, ancho, sitio = m.atributo("cerca"), m.atributo("ancho"), _vector(m, "sitio")

    difusa = nodos.new("ShaderNodeBsdfDiffuse")
    difusa.inputs["Color"].default_value = (1, 1, 1, 1)
    enlaces.new(m.nodo("ShaderNodeCombineXYZ", 0, None, X=float(SOL[0]), Y=float(SOL[1]), Z=float(SOL[2])), difusa.inputs["Normal"])
    mide = nodos.new("ShaderNodeShaderToRGB")
    enlaces.new(difusa.outputs[0], mide.inputs[0])
    gris = m.nodo("ShaderNodeRGBToBW", 0, None, Color=mide.outputs["Color"])
    sombra = m.rango(gris, 0.06 * SOL_RELIEVE, 0.94 * SOL_RELIEVE, 1.0, 0.0)
    # Donde el dibujo ya está en sombra, la nueva apenas se nota.
    oscuro = m.cuenta("SUBTRACT", 1.0, m.cuenta("MULTIPLY", sombra, m.rango(m.atributo("sol"), 0, 1, 0.34, 0.60)))

    roto = m.nodo("ShaderNodeMix", 0, {"data_type": "FLOAT"}, _0=abre, _2=1.0, _3=m.atributo("tono"))
    junta = m.cuenta("SUBTRACT", 1.0, m.cuenta("MULTIPLY", m.cuenta("MULTIPLY", m.atributo("junta"), abre), 0.72))
    luz = m.cuenta("MULTIPLY", m.cuenta("MULTIPLY", oscuro, roto), junta)
    emite = nodos.new("ShaderNodeEmission")
    enlaces.new(textura.outputs["Color"], emite.inputs["Color"])
    enlaces.new(luz, emite.inputs["Strength"])

    muesca = m.rango(m.ruido(sitio, 20.0, 4.0, 0.55), 0.3, 0.7, 0.72, 1.28)
    grieta = m.cuenta("LESS_THAN", cerca, m.cuenta("MULTIPLY", m.cuenta("MULTIPLY", ancho, abre), muesca))
    borde = m.cuenta("ADD", m.atributo("hueco"), m.rango(m.ruido(sitio, 13.0, 6.0, 0.62), 0.3, 0.7, -0.026, 0.022))
    hueco = m.cuenta("MULTIPLY", m.cuenta("LESS_THAN", borde, 0.0), m.cuenta("GREATER_THAN", ahora, golpe + movimiento.ASOMA - 0.5))
    tapa = m.cuenta("MULTIPLY", textura.outputs["Alpha"], m.cuenta("SUBTRACT", 1.0, m.cuenta("MAXIMUM", grieta, hueco)))
    nada = nodos.new("ShaderNodeBsdfTransparent")
    junta_dos = nodos.new("ShaderNodeMixShader")
    enlaces.new(tapa, junta_dos.inputs[0])
    enlaces.new(nada.outputs[0], junta_dos.inputs[1])
    enlaces.new(emite.outputs[0], junta_dos.inputs[2])
    enlaces.new(junta_dos.outputs[0], nodos["Material Output"].inputs["Surface"])
    m.material.surface_render_method = "DITHERED"
    m.material.use_transparent_shadow = True
    return m.material


def _material_dentro(golpe, frames, brasa):
    """Roca recién partida, más oscura cuanto más honda; con `brasa`, un rescoldo desigual en el fondo."""
    m = Material("dentro")
    sitio, hondo = m.sitio(), m.atributo("hondo")
    color = m.mezcla(m.rango(m.ruido(sitio, 14.0, 8.0, 0.68), 0.32, 0.68), (0.10, 0.026, 0.012), (0.30, 0.088, 0.038))
    tapado = m.rango(hondo, 0.0, 0.75, 0.8, 0.05)
    color = m.mezcla(tapado, (0.004, 0.0015, 0.001), color)
    m.poner(m.bsdf.inputs["Base Color"], color)
    m.poner(m.bsdf.inputs["Roughness"], 0.95)
    m.poner(m.bsdf.inputs["Specular IOR Level"], 0.1)
    m.poner(m.bsdf.inputs["Normal"], m.relieve(m.ruido(sitio, 18.0, 6.0, 0.6), 0.03, 0.8))
    if brasa:
        ahora = reloj(m, frames)
        late = m.nodo("ShaderNodeTexNoise", 0, {"noise_dimensions": "4D"}, Vector=sitio, W=m.cuenta("MULTIPLY", ahora, 0.07),
                      Scale=5.0, Detail=3.0)
        manchas = m.cuenta("MULTIPLY", m.rango(late, 0.46, 0.66), m.rango(m.ruido(sitio, 38.0, 6.0, 0.75), 0.42, 0.66))
        fuerza = m.cuenta("MULTIPLY", m.cuenta("POWER", m.rango(hondo, 0.35, 0.9), 1.6), m.cuenta("ADD", manchas, m.cuenta("MULTIPLY", m.rango(late, 0.45, 0.7), 0.05)))
        vive = m.cuenta("MULTIPLY", m.rango(ahora, golpe, golpe + 3), m.rango(ahora, golpe + 8, golpe + 48, 1.0, 0.3))
        m.poner(m.bsdf.inputs["Emission Color"], m.mezcla(manchas, (1.0, 0.07, 0.01), (1.0, 0.25, 0.04)))
        m.poner(m.bsdf.inputs["Emission Strength"], m.cuenta("MULTIPLY", m.cuenta("MULTIPLY", fuerza, vive), m.cuenta("MULTIPLY", m.atributo("vivo"), 2.4)))
    return m.material


def _zanja(tramos, semilla, material):
    u, v, p = _rejilla(1000, 900, lugar.ANCHO - 100, lugar.ALTO + FUERA, 3)
    cerca, ancho, _, _ = _a_grieta(p, tramos)
    normal = _normales(p)
    q = cerca / ancho
    sitio = p.reshape(-1, 3)
    grano = fractal(sitio * 16, 4, semilla + 3, 0.6).reshape(q.shape)
    hondo = suave(1.45, 0.25, q + 0.22 * grano)
    # Donde la costra se levanta, lo de debajo asoma: sigue un poco más allá del borde.
    p = p - normal * (0.006 + (5.2 * ancho * hondo * (1 + 0.35 * grano)))[:, :, None]
    return _malla("zanja", u, v, p, {"hondo": hondo, "vivo": suave(0.012, 0.04, ancho)}, material, q < 3.2)[0]


def _hueco(semilla, material):
    u, v, _ = _rejilla(2290, 630, 2530, 990, 3)
    p = _a_sitio(u, v, np.full(u.shape, lugar.COLUMNA))
    d = _a_hueco(u, v)
    grano = fractal(p.reshape(-1, 3) * 9, 5, semilla + 8, 0.62).reshape(d.shape)
    # Rotura en escalones, no un cuenco.
    escalon = np.round((0.5 + 0.5 * grano) * 4) / 4
    hondo = suave(0.014, -0.05, d)
    p[:, :, 1] += 0.01 + hondo * (0.17 + 0.16 * escalon + 0.04 * grano)
    return _malla("hueco", u, v, p, {"hondo": hondo * (0.66 + 0.24 * escalon)}, material, d < 0.03)[0]


def construir(capa, tramos, plano):
    golpe, frames, semilla = plano["tiempos"]["golpe"], plano["frames"], plano["semilla"]
    u, v, p = _rejilla(-FUERA, -FUERA, lugar.ANCHO + FUERA, lugar.ALTO + FUERA, 4)
    normal = _normales(p)
    cerca, ancho, llega, detras = _a_grieta(p, tramos)
    mueve, junta = _levantar(p, normal, cerca, ancho, detras, semilla)
    nueva = _normales(p + mueve)
    tono = (0.55 + np.clip(nueva @ SOL, 0, 1)) / (0.55 + np.clip(normal @ SOL, 0, 1))
    tono = np.where(cerca < 0.4, np.clip(tono, 0.5, 1.35), 1)
    relieve, usados = _malla("relieve", u, v, p, {
        "cerca": cerca, "ancho": ancho, "llega": llega, "hueco": _a_hueco(u, v), "tono": tono, "junta": junta,
        "sol": capa.sol(u, v), "sitio": p}, _material_dibujo(capa, golpe, frames))
    relieve.shape_key_add(name="quieto")
    base, mueve, tarda = p.reshape(-1, 3)[usados], mueve.reshape(-1, 3)[usados], llega.ravel()[usados]
    # La costra se levanta al paso de la grieta: una forma por cada fotograma que tarda en correr.
    for k in range(int(lugar.CORRE) + 1):
        parte = np.clip(1 - np.abs(tarda - k), 0, 1)[:, None]
        forma = relieve.shape_key_add(name=f"parte-{k}")
        forma.data.foreach_set("co", (base + parte * mueve).astype(np.float32).ravel())
        forma.slider_max = 2
        n = golpe + k
        poner_claves(relieve.data.shape_keys, f'key_blocks["{forma.name}"].value', 0, [0, n, n + 1, n + 2, n + 4], [0, 0, 0.75, 1.15, 1])
    dentro = [_zanja(tramos, semilla, _material_dentro(golpe, frames, True)), _hueco(semilla, _material_dentro(golpe, frames, False))]
    for objeto in dentro:
        poner_claves(objeto, "hide_render", 0, [0, golpe], [1, 0], seguido=False)
    return relieve, dentro
