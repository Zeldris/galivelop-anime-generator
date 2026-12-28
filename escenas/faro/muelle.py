"""El muelle de madera, la consola portátil y las gaviotas, que solo salen en `cierre`.

El muelle y la consola están quietos en el mundo. Las gaviotas van pegadas a la cámara: `vuelo.py` dice en qué píxel
están y cómo tienen las alas.
"""
import math
import random
from typing import NamedTuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import optica
import torre
import vuelo

# El muelle, en unidades de la Escena: entra por la izquierda y acaba mucho antes de las rocas.
IZQUIERDA, DERECHA = -17.0, -8.3
DELANTE, DETRAS = -8.0, -2.2  # hondo y más bajo que el ojo, para que se vea el piso
TABLERO, GRUESO, TABLA = 0.8, 0.17, 0.37  # altura del piso, grueso y ancho de cada tabla
PILOTES = (-15.9, -13.45, -11.0, -8.6)
AMARRES = (PILOTES[1], PILOTES[-1])  # los de delante que asoman por encima del piso, a los lados de la consola
APUNTALADOS = (PILOTES[0], PILOTES[2])  # los de delante con tornapuntas hasta el larguero, a los dos lados
LARGUERO, PUNTAL = 0.2, 0.15  # el alto de esos maderos
RADIO, HONDO = 0.23, -0.6
AZAR = 37  # la semilla de lo irregular: cada fotograma monta el mismo muelle

# La consola: dónde apoya, cuánto está echada atrás y girada, y su tamaño.
APOYO, ECHADA, GIRADA = (-11.25, -6.3, TABLERO + 0.03), math.radians(-11), math.radians(13)
ANCHA = 4.3
# Lo que sigue, en mm de la real, medido en una foto de frente: x desde el centro, z desde abajo.
MM = ANCHA / 298
FONDO = 34
# La silueta de la mitad derecha, de arriba abajo; las esquinas las redondea `_suave`.
SILUETA = ((103.5, 117), (122.5, 116), (135.2, 113), (142.6, 107.7), (146.9, 100.4), (149, 90.8), (149, 75.9),
           (148.6, 55), (147.5, 38.2), (144.8, 23.5), (139.5, 13), (131, 5.6), (120.4, 2), (103.5, 0))
# Por dónde se separa la empuñadura del frente.
EMPUNADURA = ((149, 75.9), (137.5, 75.9), (133.5, 72), (133, 53), (131.5, 44), (125, 30), (104.5, 1))


class Mando(NamedTuple):
    forma: str  # "redondo", "cruz" o "placa", con las esquinas redondeadas
    x: float
    z: float
    ancho: float
    alto: float


def _dos(nombre, *medidas):
    """El mismo mando a cada lado."""
    forma, x, *resto = medidas
    return {f"{nombre}_izquierda": Mando(forma, -x, *resto), f"{nombre}_derecha": Mando(forma, x, *resto)}


MANDOS = {
    "cristal": Mando("placa", 0, 58, 176, 107),
    "pantalla": Mando("placa", 0, 58, 151, 94),
    "cruceta": Mando("cruz", -132.9, 97.7, 23, 23),
    **{f"boton_{i}": Mando("redondo", 133.1 + 9 * dx, 97.7 + 9 * dz, 9, 9)
       for i, (dx, dz) in enumerate(((0, 1), (1, 0), (0, -1), (-1, 0)))},
    **_dos("stick", "redondo", 103.9, 92.6, 27.5, 27.5),
    **_dos("panel", "placa", 107.1, 59.4, 33.5, 33.5),
    **_dos("menu", "placa", 98.9, 33.9, 16.8, 7.2),
    **_dos("opcion", "placa", 116.4, 110.2, 9.2, 4),
}
# La rejilla de cada altavoz: ranuras, cada fila más corta que la de encima.
REJILLA = [Mando("placa", lado * (92.6 + 4.9 * i), 23.8 - 3.9 * fila, 3.9, 2.0)
           for lado in (-1, 1) for fila in range(3) for i in range(4 - fila)]
