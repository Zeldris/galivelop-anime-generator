"""La ola de la transición: filas de agua grabada pegadas a la cámara, con garras de espuma, y el hueco del vídeo.

`borde.py` dice por dónde van los bordes; aquí se les da forma. Cada fila es una malla en píxeles de la lámina: sus
columnas siguen el agua, suben y se enroscan en la garra, y por ellas corren las líneas del grabado. La luz se calcula
aquí, sin las luces de la Escena, para que la ola sea la misma de día y de noche.
"""
import math

import bpy
import numpy as np

import borde
import tinta
from optica import ALTO, ANCHO

PASO = 5  # px entre columnas
SUBIDA, FUERA, CUERPO = 44, 5, 26  # vértices de cada columna: garra, canto y agua de debajo
CANTO = 34  # px que puede salirse la espuma de la silueta
LEJOS = 2.0  # de la cámara a la primera fila; todo va delante de la Escena
GOTAS = 11  # por garra
LADOS_GOTA = 16

_capa = _filas = _hueco = _hueco_x = None


class _Fila:
    def __init__(self, i, semilla, materiales, coleccion):
        self.i, self.lejos = i, LEJOS - 0.25 * i
        self.garras = borde.garras(semilla, i)
        self.x = np.arange(-borde.LADOS, ANCHO + borde.LADOS, PASO, dtype=float)
        puntas = np.array([g.x for g in self.garras])
        self.alzada = np.array([max(borde.alzada(x, g) for g in self.garras) for x in self.x])
        self.largo = np.interp(self.x, puntas, [g.largo for g in self.garras])
        self.vuelta = np.interp(self.x, puntas, [g.vuelta for g in self.garras])
        # Dientes pequeños por el lomo, que mueren en la punta y en el pie.
        dientes = np.abs(np.sin(self.x / 31 + 1.7 * np.sin(self.x / 97))) ** 0.7
        self.alto = self.alzada * self.largo + 26 * dientes * np.sin(math.pi * np.clip(self.alzada, 0, 1)) ** 0.8
        self.cuesta = np.gradient(self.alto, PASO)
        self.puntas = [int(np.argmin(np.abs(self.x - x))) for x in puntas]
        self.datos = _rejilla(f"agua-{i}", SUBIDA + FUERA + CUERPO, len(self.x), materiales["ola"], coleccion)
        azar = np.random.default_rng([semilla, 100 + i])
        n = GOTAS * len(self.garras)
        self.gota_de = np.repeat(np.arange(len(self.garras)), GOTAS)
        lejos, rumbo = azar.uniform(0.1, 0.7, n), azar.uniform(-1.3, 0.7, n)
        self.gota_en = np.stack([np.cos(rumbo), np.sin(rumbo)], -1) * lejos[:, None]
        self.gota_radio = 2.4 + 8 * azar.uniform(0, 1, n) ** 2.2 * (1 - lejos)
        self.gotas = [(_gotas(nombre, n, materiales[material], coleccion), mas, cerca)
                      for nombre, material, mas, cerca in (("gotas", "gota", 0.0, 0.03), ("canto-gotas", "canto", 3.0, 0.02))]

    def mover(self, ola, segundos, baja, camara):
        x = self.x + borde.DERIVA * segundos
        pie = np.array([borde.cresta(u, ola, segundos, self.i, baja) for u in x])
        ultima = self.i == len(borde.FILAS) - 1
        if ultima:
            fin = np.array([borde.encaje(u, ola, segundos, baja) for u in x])
            hondo = np.maximum(fin + borde.FLECOS - pie, 60)
        else:
            hondo = np.array([borde.cresta(u, ola, segundos, self.i + 1, baja) for u in x]) + borde.FALDA - pie
            hondo = np.maximum(hondo, 60)

        # La garra: el agua sube y se va enroscando; se abre al salir y se cierra según avanza la ola.
        vuelta = self.vuelta * (0.72 + 0.4 * ola)

        def enrosca(sube):
            giro = vuelta * np.clip(sube / self.largo, 0, 1.2) ** 1.35
            tramo, medio = np.diff(sube, axis=0), (giro[1:] + giro[:-1]) / 2
            cero = np.zeros((1, len(x)))
            return (x + np.concatenate([cero, np.cumsum(np.sin(medio) * tramo, 0)]),
                    pie - np.concatenate([cero, np.cumsum(np.cos(medio) * tramo, 0)]), giro)

        sube = np.linspace(0, 1, SUBIDA)[:, None] * self.alto
        gx, gy, giro = enrosca(sube)
        # Px que hay que correr por la línea para apartarse uno de la silueta: casi la siguen por el lomo.
        tx, ty = np.gradient(gx[-1]), np.gradient(gy[-1])
        cruza = np.abs(tx * np.cos(giro[-1]) + ty * np.sin(giro[-1])) / np.maximum(np.hypot(tx, ty), 1e-6)
        inclina = 1 / np.maximum(cruza, 0.28)
        sube = np.concatenate([sube, self.alto + np.linspace(0, 1, FUERA + 1)[1:, None] * CANTO * inclina])
        gx, gy, _ = enrosca(sube)
        # Debajo, el cuerpo: las líneas caen en ese.
        cae = np.linspace(1, 0, CUERPO + 1)[:-1, None] * hondo
        fase = self.x / 260 + self.i
        bx = x - 0.34 * cae ** 2 / (cae + 160) + 30 * (np.sin(cae / 170 + fase) - np.sin(fase))
        px = np.concatenate([bx, gx])
        py = np.concatenate([pie + cae, gy])
        q = np.concatenate([self.alto + cae, self.alto - sube])
        cerca = np.concatenate([np.zeros_like(cae), 0.12 * np.clip(sube / self.largo, 0, 1)])

        # Luz de la izquierda: el lomo claro, la cara de debajo de la garra oscura, y al pie, sombra de la fila de delante.
        lado = self.cuesta / np.sqrt(1 + self.cuesta ** 2)
        suelta = np.exp(-np.concatenate([cae, np.zeros_like(sube)]) / 230)
        d = np.concatenate([cae, -sube])
        lomo = 0.30 + 0.17 * np.sin(d / 105 + self.x / 210 + 2 * self.i) + 0.10 * np.sin(d / 47 - self.x / 330)
        luz = lomo * (1 - suelta) + (0.40 + 0.52 * lado) * suelta
        pozo = np.clip((d - 0.45 * hondo) / (0.5 * hondo), 0, 1)
        luz = luz * (1 - (0.25 if ultima else 0.85) * pozo)
        espuma = 16 + 44 * np.broadcast_to(self.alzada ** 0.6, q.shape)
        resta = np.concatenate([np.broadcast_to(fin, q.shape) - py]) if ultima else np.full_like(q, 9999.0)
        self.datos.vertices.foreach_set("co", camara(px, py, self.lejos - cerca))
        for nombre, valor in (("s", np.broadcast_to(self.x + 4000 * self.i, q.shape)), ("q", q), ("luz", luz),
                              ("orilla", q / inclina), ("espuma", espuma), ("resta", resta)):
            self.datos.attributes[nombre].data.foreach_set("value", valor.astype(np.float32).ravel())
        self.datos.update()

        fila = CUERPO + SUBIDA - 1
        punta = np.array([(px[fila, c], py[fila, c]) for c in self.puntas])[self.gota_de]
        largo = np.array([g.largo for g in self.garras])[self.gota_de][:, None]
        sitio = punta + self.gota_en * largo * (0.75 + 0.6 * ola) + (0, 70 * ola * ola)
        for datos, mas, delante in self.gotas:
            a = np.arange(LADOS_GOTA) / LADOS_GOTA * math.tau
            r = (self.gota_radio + mas)[:, None]
            # Alargadas hacia donde salen, y afiladas por detrás.
            sale = self.gota_en / np.linalg.norm(self.gota_en, axis=1, keepdims=True)
            u, w = r * np.cos(a) * np.where(np.cos(a) < 0, 2.1, 1.1), r * np.sin(a) * (0.85 + 0.15 * np.cos(a))
            gx = sitio[:, :1] + u * sale[:, :1] - w * sale[:, 1:]
            gy = sitio[:, 1:] + u * sale[:, 1:] + w * sale[:, :1]
            datos.vertices.foreach_set("co", camara(gx, gy, np.full_like(gx, self.lejos - 0.12 - delante)))
            datos.update()


