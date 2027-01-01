"""Lo que le pasa al dado ya parado: si falla, el hueso se raja; si acierta, el número prende."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector, kdtree

import d20
from nodos import Material

TRAMOS = 6  # en cuántos golpes de talla se abre la raja
SUBE = 0.12  # rumbo de la raja larga, en radianes desde el filo hacia el número


def _ajeno(material):
    """El atajo de `nodos.Material` sobre un material que ya existe."""
    m = Material.__new__(Material)
    m.material, m.arbol = material, material.node_tree
    m.bsdf = m.arbol.nodes["Principled BSDF"]
    return m


def _reloj(m, claves, recta=True):
    """Un valor del material que cambia con el tiempo: {fotograma: valor}."""
    n = m.arbol.nodes.new("ShaderNodeValue")
    for f, v in claves.items():
        n.outputs[0].default_value = v
        n.outputs[0].keyframe_insert("default_value", frame=f)
    if recta:
        rectas(m.arbol)
    return n.outputs[0]


def rectas(dueno):
    from bpy_extras import anim_utils

    datos = dueno.animation_data
    for curva in anim_utils.action_get_channelbag_for_slot(datos.action, datos.action_slot).fcurves:
        for clave in curva.keyframe_points:
            clave.interpolation = "LINEAR"


# --- falla -----------------------------------------------------------------------------------------------------------

def _libra(numero):
    """Función que dice cuánto le falta a un punto para pisar el número de arriba; lejos de su cara, mucho."""
    cara = d20.CARAS[numero]
    tramos = [(*a, b[0] - a[0], b[1] - a[1]) for trazo in d20.trazos(numero) for a, b in zip(trazo, trazo[1:])]

    def lejos(p):
        p = p.tolist()
        frente = d20.punto(p, cara.normal)
        if frente < 0.6:
            return 9.0
        x, y = d20.punto(p, cara.derecha) / frente, d20.punto(p, cara.arriba) / frente
        menos = 9.0
        for ax, ay, dx, dy in tramos:
            s = min(max(((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0), 1)
            menos = min(menos, math.hypot(x - ax - s * dx, y - ay - s * dy))
        return menos

    return lejos


def _rajas(numero, giro, semilla):
    """Puntos de las rajas sobre la esfera: (dirección, ancho, cuándo llega de 0 a 1). Nacen en el filo de delante."""
    azar = np.random.default_rng(semilla)
    pose = np.array(d20.pose(numero, giro))
    cara, libra = d20.CARAS[numero], _libra(numero)
    # El filo de la cara de arriba que queda más cerca de la cámara (hacia -y).
    puntas = sorted(cara.vertices, key=lambda v: (pose @ np.array(v))[1])[:2]
    nace = np.array(puntas[0]) * 0.80 + np.array(puntas[1]) * 0.20
    nace /= np.linalg.norm(nace)
    puntos = []

    def andar(p, guia, ancho, cuando, largo, nivel):
        """Sigue su rumbo en tramos rectos y quebrados; si llega al número, ahí se para."""
        paso, hecho, queda, desvio = 0.008, 0.0, 0.0, 0.0
        while hecho < largo and len(puntos) < 9000:
            if queda <= 0:
                queda = azar.uniform(0.04, 0.15)
                desvio = -math.copysign(azar.uniform(0.15, 0.6), desvio or azar.normal())
                if nivel < 3 and hecho > 0.05 and azar.random() < 0.5:
                    andar(p, _gira(p, guia, -math.copysign(azar.uniform(0.6, 1.1), desvio)), ancho * 0.55,
                          cuando + 0.5 * hecho, (largo - hecho) * azar.uniform(0.2, 0.5), nivel + 1)
            q = p + paso * _gira(p, guia, desvio)
            q /= np.linalg.norm(q)
            if libra(q) < 0.07:
                return
            p, guia = q, guia - (guia @ q) * q
            guia /= np.linalg.norm(guia)
            hecho, queda = hecho + paso, queda - paso
            puntos.append((p, max(ancho * (0.35 + 0.65 * (1 - hecho / largo)), 0.008), cuando + 0.5 * hecho))

    a_la_cara = np.array(cara.normal) - (np.array(cara.normal) @ nace) * nace
    a_la_cara /= np.linalg.norm(a_la_cara)
    # Una raja larga que cruza el dado junto al número, y otra que se abre hacia el lado contrario.
    for lado, ancho, largo in ((SUBE, 0.034, 1.5), (math.pi + 0.25, 0.034, 1.3), (-SUBE * 2.2, 0.020, 0.8)):
        andar(nace, _gira(nace, a_la_cara, lado), ancho, 0.0, largo, 0)
    tope = max(c for _, _, c in puntos)
    return [(p, a, c / tope) for p, a, c in puntos]


def _gira(eje, v, angulo):
    return v * math.cos(angulo) + np.cross(eje, v) * math.sin(angulo)


def rajar(dado, numero, giro, semilla, claves):
    """Abre las rajas según `claves` ({fotograma: cuánto va, de 0 a 1}): hondura en la malla y negro en el hueso."""
    malla = dado.data
    puntos = np.empty(len(malla.vertices) * 3, dtype=np.float32)
    malla.vertices.foreach_get("co", puntos)
    puntos = puntos.reshape(-1, 3)
    dirs = puntos / np.linalg.norm(puntos, axis=1, keepdims=True)
    arbol = kdtree.KDTree(len(dirs))
    for i, d in enumerate(dirs.tolist()):
        arbol.insert(d, i)
    arbol.balance()
    raja, cuando = np.zeros(len(dirs)), np.ones(len(dirs))
    rajas = _rajas(numero, giro, semilla)
    for p, ancho, c in rajas:
        for _, i, lejos in arbol.find_range(Vector(p), ancho):
            v = 1 - lejos / ancho
            if v > raja[i]:
                raja[i] = v
            cuando[i] = min(cuando[i], c)
    for nombre, valores in (("raja", raja), ("cuando", cuando)):
        malla.attributes.new(nombre, "FLOAT", "POINT").data.foreach_set("value", valores.astype(np.float32))
    dado.shape_key_add(name="entero")
    fotogramas, avances = list(claves), list(claves.values())
    for k in range(TRAMOS):
        aqui = (cuando * TRAMOS).astype(int).clip(0, TRAMOS - 1) == k
        hundido = puntos * (1 - 0.085 * (raja * aqui) ** 0.7)[:, None]
        clave = dado.shape_key_add(name=f"raja-{k}")
        clave.data.foreach_set("co", hundido.astype(np.float32).reshape(-1))
        abre = float(np.interp((k + 0.5) / TRAMOS, avances, fotogramas))
        for f, v in ((abre - 0.7, 0.0), (abre + 0.7, 1.0)):
            clave.value = v
            clave.keyframe_insert("value", frame=f)
    m = _ajeno(malla.materials[0])
    va = _reloj(m, claves)
    color = m.bsdf.inputs["Base Color"]
    abierta = m.cuenta("MULTIPLY", m.rango(m.atributo("raja"), 0.1, 0.55), m.cuenta("LESS_THAN", m.atributo("cuando"), va))
    m.poner(color, m.mezcla(m.cuenta("MULTIPLY", abierta, 0.96), color.links[0].from_socket, (0.012, 0.006, 0.004)))
    return [(p, c) for p, _, c in rajas]


def astillas(rajas, pose, centro, cuando_abre, plano, gravedad, suelo):
    """Esquirlas de hueso que saltan de la raja al abrirse."""
    azar = np.random.default_rng(plano["semilla"] + 50)
    formas = [m for m in bpy.data.meshes if m.name.startswith("piedra_")]
    hueso = Material("esquirla")
    hueso.poner(hueso.bsdf.inputs["Base Color"], (0.66, 0.52, 0.34))
    hueso.poner(hueso.bsdf.inputs["Roughness"], 0.6)
    copias = [f.copy() for f in formas[:4]]
    for c in copias:
        c.materials.clear()
        c.materials.append(hueso.material)
    fps = plano["fps"]
    for _ in range(46):
        p, c = rajas[azar.integers(len(rajas))]
        fuera = pose @ p
        if fuera[2] < 0.1:
            continue
        sale = centro + fuera * 1.06
        vuela = fuera * azar.uniform(0.8, 2.6) + np.array((azar.normal(0, 0.5), azar.normal(0, 0.5), azar.uniform(3, 9)))
        n0 = cuando_abre(c) + azar.uniform(-0.4, 0.8)
        o = bpy.data.objects.new("esquirla", copias[azar.integers(len(copias))])
        bpy.context.scene.collection.objects.link(o)
        t0 = float(np.clip(0.016 * math.exp(azar.normal(0, 0.5)), 0.007, 0.04))
        o.scale = (t0, t0 * azar.uniform(0.3, 0.8), t0 * 0.4)
        rueda, quieta = azar.uniform(-16, 16, 3), None
        for k in range(0, 44):
            t = k / 2 / fps
            q = sale + vuela * t + np.array((0, 0, -gravedad * t * t / 2))
            bajo = suelo(q[0], q[1]) + 0.3 * t0
            if quieta is None and q[2] <= bajo:
                quieta = (q[0], q[1], bajo)
            if quieta is None:
                o.rotation_euler = rueda * t
            o.location = quieta or q
            o.keyframe_insert("location", frame=n0 + k / 2)
            o.keyframe_insert("rotation_euler", frame=n0 + k / 2)
        for f, oculta in ((0, True), (math.ceil(n0), False)):
            o.hide_render = oculta
            o.keyframe_insert("hide_render", frame=f)


# --- acierta ---------------------------------------------------------------------------------------------------------

def encender(dado, numero, prende):
    """El número pasa de brasa a fuego y el hueso de alrededor se tuesta."""
    malla = dado.data
    puntos = np.empty(len(malla.vertices) * 3, dtype=np.float32)
    malla.vertices.foreach_get("co", puntos)
    puntos = puntos.reshape(-1, 3)
    cara = d20.CARAS[numero]
    frente = puntos @ np.array(cara.normal)
    frente = np.where(frente > 0.1, frente, 0.1)
    x, y = puntos @ np.array(cara.derecha) / frente, puntos @ np.array(cara.arriba) / frente
    lejos = np.full(len(puntos), 9.0)
    for trazo in d20.trazos(numero):
        for a, b in zip(trazo, trazo[1:]):
            a, b = np.array(a), np.array(b)
            t = np.clip(((x - a[0]) * (b - a)[0] + (y - a[1]) * (b - a)[1]) / max((b - a) @ (b - a), 1e-9), 0, 1)
            lejos = np.minimum(lejos, np.hypot(x - a[0] - t * (b - a)[0], y - a[1] - t * (b - a)[1]))
    lejos[frente < 0.55] = 9.0
    malla.attributes.new("lejos", "FLOAT", "POINT").data.foreach_set("value", lejos.astype(np.float32))

    m = _ajeno(malla.materials[0])
    va = _reloj(m, prende)
    lugar = m.sitio()
    tiempo = _reloj(m, {0: 0.0, 300: 20.0})
    sube = m.nodo("ShaderNodeCombineXYZ", 0, None, X=tiempo, Y=m.cuenta("MULTIPLY", tiempo, 0.6), Z=tiempo)
    late = m.rango(m.ruido(m.nodo("ShaderNodeVectorMath", 0, {"operation": "ADD"}, _0=lugar, _1=m.nodo(
        "ShaderNodeVectorMath", 0, {"operation": "SCALE"}, _0=sube, Scale=0.25)), 5.0, 3.0), 0.3, 0.7, 0.45, 1.0)
    d = m.cuenta("ADD", m.atributo("lejos"), m.rango(m.ruido(lugar, 9.0, 5.0, 0.65), 0.3, 0.7, -0.07, 0.07))
    # Tostado: avanza desde el número.
    color = m.bsdf.inputs["Base Color"]
    hasta = m.cuenta("MULTIPLY", va, 0.27)
    tostado = m.cuenta("MULTIPLY", m.rango(m.cuenta("SUBTRACT", d, hasta), 0.03, -0.10), m.rango(va, 0.1, 0.5))
    m.poner(color, m.mezcla(m.cuenta("MULTIPLY", tostado, 0.9), color.links[0].from_socket, (0.03, 0.014, 0.008)))
    # Brasa: el fondo del surco, y un filo que corre por delante de lo tostado.
    fondo = m.cuenta("MULTIPLY", m.rango(m.atributo("lejos"), 0.052, 0.012), m.rango(va, 0.0, 0.45))
    filo = m.rango(m.nodo("ShaderNodeMath", 0, {"operation": "ABSOLUTE"}, _0=m.cuenta("SUBTRACT", d, hasta)), 0.022, 0.0)
    filo = m.cuenta("MULTIPLY", m.cuenta("MULTIPLY", filo, 0.35), m.cuenta("MULTIPLY", m.rango(va, 0.15, 0.3), m.rango(late, 0.5, 0.9)))
    brasa = m.cuenta("MULTIPLY", m.cuenta("MAXIMUM", fondo, filo), late)
    m.poner(m.bsdf.inputs["Emission Color"], m.mezcla(m.rango(brasa, 0.2, 0.95), (1.0, 0.10, 0.012), (1.0, 0.50, 0.12)))
    m.poner(m.bsdf.inputs["Emission Strength"], m.cuenta("MULTIPLY", m.cuenta("POWER", brasa, 1.4), 9.0))


def _material_llama(prende):
    m = Material("llama")
    nodos = m.arbol.nodes
    lugar = m.sitio()
    partes = nodos.new("ShaderNodeSeparateXYZ")
    m.poner(partes.inputs[0], lugar)
    x, z = partes.outputs[0], partes.outputs[2]
    info = nodos.new("ShaderNodeObjectInfo")
    suyo = m.cuenta("MULTIPLY", info.outputs["Random"], 50.0)
    tiempo, va = _reloj(m, {0: 0.0, 300: 10.0}), _reloj(m, prende)

    def ruido(ancho, alto, prisa, escala, detalle):
        donde = m.nodo("ShaderNodeCombineXYZ", 0, None, X=m.cuenta("ADD", m.cuenta("MULTIPLY", x, ancho), suyo), Y=suyo,
                       Z=m.cuenta("SUBTRACT", m.cuenta("MULTIPLY", z, alto), m.cuenta("MULTIPLY", tiempo, prisa)))
        return m.ruido(donde, escala, detalle)

    ondea = m.cuenta("MULTIPLY", m.cuenta("SUBTRACT", ruido(0.6, 1.0, 1.5, 2.2, 2.0), 0.5), m.cuenta("MULTIPLY", z, 1.5))
    lado = m.cuenta("MULTIPLY", m.nodo("ShaderNodeMath", 0, {"operation": "ABSOLUTE"}, _0=m.cuenta("ADD", x, ondea)), 2.0)
    alto = m.cuenta("DIVIDE", z, m.cuenta("MAXIMUM", va, 0.02))
    lengua = m.cuenta("SUBTRACT", m.cuenta("SUBTRACT", 1.0, m.cuenta("POWER", alto, 0.8)), m.cuenta("POWER", lado, 1.5))
    f = m.cuenta("ADD", lengua, m.cuenta("MULTIPLY", m.cuenta("SUBTRACT", ruido(2.2, 1.0, 1.9, 3.0, 4.0), 0.55), 1.7))
    f = m.cuenta("MULTIPLY", m.rango(f, 0.10, 0.75), m.rango(z, 0.0, 0.10))
    f = m.cuenta("MULTIPLY", f, m.cuenta("GREATER_THAN", va, 0.03))
    emite = nodos.new("ShaderNodeEmission")
    m.poner(emite.inputs["Color"], m.mezcla(m.rango(f, 0.15, 0.9), (1.0, 0.11, 0.012), (1.0, 0.46, 0.10)))
    m.poner(emite.inputs["Strength"], m.cuenta("MULTIPLY", m.cuenta("POWER", f, 1.6), 1.9))
    suma = nodos.new("ShaderNodeAddShader")
    m.poner(suma.inputs[0], emite.outputs[0])
    m.poner(suma.inputs[1], nodos.new("ShaderNodeBsdfTransparent").outputs[0])
    nodos.remove(m.bsdf)
    m.arbol.links.new(suma.outputs[0], nodos["Material Output"].inputs["Surface"])
    m.material.surface_render_method = "BLENDED"
    return m.material


def llamas(numero, giro, alto, prende, camara, semilla):
    """Lenguas de fuego en láminas que miran a la cámara: las altas detrás del número y las bajas, a los lados."""
    azar = np.random.default_rng(semilla + 70)
    malla = bpy.data.meshes.new("llama")
    malla.from_pydata([(-0.5, 0, 0), (0.5, 0, 0), (0.5, 0, 1), (-0.5, 0, 1)], [], [(0, 1, 2, 3)])
    malla.materials.append(_material_llama(prende))
    pose, cara = np.array(d20.pose(numero, giro)), d20.CARAS[numero]
    esquinas = [pose @ np.array(v) for v in cara.vertices]
    sitios = []
    for a, b in zip(esquinas, esquinas[1:] + esquinas[:1]):
        for t in np.linspace(0.08, 0.92, 5):
            p = a + t * (b - a)
            sitios.append((p[0] * 0.9, p[1] * 0.9))
    gira = math.atan2(camara[0], -camara[1])
    for x, y in sitios:
        detras = np.clip((y + 0.5) / 1.1, 0, 1)
        talla = (0.24 + 0.75 * detras) * azar.uniform(0.75, 1.2)
        o = bpy.data.objects.new("llama", malla)
        bpy.context.scene.collection.objects.link(o)
        o.location = (x, y, alto + 0.93)
        # Echadas hacia atrás: desde tan arriba, una lámina de pie se vería de canto.
        o.rotation_euler = (math.radians(-24), 0, gira + azar.normal(0, 0.15))
        o.scale = (0.42 * talla + 0.16, 1, 1.25 * talla)
        o.visible_shadow = False


def pavesas(alto, n0, plano):
    azar = np.random.default_rng(plano["semilla"] + 80)
    m = Material("pavesa")
    m.poner(m.bsdf.inputs["Emission Color"], (1.0, 0.26, 0.04))
    info = m.arbol.nodes.new("ShaderNodeObjectInfo")
    m.poner(m.bsdf.inputs["Emission Strength"], m.cuenta("MULTIPLY", info.outputs["Alpha"], 14.0))
    m.poner(m.bsdf.inputs["Base Color"], (0.02, 0.01, 0.01))
    malla = bpy.data.meshes.new("pavesa")
    malla.from_pydata([(0, 0, 1), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -1)], [],
                      [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)])
    malla.materials.append(m.material)
    fps = plano["fps"]
    for _ in range(90):
        nace = n0 + azar.uniform(0, plano["frames"] - n0)
        if azar.random() < 0.3:
            nace = n0 + azar.uniform(0, 5)
        vive = azar.uniform(0.5, 1.3)
        x, y = azar.uniform(-0.5, 0.5), azar.uniform(-0.4, 0.5)
        sube, lado, fase = azar.uniform(0.9, 2.2), azar.normal(0.35, 0.5), azar.uniform(0, 6.28, 2)
        o = bpy.data.objects.new("pavesa", malla)
        bpy.context.scene.collection.objects.link(o)
        o.visible_shadow = False
        t0 = azar.uniform(0.006, 0.014)
        for k in range(0, 15):
            t = vive * k / 14
            o.location = (x + lado * t + 0.10 * math.sin(7 * t + fase[0]), y + 0.25 * t + 0.10 * math.sin(6 * t + fase[1]),
                          alto + 1.0 + sube * t)
            o.scale = (t0 * (1 - 0.6 * t / vive),) * 3
            o.color = (1, 1, 1, max(0.0, 1 - t / vive) ** 0.7)
            for que in ("location", "scale", "color"):
                o.keyframe_insert(que, frame=nace + t * fps)
        for f, oculta in ((-2, True), (math.ceil(nace), False), (math.ceil(nace + vive * fps), True)):
            o.hide_render = oculta
            o.keyframe_insert("hide_render", frame=f)


def lumbre(alto, prende, frames, semilla):
    """La luz que da el fuego, con su temblor."""
    azar = np.random.default_rng(semilla + 90)
    luz = bpy.data.lights.new("lumbre", "POINT")
    luz.color, luz.shadow_soft_size = (1.0, 0.36, 0.10), 0.35
    o = bpy.data.objects.new("lumbre", luz)
    bpy.context.scene.collection.objects.link(o)
    o.location = (0, 0.15, alto + 1.75)
    f, v = list(prende), list(prende.values())
    for n in range(min(f) - 1, frames + 1):
        luz.energy = 150 * float(np.interp(n, f, v)) * (0.85 + 0.25 * azar.random())
        luz.keyframe_insert("energy", frame=n)


def falla(dado, alto, plano, gravedad, suelo):
    t = plano["tiempos"]
    n = t["parada"] + 18
    claves = {n: 0.0, n + 2: 0.34, n + 9: 0.38, n + 11: 0.68, n + 19: 0.72, n + 23: 1.0}
    rajas = rajar(dado, t["numero"], t["giro"], plano["semilla"], claves)
    astillas(rajas, np.array(d20.pose(t["numero"], t["giro"])), np.array((0, 0, alto)),
             lambda c: float(np.interp(c, list(claves.values()), list(claves))), plano, gravedad, suelo)
    return [n + 1, n + 10, n + 21]


def acierta(dado, alto, plano):
    t = plano["tiempos"]
    n = t["parada"] + 14
    encender(dado, t["numero"], {n: 0.0, n + 10: 0.4, n + 34: 1.0})
    fuego = {n + 9: 0.0, n + 13: 0.75, n + 18: 0.6, n + 34: 1.0}
    llamas(t["numero"], t["giro"], alto, fuego, bpy.context.scene.camera.location, plano["semilla"])
    lumbre(alto, {n: 0.0, n + 9: 0.12, n + 13: 0.9, n + 18: 0.6, n + 34: 1.0}, plano["frames"], plano["semilla"])
    pavesas(alto, n + 10, plano)
