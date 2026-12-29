"""La ola de la transición: una malla de agua con su labio y su tubo, el rodillo de espuma que deja y el rocío.

`borde.py` dice por dónde va y qué forma tiene; aquí se levanta la malla, se le calcula la luz y se lleva al cuadro. La
luz es la suya, sin las luces de la Escena: la ola es la misma en los dos Planos, y solo cambian sus tonos.
"""
import math

import bpy
import numpy as np

import borde
import optica
import tinta

COLUMNAS, LLANO, SUBIDA = 520, 14, 170  # de la malla de agua: a lo largo, y del agua de delante al filo del labio
GAJOS, VUELTA = 420, 150  # de la espuma: a lo largo y alrededor
CERCA = 1.6  # de la cámara a la cresta; todo va delante de la Escena
SOL = np.array((-0.50, 0.72, 0.48)) / math.sqrt(0.50 ** 2 + 0.72 ** 2 + 0.48 ** 2)  # derecha, arriba, hacia quien mira
GOTAS = 2600
MASAS = 150  # bultos grandes de espuma, los que se leen de lejos
MADRES = 1500  # borbotones grandes
RUEDA = 0.9  # radianes por segundo
VISTA = 0.78  # de la vuelta del rodillo que llevan borbotones; por detrás no se ven
LADOS_GOTA = 14
CANTO = 3.5  # px de la línea que rodea la ola
TUERCE = 0.09  # lo más que el ruido corre de sitio las masas de la espuma

_capa = _agua = _espuma = _borbotones = _rocio = _hueco = _tabla = None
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


def _entre_filas(tabla, antes, parte, col):
    """Lo que vale `tabla` a `parte` del camino entre la fila `antes` y la siguiente."""
    a = tabla[antes, col]
    return a + (tabla[antes + 1, col] - a) * parte