# Las capas de cada stick: (mm que se agranda, mm que sale del frente, material).
STICK = ((0.5, 0.6, "linea"), (-0.5, 1.4, "mando"), (-3.2, 2.0, "linea"), (-4.8, 6.0, "mando"), (-5.4, 6.6, "carcasa"),
         (-6.8, 6.9, "panel"))


class Gatillo(NamedTuple):
    bajo: float
    alto: float
    desde: float  # x en la mitad derecha; el izquierdo es su espejo
    hasta: float  # donde empieza a caer el hombro
    atras: float  # mm que sale del frente su cara de delante: negativo, va detrás
    grueso: float


# Detrás del cuerpo y asomando por arriba: los gatillos, uno delante de otro, y los botones de volumen.
GATILLOS = (Gatillo(100, 121, 101, 141, -9, 9), Gatillo(100, 125.5, 108, 138, -22, 9))
VOLUMEN = tuple(Mando("placa", x, 116.5, 6, 4) for x in (-82.5, -71.5))
VOLUMEN_SALE = -12  # la cara de delante; por detrás llegan hasta medio mm más allá

LEJOS = 22.0  # de la cámara a las gaviotas
RUMBO, PICADO = math.radians(40), math.radians(-24)  # vistas de tres cuartos y por debajo

_bandada = []


def _objeto(nombre, bm, material, coleccion, suave=35):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    datos = bpy.data.meshes.new(nombre)
    bm.to_mesh(datos)
    bm.free()
    datos.materials.append(material)
    datos.shade_smooth()
    datos.set_sharp_from_angle(angle=math.radians(suave))
    objeto = bpy.data.objects.new(nombre, datos)
    coleccion.objects.link(objeto)
    return objeto


def _palo(desde, hasta, radio, material, coleccion, lados=20):
    """Cilindro entre dos puntos."""
    largo = [b - a for a, b in zip(desde, hasta)]
    giro = Euler((0, math.atan2(math.hypot(*largo[:2]), largo[2]), math.atan2(largo[1], largo[0]))).to_matrix()
    centro = [(a + b) / 2 for a, b in zip(desde, hasta)]
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=lados, radius1=radio, radius2=radio, depth=math.hypot(*largo),
                          matrix=Matrix.LocRotScale(centro, giro, None))
    return _objeto("palo", bm, material, coleccion)


class Tabla(NamedTuple):
    x: float
    ancho: float
    alto: float  # la cara de arriba
    grueso: float
    delante: float
    detras: float
    ladeo: float  # giro visto de frente
    sesgo: float  # giro visto desde arriba
    rota: str  # "", "mella" o "raja"


class Pilote(NamedTuple):
    x: float
    y: float
    radio: float  # abajo
    punta: float  # radio arriba
    alto: float
    vence: float  # cuánto se va de lado la cabeza
    amarre: bool


def tablas():
    """De derecha a izquierda, cada una con sus medidas."""
    azar, lista, borde = random.Random(AZAR), [], DERECHA
    while borde - TABLA * 0.8 > IZQUIERDA:
        ancho = TABLA * azar.uniform(0.8, 1.22)
        hueco = azar.uniform(0.035, 0.07)
        rota = {2: "mella", 5: "raja", 9: "raja", 12: "mella", 16: "raja", 19: "mella"}.get(len(lista), "")
        lista.append(Tabla(borde - ancho / 2, ancho - hueco, TABLERO - azar.uniform(0, 0.05),
                           GRUESO * azar.uniform(0.82, 1.08), DELANTE + azar.uniform(-0.12, 0.12),
                           DETRAS + azar.uniform(-0.06, 0.06), math.radians(azar.uniform(-1.8, 1.8)),
                           math.radians(azar.uniform(-1.2, 1.2)), rota))
        borde -= ancho
    return lista


