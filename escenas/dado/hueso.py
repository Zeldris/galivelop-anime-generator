"""El dado: la malla tallada, con filos gastados y números a cincel, y el hueso."""
import bpy
import numpy as np

import d20
from nodos import Material
from ruido import fractal, simple, suave

CORTES = 170
ANCHO, HONDO = 0.046, 0.05  # del surco de los números
GASTADO = 0.5


def _rejilla():
    """Direcciones de todos los puntos, sin repetir los de las aristas, y triángulos mirando hacia fuera."""
    pares = [(i, j) for i in range(CORTES + 1) for j in range(CORTES + 1 - i)]
    lugar = {p: k for k, p in enumerate(pares)}
    caras = [(lugar[i, j], lugar[i + 1, j], lugar[i, j + 1]) for i, j in pares if i + j < CORTES]
    caras += [(lugar[i + 1, j], lugar[i + 1, j + 1], lugar[i, j + 1]) for i, j in pares if i + j < CORTES - 1]
    pesos, caras = np.array(pares) / CORTES, np.array(caras)
    puntos, triangulos = [], []
    for cara in d20.CARAS.values():
        a, b, c = np.array(cara.vertices)
        if np.dot(np.cross(b - a, c - a), cara.normal) < 0:
            b, c = c, b
        triangulos.append(caras + len(pesos) * len(puntos))
        puntos.append(a + pesos[:, :1] * (b - a) + pesos[:, 1:] * (c - a))
    puntos, triangulos = np.concatenate(puntos), np.concatenate(triangulos)
    _, primero, vuelta = np.unique(np.round(puntos, 5), axis=0, return_index=True, return_inverse=True)
    puntos = puntos[primero]
    return puntos / np.linalg.norm(puntos, axis=1, keepdims=True), vuelta.reshape(-1)[triangulos]


def _a_segmento(x, y, a, b):
    d = np.subtract(b, a)
    t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d), 0, 1)
    return np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1]), t


def _surcos(direcciones, semilla):
    """De 0 (sin tallar) a 1 (el fondo del surco) en cada punto."""
    surco = np.zeros(len(direcciones))
    normales = np.array([c.normal for c in d20.CARAS.values()])
    suya = np.argmax(direcciones @ normales.T, 1)
    for k, (numero, cara) in enumerate(d20.CARAS.items()):
        aqui = np.flatnonzero(suya == k)
        p = direcciones[aqui] / (direcciones[aqui] @ cara.normal)[:, None]
        x, y = p @ cara.derecha, p @ cara.arriba
        x = x + 0.010 * simple(p * 9, semilla + 1) + 0.004 * simple(p * 31, semilla + 2)
        y = y + 0.010 * simple(p * 9, semilla + 3) + 0.004 * simple(p * 31, semilla + 4)
        ancho = ANCHO * (1 + 0.35 * simple(p * 7, semilla + 5))
        for trazo in d20.trazos(numero):
            for a, b in zip(trazo, trazo[1:]):
                lejos, t = _a_segmento(x, y, a, b)
                # El cincel entra a fondo y sale fino.
                v = np.clip(1 - lejos / (ancho * (1.1 - 0.35 * t)), 0, 1)
                surco[aqui] = np.maximum(surco[aqui], v)
    return surco


def _malla(semilla, numero):
    direcciones, triangulos = _rejilla()
    normales = np.array([c.normal for c in d20.CARAS.values()])
    azar = np.random.default_rng(semilla)
    # Tallado a mano: ni las caras están a la misma distancia ni son del todo planas.
    cerca = direcciones @ normales.T / (1 + azar.uniform(-0.012, 0.012, 20))
    dos = np.sort(cerca, 1)[:, -2:]
    filo = suave(0.07, 0.0, dos[:, 1] - dos[:, 0])
    romo = 150 + 70 * simple(direcciones * 2.3, semilla + 10)
    radio = np.sum(np.clip(cerca, 0, None) ** romo[:, None], 1) ** (-1 / romo)
    bulto = fractal(direcciones * 3.1, 3, semilla + 20)
    mella = suave(0.22, 0.6, fractal(direcciones * 5.5, 3, semilla + 30)) * filo
    golpe = suave(0.55, 0.85, fractal(direcciones * 7, 2, semilla + 40))
    surco = _surcos(direcciones, semilla)
    radio += 0.007 * bulto - 0.05 * mella - 0.016 * golpe + 0.0012 * fractal(direcciones * 26, 3, semilla + 50)
    radio -= HONDO * suave(0, 1, surco) ** 0.8
    malla = bpy.data.meshes.new("dado")
    malla.from_pydata((direcciones * radio[:, None]).tolist(), [], triangulos.tolist())
    malla.shade_smooth()
    for nombre, valores in (("surco", surco), ("filo", filo), ("mella", np.maximum(mella, golpe))):
        malla.attributes.new(nombre, "FLOAT", "POINT").data.foreach_set("value", valores.astype(np.float32))
    # El número que sale conserva el hollín; los demás lo han perdido en parte y no compiten con él.
    suya = np.argmax(direcciones @ normales.T, 1)
    hollin = np.where(suya == list(d20.CARAS).index(numero), 1.0, GASTADO)
    malla.attributes.new("hollin", "FLOAT", "POINT").data.foreach_set("value", hollin.astype(np.float32))
    return malla


