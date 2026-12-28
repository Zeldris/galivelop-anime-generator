"""Planos (planos.json), huella de una Serie y síes de la persona (aprobado.json)."""
import datetime
import hashlib
import json
import os
import re
from pathlib import Path

from .config import Fallo

PAQUETE = Path(__file__).resolve().parent
ESCENAS = PAQUETE.parent / "escenas"
NOMBRE = re.compile(r"[a-z0-9][a-z0-9_-]*")
FUERA_DE_LA_ESCENA = ("planos.json", "aprobado.json", "zonas.json", "medidas.json")
# Ocultos, copias de Blender y del editor, y escrituras a medias.
RESTOS = re.compile(r"\..*|.*\.blend([1-9]|[12][0-9]|3[0-2])|.*~|.*\.parcial", re.DOTALL)


def leer_json(ruta):
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Fallo(f"no se puede leer {ruta}: {e}")


def niveles():
    return leer_json(PAQUETE / "niveles.json")


def motor():
    return leer_json(PAQUETE / "motor.json")


def _entero(v, minimo, maximo):
    return type(v) is int and minimo <= v <= maximo


def validar(donde, e):
    if not isinstance(e, dict):
        raise Fallo(f"{donde}: tiene que ser un objeto")
    sobran = set(e) - {"frames", "fps", "size", "background", "semilla", "tiempos", "bucle"}
    if sobran:
        raise Fallo(f"{donde}: claves desconocidas: {', '.join(sorted(sobran))}")
    if not _entero(e.get("frames"), 1, 100000):
        raise Fallo(f"{donde}: «frames» tiene que ser un entero entre 1 y 100000")
    if not _entero(e.get("fps"), 1, 240):
        raise Fallo(f"{donde}: «fps» tiene que ser un entero entre 1 y 240")
    size = e.get("size")
    if not (isinstance(size, list) and len(size) == 2 and all(_entero(v, 4, 16384) for v in size)):
        raise Fallo(f"{donde}: «size» tiene que ser [ancho, alto], enteros entre 4 y 16384")
    if e.get("background") not in ("opaque", "transparent"):
        raise Fallo(f"{donde}: «background» tiene que ser «opaque» o «transparent»")
    if not _entero(e.get("semilla"), 0, 2**32 - 1):
        raise Fallo(f"{donde}: «semilla» tiene que ser un entero entre 0 y 2^32-1")
    if not isinstance(e.get("tiempos", {}), dict):
        raise Fallo(f"{donde}: «tiempos» tiene que ser un objeto")
    if type(e.get("bucle", False)) is not bool:
        raise Fallo(f"{donde}: «bucle» tiene que ser true o false")


class Plano:
    def __init__(self, escena, nombre, entrada):
        self.escena, self.nombre, self.entrada = escena, nombre, entrada
        self.carpeta = ESCENAS / escena
        self.id = f"{escena}/{nombre}"
        self.frames = entrada["frames"]


def planos_de(escena):
    ruta = ESCENAS / escena / "planos.json"
    if not ruta.is_file():
        raise Fallo(f"no existe la escena «{escena}» (falta {ruta})")
    datos = leer_json(ruta)
    if not isinstance(datos, dict):
        raise Fallo(f"{ruta}: tiene que ser un objeto")
    for nombre in datos:
        if not NOMBRE.fullmatch(nombre):
            raise Fallo(f"{ruta}: nombre de plano no válido «{nombre}»")
    return datos


def cargar(nombre):
    partes = nombre.split("/")
    if len(partes) != 2 or not all(NOMBRE.fullmatch(p) for p in partes):
        raise Fallo(f"nombre no válido «{nombre}»: es <escena>/<plano>, con minúsculas, números, - y _")
    escena, plano = partes
    datos = planos_de(escena)
    if plano not in datos:
        raise Fallo(f"la escena «{escena}» no tiene el plano «{plano}»; tiene: {', '.join(sorted(datos))}")
    validar(f"{ESCENAS / escena / 'planos.json'}, «{plano}»", datos[plano])
    if not (ESCENAS / escena / "escena.py").is_file():
        raise Fallo(f"falta {ESCENAS / escena / 'escena.py'}")
    return Plano(escena, plano, datos[plano])


def todos():
    nombres = []
    for d in sorted(ESCENAS.glob("*/planos.json")):
        nombres += [f"{d.parent.name}/{p}" for p in sorted(planos_de(d.parent.name))]
    return nombres


def archivos_de_escena(carpeta):
    """Rutas relativas de lo que forma la Escena, en orden fijo."""
    salida = []
    for raiz, dirs, files in os.walk(carpeta, followlinks=True):
        dirs[:] = [d for d in dirs if d != "__pycache__" and not d.startswith(".")]
        for f in files:
            rel = os.path.relpath(os.path.join(raiz, f), carpeta)
            if rel not in FUERA_DE_LA_ESCENA and not RESTOS.fullmatch(f):
                salida.append(rel)
    return sorted(salida)


def huella(carpeta, guion, entrada, valores, datos_motor):
    h = hashlib.sha256()

    def meter(b):
        h.update(len(b).to_bytes(8, "big") + b)

    for rel in archivos_de_escena(carpeta):
        meter(rel.encode())
        meter((Path(carpeta) / rel).read_bytes())
    for dato in (entrada, valores, datos_motor):
        meter(json.dumps(dato, sort_keys=True).encode())
    meter(Path(guion).read_bytes())
    return h.hexdigest()[:12]


def huella_actual(plano, nivel):
    return huella(plano.carpeta, PAQUETE / "dentro.py", plano.entrada, niveles()[nivel], motor())


# Síes

def leer_sies(plano):
    ruta = plano.carpeta / "aprobado.json"
    return leer_json(ruta) if ruta.exists() else {}


def apuntar_si(plano, que, huella_, n=None, nivel=None):
    sies = leer_sies(plano)
    propio = sies.setdefault(plano.nombre, {})
    fecha = datetime.date.today().isoformat()
    if que == "previo":
        propio["previo"] = {"fecha": fecha, "huella": huella_, "entrada": plano.entrada}
    else:
        propio.setdefault("fotograma", {})[nivel] = {"n": n, "fecha": fecha, "huella": huella_}
    ruta = plano.carpeta / "aprobado.json"
    parcial = ruta.with_name("aprobado.json.parcial")
    parcial.write_text(json.dumps(sies, sort_keys=True, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(parcial, ruta)
    return ruta


def si_previo(plano):
    """«válido», «caducado» o «falta»."""
    si = leer_sies(plano).get(plano.nombre, {}).get("previo")
    if not si:
        return "falta"
    return "válido" if si.get("entrada") == plano.entrada else "caducado"


def si_fotograma(plano, nivel, huella_):
    si = leer_sies(plano).get(plano.nombre, {}).get("fotograma", {}).get(nivel)
    if not si:
        return "falta"
    return "válido" if si.get("huella") == huella_ else "caducado"