def pilotes():
    """Los de delante y los de detrás, hincados cada uno a su manera."""
    azar, lista = random.Random(AZAR + 1), []
    for x in PILOTES:
        for delante, y in ((True, DELANTE + 0.02), (False, DETRAS - 0.05)):
            amarre = delante and x in AMARRES
            radio = RADIO * azar.uniform(1.02, 1.2)
            lista.append(Pilote(x + azar.uniform(-0.05, 0.05), y, radio, radio * azar.uniform(0.76, 0.86),
                                TABLERO + azar.uniform(0.5, 0.58) if amarre else TABLERO - GRUESO - 0.02,
                                azar.uniform(0.025, 0.07) * azar.choice((-1, 1)), amarre))
    return lista


def eje(p, z):
    """(x, radio) del pilote a la altura `z`."""
    t = (z - HONDO) / (p.alto - HONDO)
    return p.x + p.vence * (t * t - 0.3), p.radio + (p.punta - p.radio) * t


def hincados(toma):
    """(x, y, radio) de cada pilote a ras de agua, para su espuma; el muelle solo está en `cierre`."""
    if toma != "cierre":
        return []
    dx, dy = optica.ENCUADRE.muelle
    return [(x + dx, p.y + dy, radio) for p in pilotes() for x, radio in (eje(p, 0.0),)]


def _pieza(nombre, bm, materiales, coleccion, sitio=(0, 0, 0), giro=(0, 0, 0), suave=30):
    """Como `_objeto`, con su sitio y giro, para que el dibujo vaya con ella, y más de un material."""
    objeto = _objeto(nombre, bm, materiales[0], coleccion, suave)
    for material in materiales[1:]:
        objeto.data.materials.append(material)
    objeto.location, objeto.rotation_euler = sitio, giro
    return objeto


def _tabla(t, m, coleccion, azar):
    medio, a = t.ancho / 2, t.grueso / 2
    arriba = [(medio, a), (-medio, a)]
    if t.rota == "mella":  # le falta una esquina
        arriba = [(medio, a - 0.09), (medio - 0.06, a - 0.06), (medio - 0.11, a), (-medio, a)]
    elif t.rota == "raja":
        x = azar.uniform(-0.3, 0.3) * medio
        arriba = [(medio, a), (x + 0.035, a), (x - 0.012, a - 0.12), (x - 0.02, a), (-medio, a)]
    perfil = [(-medio, -a), (medio, -a), *arriba]
    largo = (t.detras - t.delante) / 2
    bm = bmesh.new()
    caras = [[bm.verts.new((x, y, z)) for x, z in perfil] for y in (-largo, largo)]
    bm.faces.new(caras[0]).material_index = 1
    bm.faces.new(caras[1][::-1]).material_index = 1
    for i in range(len(perfil)):
        j = (i + 1) % len(perfil)
        bm.faces.new((caras[0][j], caras[0][i], caras[1][i], caras[1][j]))
    sitio = (t.x, t.delante + largo, t.alto - a)
    return _pieza("tabla", bm, (m["tabla"], m["testa"]), coleccion, sitio, (0, t.ladeo, t.sesgo))


def _pilote(p, m, coleccion, azar, lados=9):
    """Tronco con facetas, algo cónico y torcido; el de amarre, con la cabeza gastada."""
    giros = [(i + azar.uniform(-0.2, 0.2)) / lados * math.tau for i in range(lados)]
    bulto = [azar.uniform(0.9, 1.08) for _ in range(lados)]
    alturas = sorted(z for z in (HONDO, 0.0, 0.3, p.alto - 0.45, p.alto - 0.08) if z < p.alto - 0.05)
    alturas = [(z, 1.0) for z in alturas] + [(p.alto, 0.68 if p.amarre else 1.0)]
    bm = bmesh.new()
    aros = []
    for z, k in alturas:
        x, radio = eje(p, z)
        mella = 0.035 if p.amarre and z == p.alto else 0.0
        aros.append([bm.verts.new((x - p.x + radio * k * b * math.cos(g), radio * k * b * math.sin(g),
                                   z + azar.uniform(-mella, mella))) for g, b in zip(giros, bulto)])
    for a, b in zip(aros, aros[1:]):
        for i in range(lados):
            bm.faces.new((a[i], a[(i + 1) % lados], b[(i + 1) % lados], b[i]))
    bm.faces.new(aros[0][::-1])
    bm.faces.new(aros[-1]).material_index = 1
    material = m["pilote" if p.y < (DELANTE + DETRAS) / 2 else "pilote_detras"]
    return _pieza("pilote", bm, (material, m["cabeza"]), coleccion, (p.x, p.y, 0), suave=25)