def _material():
    m = Material("hueso")
    lugar, veta = m.sitio(), m.sitio((1, 1, 0.16))
    manchas = m.rango(m.ruido(lugar, 1.7, 7.0, 0.62), 0.36, 0.68)
    color = m.mezcla(manchas, (0.74, 0.60, 0.40), (0.38, 0.235, 0.11))
    vetas = m.rango(m.ruido(veta, 13.0, 5.0, 0.7), 0.5, 0.72)
    color = m.mezcla(m.cuenta("MULTIPLY", vetas, 0.5), color, (0.27, 0.155, 0.07))
    # Los filos, pulidos de tanto rodar.
    color = m.mezcla(m.cuenta("MULTIPLY", m.atributo("filo"), 0.55), color, (0.83, 0.72, 0.53))
    color = m.mezcla(m.cuenta("MULTIPLY", m.atributo("mella"), 0.75), color, (0.33, 0.19, 0.09))
    # Poros del hueso: puntos hundidos y alargados.
    poro = m.nodo("ShaderNodeTexVoronoi", "Distance", None, Vector=m.sitio((1, 1, 0.4)), Scale=27.0)
    poro = m.cuenta("MULTIPLY", m.rango(poro, 0.24, 0.1), m.rango(m.ruido(lugar, 2.6, 3.0), 0.47, 0.62))
    color = m.mezcla(m.cuenta("MULTIPLY", poro, 0.8), color, (0.12, 0.06, 0.03))
    # Grietas finas, por zonas.
    torcido = m.nodo("ShaderNodeVectorMath", 0, {"operation": "ADD"}, _0=m.sitio((1, 1, 0.45)),
                     _1=m.nodo("ShaderNodeTexNoise", 1, None, Vector=lugar, Scale=3.0, Detail=5.0))
    grieta = m.nodo("ShaderNodeTexVoronoi", "Distance", {"feature": "DISTANCE_TO_EDGE"}, Vector=torcido, Scale=2.1)
    grieta = m.cuenta("MULTIPLY", m.rango(grieta, 0.011, 0.002), m.rango(m.ruido(lugar, 1.3, 2.0), 0.48, 0.58))
    color = m.mezcla(m.cuenta("MULTIPLY", grieta, 0.9), color, (0.07, 0.035, 0.018))
    # Hollín en los números y su cerco.
    tinta = m.rango(m.cuenta("ADD", m.atributo("surco"), m.rango(m.ruido(lugar, 21.0, 3.0), 0.3, 0.7, -0.1, 0.1)), 0.06, 0.36)
    color = m.mezcla(m.cuenta("MULTIPLY", tinta, m.cuenta("MULTIPLY", m.atributo("hollin"), 0.97)), color, (0.022, 0.012, 0.008))
    m.poner(m.bsdf.inputs["Base Color"], color)
    liso = m.rango(m.ruido(lugar, 8.0, 5.0), 0.3, 0.7, 0.27, 0.52)
    m.poner(m.bsdf.inputs["Roughness"], m.cuenta("ADD", liso, m.cuenta("MULTIPLY", tinta, 0.35)))
    m.poner(m.bsdf.inputs["Subsurface Weight"], 0.12)
    m.poner(m.bsdf.inputs["Subsurface Radius"], (0.10, 0.05, 0.025))
    m.poner(m.bsdf.inputs["Subsurface Scale"], 0.6)
    hondo = m.cuenta("ADD", m.cuenta("MULTIPLY", poro, -1.0), m.cuenta("MULTIPLY", grieta, -1.4))
    hondo = m.cuenta("ADD", hondo, m.cuenta("MULTIPLY", m.ruido(veta, 34.0, 6.0, 0.7), 0.7))
    m.poner(m.bsdf.inputs["Normal"], m.relieve(hondo, 0.012, 0.8))
    return m.material


def construir(semilla, numero):
    dado = bpy.data.objects.new("dado", _malla(semilla, numero))
    dado.data.materials.append(_material())
    bpy.context.scene.collection.objects.link(dado)
    return dado


def posar(dado, numero, giro):
    """Lo deja quieto sobre z = 0, con el número arriba."""
    from mathutils import Matrix

    matriz = np.array(d20.pose(numero, giro))
    puntos = np.empty(len(dado.data.vertices) * 3, dtype=np.float32)
    dado.data.vertices.foreach_get("co", puntos)
    bajo = (puntos.reshape(-1, 3) @ matriz[2]).min()
    dado.matrix_world = Matrix.Translation((0, 0, -bajo - 0.045)) @ Matrix(matriz.tolist()).to_4x4()
