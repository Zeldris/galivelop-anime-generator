"""La ola de la transición: una malla de agua con su labio y su tubo, el rodillo de espuma que deja y el rocío.

`borde.py` dice por dónde va y qué forma tiene; aquí se levanta la malla, se le calcula la luz y se lleva al cuadro. La
luz es la suya, sin las luces de la Escena: la ola es la misma en los dos Planos, y solo cambian sus tonos.
"""
import math

import bpy
import numpy as np

import borde
import tinta
from optica import ALTO, ANCHO

COLUMNAS, LLANO, SUBIDA = 520, 14, 170  # de la malla de agua: a lo largo, y del agua de delante al filo del labio
GAJOS, VUELTA = 420, 150  # de la espuma: a lo largo y alrededor
CERCA = 1.6  # de la cámara a la cresta; todo va delante de la Escena
SOL = np.array((-0.50, 0.72, 0.48)) / math.sqrt(0.50 ** 2 + 0.72 ** 2 + 0.48 ** 2)  # derecha, arriba, hacia quien mira
GOTAS = 2600
LADOS_GOTA = 14
CANTO = 3.5  # px de la línea que rodea la ola

_capa = _agua = _espuma = _rocio = _hueco = _tabla = None
_espejo = False


def _liso(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def _dado(i, j, k, cual=0):
    t = _tabla
    return t[(t[(t[(i + 37 * cual) & 255] + j) & 255] + k) & 255] / 255


def _ruido(x, y, z):
    """Ruido suave, entre -1 y 1."""
    x, y, z = np.broadcast_arrays(x, y, z)
    i, j, k = (np.floor(v).astype(np.int64) for v in (x, y, z))
    u, v, w = (_liso(a - b) for a, b in ((x, i), (y, j), (z, k)))
    suma = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                peso = (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
                suma = suma + peso * _dado(i + a, j + b, k + c)
    return 2 * suma - 1


def _bultos(x, y, z):
    """Borbotones: de 1, en lo alto de cada uno, a 0, en el pliegue con el de al lado."""
    x, y, z = np.broadcast_arrays(x, y, z)
    i, j, k = (np.floor(v).astype(np.int64) for v in (x, y, z))
    cerca = np.full(x.shape, 9.0)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                p, q, r = i + a, j + b, k + c
                d = ((p + _dado(p, q, r, 1) - x) ** 2 + (q + _dado(p, q, r, 2) - y) ** 2 + (r + _dado(p, q, r, 3) - z) ** 2)
                np.minimum(cerca, d, out=cerca)
    return np.sqrt(np.clip(1 - cerca, 0, 1))


def _columnas(f, c, *resto):
    return np.array([f(float(x), *resto) for x in c])


def _normales(p):
    """(derecha, arriba, hacia quien mira) de cada punto de la rejilla, por el lado del aire."""
    a, b = np.gradient(p, axis=0), np.gradient(p, axis=1)
    n = np.cross(b, a)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    x, y, z = n[..., 0], n[..., 1], n[..., 2]
    return np.stack([x * borde.COS - z * borde.SEN, y, x * borde.SEN + z * borde.COS], -1)


class _Pieza:
    """Una rejilla y su canto: la misma, algo más grande y detrás de todo, de la que solo asoma el filo."""

    def __init__(self, nombre, filas, columnas, m, coleccion, atributos):
        self.atributos = atributos
        self.datos = _rejilla(nombre, filas, columnas, m[nombre], coleccion, atributos)
        self.canto = _rejilla(nombre + "_canto", filas, columnas, m[nombre + "_canto"], coleccion, atributos)

    def poner(self, p, normal, en_cuadro, camara, **valores):
        px, py, cerca = en_cuadro(p[..., 0], p[..., 1], p[..., 2])
        self.datos.vertices.foreach_set("co", camara(px, py, CERCA / cerca))
        largo = np.maximum(np.hypot(normal[..., 0], normal[..., 1]), 0.25)
        lado = -1 if _espejo else 1
        self.canto.vertices.foreach_set("co", camara(px + lado * CANTO * normal[..., 0] / largo,
                                                    py - CANTO * normal[..., 1] / largo, 2 * CERCA + 0.4 - 0.1 * cerca))
        for datos in (self.datos, self.canto):
            for nombre in self.atributos:
                valor = np.broadcast_to(valores[nombre], px.shape).astype(np.float32)
                datos.attributes[nombre].data.foreach_set("value", valor.ravel())
            datos.update()


class _Agua(_Pieza):
    """El agua sin romper, de la llana de delante a la cara, el tubo y el labio."""

    def __init__(self, m, coleccion):
        super().__init__("agua", LLANO + SUBIDA, COLUMNAS, m, coleccion,
                         ("s", "q", "tono", "luz", "filo", "encaje", "cola"))
        self.c = np.linspace(borde.COLA, borde.HOMBRO + 0.35, COLUMNAS)

    def mover(self, ola, rota, segundos, en_cuadro, camara):
        c = self.c
        alto = np.maximum(_columnas(borde.alto_pared, c, ola), 0.0)
        roto = _columnas(borde.rotura, c, rota)
        roto = np.clip(roto + 0.07 * _ruido(c * 2.3, 0.4, segundos * 0.8) * roto * (1 - roto) * 4, 0, 1)

        # La cara y el labio, siguiendo el agua que sube: a cada paso, hacia dónde va.
        cara, cresta = 0.52, 0.64
        l = np.linspace(0, 1, SUBIDA)[:, None]
        medio = (l[1:] + l[:-1]) / 2
        g = math.radians(1)
        vuelto = roto ** 0.62  # primero se dobla y luego crece
        en_cresta, en_lomo, al_final = (g * (a + (b - a) * vuelto) for a, b in ((46, 103), (-18, 178), (-28, 264)))
        rumbo = np.where(medio < cara, en_cresta * (medio / cara) ** 1.25,
                         np.where(medio < cresta, en_cresta + (en_lomo - en_cresta) * _liso((medio - cara) / (cresta - cara)),
                                  en_lomo + (al_final - en_lomo) * np.clip((medio - cresta) / (1 - cresta), 0, 1) ** 0.8))
        largo = np.where(medio < cara, 1.75 / cara, np.where(medio < cresta, 0.17 / (cresta - cara),
                         (0.16 + 1.09 * roto ** 1.3) / (1 - cresta))) * np.diff(l, axis=0)
        cero = np.zeros((1, len(c)))
        y = np.concatenate([cero, np.cumsum(np.sin(rumbo) * largo, 0)])
        z = np.concatenate([cero, np.cumsum(-np.cos(rumbo) * largo, 0)])
        arco = np.concatenate([cero, np.cumsum(np.broadcast_to(largo, rumbo.shape), 0)])
        mide = alto / np.maximum(y.max(0), 1e-6)
        fila = int(cara * SUBIDA)
        z = (z - z[fila]) * np.maximum(mide, 0.25) + 0.05 * np.sin(c * 3.1)
        y = y * mide
        # Lomos pequeños por la cara, que suben con el agua.
        sube = arco * 2.2 - segundos * 1.6
        onda = 0.030 * _ruido(c * 2.4, sube, 0.3) + 0.013 * _ruido(c * 6.5, sube * 2.2, 5.3)
        fuerza = _liso(l * 5) * np.minimum(alto * 2, 1)
        z = z + onda * fuerza
        y = y + 0.35 * onda * fuerza
        # Delante, el agua llana.
        d = np.linspace(2.0, 0, LLANO + 1)[:-1, None]
        zz = np.concatenate([z[0] + d, z])
        yy = np.concatenate([np.zeros((LLANO, len(c))), y])
        arco = np.concatenate([-np.broadcast_to(d, (LLANO, len(c))), arco])
        l = np.concatenate([np.zeros((LLANO, 1)), l])
        p = np.stack([np.broadcast_to(c, zz.shape), yy, zz], -1)
        normal = _normales(p)
        luz = normal @ SOL

        # Dentro del tubo no llega el sol; junto a la cresta, el agua es fina y la luz la atraviesa.
        techo = _liso((roto - 0.12) / 0.45)
        hueco = techo * _liso((l - 0.20) / 0.24)
        fina = np.exp(-((l - 0.53) / 0.13) ** 2) * (1 - 0.75 * _liso((roto - 0.45) / 0.3)) * np.minimum(alto * 1.6, 1)
        tono = 1.25 + 1.5 * luz - 2.3 * hueco + 2.7 * fina
        encaje = _liso((l - 0.30) / 0.25) * (1 - techo) * np.minimum(alto * 1.5, 1)
        self.poner(p, normal, en_cuadro, camara, s=1000 * c, q=1000 * arco, tono=tono, luz=luz,
                   filo=1000 * (1 - l) * (0.5 + 1.3 * roto), encaje=encaje, cola=1000 * (c - borde.COLA - 0.62))


class _Espuma(_Pieza):
    """Lo ya roto: un rodillo de borbotones que cae hacia delante."""

    def __init__(self, m, coleccion):
        super().__init__("espuma", VUELTA, GAJOS, m, coleccion, ("s", "t", "q", "luz", "pliegue", "cola"))
        self.c = np.linspace(borde.COLA, 0.05, GAJOS)

    def mover(self, ola, rota, segundos, en_cuadro, camara):
        """Devuelve el sol visto desde el dibujo de la espuma, que rueda con ella."""
        c = self.c
        alto = np.maximum(_columnas(borde.alto_espuma, c + 0.10 * _ruido(c * 3, 0.2, segundos), ola), 0)
        grueso = 0.30 + 0.62 * alto
        a = np.radians(np.linspace(3, 168, VUELTA))[:, None]
        y, z = alto * np.sin(a), 0.22 + grueso * np.cos(a)
        # El dibujo es un sólido que rueda hacia delante: ni se estira ni resbala sobre la malla.
        giro = segundos * 0.9
        cos, sen = math.cos(giro), math.sin(giro)
        u, v, w = np.broadcast_to(c, z.shape), y * cos + z * sen, z * cos - y * sen
        grandes = _bultos(u * 2.7, v * 2.7, w * 2.7 + 40)
        medianos = _bultos(u * 6.5 + 0.3 * grandes, v * 6.5, w * 6.5 + 80)
        finos = _bultos(u * 14, v * 14 + 0.3 * medianos, w * 14 + 120)
        bulto = 0.62 * grandes + 0.27 * medianos + 0.11 * finos
        sale = (bulto - 0.45) * 0.50 * np.minimum(alto * 1.4, 1)
        y, z = y + sale * np.sin(a), z + sale * np.cos(a)
        p = np.stack([u + 0.10 * (medianos - 0.5) * np.minimum(alto, 1), np.maximum(y, 0.015), z], -1)
        normal = _normales(p)
        # Se abre por la cola y al pie, donde se tiende sobre el agua.
        cola = np.minimum(np.minimum(c - borde.COLA, 0.9 * alto + 0.02), np.degrees(a) * 0.011 + 0.03)
        self.poner(p, normal, en_cuadro, camara, s=1000 * u, t=1000 * v, q=1000 * w, luz=normal @ SOL,
                   pliegue=0.55 * grandes + 0.45 * medianos, cola=1000 * cola)
        x, arriba, hacia = SOL
        largo, fuera = x * borde.COS + hacia * borde.SEN, hacia * borde.COS - x * borde.SEN
        return largo, arriba * cos + fuera * sen, fuera * cos - arriba * sen


class _Rocio:
    """Gotas de tamaños muy distintos, casi todas finas: salen de la cresta, de donde pega el labio y de la espuma."""

    def __init__(self, m, coleccion, semilla):
        azar = np.random.default_rng([semilla, 41])
        n = GOTAS
        self.de = azar.choice(3, n, p=(0.34, 0.40, 0.26))
        self.c = np.choose(self.de, (azar.uniform(-0.9, 0.95, n), azar.uniform(-1.3, 0.05, n), azar.uniform(-2.7, -1.0, n)))
        self.empieza, self.dura = azar.uniform(0, 1, n), azar.uniform(0.7, 1.4, n)
        fuerza = azar.uniform(0.15, 1, n) ** 1.3
        self.v = np.stack([azar.normal(-0.10, 0.22, n), fuerza * np.choose(self.de, (0.55, 1.25, 0.6)),
                           azar.normal(np.choose(self.de, (-0.05, 0.35, 0.1)), 0.25, n)], -1)
        self.radio = 0.0011 + 0.0048 * azar.uniform(0, 1, n) ** 6
        self.forma = 1 + 0.05 * azar.normal(0, 1, (n, LADOS_GOTA)).clip(-1.5, 1.5)
        caras = np.arange(n * LADOS_GOTA).reshape(n, LADOS_GOTA)
        self.gotas = _nueva("rocio", caras.size, caras, m["gota"], coleccion)
        self.canto = _nueva("rocio_canto", caras.size, caras, m["canto"], coleccion)

    def mover(self, ola, rota, escala, en_cuadro, camara):
        edad = np.mod(self.empieza + ola * 2.6 * self.dura, 1)
        pared = np.maximum(_columnas(borde.alto_pared, self.c, ola), 0)
        espuma = np.maximum(_columnas(borde.alto_espuma, self.c, ola), 0)
        alto = np.where(self.de == 0, pared, np.where(self.de == 1, np.maximum(espuma * 0.8, 0.15), espuma))
        z = np.choose(self.de, (0.05, 0.75, 0.3))

        def sitio(t):
            return en_cuadro(self.c + self.v[:, 0] * t, alto + self.v[:, 1] * t - 0.75 * t * t, z + self.v[:, 2] * t)

        px, py, cerca = sitio(edad)
        qx, qy, _ = sitio(edad + 0.03)
        va = np.stack([qx - px, qy - py], -1)
        va /= np.maximum(np.linalg.norm(va, axis=1, keepdims=True), 1e-6)
        radio = escala * self.radio * cerca * np.sqrt(np.clip(np.sin(math.pi * edad), 0, 1)) * (alto > 0.12)
        a = np.arange(LADOS_GOTA) / LADOS_GOTA * math.tau
        for datos, mas, detras in ((self.gotas, 0.0, 0.0), (self.canto, 1.0, 0.004)):
            r = (radio + mas * np.clip(radio / 3, 0, 2.2))[:, None] * self.forma
            u, w = r * np.cos(a) * np.where(np.cos(a) < 0, 1.7, 1.0), r * np.sin(a) * 0.85
            gx = px[:, None] + u * va[:, :1] - w * va[:, 1:]
            gy = py[:, None] + u * va[:, 1:] + w * va[:, :1]
            datos.vertices.foreach_set("co", camara(gx, gy, np.broadcast_to((CERCA / cerca - 0.05 + detras)[:, None], gx.shape)))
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


def _rejilla(nombre, filas, columnas, material, coleccion, atributos=()):
    i = np.arange(filas * columnas).reshape(filas, columnas)
    esquinas = [i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]]
    caras = np.stack(esquinas[::-1] if _espejo else esquinas, -1).reshape(-1, 4)
    datos = _nueva(nombre, i.size, caras, material, coleccion)
    for atributo in atributos:
        datos.attributes.new(atributo, "FLOAT", "POINT")
    return datos


def construir(m, coleccion, semilla, espejo):
    """`espejo`: la ola va de derecha a izquierda."""
    global _capa, _agua, _espuma, _rocio, _hueco, _tabla, _espejo
    _capa, _espejo = coleccion, espejo
    _tabla = np.random.default_rng([semilla, 40]).permutation(256)
    _agua, _espuma, _rocio = _Agua(m, coleccion), _Espuma(m, coleccion), _Rocio(m, coleccion, semilla)
    _hueco = _rejilla("hueco", 2, 2, m["video"], coleccion)
    coleccion.hide_render = True


def mover(m, camara, v, segundos, video_delante):
    """`camara`: del píxel y lo lejos, a la cámara; `v`, los valores de `tiempos`; `segundos`, los de la ola.

    `video_delante`: el vídeo es lo que la ola va tapando, y no lo que deja al pasar.
    """
    _capa.hide_render = v.ola is None
    if v.ola is None:
        return
    columna, escala, rota = borde.paso(v.ola)

    def sitio(px, py, lejos):
        px = ANCHO - px if _espejo else px
        return np.stack(np.broadcast_arrays(*camara(px, py, lejos)), -1).astype(np.float32).ravel()

    def en_cuadro(c, y, z):
        return borde.proyecta(c, y, z, columna, escala)

    _agua.mover(v.ola, rota, segundos, en_cuadro, sitio)
    for eje, valor in zip("xyz", _espuma.mover(v.ola, rota, segundos, en_cuadro, sitio)):
        tinta.poner(m["espuma"], "sol_" + eje, valor)
    _rocio.mover(v.ola, rota, escala, en_cuadro, sitio)
    raya = borde.frontera(v.ola)
    x = np.array((raya, ANCHO + 60) if video_delante else (-60, raya))
    _hueco.vertices.foreach_set("co", sitio(np.stack([x, x]), np.array([[-40.0], [ALTO + 40]]), 2 * CERCA + 0.6))
    _hueco.update()
    for nombre in ("agua", "agua_canto"):
        tinta.poner(m[nombre], "segundos", segundos)