def _tramo(c0, r):
    """Entre qué `c` de la malla puede caer una masa de radio `r` centrada en `c0`, con la espuma torcida."""
    return c0 - r - TUERCE, c0 + r + TUERCE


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
        # `normal` es la de la ola sin espejar: el espejo lo pone `camara`, para el canto igual que para la pieza.
        self.canto.vertices.foreach_set("co", camara(px + CANTO * normal[..., 0] / largo,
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
        # Y al pie de lo que ya ha roto, la espuma que queda sobre el agua.
        encaje = np.maximum(encaje, 0.95 * _liso((roto - 0.55) / 0.4) * _liso((0.34 - l) / 0.3))
        self.poner(p, normal, en_cuadro, camara, s=1000 * c, q=1000 * arco, tono=tono, luz=luz,
                   filo=1000 * (1 - l) * (0.5 + 1.3 * roto) + 230 * (1 - _liso(roto / 0.55)), encaje=encaje, cola=1000 * (c - borde.COLA - 0.95))


class _Espuma(_Pieza):
    """Lo ya roto: un rodillo que cae hacia delante, hecho de masas grandes; encima van los borbotones."""

    def __init__(self, m, coleccion, semilla):
        super().__init__("espuma", VUELTA, GAJOS, m, coleccion, ("s", "t", "q", "tono", "cola", "borde"))
        self.c = np.linspace(borde.COLA, 0.05, GAJOS)
        self.a = np.radians(np.linspace(3, 168, VUELTA))
        self.pie = _columnas(borde.pie_espuma, self.c)
        azar = np.random.default_rng([semilla, 43])
        self.masa_c = borde.COLA + (0.1 - borde.COLA) * (np.arange(MASAS) + azar.uniform(0, 1, MASAS)) / MASAS
        self.masa_a = np.mod(np.arange(MASAS) * 0.618 + azar.uniform(-0.12, 0.12, MASAS), 1)
        self.masa_r = 0.15 + 0.17 * azar.uniform(0, 1, MASAS) ** 1.4

    def masas(self, c, a, alto, segundos):
        """De 0, en el hueco entre dos masas, a 1, en lo alto de una; y lo que sale del rodillo."""
        vuelta = math.radians(168)
        va = np.mod(self.masa_a - segundos * RUEDA / vuelta, 1)
        radio = self.masa_r * _liso(va / 0.06) * _liso((1 - va) / 0.15) + 1e-3
        ancho = 0.30 + 0.75 * alto
        lleno, sale = np.zeros(c.shape), np.zeros(c.shape)
        for c0, a0, r in zip(self.masa_c, va * vuelta, radio):
            de, hasta = np.searchsorted(self.c, _tramo(c0, r))
            tramo = slice(de, hasta)
            queda = 1 - ((c[:, tramo] - c0) ** 2 + ((a[:, tramo] - a0) * ancho[:, tramo]) ** 2) / (r * r)
            alza = np.sqrt(np.clip(queda, 0, 1))
            lleno[:, tramo] = np.maximum(lleno[:, tramo], alza)
            sale[:, tramo] = np.maximum(sale[:, tramo], alza * r)
        return lleno, sale

    def mover(self, ola, rota, segundos, en_cuadro, camara):
        """Devuelve dónde está el rodillo y la luz que le da, para poner encima los borbotones."""
        c, a = self.c, self.a[:, None]
        alto = np.maximum(_columnas(borde.alto_espuma, c + 0.10 * _ruido(c * 3, 0.2, segundos), ola), 0)
        y, z = alto * np.sin(a), 0.40 + (0.30 + 0.62 * alto) * np.cos(a)
        # Detrás, lo ya caído se extiende hacia quien mira: por debajo de la espuma no asoma lo que hay al otro lado.
        z = z + (self.pie - 0.7) * np.clip(1 - a / 0.9, 0, 1) ** 1.3
        # Los bultos son un sólido que rueda hacia delante.
        cos, sen = math.cos(RUEDA * segundos), math.sin(RUEDA * segundos)
        u, v, w = np.broadcast_to(c, z.shape), y * cos + z * sen, z * cos - y * sen
        tuerce, dobla = (TUERCE * _ruido(u * 4, v * 4, w * 4 + k) for k in (90, 130))
        lleno, sale = self.masas(u + tuerce, a + dobla, np.broadcast_to(alto, z.shape), segundos)
        sale = (0.95 * sale + 0.07 * _ruido(u * 2.3, v * 2.3, w * 2.3 + 40)) * np.minimum(alto * 1.4, 1)
        y, z = y + sale * np.sin(a), z + sale * np.cos(a)
        y = y * _liso((a - 0.05) / 0.25)  # el filo de abajo, en el suelo
        p = np.stack([u, y, z], -1)
        normal = _normales(p)
        # De un lado, el sol; en la base de cada masa y en los huecos entre ellas no entra.
        detras = _liso((-0.9 - c) / 0.8)
        luz = 1.7 * (normal @ SOL) - 0.62 - 0.40 * detras - 0.60 * (1 - _liso(lleno / 0.65))
        cola = np.minimum(np.minimum(c - borde.COLA + 0.15 * detras, 0.9 * alto + 0.01 + 0.16 * detras),
                          np.degrees(a) * 0.020 + 0.12 + 0.6 * detras - 0.60 * _liso((c + 0.42) / 0.25))
        # Por delante, el dorso no se ve: asomaría de canto, como una aleta.
        cola = np.minimum(cola, 1.2 - 1.2 * _liso((a - 1.35) / 0.5) * _liso((c + 1.0) / 0.3))
        self.poner(p, normal, en_cuadro, camara, s=1000 * u, t=1000 * v, q=1000 * w, tono=2.35 + 1.45 * luz, borde=9.0,
                   cola=1000 * (cola - 0.24))
        return p, luz, cola + 0.15 * detras * _liso((1.2 - a) / 0.8)


class _Borbotones:
    """Bolas sobre el rodillo, y más bolas sobre ellas: la espuma que revienta. Ruedan con él y, en la cola, se sueltan."""

    LADOS, ANILLOS, HIJAS = (22, 16, 12), (4, 3, 2), (8, 2)

    def __init__(self, m, coleccion, semilla):
        azar = np.random.default_rng([semilla, 42])
        n = MADRES
        self.c = borde.COLA + (0.06 - borde.COLA) * (np.arange(n) + azar.uniform(0, 1, n)) / n
        self.a = azar.uniform(0, 1, n)
        self.tandas = []
        madre, radio = np.arange(n), 0.038 + 0.120 * azar.uniform(0, 1, n) ** 2.2
        for lados, anillos, hijas in zip(self.LADOS, self.ANILLOS, (None, *self.HIJAS)):
            sube = None
            if hijas:
                sube = np.repeat(np.arange(len(madre)), hijas)
                madre = madre[sube]
                radio = radio[sube] * azar.uniform(0.30, 0.62, len(sube))
            # Alguna salta de la espuma, más menuda.
            salta = azar.uniform(0, 1, len(madre)) ** 9 * (sube is not None)
            radio = radio * (1 - 0.84 * salta)
            total = len(madre)
            d = azar.normal(0, 1, (total, 3))
            d /= np.linalg.norm(d, axis=1, keepdims=True)
            # Media bola, de cara a quien mira: la coronilla y sus anillos.
            baja = np.linspace(0, math.pi / 2, anillos + 1)[1:, None]
            vuelta = np.arange(lados) / lados * math.tau
            bola = np.concatenate([[[0, 0, 1]], np.stack(np.broadcast_arrays(
                np.sin(baja) * np.cos(vuelta), np.sin(baja) * np.sin(vuelta), np.cos(baja)), -1).reshape(-1, 3)])
            i, k = np.arange(lados), np.roll(np.arange(lados), -1)
            caras = [np.stack([0 * i, 0 * i, 1 + i, 1 + k], -1)[:, 1:]]
            for anillo in range(anillos - 1):
                f = 1 + anillo * lados
                caras += [np.stack([f + i, f + lados + i, f + lados + k], -1), np.stack([f + i, f + lados + k, f + k], -1)]
            caras = np.concatenate(caras)
            caras = (caras[None] + np.arange(total)[:, None, None] * len(bola)).reshape(-1, 3)
            # Ninguna es redonda del todo: cada lado sale lo que quiere, sin saltos.
            borde_roto = azar.normal(0, 1, (total, lados)).clip(-1.6, 1.6)
            borde_roto = 1 + 0.045 * (borde_roto + 0.5 * np.roll(borde_roto, 1, 1) + 0.5 * np.roll(borde_roto, -1, 1))
            forma = 1 + 0.13 * azar.normal(0, 1, (total, 3)).clip(-1.5, 1.5)
            datos = _nueva("borbotones", total * len(bola), caras, m["espuma"], coleccion)
            # El canto, solo la coronilla y el corro.
            corro = (np.stack([0 * i, 1 + i, 1 + k], -1)[None] + np.arange(total)[:, None, None] * (lados + 1)).reshape(-1, 3)
            canto = _nueva("borbotones_canto", total * (lados + 1), corro, m["espuma_canto"], coleccion)
            fijos = 1 - np.concatenate([[0], np.repeat(np.sin(baja[:, 0]), lados)]), 1 - np.concatenate([[0], np.ones(lados)])
            for malla, borde_malla, suyos in ((datos, fijos[0], ("tono",)), (canto, fijos[1], ())):
                for nombre in ("s", "t", "q", "cola", "borde", *suyos):
                    malla.attributes.new(nombre, "FLOAT", "POINT")
                malla.attributes["cola"].data.foreach_set("value", np.full(len(malla.vertices), 1e4, np.float32))
                malla.attributes["borde"].data.foreach_set("value", np.tile(borde_malla, total).astype(np.float32))
            self.tandas.append((datos, canto, bola, vuelta, madre, sube, radio, d, forma, azar.uniform(0, 1, total),
                                0.90 + 0.8 * salta, borde_roto))

    def mover(self, rodillo, segundos, escala, en_cuadro, camara):
        p, luz, cola = rodillo
        # La madre baja por delante y vuelve a nacer detrás, sin tamaño.
        va = np.mod(self.a - segundos * RUEDA / math.radians(165 * VISTA), 1)
        fila, col = va * VISTA * (VUELTA - 1), (self.c - borde.COLA) / (0.05 - borde.COLA) * (GAJOS - 1)
        # Entre dos filas, no en la más cercana: si no, ruedan a saltos desiguales.
        antes, col = fila.astype(int), np.clip(col, 0, GAJOS - 1).astype(int)
        parte = fila - antes
        nace = _liso(va / 0.05) * _liso((1 - va) / 0.10)
        sitio = _entre_filas(p, antes, parte[:, None], col)
        luz, cola = [_entre_filas(t, antes, parte, col) for t in (luz, cola)]
        giro = -segundos * RUEDA
        cos, sen = math.cos(giro), math.sin(giro)
        de_cuadro = np.array([[borde.COS, 0, -borde.SEN], [0, 1, 0], [borde.SEN, 0, borde.COS]])
        antes = None
        for datos, canto, bola, vuelta, madre, sube, radio, d, forma, suerte, aparta, borde_roto in self.tandas:
            # `d`, de la bola de la que sale; gira hacia delante con ella.
            d = np.stack([d[:, 0], d[:, 1] * cos - d[:, 2] * -sen, d[:, 2] * cos + d[:, 1] * -sen], -1)
            queda = _liso((cola[madre] - 0.05 - 0.75 * suerte ** 1.5) / 0.14) * (0.48 + 0.52 * _liso(cola[madre] / 0.8))
            fina = 1 - _liso((self.c[madre] - borde.COLA - 0.1) / 1.8)  # por donde se adelgaza, la luz la atraviesa y azulea
            r = radio * nace[madre] * queda * (0.9 + 0.1 * np.sin(segundos * 5 + 40 * suerte))
            r = r * (0.72 + 0.28 * _liso((-0.15 - self.c[madre]) / 0.9))  # la recién rota, más menuda
            cuadro = np.stack([d[:, 0] * borde.COS - d[:, 2] * borde.SEN, d[:, 1], d[:, 0] * borde.SEN + d[:, 2] * borde.COS], -1)
            # Y las más menudas se sueltan.
            vuela = 0 if sube is None or antes[3] is None else fina * suerte ** 3
            r = r * (1 - 0.6 * vuela)
            if sube is None:
                centro, heredada = sitio + d * 0.03, luz[madre] * 0.85
            else:
                centro = antes[0][sube] + d * (antes[1][sube] * (aparta + 1.6 * vuela))[:, None]
                heredada = antes[2][sube] + (cuadro @ SOL) * (0.55 if antes[3] is None else 0.25)
            antes = centro, r, heredada, sube
            px, py, cerca = en_cuadro(centro[:, 0], centro[:, 1], centro[:, 2])
            mide = escala * r * cerca
            sale = np.concatenate([np.ones((len(px), 1)), np.tile(borde_roto, len(bola) // len(vuelta))], 1) * mide[:, None]
            x = px[:, None] + sale * forma[:, :1] * bola[:, 0]
            y = py[:, None] - sale * forma[:, 1:2] * bola[:, 1]
            hacia = (CERCA / cerca)[:, None] - CERCA / borde.LEJOS * r[:, None] * bola[:, 2]
            datos.vertices.foreach_set("co", camara(x, y, hacia))
            tono = 2.75 + (1.7 * np.tanh(1.5 * heredada) - 1.6 * fina)[:, None] + (bola @ SOL) * 0.95 - 0.27 + 0.35 * (bola[:, 2] - 0.6)
            # El dibujo es el mismo sólido que rueda, para que pase de una bola a otra.
            punto = centro[:, None] + r[:, None, None] * (bola @ de_cuadro)
            vv, ww = punto[..., 1] * cos - punto[..., 2] * sen, punto[..., 2] * cos + punto[..., 1] * sen
            for nombre, valor in zip("stq", (1000 * punto[..., 0], 1000 * vv, 1000 * ww)):
                datos.attributes[nombre].data.foreach_set("value", valor.astype(np.float32).ravel())
                fuera = np.concatenate([valor[:, :1], valor[:, -len(vuelta):]], 1)
                canto.attributes[nombre].data.foreach_set("value", fuera.astype(np.float32).ravel())
            datos.attributes["tono"].data.foreach_set("value", tono.astype(np.float32).ravel())
            datos.update()
            fuera = mide[:, None] * borde_roto + CANTO * np.clip(mide / 4, 0, 1)[:, None]
            x = np.concatenate([px[:, None], px[:, None] + fuera * forma[:, :1] * np.cos(vuelta)], 1)
            y = np.concatenate([py[:, None], py[:, None] - fuera * forma[:, 1:2] * np.sin(vuelta)], 1)
            canto.vertices.foreach_set("co", camara(x, y, np.broadcast_to((2 * CERCA + 0.45 - 0.1 * cerca)[:, None], x.shape)))
            canto.update()


class _Rocio:
    """Gotas de tamaños muy distintos, casi todas finas: salen de la cresta, de donde pega el labio y de la espuma."""

    def __init__(self, m, coleccion, semilla):
        azar = np.random.default_rng([semilla, 41])
        n = GOTAS
        self.de = azar.choice(3, n, p=(0.30, 0.34, 0.36))
        self.c = np.choose(self.de, (azar.uniform(-0.9, 0.95, n), azar.uniform(-1.3, 0.05, n), azar.uniform(-2.7, -1.0, n)))
        self.empieza, self.dura = azar.uniform(0, 1, n), azar.uniform(0.7, 1.4, n)
        fuerza = azar.uniform(0.15, 1, n) ** 1.3
        self.v = np.stack([azar.normal(-0.10, 0.22, n), fuerza * np.choose(self.de, (0.55, 1.25, 0.6)),
                           azar.normal(np.choose(self.de, (-0.05, 0.35, 0.1)), 0.25, n)], -1)
        self.radio = 0.0011 + 0.0034 * azar.uniform(0, 1, n) ** 5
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
            r = (radio + mas * np.clip(radio / 4, 0, 1.2))[:, None] * self.forma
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
    global _capa, _agua, _espuma, _borbotones, _rocio, _hueco, _tabla, _espejo
    _capa, _espejo = coleccion, espejo
    _tabla = np.random.default_rng([semilla, 40]).permutation(256)
    _agua, _espuma, _rocio = _Agua(m, coleccion), _Espuma(m, coleccion, semilla), _Rocio(m, coleccion, semilla)
    _borbotones = _Borbotones(m, coleccion, semilla)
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
    mide = escala * borde.ventana()[0]  # px del cuadro por altura de ola

    def sitio(px, py, lejos):
        px = optica.ANCHO - px if _espejo else px
        return np.stack(np.broadcast_arrays(*camara(px, py, lejos)), -1).astype(np.float32).ravel()

    def en_cuadro(c, y, z):
        return borde.proyecta(c, y, z, columna, escala)

    _agua.mover(v.ola, rota, segundos, en_cuadro, sitio)
    rodillo = _espuma.mover(v.ola, rota, segundos, en_cuadro, sitio)
    _borbotones.mover(rodillo, segundos, mide, en_cuadro, sitio)
    _rocio.mover(v.ola, rota, mide, en_cuadro, sitio)
    raya = borde.frontera(v.ola)
    x = np.array((raya, optica.ANCHO + 60) if video_delante else (-60, raya))
    _hueco.vertices.foreach_set("co", sitio(np.stack([x, x]), np.array([[-40.0], [optica.ALTO + 40]]), 2 * CERCA + 0.6))
    _hueco.update()
    for nombre in ("agua", "agua_canto"):
        tinta.poner(m[nombre], "segundos", segundos)