def _nueva(nombre, vertices, caras, material, coleccion):
    datos = bpy.data.meshes.new(nombre)
    caras = np.asarray(caras, np.int32)
    datos.vertices.add(vertices)
    datos.loops.add(caras.size)
    datos.loops.foreach_set("vertex_index", caras.ravel())
    datos.polygons.add(len(caras))
    datos.polygons.foreach_set("loop_start", np.arange(0, caras.size, caras.shape[1], dtype=np.int32))
    datos.update(calc_edges=True)
    datos.materials.append(material)
    objeto = bpy.data.objects.new(nombre, datos)
    objeto.visible_shadow = False
    coleccion.objects.link(objeto)
    return datos


def _rejilla(nombre, filas, columnas, material, coleccion):
    i = np.arange(filas * columnas).reshape(filas, columnas)
    caras = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    datos = _nueva(nombre, i.size, caras, material, coleccion)
    for atributo in ("s", "q", "luz", "orilla", "espuma", "resta"):
        datos.attributes.new(atributo, "FLOAT", "POINT")
    return datos


def _gotas(nombre, cuantas, material, coleccion):
    caras = np.arange(cuantas * LADOS_GOTA).reshape(cuantas, LADOS_GOTA)
    return _nueva(nombre, caras.size, caras, material, coleccion)


def construir(m, coleccion, semilla):
    global _capa, _filas, _hueco, _hueco_x
    _capa = coleccion
    _filas = [_Fila(i, semilla, m, coleccion) for i in range(len(borde.FILAS))]
    _hueco_x = np.arange(-20.0, ANCHO + 21, 20)
    _hueco = _rejilla("hueco", 2, len(_hueco_x), m["video"], coleccion)
    coleccion.hide_render = True


def mover(m, camara, v, segundos, baja):
    """`camara`: del píxel y lo lejos, a la cámara; `v`, los valores de `tiempos`; `segundos`, los de la ola."""
    _capa.hide_render = v.ola is None
    if v.ola is None:
        return

    def sitio(px, py, lejos):
        return np.stack(np.broadcast_arrays(*camara(px, py, lejos)), -1).astype(np.float32).ravel()

    for fila in _filas:
        fila.mover(v.ola, segundos, baja, sitio)
    x = _hueco_x
    alto = np.array([borde.encaje(u, v.ola, segundos, baja) for u in x])
    y = np.stack([alto - borde.TAPADO, np.maximum(alto, ALTO + 40)])
    _hueco.vertices.foreach_set("co", sitio(np.stack([x, x]), y, LEJOS + 0.2))
    _hueco.update()
    tinta.poner(m["ola"], "segundos", segundos)
