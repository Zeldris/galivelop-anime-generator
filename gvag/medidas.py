"""Las Medidas de una Serie: lo que descarta un Plano antes de enseñarlo. Los límites, en docs/ddd.md §8."""
import math
import re
import struct

from . import plano as p
from . import tandas
from . import zona
from .config import Fallo, comprobar_montaje

# Con qué se comparan los dos Renders aprobados del faro está en docs/ddd.md §8.
LIMITES = {
    "saltos": 30.0,  # niveles de luz media (0-255) entre dos fotogramas seguidos
    "pico": 10.0,  # niveles que un solo fotograma se aparta de sus dos vecinos
    "parpadeo": 0.5,  # niveles que sube y baja tres veces seguidas
    "ruido": 3.0,  # sigma de Immerkaer (0-255)
    "restos": 0.01,  # fracción de píxeles con alfa entre 1 y 7
    "bucle": 1.2,  # veces el mayor cambio de píxeles entre dos fotogramas seguidos
}
CLAVES = {"bucle", "limites", "excluidos"}
EXCLUIBLES = ("repetidos", "vacios", "saltos", "pico")  # las medidas que admiten tramos excluidos
HILOS = "2"
NEGRO = 2  # hasta aquí llega el píxel más claro de un fotograma negro liso


def _validar(donde, d, entrada):
    if not isinstance(d, dict):
        raise Fallo(f"{donde}: tiene que ser un objeto")
    sobran = set(d) - CLAVES
    if sobran:
        raise Fallo(f"{donde}: claves desconocidas: {', '.join(sorted(sobran))}")
    if type(d.get("bucle", False)) is not bool:
        raise Fallo(f"{donde}: «bucle» tiene que ser true o false")
    limites = d.get("limites", {})
    if not isinstance(limites, dict):
        raise Fallo(f"{donde}: «limites» tiene que ser un objeto")
    sobran = set(limites) - set(LIMITES)
    if sobran:
        raise Fallo(f"{donde}: límites desconocidos: {', '.join(sorted(sobran))}")
    for nombre, v in limites.items():
        if not (type(v) in (int, float) and math.isfinite(v) and v >= 0):
            raise Fallo(f"{donde}: el límite «{nombre}» tiene que ser un número de 0 en adelante")
    excluidos = d.get("excluidos", {})
    if not isinstance(excluidos, dict):
        raise Fallo(f"{donde}: «excluidos» tiene que ser un objeto, con los tramos de cada medida")
    sobran = set(excluidos) - set(EXCLUIBLES)
    if sobran:
        raise Fallo(f"{donde}: «excluidos» no admite {', '.join(sorted(sobran))}; solo {', '.join(EXCLUIBLES)}")
    ultimo = entrada["frames"] - 1
    for medida, tramos in excluidos.items():
        if not (isinstance(tramos, list) and all(
                isinstance(t, list) and len(t) == 2 and all(type(n) is int for n in t) and 0 <= t[0] <= t[1] <= ultimo
                for t in tramos)):
            raise Fallo(f"{donde}: «excluidos», «{medida}»: tiene que ser una lista de [primero, último], enteros "
                        f"entre 0 y {ultimo}, en ese orden")


def apuntado(plano):
    """(límites, tramos excluidos, si es un bucle) del Plano: los de `medidas.json` sobre los de aquí; valida el archivo entero."""
    ruta = plano.carpeta / "medidas.json"
    if not ruta.exists():
        return dict(LIMITES), {m: set() for m in EXCLUIBLES}, False
    datos = p.leer_json(ruta)
    if not isinstance(datos, dict):
        raise Fallo(f"{ruta}: tiene que ser un objeto")
    planos = p.planos_de(plano.escena)
    for nombre, d in datos.items():
        if nombre not in planos:
            raise Fallo(f"{ruta}: la escena no tiene el plano «{nombre}»")
        p.validar(f"{plano.carpeta / 'planos.json'}, «{nombre}»", planos[nombre])
        _validar(f"{ruta}, «{nombre}»", d, planos[nombre])
    propio = datos.get(plano.nombre, {})
    fuera = {m: {n for a, b in propio.get("excluidos", {}).get(m, []) for n in range(a, b + 1)} for m in EXCLUIBLES}
    return {**LIMITES, **propio.get("limites", {})}, fuera, propio.get("bucle", False)


