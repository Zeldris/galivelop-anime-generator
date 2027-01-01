"""Las piedras, las esquirlas y los bloques de `movimiento`, con la roca del dibujo."""
import math

import bpy
import numpy as np
from mathutils import Vector

import lugar
from nodos import Material
from relieve import poner_claves

EN_LA_PARED = 0.62  # lo que mide la luz en una cara mirando a la cámara, como la pared


def _roca(m, parche, escala):
    nodos = m.arbol.nodes
    textura = nodos.new("ShaderNodeTexImage")
    textura.image, textura.projection, textura.projection_blend = parche, "BOX", 0.25
    info = nodos.new("ShaderNodeObjectInfo")
    lugar_suyo = m.nodo("ShaderNodeVectorMath", 0, {"operation": "ADD"}, _0=m.sitio((escala,) * 3), _1=m.cuenta("MULTIPLY", info.outputs["Random"], 7.0))
    m.arbol.links.new(lugar_suyo, textura.inputs["Vector"])
    # Cada piedra, un poco más clara o más oscura que la de al lado.
    vario = m.rango(info.outputs["Random"], 0, 1, 0.72, 1.18)
    color = m.nodo("ShaderNodeVectorMath", 0, {"operation": "SCALE"}, _0=textura.outputs["Color"], Scale=vario)
    return color, info


def _material_piedra(parche):
    m = Material("piedra")
    color, info = _roca(m, parche, 3.2)
    color = m.nodo("ShaderNodeVectorMath", 0, {"operation": "MULTIPLY"}, _0=color, _1=info.outputs["Color"])
    m.poner(m.bsdf.inputs["Base Color"], color)
    m.poner(m.bsdf.inputs["Roughness"], 0.95)
    m.poner(m.bsdf.inputs["Specular IOR Level"], 0.12)
    m.poner(m.bsdf.inputs["Normal"], m.relieve(m.ruido(m.sitio(), 55.0, 7.0, 0.7), 0.008, 0.9))
    return m.material


def _material_bloque(capa, parche):
    """La cara de delante es el propio dibujo; lo demás, roca recién partida. Al soltarse pasa a tener luz de verdad."""
    m = Material("bloque")
    nodos, enlaces = m.arbol.nodes, m.arbol.links
    roca, info = _roca(m, parche, 1.5)
    roca = m.nodo("ShaderNodeVectorMath", 0, {"operation": "MULTIPLY"}, _0=roca, _1=(0.95, 0.84, 0.80))
    grano = m.rango(m.ruido(m.sitio(), 34.0, 8.0, 0.72), 0.3, 0.7, 0.62, 1.25)
    roca = m.nodo("ShaderNodeVectorMath", 0, {"operation": "SCALE"}, _0=roca, Scale=grano)
    dibujo = nodos.new("ShaderNodeTexImage")
    dibujo.image, dibujo.extension = capa.imagen, "EXTEND"
    color = m.mezcla(m.atributo("frente"), roca, dibujo.outputs["Color"])

    # La luz se mide en blanco y se lleva a la gama del dibujo, para que ninguna cara salga más viva que su roca.
    difusa = nodos.new("ShaderNodeBsdfDiffuse")
    difusa.inputs["Color"].default_value = (1, 1, 1, 1)
    enlaces.new(m.relieve(m.ruido(m.sitio(), 16.0, 8.0, 0.66), 0.03, 0.8), difusa.inputs["Normal"])
    mide = nodos.new("ShaderNodeShaderToRGB")
    enlaces.new(difusa.outputs[0], mide.inputs[0])
    gris = m.nodo("ShaderNodeRGBToBW", 0, None, Color=mide.outputs["Color"])
    luz = m.cuenta("MULTIPLY", m.rango(gris, 0.08, EN_LA_PARED, 0.22, 1.0), m.rango(gris, EN_LA_PARED, 1.9, 1.0, 1.35))
    suelto = m.nodo("ShaderNodeVectorMath", 0, {"operation": "SCALE"}, _0=color, Scale=luz)
    suelto = m.nodo("ShaderNodeVectorMath", 0, {"operation": "MULTIPLY"}, _0=suelto, _1=info.outputs["Color"])
    # Quieto en la pared, lo que no es cara es el canto de la rotura: casi no le llega luz.
    quieto = m.nodo("ShaderNodeVectorMath", 0, {"operation": "SCALE"}, _0=color, Scale=m.rango(m.atributo("frente"), 0, 1, 0.25, 1))
    emite = nodos.new("ShaderNodeEmission")
    enlaces.new(m.mezcla(info.outputs["Alpha"], quieto, suelto), emite.inputs["Color"])
    # El sol viene de detrás de la pared: lo que sigue enterrado daría sombra a través de la roca. Solo la da lo que ya
    # ha salido, y entra poco a poco.
    y = m.nodo("ShaderNodeSeparateXYZ", 1, None, _0=m.nodo("ShaderNodeNewGeometry", "Position"))
    fuera = m.cuenta("MULTIPLY", m.cuenta("LESS_THAN", y, lugar.COLUMNA - 0.01), info.outputs["Alpha"])
    deja = m.cuenta("MULTIPLY", m.nodo("ShaderNodeLightPath", "Is Shadow Ray"), m.cuenta("SUBTRACT", 1.0, fuera))
    nada, junta = nodos.new("ShaderNodeBsdfTransparent"), nodos.new("ShaderNodeMixShader")
    enlaces.new(deja, junta.inputs[0])
    enlaces.new(emite.outputs[0], junta.inputs[1])
    enlaces.new(nada.outputs[0], junta.inputs[2])
    enlaces.new(junta.outputs[0], nodos["Material Output"].inputs["Surface"])
    m.material.use_transparent_shadow = True
    return m.material


