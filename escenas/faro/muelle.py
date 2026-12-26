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

import torre
import vuelo
from optica import FOCAL

# El muelle, en unidades de la Escena: entra por la izquierda y acaba mucho antes de las rocas.
IZQUIERDA, DERECHA = -17.0, -8.3
DELANTE, DETRAS = -7.2, -5.2
TABLERO, GRUESO, TABLA = 0.95, 0.25, 0.44  # altura del piso, grueso y ancho de cada tabla
PILOTES = (-16.1, -14.2, -12.4, -10.55, -8.55)
AMARRES = (PILOTES[1], PILOTES[-1])  # los de delante que asoman por encima del piso, a los lados de la consola
RADIO, HONDO = 0.17, -0.6
AZAR = 37  # la semilla de lo irregular: cada fotograma monta el mismo muelle

# La consola: dónde apoya, cuánto está echada atrás y girada, y su tamaño.
APOYO, ECHADA, GIRADA = (-11.8, -6.7, TABLERO), math.radians(-11), math.radians(13)
ANCHA, ALTA, FONDO = 2.45, 1.18, 0.26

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


def _caja(centro, medidas, material, coleccion, bisel=0.02, pasos=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.LocRotScale(centro, None, medidas))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bisel, segments=pasos, affect="EDGES", profile=0.5)
    return _objeto("caja", bm, material, coleccion)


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
        rota = {2: "mella", 5: "raja", 9: "raja", 12: "mella", 16: "raja"}.get(len(lista), "")
        lista.append(Tabla(borde - ancho / 2, ancho - hueco, TABLERO - azar.uniform(0, 0.05),
                           GRUESO * azar.uniform(0.82, 1.08), DELANTE + azar.uniform(-0.09, 0.09),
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
    return [(x, p.y, radio) for p in pilotes() for x, radio in (eje(p, 0.0),)]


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
        arriba = [(medio, a - 0.11), (medio - 0.07, a - 0.07), (medio - 0.12, a), (-medio, a)]
    elif t.rota == "raja":
        x = azar.uniform(-0.3, 0.3) * medio
        arriba = [(medio, a), (x + 0.035, a), (x - 0.012, a - 0.17), (x - 0.02, a), (-medio, a)]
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
    piezas, herraje = [], []
    for t in tablas():
        piezas.append(_tabla(t, m, coleccion, azar))
        for lado in (-0.22, 0.22) if t.ancho > TABLA else (0.0,):
            herraje.append(_cabeza(t.x + (lado + azar.uniform(-0.08, 0.08)) * t.ancho, t.delante,
                                   t.alto - t.grueso * azar.uniform(0.28, 0.4), 0.028, m, coleccion, 8))
    for y in (DELANTE + 0.14, DETRAS - 0.14):
        z = TABLERO - GRUESO - 0.11
        corte = PILOTES[2] + azar.uniform(-0.1, 0.1)  # el larguero va en dos maderos
        for desde, hasta in ((IZQUIERDA + 0.1, corte - 0.01), (corte + 0.01, DERECHA - 0.1)):
            piezas.append(_viga((desde, y, z), (hasta, y, z), 0.19, 0.16, m, coleccion, azar))
    hincados = pilotes()
    for p in hincados:
        piezas.append(_pilote(p, m, coleccion, azar))
        if p.amarre:
            piezas.append(_maroma(p, m, coleccion))
    frente = [p for p in hincados if p.y < (DELANTE + DETRAS) / 2]
    abajo, arriba = -0.04, TABLERO - GRUESO - 0.17
    for a, b in zip(frente, frente[1:]):
        for y, z0, z1 in ((a.y - 0.19, abajo, arriba), (a.y - 0.1, arriba, abajo)):
            y += azar.uniform(-0.01, 0.01)
            piezas.append(_viga((a.x, y, z0), (b.x, y, z1), 0.105, 0.08, m, coleccion, azar))
        herraje.append(_cabeza((a.x + b.x) / 2, a.y - 0.23, (abajo + arriba) / 2, 0.04, m, coleccion))
    for p in frente:
        herraje.append(_cabeza(eje(p, arriba)[0], p.y - 0.23, arriba, 0.045, m, coleccion))
    for pieza in piezas:
        torre._contorno(pieza, m["contorno"], coleccion, 0.015)
    for pieza in herraje:
        torre._contorno(pieza, m["contorno"], coleccion, 0.008)


def _consola(m, coleccion):
    """Aparato sin marca: cruceta a la izquierda, pantalla en medio y tres botones a la derecha."""
    cara = -FONDO / 2

    def placa(x, z, ancho, alto, material, sale, bisel=0.012, pasos=2):
        return _caja((x, cara - sale / 2, z), (ancho, sale + 0.02, alto), material, coleccion, bisel, pasos)

    medio = ALTA / 2
    piezas = [_caja((0, 0, medio), (ANCHA, FONDO, ALTA), m["carcasa"], coleccion, 0.12, 5),
              placa(0, medio, 1.42, 0.94, m["hueco"], 0.02, 0.009),
              placa(0, medio, 1.26, 0.79, m["pantalla"], 0.035, 0.008)]
    cruz = -0.97
    brazos = [placa(cruz, medio + 0.04, 0.37, 0.13, m["hueco"], 0.07),
              placa(cruz, medio + 0.04, 0.13, 0.37, m["hueco"], 0.07)]
    for x, z in ((0.83, -0.03), (1.07, -0.09), (0.98, 0.2)):
        piezas.append(_palo((x, cara + 0.01, medio + z), (x, cara - 0.07, medio + z), 0.095, m["hueco"], coleccion))
    for x in (-1.02, -0.9, 0.9, 1.02):  # rejilla
        brazos.append(placa(x, 0.2, 0.04, 0.13, m["hueco"], 0.012))
    for pieza in piezas + brazos:
        pieza.location, pieza.rotation_euler = APOYO, (ECHADA, 0, GIRADA)
    for pieza in (piezas[0], *piezas[3:]):  # el hueco y la pantalla, sin línea: la suya asoma por el marco
        torre._contorno(pieza, m["contorno"], coleccion, 0.018)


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
    _muelle(m, coleccion)
    _consola(m, coleccion)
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
        raiz.scale = (g.envergadura * LEJOS / FOCAL / math.cos(RUMBO),) * 3
        for brazo, punta, lado in alas:
            brazo.rotation_euler = (0, 0, math.radians(g.hombro) * lado)
            punta.rotation_euler = (0, 0, math.radians(g.codo) * lado)
