"""El haz que gira como el de un faro: luz en el aire, calculada rayo a rayo.

Por cada punto de dos láminas de cara a la cámara se suma la luz que el haz deja en la bruma a lo largo de la mirada. No
hay muestras al azar: ni grano ni parpadeo. La lámina de detrás lleva lo que queda más allá de la torre, que la tapa; la
de delante, lo que viene hacia quien mira.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import optica
import tinta
import torre

RADIOS, VUELTA = 140, 480  # puntos de la lámina, repartidos en anillos alrededor de la linterna
DETRAS, DELANTE = optica.DISTANCIA + 4.2, 20.0  # a qué distancia de la cámara va cada una
NACE = 0.13  # radio del haz en la lente
SE_PIERDE = 42.0  # distancia en la que la bruma se come dos tercios de la luz
FUERZA = 0.50
REPARTO = 1.55  # cuánto pierde el haz al abrirse: con 2, lo que da la física, la lente quema y lo lejano no se ve
HACIA_LA_CAMARA = 0.2  # cuánto más brilla la bruma cuando la luz viene de cara
CELDA, GRUESO = (5.0, 5.0, 1.7), 32  # tamaño de los jirones de bruma y lado del dado que se repite
GIRADO = np.array(((0.64, 0.48, 0.60), (-0.60, 0.80, 0.0), (-0.48, -0.36, 0.80)), np.float32)
CORRE = (0.55, 0.12, 0.05)  # a lo que se mueven, por segundo
SALIDA = 1.9  # las luces nacen fuera del balcón
REGUERO = 2800.0  # la luz que se escapa hacia abajo y da en las rocas
CHARCO, REFLEJO = 2.2, 1.6  # en el agua: donde cae el haz, y su reflejo
TENDIDO = (1.0, 2.2, 4.5)  # el oleaje estira el reflejo hacia quien mira

_laminas = _dado = _reguero = None


def _lamina(nombre, material, coleccion):
    i = np.arange(RADIOS * VUELTA).reshape(RADIOS, VUELTA)
    j = np.roll(i, -1, 1)
    caras = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)
    objeto = tinta.malla(nombre, [(0, 0, 0)] * i.size, caras.tolist(), material, coleccion)
    for dato in ("luz", "hebra", "neta"):
        objeto.data.attributes.new(dato, "FLOAT", "POINT")
    objeto.visible_shadow = False
    return objeto


def _luz(nombre, coleccion, abre):
    luz = bpy.data.lights.new(nombre, "SPOT")
    luz.color, luz.spot_size, luz.spot_blend, luz.shadow_soft_size = (0.55, 0.86, 1.0), abre, 1.0, 0.12
    objeto = bpy.data.objects.new(nombre, luz)
    coleccion.objects.link(objeto)
    return objeto


def construir(m, coleccion, semilla):
    global _laminas, _dado, _reguero
    _laminas = [_lamina(nombre, m["bruma"], coleccion) for nombre in ("haz_detras", "haz_delante")]
    _dado = np.random.default_rng([semilla, 42]).random((GRUESO,) * 3, np.float32)
    _reguero = _luz("reguero", coleccion, math.radians(120))


def _ruido(p):
    """De 0 a 1, liso y continuo, en puntos (…, 3) medidos en celdas."""
    base = np.floor(p)
    f = p - base
    f = f * f * (3 - 2 * f)
    a = base.astype(np.int64) % GRUESO
    b = (a + 1) % GRUESO
    total = 0.0
    for i, fx in ((a, 1 - f[..., 0]), (b, f[..., 0])):
        for j, fy in ((a, 1 - f[..., 1]), (b, f[..., 1])):
            for k, fz in ((a, 1 - f[..., 2]), (b, f[..., 2])):
                total = total + _dado[i[..., 0], j[..., 1], k[..., 2]] * fx * fy * fz
    return total


def _bruma(p, segundos):
    q = (p - np.array(CORRE, np.float32) * segundos) / np.array(CELDA, np.float32)
    # Cada escala va girada: con los ejes a escuadra, los jirones salen como ladrillos.
    jiron = 0.45 * _ruido(q @ GIRADO) + 0.33 * _ruido(q @ GIRADO.T * 2.3 + 11.3) + 0.22 * _ruido(q @ GIRADO * 5.1 + 23.7)
    return 1 + 0.75 * np.tanh((jiron - 0.5) * 3.2)


def _densidad(p, eje, medio, segundos):
    """Luz que la bruma devuelve en esos puntos, medidos desde la lámpara."""
    s = p @ eje
    r2 = np.maximum((p * p).sum(-1) - s * s, 0)
    dentro = s > 0.02
    s = np.maximum(s, 0.02)
    ancho = NACE + s * math.tan(medio)
    r2 = r2 / (ancho * ancho)
    nucleo = 0.75 * np.exp(-1.15 * r2) + 0.55 * np.exp(-7.0 * r2)
    luz = nucleo * dentro * np.exp(-s / SE_PIERDE) / ancho ** REPARTO * np.minimum(s / 0.25, 1)
    hay = luz > 1e-5
    luz[hay] *= _bruma(p[hay], segundos)
    return luz


def _sumar(ojo, v, eje, medio, hasta, segundos):
    """Por rayo, la luz de detrás de la torre y la de delante. `ojo`, desde la lámpara; `hasta`, dónde acaba el rayo.

    `ojo` puede ser uno o uno por rayo.
    """
    ojo = np.broadcast_to(ojo, v.shape)
    b, a, d = v @ eje, ojo @ eje, (v * ojo).sum(1)
    cruza = np.maximum(1 - b * b, 1e-6)
    detras, delante = np.zeros(len(v), np.float32), np.zeros(len(v), np.float32)
    # De través, muestras alrededor de donde la mirada pasa más cerca del eje; a lo largo, muestras por el eje.
    mezcla = np.clip((np.abs(b) - 0.80) / 0.15, 0, 1)
    mezcla = mezcla * mezcla * (3 - 2 * mezcla)

    def anade(cuales, t, dt, peso):
        t, dt, fin = t.astype(np.float32), dt.astype(np.float32), hasta[cuales][:, None]
        entra = np.clip((fin - t) / dt + 0.5, 0, 1) * np.clip(t / dt, 0, 1)
        luz = np.zeros_like(t)
        vale = entra > 0
        puntos = ojo[cuales][:, None] + v[cuales][:, None] * t[..., None]
        luz[vale] = _densidad(puntos[vale], eje, medio, segundos)
        luz *= entra * dt * peso[:, None]
        atras = np.clip(puntos[..., 1] / (np.abs(v[cuales][:, 1:2]) * dt) + 0.5, 0, 1)
        detras[cuales] += (luz * atras).sum(1)
        delante[cuales] += (luz * (1 - atras)).sum(1)

    s = (a - b * d) / cruza
    t = (b * a - d) / cruza
    ancho = NACE + np.clip(s, 0, 120) * math.tan(medio)
    lejos = np.sqrt(np.maximum((ojo * ojo).sum(1) + 2 * t * d + t * t - s * s, 0))
    cuales = np.flatnonzero((mezcla < 1) & (lejos < 2.6 * ancho) & (s > -1))
    if len(cuales):
        n = 36
        paso = 2 * 2.7 * ancho[cuales] / np.sqrt(cruza[cuales]) / n
        anade(cuales, t[cuales][:, None] + paso[:, None] * (np.arange(n) - (n - 1) / 2), np.repeat(paso[:, None], n, 1),
              1 - mezcla[cuales])
    cuales = np.flatnonzero(mezcla > 0)
    if len(cuales):
        # Fuera los rayos que no entran en el haz: se mira en unos pocos puntos y con holgura.
        t = np.clip((np.geomspace(0.1, 110, 14) - a[cuales][:, None]) / b[cuales][:, None], 0, hasta[cuales][:, None])
        p = ojo[cuales][:, None] + v[cuales][:, None] * t[..., None]
        s = p @ eje
        cerca = (p * p).sum(-1) - s * s < (3.2 * (NACE + np.maximum(s, 0) * math.tan(medio))) ** 2
        cuales = cuales[cerca.any(1)]
        bordes = np.geomspace(0.05, 110, 57)
        en, tramo = (bordes[1:] + bordes[:-1]) / 2, np.diff(bordes)
        anade(cuales, (en - a[cuales][:, None]) / b[cuales][:, None], tramo / np.abs(b[cuales])[:, None], mezcla[cuales])
    return detras, delante


def _hebra(ojo, v, eje, medio):
    """(a qué parte del ancho del haz mira cada rayo, cuánto se marca). Lo primero no cambia a lo largo de la luz que sale."""
    lado = np.cross(v, eje)
    lado /= np.maximum(np.linalg.norm(lado, axis=1), 1e-3)[:, None]
    b, a, d = v @ eje, float(ojo @ eje), v @ ojo
    s = np.clip((a - b * d) / np.maximum(1 - b * b, 1e-3), 0, 200)
    # De cara, las hebras se abrirían en abanico por todo el cuadro: ahí se borran.
    return (lado @ ojo) / (NACE + s * math.tan(medio)), np.clip((0.93 - np.abs(b)) / 0.3, 0, 1)


def _miradas(toma, x):
    """Hacia dónde mira cada punto de la lámina: más juntos cerca de la linterna."""
    lx, ly = optica.LINTERNA[toma]
    lejos = max(math.hypot(px - lx, py - ly) for px in (0, optica.ANCHO) for py in (0, optica.ALTO)) + 40
    radios = np.geomspace(1.5, lejos, RADIOS)
    radios[0] = 0
    vueltas = np.arange(VUELTA) / VUELTA * math.tau
    px, py = lx + radios[:, None] * np.cos(vueltas), ly + radios[:, None] * np.sin(vueltas)
    rayo = np.stack(np.broadcast_arrays(*optica.rayo(toma, x, px, py)), -1).reshape(-1, 3)
    return rayo / optica.FOCAL  # avanza 1 hacia el fondo


def _apuntar_luz(objeto, hacia):
    hacia = Vector(hacia).normalized()
    objeto.matrix_world = (Matrix.Translation(Vector(optica.LAMPARA) + hacia * SALIDA)
                           @ (-hacia).to_track_quat("Z", "Y").to_matrix().to_4x4())


def apuntar(toma, x, v, segundos):
    """Con la cámara en `x`; `v`, los valores de `tiempos`: `angulo` es hacia dónde mira la lente, vista desde arriba."""
    eje = np.array(optica.eje_del_giro(v.angulo, v.baja), np.float32)
    medio = math.radians(v.medio)
    _reguero.data.energy = REGUERO * v.haz
    _apuntar_luz(_reguero, optica.eje_del_giro(v.angulo, 38))
    for lamina in _laminas:
        lamina.hide_render = v.haz == 0
    if v.haz == 0:
        return
    ojo = np.array((x, -optica.DISTANCIA, optica.OJO), np.float32)
    rayo = _miradas(toma, x).astype(np.float32)
    largo = np.linalg.norm(rayo, axis=1)
    mira = rayo / largo[:, None]
    hasta = np.where(mira[:, 2] < -1e-5, optica.OJO / np.maximum(-mira[:, 2], 1e-5), 1e5)
    desde = ojo - np.array(optica.LAMPARA, np.float32)
    luces, (hebra, neta) = _sumar(desde, mira, eje, medio, hasta, segundos), _hebra(desde, mira, eje, medio)
    # La bruma devuelve más luz hacia delante que hacia atrás: el haz se enciende al venir de cara.
    g = HACIA_LA_CAMARA
    fase = (1 - g * g) / (1 + g * g + 2 * g * (mira @ eje)) ** 1.5
    for lamina, luz, lejos in zip(_laminas, luces, (DETRAS, DELANTE)):
        lamina.data.vertices.foreach_set("co", (ojo + rayo * lejos).astype(np.float32).ravel())
        lamina.data.attributes["luz"].data.foreach_set("value", (FUERZA * v.haz * fase * luz).astype(np.float32))
        lamina.data.attributes["hebra"].data.foreach_set("value", hebra.astype(np.float32))
        lamina.data.attributes["neta"].data.foreach_set("value", neta.astype(np.float32))
        lamina.data.update()


def en_el_agua(x, v, puntos, segundos):
    """Cuánto alumbra el haz en esos puntos (x, y) del agua, vistos con la cámara en `x`: donde cae y su reflejo."""
    if v.haz == 0:
        return np.zeros(len(puntos), np.float32)
    eje = np.array(optica.eje_del_giro(v.angulo, v.baja), np.float32)
    medio, lampara = math.radians(v.medio), np.array(optica.LAMPARA, np.float32)
    puntos = np.column_stack([puntos, np.zeros(len(puntos))]).astype(np.float32)
    p = puntos - lampara
    s = np.maximum(p @ eje, 0.02)
    ancho = NACE + s * math.tan(medio)
    r2 = np.maximum((p * p).sum(1) - s * s, 0) / (ancho * ancho)
    cae = CHARCO * np.exp(-0.9 * r2) * np.exp(-s / (3 * SE_PIERDE))
    mira = puntos - np.array((x, -optica.DISTANCIA, optica.OJO), np.float32)
    mira /= np.linalg.norm(mira, axis=1)[:, None]
    refleja = np.zeros(len(puntos), np.float32)
    for veces in TENDIDO:
        sube = mira * np.array((1, 1, -veces), np.float32)
        sube /= np.linalg.norm(sube, axis=1)[:, None]
        detras, delante = _sumar(p, sube, eje, medio, np.full(len(p), 1e5, np.float32), segundos)
        # Desde el agua de delante, la torre tapa lo que queda detrás: tampoco se refleja.
        cruza = np.abs(p[:, 0] - p[:, 1] * sube[:, 0] / np.maximum(sube[:, 1], 1e-3))
        libre = np.where(p[:, 1] < 0, np.clip((cruza - torre.MEDIO) / torre.MEDIO, 0, 1), 1)
        refleja += (detras * libre * libre * (3 - 2 * libre) + delante) / len(TENDIDO)
    return (v.haz * (cae + REFLEJO * FUERZA * refleja)).astype(np.float32)