def _malla_bloque(k, cuerpo, material):
    """Las caras de `movimiento`, con la fractura comida hacia dentro: el apoyo está calculado con las puntas."""
    import bmesh
    from mathutils import noise

    malla = bpy.data.meshes.new(f"bloque_{k}")
    bm = bmesh.new()
    puntas = [bm.verts.new(p) for p in cuerpo.puntas]
    for cara in cuerpo.caras:
        bm.faces.new([puntas[i] for i in cara])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()
    for _ in range(7):
        largas = [e for e in bm.edges if e.calc_length() > 0.013]
        if not largas:
            break
        bmesh.ops.subdivide_edges(bm, edges=largas, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()
    desde = Vector((k * 3.1, 5.0, 0))
    mueve = {}
    for v in bm.verts:
        p = v.co + desde
        canto = min(max((e.calc_face_angle(0) for e in v.link_edges), default=0) / 0.9, 1)
        # Lascas: cada celda del ruido es una cara de rotura a su hondura; el filo se come más, y a trozos.
        lasca = 0.0
        for cuantas, honda in ((17, 0.005), (7, 0.016 * min(cuerpo.radio / 0.15, 1))):
            _, sitios = noise.voronoi((p + 0.02 * noise.noise_vector(p * 15)) * cuantas)
            # Cada lasca, además, inclinada: caras, no escalones planos.
            lasca += honda * (0.5 + 0.5 * noise.cell(sitios[0] * 7.3) + 0.9 * (p * cuantas - sitios[0]).dot(noise.cell_vector(sitios[0] * 5.1)))
        grano = 0.5 + 0.5 * noise.fractal(p * 26, 0.7, 2.0, 5)
        come = max(lasca, 0) + 0.004 * max(grano, 0) + canto * 0.012 * max(noise.noise(p * 21) + 0.35, 0)
        mueve[v] = v.normal * min(come, 0.14 * cuerpo.radio)
    for v, d in mueve.items():
        v.co -= d
    bm.normal_update()
    bm.to_mesh(malla)
    bm.free()
    malla.shade_smooth()
    malla.set_sharp_from_angle(angle=math.radians(32))
    malla.materials.append(material)
    return malla


def _malla(k, cuerpo, material):
    import bmesh
    from mathutils import noise

    malla = bpy.data.meshes.new(f"{cuerpo.clase}_{k}")
    bm = bmesh.new()
    puntas = [bm.verts.new(p) for p in cuerpo.puntas]
    hecho = bmesh.ops.convex_hull(bm, input=puntas)
    bmesh.ops.delete(bm, geom=list({v for v in hecho["geom_interior"] if isinstance(v, bmesh.types.BMVert)}), context="VERTS")
    r = cuerpo.radio
    if cuerpo.clase != "china":
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r * 0.07, segments=1, affect="EDGES", clamp_overlap=True)
        # El bisel deja caras sin área.
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=r * 0.004)
        bmesh.ops.dissolve_degenerate(bm, edges=list(bm.edges), dist=r * 0.004)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        for _ in range(3):
            largas = [e for e in bm.edges if e.calc_length() > r * 0.16]
            if largas:
                bmesh.ops.subdivide_edges(bm, edges=largas, cuts=1, use_grid_fill=False)
                bmesh.ops.triangulate(bm, faces=bm.faces)
        for v in bm.verts:
            # Solo hacia dentro: el apoyo está calculado con las puntas.
            come = 0.5 + 0.5 * noise.fractal(v.co * (2.2 / r), 0.6, 2.0, 4)
            v.co *= 1 - 0.11 * min(max(come, 0), 1)
    bm.normal_update()
    bm.to_mesh(malla)
    bm.free()
    malla.materials.append(material)
    return malla