def _viga(desde, hasta, alto, fondo, m, coleccion, azar):
    """Madero escuadrado entre dos puntos de un plano de frente; las vetas corren a lo largo."""
    dx, dz = hasta[0] - desde[0], hasta[2] - desde[2]
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((math.hypot(dx, dz), fondo, alto, 1)))
    for v in bm.verts:
        v.co.z += azar.uniform(-0.01, 0.01)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.015, segments=1, affect="EDGES", profile=0.5)
    sitio = [(a + b) / 2 for a, b in zip(desde, hasta)]
    return _pieza("viga", bm, (m["viga"],), coleccion, sitio, (0, -math.atan2(dz, dx), 0))


def _cabeza(x, y, z, radio, m, coleccion, lados=6):
    """La de un clavo o un perno, que sobresale hacia delante."""
    return _palo((x, y, z), (x, y - 0.025, z), radio, m["hueco"], coleccion, lados)


def _tubo(puntos, radio, material, coleccion, lados=7):
    bm = bmesh.new()
    aros = []
    for i, p in enumerate(puntos):
        sigue = (Vector(puntos[min(i + 1, len(puntos) - 1)]) - Vector(puntos[max(i - 1, 0)])).normalized()
        uno = sigue.orthogonal().normalized() if i == 0 else (uno - sigue * uno.dot(sigue)).normalized()
        otro = sigue.cross(uno)
        aros.append([bm.verts.new(Vector(p) + (uno * math.cos(a) + otro * math.sin(a)) * radio)
                     for a in (j / lados * math.tau for j in range(lados))])
    for a, b in zip(aros, aros[1:]):
        for i in range(lados):
            bm.faces.new((a[i], a[(i + 1) % lados], b[(i + 1) % lados], b[i]))
    bm.faces.new(aros[0][::-1])
    bm.faces.new(aros[-1])
    return _objeto("maroma", bm, material, coleccion, 60)


def _maroma(p, m, coleccion, vueltas=2.8, paso=20):
    """Vueltas alrededor del pilote y un cabo que baja a descansar en el piso."""
    puntos = []
    for i in range(int(vueltas * paso) + 1):
        a = math.radians(-70) - i / paso * math.tau  # acaba delante
        z = TABLERO + 0.1 + 0.074 * i / paso
        x, radio = eje(p, z)
        puntos.append((x + (radio + 0.03) * math.cos(a), p.y + (radio + 0.03) * math.sin(a), z))
    x, _ = eje(p, TABLERO)
    lado = 1 if p.x < APOYO[0] else -1  # hacia la consola
    cabo = [(x + lado * dx, y, h) for dx, y, h in
            ((0.52, DELANTE + 0.3, TABLERO + 0.02), (0.4, DELANTE + 0.1, TABLERO + 0.015),
             (0.26, DELANTE - 0.1, TABLERO + 0.05))]
    return _tubo(cabo + puntos, 0.036, m["maroma"], coleccion)


