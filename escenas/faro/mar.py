"""El mar: una malla quieta en el mundo, repartida según la pantalla, cuyas alturas salen solo del segundo."""
import math

import bpy
import numpy as np

import dia
import muelle
import optica
import tinta
from optica import DISTANCIA, OJO
from torre import ROCAS

FILAS, COLUMNAS = 520, 760
MARGEN = 90  # px de más a cada lado del cuadro
CALMA = 0.5  # las olas, a la mitad de su velocidad real
HACIA_EL_FONDO = 0.5  # cuánto se estira, al fondo, la espuma de los pilotes
AL_PIE = 0.75  # hasta dónde llega
ACORTA = 2.6  # multiplica la altura que se ve reflejada: el reflejo sale más corto que en un espejo quieto
EMPINADA = 0.045  # la pendiente de cara al sol que ya cuenta como plena luz
ADELANTO = 0.8  # segundos que lleva ya andando el mar en el fotograma 0

_datos = _dx = _dy = _sitios = _senos = _cosenos = _ritmos = _roca = _junto = _palo = _al_pie = None


def _distancias(toma):
    """De la cámara a cada fila: cada medio píxel, y más juntas al llegar al horizonte."""
    filas = np.linspace(optica.pie_del_agua(toma), 1.0, FILAS - 12)
    return optica.FOCAL * OJO / np.concatenate([filas, np.geomspace(0.9, 0.05, 12)])


def _a_la_roca(x, y):
    """Distancia a la orilla de la roca más cercana."""
    cerca = np.full(x.shape, 9.0)
    for rx, ry, rz, sx, sy, sz in ROCAS:
        w = math.sqrt(max(0.05, 1 - (rz / sz) ** 2))  # lo que mide la roca a la altura del agua
        e = np.sqrt(((x - rx) / (sx * w)) ** 2 + ((y - ry) / (sy * w)) ** 2)
        cerca = np.minimum(cerca, (e - 1) * min(sx, sy) * w)
    return cerca


def _a_los_pilotes(x, y, pilotes):
    """Distancia al pilote más cercano; cada uno es (x, y, radio). Hacia el fondo cuenta menos: casi de canto, no se vería."""
    cerca = np.full(x.shape, 9.0)
    for px, py, radio in pilotes:
        cerca = np.minimum(cerca, np.hypot(x - px, (y - py) * HACIA_EL_FONDO) - radio)
    return cerca


def _a_la_sombra(x, y, pilotes):
    """De 0 a algo más de 1: el agua que tapa el muelle y, desde cada pilote hacia la cámara, su reflejo."""
    if not pilotes:
        return np.zeros_like(x)
    dx, dy = optica.ENCUADRE.muelle
    dentro = np.minimum.reduce([x - muelle.IZQUIERDA - dx, muelle.DERECHA + dx + 0.5 - x, y - muelle.DELANTE - dy,
                                muelle.DETRAS + dy + 1 - y])
    sombra = np.clip(dentro / 0.5, 0, 1) * 0.95
    camara = sum(optica.PASEO["cierre"]) / 2  # se mueve poco para lo corto que es el reflejo
    for px, py, radio in pilotes:
        cerca = py - y  # cuánto más cerca de la cámara
        lado = np.abs(x - px - (camara - px) * cerca / (py + DISTANCIA)) / radio
        reflejo = np.clip(1.5 - 0.65 * lado, 0, 1) * np.clip(1.1 - 0.12 * cerca, 0, 1) * (cerca > -0.2)
        sombra = np.maximum(sombra, reflejo)
    return sombra


def reflejado(x, y, fondo, camara):
    """(x, altura) de lo que se ve reflejado en ese punto del agua, de algo cuya `y` es `fondo`."""
    veces = (fondo + DISTANCIA) / (y + DISTANCIA)
    return camara + (x - camara) * veces, OJO * (veces - 1) * ACORTA


def al_sol(por_x, por_y):
    """Cuánto mira el agua al sol, según lo que sube hacia +x y hacia +y: 1 es ya plena luz de cara y -1, de espaldas.

    No está acotada: una pendiente mayor da más, y `mover` la recorta a ±2.
    """
    x, y, _ = dia.SOL
    return (por_x * x + por_y * y) / math.hypot(*dia.SOL) / EMPINADA


