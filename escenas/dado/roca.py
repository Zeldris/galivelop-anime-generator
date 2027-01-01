"""El suelo: una losa de roca rojiza del desierto, con arena en los huecos y piedras sueltas."""
import functools

import bpy
import numpy as np

from nodos import Material
from ruido import fractal, simple, suave

LADO = 640


def altura(x, y, semilla):
    """Alto de la roca en cada punto. Junto al origen, donde se para el dado, es casi llana."""
    p = np.stack([x, y, np.zeros_like(x)], 1)
    lejos = suave(1.1, 3.4, np.hypot(x, y))
    onda = fractal(p * 0.23, 3, semilla) * 0.55
    # Capas de arcilla que el viento ha ido dejando en escalones.
    capa = (x * 0.35 + y * 0.9) * 0.55 + 1.3 * fractal(p * 0.34, 3, semilla + 5)
    escalon = capa - np.floor(capa)
    capas = 0.30 * (suave(0.0, 0.14, escalon) - escalon)
    fino = 0.035 * fractal(p * 2.6, 5, semilla + 9, 0.58)
    return (onda + capas) * (0.06 + 0.94 * lejos) + fino * (0.45 + 0.55 * lejos)


@functools.cache
def cero(semilla):
    """Lo que hay que bajar la roca para que el dado, parado en z = 0, se apoye en ella."""
    a = np.linspace(0, 2 * np.pi, 24)
    return altura(0.6 * np.cos(a), 0.6 * np.sin(a), semilla).mean()


def apoyo(x, y, semilla):
    """Alto medio del suelo bajo el dado cuando su centro pasa por ahí."""
    a = np.linspace(0, 2 * np.pi, 24)
    return float(altura(x + 0.6 * np.cos(a), y + 0.6 * np.sin(a), semilla).mean() - cero(semilla))


def _material():
    m = Material("roca")
    lugar = m.sitio()
    color = m.mezcla(m.rango(m.ruido(lugar, 0.9, 8.0, 0.62), 0.34, 0.66), (0.30, 0.095, 0.042), (0.155, 0.048, 0.026))
    color = m.mezcla(m.rango(m.ruido(m.sitio((0.5, 1.6, 1)), 4.5, 8.0, 0.7), 0.5, 0.75, 0, 0.6), color, (0.42, 0.17, 0.08))
    arena = m.cuenta("ADD", m.atributo("arena"), m.rango(m.ruido(lugar, 2.2, 8.0, 0.65), 0.35, 0.65, -0.45, 0.45))
    arena = m.rango(arena, 0.35, 0.7)
    color = m.mezcla(m.cuenta("MULTIPLY", arena, 0.85), color, (0.47, 0.225, 0.115))
    m.poner(m.bsdf.inputs["Base Color"], color)
    m.poner(m.bsdf.inputs["Roughness"], 0.93)
    m.poner(m.bsdf.inputs["Specular IOR Level"], 0.25)
    grano = m.cuenta("ADD", m.ruido(lugar, 17.0, 10.0, 0.72), m.cuenta("MULTIPLY", m.ruido(lugar, 95.0, 3.0, 0.7), 0.3))
    m.poner(m.bsdf.inputs["Normal"], m.relieve(grano, 0.05, 0.85))
    return m.material


def _suelo(semilla, material):
    # Más fino junto al dado y más basto lejos.
    eje = np.sinh(np.linspace(-1, 1, LADO) * 2.4) / np.sinh(2.4)
    x, y = np.meshgrid(eje * 16, eje * 16 + 4)
    x, y = x.ravel(), y.ravel()
    z = altura(x, y, semilla) - cero(semilla)
    i = np.arange(LADO * (LADO - 1)).reshape(LADO - 1, LADO)[:, :-1].ravel()
    malla = bpy.data.meshes.new("suelo")
    malla.from_pydata(np.stack([x, y, z], 1).tolist(), [], np.stack([i, i + 1, i + LADO + 1, i + LADO], 1).tolist())
    malla.shade_smooth()
    p = np.stack([x, y, z * 0], 1)
    arena = suave(0.05, 0.5, 0.35 + 0.6 * fractal(p * 0.6, 3, semilla + 70) - 2.2 * (z - z.mean()))
    malla.attributes.new("arena", "FLOAT", "POINT").data.foreach_set("value", arena.astype(np.float32))
    malla.materials.append(material)
    objeto = bpy.data.objects.new("suelo", malla)
    bpy.context.scene.collection.objects.link(objeto)


def _piedra(k, semilla, material):
    import bmesh

    malla = bpy.data.meshes.new(f"piedra_{k}")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
    bm.to_mesh(malla)
    bm.free()
    p = np.empty(len(malla.vertices) * 3, dtype=np.float32)
    malla.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3).astype(float)
    azar = np.random.default_rng(semilla * 100 + k)
    # Cortes planos al azar: piedra partida, no canto rodado.
    cortes = azar.normal(size=(11, 3))
    cortes /= np.linalg.norm(cortes, axis=1, keepdims=True)
    s = np.clip(p @ cortes.T / azar.uniform(0.55, 0.95, 11), 1e-3, None)
    radio = np.minimum(1.0, np.sum(s ** 24, 1) ** (-1 / 24))
    radio += 0.05 * fractal(p * 3 + 9 * k, 4, semilla + k)
    p = p * radio[:, None] * azar.uniform((0.8, 0.7, 0.45), (1.2, 1.0, 0.75))
    malla.vertices.foreach_set("co", p.astype(np.float32).ravel())
    malla.shade_smooth()
    malla.attributes.new("arena", "FLOAT", "POINT").data.foreach_set("value", np.zeros(len(p), np.float32))
    malla.materials.append(material)
    return malla


def _piedras(semilla, material):
    azar = np.random.default_rng(semilla + 500)
    formas = [_piedra(k, semilla, material) for k in range(7)]
    n = 900
    x, y = azar.uniform(-9, 9, n), azar.uniform(-4, 15, n)
    tamano = np.clip(0.026 * np.exp(azar.normal(0, 0.95, n)), 0.01, 0.5)
    junto = np.hypot(x, y)
    # Nada grande donde cae el dado ni entre él y la cámara.
    vale = (junto > 1.15 + tamano * 2) & ~((tamano > 0.06) & (junto < 2.1)) & ~((y < -1) & (tamano > 0.12))
    x, y, tamano = x[vale], y[vale], tamano[vale]
    z = altura(x, y, semilla) - cero(semilla) + tamano * 0.18
    for k in range(len(x)):
        o = bpy.data.objects.new("piedra", formas[k % len(formas)])
        o.location, o.scale = (x[k], y[k], z[k]), (tamano[k],) * 3
        o.rotation_euler = (*azar.uniform(-0.4, 0.4, 2), azar.uniform(0, 6.3))
        bpy.context.scene.collection.objects.link(o)


def construir(semilla):
    material = _material()
    _suelo(semilla, material)
    _piedras(semilla, material)
