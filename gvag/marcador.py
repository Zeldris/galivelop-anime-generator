"""El Marcador: qué costó cada Plano y qué nota tuvo (docs/tasks/GVAG-12.md). Mirarlo no pide configuración, Blender ni `gvrun`."""
import datetime
import os
import re
from pathlib import Path

from . import contrato
from . import plano as p
from .config import Fallo
from .serie import Serie

RUTA = Path(__file__).resolve().parent.parent / "docs" / "records" / "marcador.md"
COLUMNAS = ("Plano", "Tipo", "Nivel", "s/fotograma", "Trabajo", "Vueltas", "Nota", "Fecha")
NIVELES = ("estable", "alto")
SIN_DATO = "—"
TIPO_MAXIMO = 30
CABECERA = """# Marcador

Una fila por Plano y Nivel aprobado. Se apunta y se comprueba con `bin/gvag marcador` (docs/tasks/GVAG-12.md).
Trabajo, en horas; Vueltas, Visionados hasta el sí; Nota, de 1 a 10 y solo de la persona. `—` es que no se sabe.

"""


def _linea(celdas):
    return "| " + " | ".join(celdas) + " |"


def _celdas(linea):
    linea = linea.strip()
    if len(linea) < 2 or not (linea.startswith("|") and linea.endswith("|")):
        return None
    return [c.strip() for c in linea[1:-1].split("|")]


def _es_fecha(texto):
    if not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", texto):
        return False
    try:
        datetime.date.fromisoformat(texto)
    except ValueError:
        return False
    return True


def _fallos_de_fila(fila):
    """Lo que está mal en una fila, {columna: texto}."""
    partes = fila["Plano"].split("/")
    tipo = fila["Tipo"]
    reglas = (
        ("Plano", len(partes) == 2 and all(p.NOMBRE.fullmatch(x) for x in partes), "es <escena>/<plano>"),
        ("Tipo", tipo not in ("", SIN_DATO) and len(tipo) <= TIPO_MAXIMO and "|" not in tipo and tipo.isprintable(),
         f"es un texto de 1 a {TIPO_MAXIMO} caracteres, sin «|»"),
        ("Nivel", fila["Nivel"] in NIVELES, "es " + " o ".join(NIVELES)),
        ("s/fotograma", re.fullmatch(r"[0-9]+\.[0-9]{2}", fila["s/fotograma"]), "son segundos con dos decimales"),
        ("Trabajo", re.fullmatch(rf"[0-9]+(\.[0-9]+)?|{SIN_DATO}", fila["Trabajo"]), f"son horas (2 o 1.5) o {SIN_DATO}"),
        ("Vueltas", re.fullmatch(f"[1-9][0-9]*|{SIN_DATO}", fila["Vueltas"]), f"es un entero de 1 o más, o {SIN_DATO}"),
        ("Nota", re.fullmatch(f"10|[1-9]|{SIN_DATO}", fila["Nota"]), f"es de 1 a 10, o {SIN_DATO}"),
        ("Fecha", _es_fecha(fila["Fecha"]), "es AAAA-MM-DD"),
    )
    return [f"{columna} «{fila[columna]}»: {regla}" for columna, vale, regla in reglas if not vale]


def mirar(texto):
    """(lo que va antes de la tabla, las filas, todos los fallos). La tabla es lo último del archivo."""
    lineas = texto.split("\n")
    inicio = next((i for i, linea in enumerate(lineas) if linea.lstrip().startswith("|")), None)
    if inicio is None:
        return texto, [], ["no hay tabla"]
    fallos, filas, vistas, cortada = [], [], set(), False
    if _celdas(lineas[inicio]) != list(COLUMNAS):
        fallos.append(f"línea {inicio + 1}: la cabecera tiene que ser «{_linea(COLUMNAS)}»")
    separador = _celdas(lineas[inicio + 1]) if inicio + 1 < len(lineas) else None
    if not (separador and len(separador) == len(COLUMNAS) and all(re.fullmatch(":?-+:?", c) for c in separador)):
        fallos.append(f"línea {inicio + 2}: falta la línea de guiones bajo la cabecera")
    for numero, linea in enumerate(lineas[inicio + 2:], inicio + 3):
        if not linea.strip():
            cortada = True
            continue
        donde = f"línea {numero}"
        celdas = _celdas(linea)
        if cortada:
            fallos.append(f"{donde}: va tras una línea en blanco, fuera de la tabla")
        if celdas is None or len(celdas) != len(COLUMNAS):
            fallos.append(f"{donde}: una fila son {len(COLUMNAS)} celdas entre «|»")
            continue
        fila = dict(zip(COLUMNAS, celdas))
        fallos += [f"{donde}: {f}" for f in _fallos_de_fila(fila)]
        clave = (fila["Plano"], fila["Nivel"])
        if clave in vistas:
            fallos.append(f"{donde}: {clave[0]} en {clave[1]} está repetido")
        vistas.add(clave)
        filas.append(fila)
    return "".join(linea + "\n" for linea in lineas[:inicio]), filas, fallos


def _leer():
    try:
        return RUTA.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise contrato.Fallos([f"no se puede leer {RUTA}: {e}"])


def marcador():
    """Imprime la tabla y falla con todo lo que está mal."""
    texto = _leer()
    print(texto, end="")
    fallos = mirar(texto)[2]
    if fallos:
        raise contrato.Fallos([f"{RUTA.name}: {f}" for f in fallos])


def apuntar(cfg, plano, nivel, tipo, trabajo=None, vueltas=None, nota=None):
    """Añade o actualiza la fila de ese Plano y Nivel; lo que no se pasa se conserva."""
    if nivel not in NIVELES:
        raise Fallo(f"el Marcador es de {' o '.join(NIVELES)}, no de {nivel}")
    antes, filas = CABECERA, []
    if RUTA.exists():
        antes, filas, fallos = mirar(_leer())
        if fallos:
            raise contrato.Fallos([f"{RUTA.name}: {f}" for f in fallos])
    serie = Serie(cfg, plano, nivel)
    estado = p.si_fotograma(plano, nivel, serie.huella)
    if estado != "válido":
        raise Fallo(f"{plano.id} no tiene un sí válido al fotograma en {nivel} ({estado}): no se apunta")
    segundos = serie.segundos()
    if segundos is None:
        raise Fallo(f"no hay fotogramas medidos en {serie.ruta}: no se apunta")
    fila = next((f for f in filas if (f["Plano"], f["Nivel"]) == (plano.id, nivel)), None)
    if fila is None:
        fila = dict.fromkeys(COLUMNAS, SIN_DATO)
        filas.append(fila)
    dados = {"Tipo": tipo, "Trabajo": trabajo, "Vueltas": vueltas, "Nota": nota}
    fila.update({columna: valor.strip() for columna, valor in dados.items() if valor is not None})
    fila.update({"Plano": plano.id, "Nivel": nivel, "s/fotograma": f"{segundos:.2f}",
                 "Fecha": datetime.date.today().isoformat()})
    fallos = _fallos_de_fila(fila)
    if fallos:
        raise contrato.Fallos(fallos)
    tabla = [_linea(COLUMNAS), _linea(["---"] * len(COLUMNAS))] + [_linea([f[c] for c in COLUMNAS]) for f in filas]
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    parcial = RUTA.with_name(RUTA.name + ".parcial")
    parcial.write_text(antes + "\n".join(tabla) + "\n", encoding="utf-8")
    os.replace(parcial, RUTA)
    print(f"apuntado en {RUTA}:\n{_linea([fila[c] for c in COLUMNAS])}")