def _tamano_png(ruta):
    with open(ruta, "rb") as f:
        cabecera = f.read(24)
    if len(cabecera) < 24 or cabecera[12:16] != b"IHDR":
        raise Fallo(f"{ruta}: no es un PNG con cabecera")
    return list(struct.unpack(">II", cabecera[16:24]))


def _ruta_en_grafo(ruta):
    """Escapada dos veces: como valor de una opción y dentro del grafo."""
    valor = re.sub(r"([\\':])", r"\\\1", str(ruta))
    return re.sub(r"([\\'\[\],;])", r"\\\1", valor)


def _media(salida, maximo=None):
    """El filtro que apunta en `salida` la media de cada fotograma y, con `maximo`, ahí su píxel más claro."""
    cifras = [("YAVG", salida)] + ([("YMAX", maximo)] if maximo else [])
    return ",".join(["signalstats"] + [f"metadata=mode=print:key=lavfi.signalstats.{clave}:file={_ruta_en_grafo(a)}"
                                       for clave, a in cifras])


def _orden(serie, bucle, salidas):
    """Los argumentos de ffmpeg: una sola pasada por los fotogramas, y cada medida a su archivo."""
    transparente = serie.plano.entrada["background"] == "transparent"
    frames = serie.plano.frames
    ancho, alto = serie.tamano()
    hilos = ["-threads", HILOS, *tandas.ESTRICTO]
    entradas = ["-filter_threads", HILOS, "-filter_complex_threads", HILOS, *hilos, "-framerate", "1",
                "-start_number", "0", "-i", str(serie.ruta / "%04d.png")]
    # Lo que se ve: lo transparente, con gris detrás.
    detras = f"color=c={tandas.color_detras()}:s={ancho}x{alto}:r=1"
    vista = lambda de, a: (f"{detras}[f{a}];[f{a}]{de}overlay=shortest=1:format=rgb,format=gray[{a}]"
                           if transparente else f"{de}format=gray[{a}]")
    ramas = ["v", "crudo"] + (["alfa"] if transparente else [])
    cadenas = [f"[0:v]split={len(ramas)}" + "".join(f"[{r}]" for r in ramas)]
    cadenas.append(vista("[v]", "gris"))
    partes = ["luz", "mas", "menos"] + (["cambio"] if "cambio" in salidas else [])
    cadenas.append(f"[gris]split={len(partes)}" + "".join(f"[g_{x}]" for x in partes))
    cadenas.append(f"[g_luz]{_media(salidas['luz'], salidas['claro'])},nullsink")
    # Immerkaer: el valor absoluto es lo positivo de la convolución más lo positivo de la contraria.
    for nombre, matriz in (("mas", "1 -2 1 -2 4 -2 1 -2 1"), ("menos", "-1 2 -1 2 -4 2 -1 2 -1")):
        cadenas.append(f"[g_{nombre}]convolution=0m='{matriz}':0rdiv=1:0bias=0,{_media(salidas[nombre])},nullsink")
    if "cambio" in salidas:
        cadenas.append(f"[g_cambio]tblend=all_mode=difference,{_media(salidas['cambio'])},nullsink")
    if transparente:
        cadenas.append("[alfa]format=rgba,alphaextract,split[a_restos][a_tope]")
        cadenas.append(f"[a_restos]lut=y='if(gt(val,0)*lt(val,8),255,0)',{_media(salidas['alfa'])},nullsink")
        cadenas.append(f"[a_tope]{_media(salidas['media'], salidas['opaco'])},nullsink")
    mapas = ["-map", "[crudo]", "-fps_mode", "passthrough", "-frames:v", str(frames), "-f", "framemd5",
             str(salidas["md5"])]
    if bucle:
        for n in (frames - 1, 0):
            entradas += [*hilos, "-i", str(serie.fotograma(n))]
        cadenas.append(vista("[1:v]", "ultimo"))
        cadenas.append(vista("[2:v]", "primero"))
        cadenas.append(f"[ultimo][primero]blend=all_mode=difference,{_media(salidas['vuelta'])},nullsink")
    return [*entradas, "-filter_complex", ";".join(cadenas), *mapas]