def _muelle(m, coleccion):
    azar = random.Random(AZAR + 2)
    piezas = [_tabla(t, m, coleccion, azar) for t in tablas()]
    herraje = []
    alto = TABLERO - GRUESO - LARGUERO / 2 - 0.02
    for y in (DELANTE + 0.16, (DELANTE + DETRAS) / 2, DETRAS - 0.14):
        corte = PILOTES[2] + azar.uniform(0.3, 0.5)  # el larguero va en dos maderos
        for desde, hasta in ((IZQUIERDA + 0.1, corte - 0.01), (corte + 0.01, DERECHA - 0.1)):
            piezas.append(_viga((desde, y, alto), (hasta, y, alto), LARGUERO, 0.18, m, coleccion, azar))
    for p in pilotes():
        piezas.append(_pilote(p, m, coleccion, azar))
        if p.amarre:
            piezas.append(_maroma(p, m, coleccion))
        if p.y > (DELANTE + DETRAS) / 2:
            continue
        x, radio = eje(p, alto)
        herraje.append(_cabeza(x, p.y - radio, alto, 0.036, m, coleccion))
        if min(abs(p.x - q) for q in APUNTALADOS) < 0.1:
            for lado in (-1, 1):
                pie, cima = (x + lado * 0.1, p.y - 0.05, 0.1), (x + lado * 0.72, p.y - 0.05, alto + 0.02)
                piezas.append(_viga(pie, cima, PUNTAL, 0.12, m, coleccion, azar))
                herraje.append(_cabeza(cima[0] - lado * 0.06, p.y - 0.11, alto - 0.02, 0.028, m, coleccion))
    for pieza in piezas:
        torre._contorno(pieza, m["contorno"], coleccion, 0.013)
    for pieza in herraje:
        torre._contorno(pieza, m["contorno"], coleccion, 0.008)


def _suave(puntos, veces=2):
    """Corta las esquinas de un polígono cerrado; los lados largos siguen rectos."""
    for _ in range(veces):
        puntos = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                  for a, b in zip(puntos, puntos[1:] + puntos[:1]) for t in (0.25, 0.75)]
    return puntos


def _meter(puntos, mm):
    """El polígono, que gira a derechas, `mm` más adentro."""
    dentro = []
    for a, b, c in zip(puntos[-1:] + puntos[:-1], puntos, puntos[1:] + puntos[:1]):
        x, z = c[0] - a[0], c[1] - a[1]
        largo = math.hypot(x, z)
        dentro.append((b[0] + z / largo * mm, b[1] - x / largo * mm))
    return dentro


def silueta():
    """El contorno de la consola, en mm, a derechas."""
    return _suave([*SILUETA, *((-x, z) for x, z in reversed(SILUETA))])


def forma(mando, mas=0.0):
    """El contorno de un mando, en mm, a derechas y `mas` mm más grande por cada lado."""
    a, b = mando.ancho / 2 + mas, mando.alto / 2 + mas
    if mando.forma == "redondo":
        puntos = [(a * math.sin(i / 28 * math.tau), b * math.cos(i / 28 * math.tau)) for i in range(28)]
    elif mando.forma == "cruz":
        g = 4.4 + mas  # medio grueso del brazo
        puntos = [(-g, b), (g, b), (g, g), (a, g), (a, -g), (g, -g), (g, -b), (-g, -b), (-g, -g), (-a, -g), (-a, g), (-g, g)]
        puntos = _redondea(puntos, 1.6)
    else:
        puntos = _redondea([(-a, b), (a, b), (a, -b), (-a, -b)], min(4.0 + mas, a, b) if mando.ancho < 100 else 1.0)
    return [(mando.x + x, mando.z + z) for x, z in puntos]


def _curva(a, b, c, radio):
    """La esquina `b` de `a` a `c`, en curva desde `radio` mm antes hasta `radio` mm después."""
    antes, luego = ([i + (j - i) * min(0.5, radio / math.dist(otro, b)) for i, j in zip(b, otro)] for otro in (a, c))
    return [tuple(i * (1 - t) ** 2 + 2 * j * t * (1 - t) + k * t * t for i, j, k in zip(antes, b, luego))
            for t in (0, 0.25, 0.5, 0.75, 1)]