def _reflejos(x, y, toma):
    """De 0 a 1, cuánto se reflejan las rocas en cada punto; hacia los lados se deshacen."""
    camara = sum(optica.PASEO[toma]) / 2
    de_roca = np.zeros_like(x)
    for rx, ry, rz, sx, sy, sz in ROCAS:
        ex, z = reflejado(x, y, ry, camara)
        ancho = sx * np.sqrt(np.clip(1 - ((z - rz) / sz) ** 2, 0, 1))
        de_roca = np.maximum(de_roca, np.clip(0.5 + (ancho - np.abs(ex - rx)) / 0.5, 0, 1) * (z > 0) * (z < rz + sz))
    return de_roca


def _malla(material, coleccion):
    datos = bpy.data.meshes.new("mar")
    i = np.arange(FILAS * COLUMNAS, dtype=np.int32).reshape(FILAS, COLUMNAS)
    caras = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    datos.vertices.add(i.size)
    datos.loops.add(caras.size)
    datos.loops.foreach_set("vertex_index", caras.ravel())
    datos.polygons.add(len(caras))
    datos.polygons.foreach_set("loop_start", np.arange(0, caras.size, 4, dtype=np.int32))
    datos.vertices.foreach_set("co", _sitios.ravel())
    datos.update(calc_edges=True)
    datos.shade_smooth()
    datos.materials.append(material)
    for nombre in ("espuma", "pie", "sombra", "cresta", "cerca", "sol", "lejos", "orilla", "rocas", "haz"):
        datos.attributes.new(nombre, "FLOAT", "POINT")
    objeto = bpy.data.objects.new("mar", datos)
    objeto.visible_shadow = False
    coleccion.objects.link(objeto)
    return datos


def construir(m, coleccion, toma, lados, semilla, pilotes=()):
    """`lados(d)`: de dónde a dónde se ve el agua a la distancia `d`, contando todo el paseo de la cámara."""
    global _datos, _sitios, _senos, _cosenos, _ritmos, _roca, _junto, _palo, _al_pie, _dx, _dy
    d = _distancias(toma)
    izquierda, derecha = lados(d, MARGEN)
    x = izquierda[:, None] + (derecha - izquierda)[:, None] * np.linspace(0, 1, COLUMNAS)
    y = np.repeat((d - DISTANCIA)[:, None], COLUMNAS, 1)
    _sitios = np.stack([x, y, np.zeros_like(x)], -1).reshape(-1, 3).astype(np.float32)

    # sen(a - wt) = sen a · cos wt - cos a · sen wt: por fotograma queda una suma con pesos.
    azar = np.random.default_rng([semilla, 6])  # con otro número, otro mar; las rocas usan la semilla sola
    celda = np.abs(np.gradient(d))[:, None]
    largos = np.geomspace(0.45, 11, 46)
    _ritmos = CALMA * np.sqrt(9.8 * math.tau / largos)
    _senos = np.empty((len(largos), x.size), np.float32)
    _cosenos = np.empty_like(_senos)
    for i, largo in enumerate(largos):
        rumbo, k = azar.normal(-1.25, 0.55), math.tau / largo
        fase = k * (x * math.cos(rumbo) + y * math.sin(rumbo)) + azar.uniform(0, 6.28) - _ritmos[i] * ADELANTO
        # Fuera lo que no cabe en la malla; y lo corto, bajo: movía los trazos a saltitos.
        alto = np.clip(largo / (4 * celda) - 0.5, 0, 1) * 0.0052 * largo ** 0.8 * min(1, (largo / 2) ** 2)
        _senos[i], _cosenos[i] = (alto * np.sin(fase)).ravel(), (alto * np.cos(fase)).ravel()

    _dx, _dy = np.gradient(x, axis=1).astype(np.float32), np.gradient(d).astype(np.float32)[:, None]
    roca = _a_la_roca(x, y).ravel()
    _junto = np.flatnonzero(roca < 1.5)
    _roca = roca[_junto]
    palo = _a_los_pilotes(x, y, pilotes).ravel()
    _al_pie = np.flatnonzero(palo < AL_PIE + 0.1)
    _palo = palo[_al_pie]
    _datos = _malla(m["mar"], coleccion)
    cerca = np.repeat(np.clip(1.4 - d / 90, 0, 1), COLUMNAS).astype(np.float32)
    _datos.attributes["cerca"].data.foreach_set("value", cerca)
    for nombre, valor in (("sombra", _a_la_sombra(x, y, pilotes)), ("lejos", np.repeat(lejania(d), COLUMNAS)),
                          ("orilla", np.clip(roca, 0, 9)), ("rocas", _reflejos(x, y, toma))):
        _datos.attributes[nombre].data.foreach_set("value", valor.ravel().astype(np.float32))