def _cifras(ruta, cuantas):
    valores = [float(v) for v in re.findall(r"lavfi\.signalstats\.Y(?:AVG|MAX)=([0-9.eE+-]+)", ruta.read_text())]
    if len(valores) != cuantas:
        raise Fallo(f"ffmpeg dio {len(valores)} cifras en {ruta.name} y se esperaban {cuantas}")
    return valores


def _md5(ruta, cuantos):
    valores = [ln.rsplit(",", 1)[1].strip() for ln in ruta.read_text().splitlines() if ln and ln[0] != "#"]
    if len(valores) != cuantos:
        raise Fallo(f"ffmpeg dio {len(valores)} sumas de fotograma y se esperaban {cuantos}")
    return valores


def parpadeo(deltas):
    """[(fotograma, amplitud)]: lo que la luz sube y baja en tres saltos seguidos de signo alterno."""
    salida = []
    for i in range(1, len(deltas) - 1):
        a, b, c = deltas[i - 1:i + 2]
        salida.append((i + 1, min(abs(a), abs(b), abs(c)) if a * b < 0 and b * c < 0 else 0.0))
    return salida


def picos(luz, bucle):
    """[(fotograma, amplitud)]: lo que un fotograma suelto se aparta, hacia el mismo lado, de sus dos vecinos."""
    cuantos = len(luz)
    salida = []
    for n in range(cuantos) if bucle else range(1, cuantos - 1):
        a, b = luz[n] - luz[n - 1], luz[(n + 1) % cuantos] - luz[n]
        salida.append((n, min(abs(a), abs(b)) if a * b < 0 else 0.0))
    return salida


class _Informe:
    def __init__(self):
        self.mal = []

    def linea(self, nombre, texto, bien):
        print(f"{nombre}: {texto}: {'bien' if bien else 'MAL'}")
        if not bien:
            self.mal.append(nombre)

    def peor(self, nombre, pares, limite, decimales=2):
        """De [(fotograma, cifra)], la peor contra el límite."""
        if not pares:
            self.linea(nombre, f"sin fotogramas que comparar (límite {limite:g})", True)
            return
        n, cifra = max(pares, key=lambda x: x[1])
        self.linea(nombre, f"máximo {cifra:.{decimales}f} (límite {limite:g}), peor el {n}", cifra <= limite)

    def cerrar(self):
        if self.mal:
            raise Fallo(f"no pasa las Medidas: {', '.join(self.mal)}")


