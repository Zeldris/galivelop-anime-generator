"""Las piedras, las esquirlas y los bloques de `movimiento`, con la roca del dibujo."""
import math

import bpy
import numpy as np

import lugar
import movimiento
from nodos import Material
from relieve import poner_claves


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
    color, info = _roca(m, parche, 1.5)
    dibujo = nodos.new("ShaderNodeTexImage")
    dibujo.image, dibujo.extension = capa.imagen, "EXTEND"
    con_luz = m.mezcla(m.cuenta("MULTIPLY", m.atributo("frente"), 0.7), color, dibujo.outputs["Color"])
    con_luz = m.nodo("ShaderNodeVectorMath", 0, {"operation": "MULTIPLY"}, _0=con_luz, _1=info.outputs["Color"])
    con_luz = m.nodo("ShaderNodeVectorMath", 0, {"operation": "MULTIPLY"}, _0=con_luz, _1=(0.82, 0.60, 0.50))
    color = m.mezcla(m.atributo("frente"), color, dibujo.outputs["Color"])
    m.poner(m.bsdf.inputs["Base Color"], con_luz)
    m.poner(m.bsdf.inputs["Roughness"], 0.95)
    m.poner(m.bsdf.inputs["Specular IOR Level"], 0.12)
    m.poner(m.bsdf.inputs["Normal"], m.relieve(m.ruido(m.sitio(), 11.0, 6.0, 0.6), 0.03, 0.7))
    emite = nodos.new("ShaderNodeEmission")
    enlaces.new(color, emite.inputs["Color"])
    mezcla = nodos.new("ShaderNodeMixShader")
    enlaces.new(info.outputs["Alpha"], mezcla.inputs[0])
    enlaces.new(emite.outputs[0], mezcla.inputs[1])
    enlaces.new(m.bsdf.outputs[0], mezcla.inputs[2])
    enlaces.new(mezcla.outputs[0], nodos["Material Output"].inputs["Surface"])
    return m.material


def _malla(k, cuerpo, material):
    import bmesh
    from mathutils import noise

    malla = bpy.data.meshes.new(f"{cuerpo.clase}_{k}")
    bm = bmesh.new()
    puntas = [bm.verts.new(p) for p in cuerpo.puntas]
    hecho = bmesh.ops.convex_hull(bm, input=puntas)
    bmesh.ops.delete(bm, geom=list({v for v in hecho["geom_interior"] if isinstance(v, bmesh.types.BMVert)}), context="VERTS")
    bloque, r = cuerpo.clase == "bloque", cuerpo.radio
    if cuerpo.clase != "china":
        delante = min(p[1] for p in cuerpo.puntas)
        # La cara del dibujo no se bisela: encogería y se vería el hueco antes de soltarse.
        aristas = [e for e in bm.edges if not (bloque and any(v.co.y < delante + 0.001 for v in e.verts))]
        bmesh.ops.bevel(bm, geom=aristas, offset=r * (0.06 if bloque else 0.07), segments=1, affect="EDGES", clamp_overlap=True)
        # El bisel deja caras sin área.
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=r * 0.004)
        bmesh.ops.dissolve_degenerate(bm, edges=list(bm.edges), dist=r * 0.004)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        for _ in range(5 if bloque else 3):
            largas = [e for e in bm.edges if e.calc_length() > r * (0.07 if bloque else 0.16)]
            if largas:
                bmesh.ops.subdivide_edges(bm, edges=largas, cuts=1, use_grid_fill=False)
                bmesh.ops.triangulate(bm, faces=bm.faces)
        for v in bm.verts:
            # Solo hacia dentro: el apoyo está calculado con las puntas.
            come = 0.5 + 0.5 * noise.fractal(v.co * (2.2 / r), 0.6, 2.0, 4)
            quieto = bloque and v.co.y < delante + 0.004
            v.co *= 1 - (0 if quieto else (0.2 if bloque else 0.11) * min(max(come, 0), 1))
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
    frente = np.clip(1 - (p[:, 1] - lugar.COLUMNA) / 0.02, 0, 1)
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
    luz = 0.36 + 0.64 * np.maximum(sol, np.clip((sitios[:, 2] - 0.15) / 0.6, 0, 1))
    for k in range(3):
        poner_claves(objeto, "color", k, n, luz)
    if cuerpo.clase == "bloque":
        suelta = golpe + movimiento.SUELTA[int(objeto["orden"])]
        poner_claves(objeto, "color", 3, [0, suelta, suelta + 4], [0, 0, 1])
    poner_claves(objeto, "hide_render", 0, [0, math.ceil(golpe + cuerpo.sale)], [1, 0], seguido=False)


def construir(cuerpos, capa, golpe):
    parche = capa.parche()
    piedra, bloque = _material_piedra(parche), _material_bloque(capa, parche)
    salida = []
    for k, cuerpo in enumerate(cuerpos):
        es_bloque = cuerpo.clase == "bloque"
        malla = _malla(k, cuerpo, bloque if es_bloque else piedra)
        if es_bloque:
            _frente(malla, cuerpo.poses[0][0])
        objeto = bpy.data.objects.new(malla.name, malla)
        objeto["orden"] = k
        bpy.context.scene.collection.objects.link(objeto)
        _mover(objeto, cuerpo, golpe, capa)
        salida.append(objeto)
    return salida