def _redondea(puntos, radio):
    """Un polígono cerrado con las esquinas en curva."""
    return [punto for a, b, c in zip(puntos[-1:] + puntos[:-1], puntos, puntos[1:] + puntos[:1])
            for punto in _curva(a, b, c, radio)]


def gatillo(g, lado):
    """El contorno de un gatillo, en mm; `lado`, -1 o 1."""
    puntos = [(g.desde, g.bajo), (g.desde, g.alto), (g.hasta - 14, g.alto - 0.5), (g.hasta - 3, g.alto - 6),
              (g.hasta + 4, g.alto - 14), (g.hasta + 4, g.bajo)]
    return _redondea([(lado * x, z) for x, z in puntos][::lado], 2.5)


def capas_cuerpo():
    """(mm que sale del frente, contorno) de la carcasa, de atrás adelante."""
    fuera = silueta()
    return [(-FONDO, _meter(fuera, 9)), (-FONDO + 7, _meter(fuera, 2)), (-14, fuera), (-6, fuera), (-2.5, _meter(fuera, 0.9)),
            (-0.7, _meter(fuera, 2.6)), (0, _meter(fuera, 4.6))]


def en_la_escena(x, sale, z):
    """Un punto de la consola, en mm (`sale`: hacia delante del frente), en la Escena."""
    y, c, s = -(FONDO / 2 + sale) * MM, math.cos(ECHADA), math.sin(ECHADA)
    x, y, z = x * MM, y * c - z * MM * s, y * s + z * MM * c
    c, s = math.cos(GIRADA), math.sin(GIRADA)
    return APOYO[0] + x * c - y * s, APOYO[1] + x * s + y * c, APOYO[2] + z


def esquinas():
    """La caja de la consola en la Escena, para saber qué ocupa en la lámina."""
    puntos = [*silueta(), *(p for g in GATILLOS for lado in (-1, 1) for p in gatillo(g, lado)),
              *(p for boton in VOLUMEN for p in forma(boton))]
    x, z = zip(*puntos)
    sale = (-FONDO, max(capa[1] for capa in STICK))  # del fondo del cuerpo a lo alto de los sticks
    dx, dy = optica.ENCUADRE.muelle
    return [(px + dx, py + dy, pz) for i in (min(x), max(x)) for j in sale for k in (min(z), max(z))
            for px, py, pz in (en_la_escena(i, j, k),)]