def medir(serie):
    """Imprime una línea por medida; falla si alguna se pasa o si falta algún fotograma."""
    limites, excluidos, en_bucle = apuntado(serie.plano)
    frames = serie.plano.frames
    faltan = sorted(set(range(frames)) - serie.hechos())
    if faltan:
        raise Fallo(f"faltan en {serie.nivel} los fotogramas {zona.rangos(faltan)} de {serie.plano.id}: "
                    f"{zona._como_sacarlos(serie, faltan)}")
    informe = _Informe()
    tamano = serie.tamano()
    otros = {}
    for n in range(frames):
        t = _tamano_png(serie.fotograma(n))
        if t != tamano:
            otros[n] = t
    if otros:
        n = min(otros)
        informe.linea("fotogramas", f"{len(otros)} de otro tamaño, {zona.rangos(sorted(otros))} (el {n} es "
                      f"{otros[n][0]}x{otros[n][1]} y se esperaba {tamano[0]}x{tamano[1]})", False)
        informe.cerrar()

    transparente = serie.plano.entrada["background"] == "transparent"
    bucle = en_bucle and frames > 1
    nombres = ["md5", "luz", "claro", "mas", "menos"] + (["alfa", "media", "opaco"] if transparente else []) + (["cambio", "vuelta"] if bucle else [])
    salidas = {x: serie.ruta / f"medidas-{x}.parcial.txt" for x in nombres}
    comprobar_montaje(serie.cfg)
    serie.hay_sitio(1000 * frames * len(salidas))
    with serie.en_uso() as cerrojo:
        try:
            for ruta in salidas.values():
                ruta.unlink(missing_ok=True)
            tandas.con_ffmpeg(serie, cerrojo, _orden(serie, bucle, salidas), serie.ruta / "medidas.log",
                              list(salidas.values()))
            md5 = _md5(salidas["md5"], frames)
            luz = _cifras(salidas["luz"], frames)
            claro = _cifras(salidas["claro"], frames)
            opaco = _cifras(salidas["opaco"], frames) if transparente else [255] * frames
            ruido = [math.sqrt(math.pi / 2) / 6 * (a + b)
                     for a, b in zip(_cifras(salidas["mas"], frames), _cifras(salidas["menos"], frames))]
            alfa = [v / 255 for v in _cifras(salidas["alfa"], frames)] if transparente else []
            if bucle:
                # `tblend` da un fotograma menos: el primero es el cambio del 0 al 1.
                cambio = _cifras(salidas["cambio"], frames - 1)
                vuelta, = _cifras(salidas["vuelta"], 1)
        finally:
            for ruta in salidas.values():
                ruta.unlink(missing_ok=True)

    repetidos = [n for n in range(1, frames) if md5[n] == md5[n - 1]]
    if bucle and md5[0] == md5[-1]:
        repetidos.insert(0, 0)  # tras el último va el 0
    excusados = [n for n in repetidos if n in excluidos["repetidos"]]
    repetidos = [n for n in repetidos if n not in excluidos["repetidos"]]
    texto = f"{frames} a {tamano[0]}x{tamano[1]}, {len(repetidos)} repetidos (límite 0)"
    if repetidos:
        texto += f", iguales al anterior: {zona.rangos(repetidos)}"
    if excusados:
        texto += f"; excluidos, {zona.rangos(excusados)}"
    informe.linea("fotogramas", texto, not repetidos)

    vacios = [n for n in range(frames) if claro[n] <= NEGRO or opaco[n] == 0]
    excusados = [n for n in vacios if n in excluidos["vacios"]]
    vacios = [n for n in vacios if n not in excluidos["vacios"]]
    texto = f"{len(vacios)} (límite 0)"
    if vacios:
        texto += f", negros o sin nada: {zona.rangos(vacios)}"
    if excusados:
        texto += f"; excluidos, {zona.rangos(excusados)}"
    informe.linea("vacios", texto, not vacios)

    fuera = excluidos["saltos"]
    deltas = [b - a for a, b in zip(luz, luz[1:])]
    informe.peor("saltos", [(n, abs(d)) for n, d in enumerate(deltas, 1) if n not in fuera], limites["saltos"])
    informe.peor("pico", [(n, v) for n, v in picos(luz, bucle) if n not in excluidos["pico"]], limites["pico"])
    informe.peor("parpadeo", parpadeo(deltas), limites["parpadeo"])
    informe.peor("ruido", list(enumerate(ruido)), limites["ruido"])
    if transparente:
        informe.peor("restos", list(enumerate(alfa)), limites["restos"], decimales=4)
    if bucle:
        normales = [c for n, c in enumerate(cambio, 1) if n not in fuera]
        if not normales:
            raise Fallo("bucle: los tramos excluidos no dejan ningún salto normal con el que comparar")
        tope = max(normales) * limites["bucle"]
        informe.linea("bucle", f"del {frames - 1} al 0 cambian {vuelta:.2f} (límite {tope:.2f}: {limites['bucle']:g} "
                      f"veces el mayor entre seguidos)", vuelta <= tope)
    informe.cerrar()