def _frente(malla, centro):
    """Pega el dibujo en la cara de delante, desde la cámara, tal como está en la pared."""
    n = len(malla.vertices)
    p = np.empty(n * 3, np.float32)
    malla.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3) + np.array(centro)
    u, v = lugar.CENTRO + lugar.FOCAL * p[:, 0] / p[:, 1], lugar.HORIZONTE + lugar.FOCAL * (lugar.OJO - p[:, 2]) / p[:, 1]
    vertice = np.empty(len(malla.loops), np.int32)
    malla.loops.foreach_get("vertex_index", vertice)
    uv = np.stack([u / lugar.ANCHO, 1 - v / lugar.ALTO], 1)[vertice]
    malla.uv_layers.new(name="dibujo").data.foreach_set("uv", uv.astype(np.float32).ravel())
    frente = np.clip(1.5 - (p[:, 1] - lugar.COLUMNA) / 0.014, 0, 1)
    malla.attributes.new("frente", "FLOAT", "POINT").data.foreach_set("value", frente.astype(np.float32))


def _mover(objeto, cuerpo, golpe, capa):
    n = golpe + cuerpo.sale + np.arange(len(cuerpo.poses)) / 4
    sitios, giros = np.array([c for c, _ in cuerpo.poses]), np.array([q for _, q in cuerpo.poses])
    if cuerpo.clase == "bloque":
        sitios[:, 1] -= 0.004  # en el mismo plano que la pared se pisan, y el bloque sale negro
    signo = np.cumprod(np.concatenate([[1], np.where((giros[1:] * giros[:-1]).sum(1) < 0, -1, 1)]))
    giros = giros * signo[:, None]
    objeto.rotation_mode = "QUATERNION"
    for k in range(3):
        poner_claves(objeto, "location", k, n, sitios[:, k])
    for k in range(4):
        poner_claves(objeto, "rotation_quaternion", k, n, giros[:, k])
    # A ras de suelo le da la misma luz que al dibujo; en el aire, la del sol.
    y = np.maximum(sitios[:, 1], 1.5)
    u, v = lugar.CENTRO + lugar.FOCAL * sitios[:, 0] / y, lugar.HORIZONTE + lugar.FOCAL * lugar.OJO / y
    sol = capa.sol(u, v)
    luz = 0.27 + 0.73 * np.maximum(sol, np.clip((sitios[:, 2] - cuerpo.radio - 0.15) / 0.6, 0, 1))
    # En sombra, el dibujo no solo baja de luz: se va al rojo.
    for k, rojo in enumerate((1.0, 1.25, 1.35)):
        poner_claves(objeto, "color", k, n, luz ** rojo)
    if cuerpo.clase == "bloque":
        suelta = golpe + cuerpo.suelta
        poner_claves(objeto, "color", 3, [0, suelta, suelta + 4], [0, 0, 1])
    poner_claves(objeto, "hide_render", 0, [0, math.ceil(golpe + cuerpo.sale) - 0.5], [1, 0], seguido=False)  # a medio camino: si aparece con el obturador abierto, sale a medias


def construir(cuerpos, capa, golpe):
    parche = capa.parche()
    piedra, bloque = _material_piedra(parche), _material_bloque(capa, parche)
    salida = []
    for k, cuerpo in enumerate(cuerpos):
        es_bloque = cuerpo.clase == "bloque"
        malla = _malla_bloque(k, cuerpo, bloque) if es_bloque else _malla(k, cuerpo, piedra)
        if es_bloque:
            _frente(malla, cuerpo.poses[0][0])
        objeto = bpy.data.objects.new(malla.name, malla)
        bpy.context.scene.collection.objects.link(objeto)
        _mover(objeto, cuerpo, golpe, capa)
        salida.append(objeto)
    return salida