def _consola(m, coleccion):
    """Una Steam Deck sin su marca: ni logotipos ni letras, tampoco en los botones."""
    def prisma(capas, material, contorno=0.0):
        """`capas`: (mm que sale del frente, polígono), de atrás adelante."""
        bm = bmesh.new()
        aros = [[bm.verts.new((x * MM, -(FONDO / 2 + sale) * MM, z * MM)) for x, z in puntos] for sale, puntos in capas]
        for a, b in zip(aros, aros[1:]):
            for i in range(len(a)):
                j = (i + 1) % len(a)
                bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(aros[0])
        bm.faces.new(aros[-1])
        pieza = _pieza("consola", bm, (material,), coleccion, APOYO, (ECHADA, 0, GIRADA))
        if contorno:
            torre._contorno(pieza, m["contorno"], coleccion, contorno)
        return pieza

    def placa(mando, material, sale, mas=0.0, canto=0.5):
        """Con el canto matado; `mas` la agranda."""
        prisma([(-2, forma(mando, mas)), (sale - canto, forma(mando, mas)), (sale, forma(mando, mas - canto))], material)

    fuera = silueta()
    for lado in (-1, 1):
        for g in GATILLOS:
            contorno = gatillo(g, lado)
            prisma([(g.atras - g.grueso, contorno), (g.atras, contorno)], m["mando"], 0.016)
    for boton in VOLUMEN:
        placa(boton, m["mando"], VOLUMEN_SALE)
    prisma(capas_cuerpo(), m["carcasa"], 0.02)
    # Las empuñaduras: el trozo de frente que queda por fuera de su línea.
    dentro = _meter(fuera, 4.4)
    for lado in (-1, 1):
        borde = [(x, z) for x, z in dentro if lado * x > 104.5 and z < 75.9]
        borde.sort(key=lambda p: math.atan2(p[1] - 60, lado * p[0] - 100))
        linea = [(lado * min(x, 144.6), z + (4.4 if z < 2 else 0)) for x, z in EMPUNADURA]
        curva = [punto for i in range(1, len(linea) - 1) for punto in _curva(*linea[i - 1:i + 2], 6)]
        linea = [linea[0], *curva, linea[-1]]
        mancha = [*linea, *borde]
        prisma([(-1, mancha), (0.35, mancha)], m["empunadura"])
        for a, b in zip(linea, linea[1:]):
            largo = math.dist(a, b)
            if largo < 1e-6:  # dos curvas que se tocan
                continue
            dx, dz = (b[1] - a[1]) / largo * 0.45, (a[0] - b[0]) / largo * 0.45
            trazo = [(a[0] - dx, a[1] - dz), (b[0] - dx, b[1] - dz), (b[0] + dx, b[1] + dz), (a[0] + dx, a[1] + dz)]
            prisma([(-1, trazo), (0.7, trazo)], m["linea"])

    placa(MANDOS["cristal"], m["linea"], 0.4, 0.5)
    placa(MANDOS["cristal"], m["mando"], 0.9)
    placa(MANDOS["pantalla"], m["pantalla"], 1.3)
    for nombre, mando in MANDOS.items():
        if nombre.startswith(("panel", "menu", "opcion")):
            placa(mando, m["linea"], 0.5, 0.4)
            placa(mando, m["panel" if nombre.startswith("panel") else "mando"], 1.0, -0.5)
        elif nombre.startswith(("boton", "cruceta")):
            placa(mando, m["linea"], 0.6, 0.5)
            placa(mando, m["mando"], 3.5, -0.4, 1.0)
            brillo = Mando("redondo", mando.x - 1.6, mando.z + (1.8 if mando.ancho < 10 else 8.4), 2.2, 1.6)
            placa(brillo, m["linea"], 3.8, canto=0.1)
        elif nombre.startswith("stick"):
            for sobra, sale, material in STICK:
                placa(mando, m[material], sale, sobra)
    for ranura in REJILLA:
        placa(ranura, m["ranura"], 0.4, canto=0.1)


def _con_contorno(objeto, m, coleccion, grueso):
    """La línea de una pieza que se mueve: cuelga de ella."""
    copia = torre._contorno(objeto, m["contorno"], coleccion, grueso)
    copia.parent = objeto
    copia.matrix_basis.identity()  # trae el sitio de la pieza, que ya pone el colgarla de ella
    objeto.visible_shadow = False
    return [objeto, copia]


def _ala(planta, lado, material, coleccion, grueso=0.012):
    """Lámina con la silueta `planta`, puntos (a lo ancho, hacia delante)."""
    bm = bmesh.new()
    abajo = [bm.verts.new((x * lado, -grueso / 2, z)) for x, z in planta]
    arriba = [bm.verts.new((x * lado, grueso / 2, z)) for x, z in planta]
    bm.faces.new(abajo)
    bm.faces.new(arriba[::-1])
    for i in range(len(planta)):
        j = (i + 1) % len(planta)
        bm.faces.new((abajo[i], abajo[j], arriba[j], arriba[i]))
    return _objeto("ala", bm, material, coleccion)


BRAZO = 0.23  # del hombro al codo; la envergadura es 1
HOMBRO = 0.035
DENTRO = ((0, 0.075), (0.09, 0.115), (BRAZO, 0.11), (BRAZO, -0.045), (0.12, -0.085), (0, -0.095))
FUERA = ((0, 0.11), (0.09, 0.09), (0.19, 0.035), (0.265, -0.075), (0.17, -0.055), (0.08, -0.068), (0, -0.062))
PUNTA = ((0.12, 0.0735), (0.19, 0.035), (0.265, -0.075), (0.17, -0.055), (0.12, -0.062))  # lo negro, encima del final del ala
CUERPO = ((-0.2, 0.004), (-0.13, 0.026), (-0.04, 0.05), (0.05, 0.052), (0.11, 0.034), (0.145, 0.037), (0.18, 0.028),
          (0.2, 0.008))  # (hacia delante, radio)
