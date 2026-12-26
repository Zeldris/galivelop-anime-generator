"""El muelle de madera, la consola portátil y las gaviotas, que solo salen en `cierre`.

El muelle y la consola están quietos en el mundo. Las gaviotas van pegadas a la cámara: `vuelo.py` dice en qué píxel
están y cómo tienen las alas.
"""
import math

import bmesh
import bpy
from mathutils import Euler, Matrix

import tinta
import torre
import vuelo
from optica import FOCAL

# El muelle, en unidades de la Escena: entra por la izquierda y acaba mucho antes de las rocas.
IZQUIERDA, DERECHA = -17.0, -8.3
DELANTE, DETRAS = -7.2, -5.2
TABLERO, GRUESO, TABLA = 0.95, 0.25, 0.44  # altura del piso, grueso y ancho de cada tabla
PILOTES = (-16.1, -14.2, -12.4, -10.55, -8.55)
AMARRES = (-14.2, -8.55)  # los de delante que asoman por encima del piso, a los lados de la consola
RADIO, HONDO = 0.17, -0.6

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


def _anillo(x, y, material, coleccion, lados=40):
    """La línea del agua alrededor de un pilote."""
    vueltas = [i / lados * math.tau for i in range(lados)]
    vertices = [(x + r * math.cos(a), y + r * math.sin(a), 0.07) for r in (RADIO * 1.25, RADIO * 1.55) for a in vueltas]
    caras = [(i, lados + i, lados + (i + 1) % lados, (i + 1) % lados) for i in range(lados)]
    tinta.malla("anillo", vertices, caras, material, coleccion)


def _muelle(m, coleccion):
    piezas = []
    fondo = DETRAS - DELANTE
    n = 0
    while (x := DERECHA - TABLA * (n + 0.5)) > IZQUIERDA:
        sale = 0.05 * math.sin(n * 2.3)  # ninguna tabla asoma lo mismo
        piezas.append(_caja((x, DELANTE + fondo / 2 + sale, TABLERO - GRUESO / 2), (TABLA - 0.07, fondo, GRUESO),
                            m["tabla"], coleccion))
        n += 1
    medio, largo = (IZQUIERDA + DERECHA) / 2, DERECHA - IZQUIERDA - 0.2
    for y in (DELANTE + 0.14, DETRAS - 0.14):
        piezas.append(_caja((medio, y, TABLERO - GRUESO - 0.11), (largo, 0.16, 0.2), m["tabla"], coleccion))
    delante, detras = DELANTE + 0.02, DETRAS - 0.05
    for x in PILOTES:
        for y in (delante, detras):
            alto = TABLERO + 0.55 if y == delante and x in AMARRES else TABLERO - GRUESO
            piezas.append(_palo((x, y, HONDO), (x, y, alto), RADIO, m["pilote"], coleccion))
            if alto > TABLERO:
                piezas.append(_palo((x, y, alto - 0.14), (x, y, alto + 0.04), RADIO * 1.2, m["pilote"], coleccion))
            _anillo(x, y, m["contorno"], coleccion)
    for a, b in zip(PILOTES, PILOTES[1:]):
        piezas.append(_palo((a, delante, 0.16), (b, delante, TABLERO - 0.36), 0.055, m["pilote"], coleccion, 10))
    for pieza in piezas:
        torre._contorno(pieza, m["contorno"], coleccion, 0.016)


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
    for pieza in piezas:
        torre._contorno(pieza, m["contorno"], coleccion, 0.018)


def _con_contorno(objeto, m, coleccion, grueso):
    """La línea de una pieza que se mueve: cuelga de ella."""
    antes = set(coleccion.objects)
    torre._contorno(objeto, m["contorno"], coleccion, grueso)
    (copia,) = set(coleccion.objects) - antes
    copia.parent = objeto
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
PUNTA = ((0.19, 0.035), (0.265, -0.075), (0.17, -0.055))  # lo negro, encima del final del ala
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