def _claras():
    return np.unique(np.r_[0:FILAS:7, FILAS - 1]), np.unique(np.r_[0:COLUMNAS:7, COLUMNAS - 1])


def reja():
    """Una parte de los puntos del agua, (x, y): bastan para una luz que cambia despacio."""
    filas, columnas = _claras()
    return _sitios.reshape(FILAS, COLUMNAS, 3)[np.ix_(filas, columnas)][..., :2].reshape(-1, 2)


def alumbrar(luz):
    """`luz`, la del haz en cada punto de `reja`; entre ellos cambia seguida."""
    filas, columnas = _claras()
    luz = luz.reshape(len(filas), len(columnas))
    luz = np.stack([np.interp(np.arange(COLUMNAS), columnas, fila) for fila in luz])
    i = np.clip(np.searchsorted(filas, np.arange(FILAS), "right") - 1, 0, len(filas) - 2)
    f = ((np.arange(FILAS) - filas[i]) / (filas[i + 1] - filas[i]))[:, None]
    _datos.attributes["haz"].data.foreach_set("value", (luz[i] * (1 - f) + luz[i + 1] * f).ravel().astype(np.float32))
    _datos.update()


def lejania(d):
    """De 0, al pie del cuadro, a 1, en el horizonte: como se ve en la lámina, no en metros."""
    return 1 - optica.FOCAL * OJO / d / (optica.ALTO - optica.horizonte("cierre"))


def mover(m, segundos):
    alto = np.cos(_ritmos * segundos).astype(np.float32) @ _senos - np.sin(_ritmos * segundos).astype(np.float32) @ _cosenos
    cresta = np.clip(alto / 0.12, -1, 1)
    plano = alto.reshape(FILAS, COLUMNAS)
    sol = np.clip(al_sol(np.gradient(plano, axis=1) / _dx, np.gradient(plano, axis=0) / _dy), -2, 2)
    # La espuma avanza y se retira despacio, cada tramo de orilla a su tiempo.
    x, y = _sitios[_junto, 0], _sitios[_junto, 1]
    vaiven = 0.10 * np.sin(1.9 * (segundos - 2) + 1.1 * x + 0.7 * y) - 0.10 * np.sin(1.1 * x + 0.7 * y)
    orilla = np.clip(1 - (_roca + vaiven) / 1.05, 0, 1) ** 1.3
    espuma = np.zeros_like(alto)
    espuma[_junto] = orilla
    # Al pie de cada pilote, otra aparte, que no levanta el agua: cuánto se está cerca, con su vaivén.
    x, y = _sitios[_al_pie, 0], _sitios[_al_pie, 1]
    vaiven = 0.05 * np.sin(1.9 * segundos + 2.3 * x + 0.7 * y)
    pie = np.zeros_like(alto)
    pie[_al_pie] = np.clip(1 - (_palo + vaiven) / AL_PIE, 0, 1)
    _sitios[:, 2] = alto * (1 + 0.6 * espuma) + 0.10 * espuma ** 2
    _datos.vertices.foreach_set("co", _sitios.ravel())
    _datos.attributes["espuma"].data.foreach_set("value", espuma)
    _datos.attributes["pie"].data.foreach_set("value", pie)
    _datos.attributes["cresta"].data.foreach_set("value", cresta)
    _datos.attributes["sol"].data.foreach_set("value", sol.ravel().astype(np.float32))
    _datos.update()
    tinta.poner(m["mar"], "segundos", segundos)