COLA = ((0, -0.12), (0.035, -0.16), (0.07, -0.265), (0, -0.245), (-0.07, -0.265), (-0.035, -0.16))


def _cuerpo(material, coleccion, lados=14):
    bm = bmesh.new()
    aros = [[bm.verts.new((r * math.cos(i / lados * math.tau), r * math.sin(i / lados * math.tau), z))
             for i in range(lados)] for z, r in CUERPO]
    for a, b in zip(aros, aros[1:]):
        for i in range(lados):
            bm.faces.new((a[i], a[(i + 1) % lados], b[(i + 1) % lados], b[i]))
    bm.faces.new(aros[0])
    bm.faces.new(aros[-1])
    return _objeto("cuerpo", bm, material, coleccion, 50)


def _gaviota(m, camara, coleccion):
    """Devuelve (raíz, piezas, [(brazo, punta, lado)])."""
    raiz = bpy.data.objects.new("gaviota", None)
    raiz.parent = camara
    raiz.rotation_euler = (Matrix.Rotation(PICADO, 3, "X") @ Matrix.Rotation(RUMBO, 3, "Y")).to_euler()
    coleccion.objects.link(raiz)
    piezas, alas = [], []
    pico = _palo((0, 0, 0.19), (0, -0.008, 0.255), 0.009, m["pico"], coleccion, 8)
    for objeto in (_cuerpo(m["pluma"], coleccion), _ala(COLA, 1, m["pluma"], coleccion), pico):
        objeto.parent = raiz
        piezas += _con_contorno(objeto, m, coleccion, 0.011)
    for lado in (-1, 1):
        brazo = _ala(DENTRO, lado, m["pluma"], coleccion)
        brazo.parent, brazo.location = raiz, (HOMBRO * lado, 0.01, 0)
        punta = _ala(FUERA, lado, m["pluma"], coleccion)
        punta.parent, punta.location = brazo, (BRAZO * lado, 0, 0)
        negro = _ala(PUNTA, lado, m["pico"], coleccion, 0.016)
        negro.parent = punta
        negro.visible_shadow = False
        piezas += [negro]
        for objeto in (brazo, punta):
            piezas += _con_contorno(objeto, m, coleccion, 0.011)
        alas.append((brazo, punta, lado))
    return raiz, piezas, alas


def construir(m, coleccion, camara):
    antes = set(coleccion.objects)
    _muelle(m, coleccion)
    _consola(m, coleccion)
    dx, dy = optica.ENCUADRE.muelle
    if dx or dy:
        for objeto in set(coleccion.objects) - antes:
            objeto.location.x += dx
            objeto.location.y += dy
    _bandada[:] = [_gaviota(m, camara, coleccion) for _ in vuelo.BANDADA]


def mover(tramo, n, fps, en_camara):
    estado = vuelo.gaviotas(tramo, n, fps)
    for i, (raiz, piezas, alas) in enumerate(_bandada):
        for pieza in piezas:
            pieza.hide_render = not estado
        if not estado:
            continue
        g = estado[i]
        raiz.location = en_camara(g.x, g.y, LEJOS)
        # De lado a lado se ve su parte `cos(RUMBO)`: se agranda para que en pantalla mida lo que dice.
        raiz.scale = (g.envergadura * LEJOS / optica.FOCAL / math.cos(RUMBO),) * 3
        for brazo, punta, lado in alas:
            brazo.rotation_euler = (0, 0, math.radians(g.hombro) * lado)
            punta.rotation_euler = (0, 0, math.radians(g.codo) * lado)
