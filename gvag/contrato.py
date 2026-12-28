"""Comprueba un Encargo y una Entrega (docs/contrato.md), y lee las fichas de la Biblioteca. No usa la configuración, Blender ni la tarjeta SD."""
import datetime
import hashlib
import json
import math
import os
import re
import stat
import struct
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import esquema
from .config import Fallo
from .dentro import png_completo
from .zona import rangos

ESQUEMAS = Path(__file__).resolve().parent / "esquemas"
FORMATOS = {"encargo": {"gvag.encargo/1": "encargo.1.schema.json"},
            "entrega": {"gvag.entrega/1": "entrega.1.schema.json"},
            "pieza": {"gvag.pieza/1": "pieza.1.schema.json"}}
NOMBRE = {"encargo": "un Encargo", "entrega": "una Entrega", "pieza": "una ficha de la Biblioteca"}
ORDEN = {"pieza": "biblioteca"}  # la que no se llama como su formato
COLOR = {"gris": 0, "RGB": 2, "RGBA": 6}  # el «color type» del PNG
VALLA = re.compile(r"\s*(`{3,}|~{3,})\s*([^\s`]*)")
SUMA = re.compile(r"([0-9a-f]{64})  (.+)")
HILOS = 4


def _una_linea(texto):
    """Un fallo por línea, y sin caracteres que la terminal no pueda escribir."""
    return "".join(c if c.isprintable() else repr(c)[1:-1] for c in texto)


class Fallos(Fallo):
    """Todos los fallos, para juntar los de varios archivos."""

    def __init__(self, fallos):
        self.lineas = list(fallos)
        super().__init__("\ngvag: ".join(map(_una_linea, self.lineas)))


def _fallar(fallos):
    raise Fallos(fallos)


# Lectura

def _abre(linea):
    """La valla que abre un bloque, o None. Con otra comilla detrás, ``` es código en línea, no una valla."""
    m = VALLA.match(linea)
    return None if m and m[1][0] == "`" and "`" in linea[m.end(1):] else m


def _bloque(donde, texto):
    """El JSON del único bloque ```json de un Markdown."""
    bloques, abierto, lineas = [], None, []
    for linea in texto.split("\n"):
        linea = linea.rstrip("\r")
        m = VALLA.match(linea) if abierto else _abre(linea)
        if abierto is None:
            if m:
                abierto, lineas = (m[1], m[2].lower()), []
        elif m and m[1].startswith(abierto[0]) and not linea[m.end(1):].strip():
            if abierto[1] == "json":
                bloques.append("\n".join(lineas))
            abierto = None
        else:
            lineas.append(linea)
    if abierto and abierto[1] == "json":
        _fallar([f"{donde}: el bloque ```json no se cierra"])
    if len(bloques) != 1:
        _fallar([f"{donde}: tiene que ser el JSON solo o un Markdown con un único bloque ```json, "
                 f"y hay {len(bloques)}"])
    return bloques[0]


def _leer(origen, markdown=False):
    """(dato, fallos de claves repetidas) de un archivo o, con «-», de la entrada."""
    donde = "la entrada" if origen == "-" else origen
    try:
        if origen == "-":
            if sys.stdin is None:
                _fallar(["no hay entrada que leer: está cerrada"])
            crudo = sys.stdin.buffer.read()
        else:  # sin mirar antes qué es: una tubería, `<(cat p.md)`, también se lee
            crudo = Path(origen).read_bytes()
        texto = crudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        _fallar([f"{donde}: no es UTF-8"])
    except FileNotFoundError:
        _fallar([f"no existe el archivo {donde}"])
    except IsADirectoryError:
        _fallar([f"{donde} es una carpeta, no un archivo"])
    except OSError as e:
        _fallar([f"no se puede leer {donde}: {e.strerror}"])
    # Un texto de JSON no puede llevar un salto de línea, así que una línea que empieza por ``` es de Markdown.
    if markdown and (any(_abre(t) for t in texto.split("\n")) or not texto.lstrip().startswith(("{", "["))):
        texto = _bloque(donde, texto)
    repetidas = []

    def objeto(pares):
        claves = set()
        for clave, _ in pares:
            if clave in claves:
                repetidas.append(f"{donde}: la clave «{clave}» está repetida")
            claves.add(clave)
        return dict(pares)

    def no_finito(valor):
        _fallar([f"{donde}: {valor} no es un número de JSON"])

    def decimal(valor):
        numero = float(valor)
        return numero if math.isfinite(numero) else no_finito(valor)

    try:
        dato = json.loads(texto, object_pairs_hook=objeto, parse_constant=no_finito, parse_float=decimal)
    except (ValueError, RecursionError) as e:
        _fallar([f"{donde}: el JSON está roto: {e}"])
    return dato, repetidas


def _segun_esquema(tipo, donde, dato):
    """Los fallos de `dato` contra el esquema que diga su clave `schema`."""
    formato = dato.get("schema") if isinstance(dato, dict) else None
    admitidos = FORMATOS[tipo]
    if not (isinstance(formato, str) and formato in admitidos):
        for otro, formatos in FORMATOS.items():
            if isinstance(formato, str) and formato in formatos:
                return [f"{donde}: es {NOMBRE[otro]} y aquí va {NOMBRE[tipo]}: usa bin/gvag {ORDEN.get(otro, otro)}"]
        return [f"{donde}: formato desconocido o sin «schema»; se admite: {', '.join(admitidos)}"]
    reglas = json.loads((ESQUEMAS / admitidos[formato]).read_text(encoding="utf-8"))
    return [f"{donde}: {f}" for f in esquema.validar(reglas, dato)]


# Lo que el esquema no puede decir

def _repetidos(donde, que, nombres):
    return [f"{donde}: {que} «{n}» está repetido" for n in dict.fromkeys(nombres) if nombres.count(n) > 1]


def _tramo(donde, tramo, frames):
    if 0 <= tramo[0] <= tramo[1] < frames:
        return []
    return [f"{donde}: el tramo {tramo} tiene que ir en orden y entre 0 y {frames - 1}"]


def _caja(donde, caja, size):
    x0, y0, x1, y1 = caja
    if x0 < x1 <= size[0] and y0 < y1 <= size[1]:
        return []
    return [f"{donde}: la caja {caja} tiene que ser [x0, y0, x1, y1], no vacía y dentro de {size[0]}x{size[1]}"]


def _zonas(donde, zonas, frames, size):
    fallos = _repetidos(donde, "la zona", [z["nombre"] for z in zonas])
    for i, z in enumerate(zonas):
        if not z["nombre"].isprintable():  # como en zonas.json
            fallos.append(f"{donde}[{i}]: el nombre «{z['nombre']}» tiene que ser de una línea, "
                          "sin caracteres de control")
        fallos += _tramo(f"{donde}[{i}]", z["tramo"], frames) + _caja(f"{donde}[{i}]", z["caja"], size)
    return fallos


def _aviso(plano):
    return f"aviso: {plano} lleva duracion_cerrada false: solo se hace el Previo hasta que la voz y la música estén"


def _mas_del_encargo(donde, datos):
    fallos = _repetidos(donde, "el id", [p["id"] for p in datos["planos"]])
    if "fecha" in datos:
        try:
            datetime.date.fromisoformat(datos["fecha"])
        except ValueError:
            fallos.append(f"{donde}: fecha: {datos['fecha']} no es una fecha real")
    for i, plano in enumerate(datos["planos"]):
        aqui, frames = f"{donde}: planos[{i}]", plano["frames"]
        fallos += _zonas(f"{aqui}.zonas", plano.get("zonas", []), frames, plano["size"])
        for j, marca in enumerate(plano.get("marcas", [])):
            fallos += _tramo(f"{aqui}.marcas[{j}]", marca["tramo"], frames)
        capas = plano.get("capas", [])
        fallos += _repetidos(f"{aqui}.capas", "la capa", [c["nombre"] for c in capas])
        for j, capa in enumerate(capas):
            if "tramo" in capa:
                fallos += _tramo(f"{aqui}.capas[{j}]", capa["tramo"], frames)
    return fallos


def _leer_encargo(origen):
    """(datos, fallos); con fallos, los datos no sirven para comparar."""
    donde = "la entrada" if origen == "-" else origen
    datos, fallos = _leer(origen, markdown=True)
    del_esquema = _segun_esquema("encargo", donde, datos)
    return datos, fallos + (del_esquema or _mas_del_encargo(donde, datos))


def encargo(origen):
    """Las líneas que se dicen de un Encargo bueno: una por Plano y los avisos."""
    datos, fallos = _leer_encargo(origen)
    if fallos:
        _fallar(fallos)
    lineas = []
    for p in datos["planos"]:
        ancho, alto = p["size"]
        lineas.append(f"{p['id']}: {ancho}x{alto}, {p['frames']} fotogramas a {p['fps']} fps "
                      f"({p['frames'] / p['fps']:.2f} s), {p['background']}")
    lineas += [_aviso(p["id"]) for p in datos["planos"] if not p["duracion_cerrada"]]
    return lineas


# Entrega

def _leer_sumas(ruta, declarada):
    """({ruta relativa: suma}, bytes del archivo, fallos)."""
    try:
        if not stat.S_ISREG(ruta.stat().st_mode):
            return None, None, [f"faltan las sumas: {ruta} no es un archivo"]
        crudo = ruta.read_bytes()
    except FileNotFoundError:
        return None, None, [f"faltan las sumas: no existe {ruta}"]
    except OSError as e:
        return None, None, [f"no se puede leer {ruta}: {e.strerror}"]
    fallos, sumas = [], {}
    if hashlib.sha256(crudo).hexdigest() != declarada:
        fallos.append(f"{ruta}: su sha256 no es el «sumas_sha256» de la Ficha")
    lineas = crudo.decode("utf-8", "replace").split("\n")
    if lineas[-1] == "":
        lineas.pop()
    for i, linea in enumerate(lineas, 1):
        m = SUMA.fullmatch(linea)
        if not (m and linea.isprintable()):
            fallos.append(f"{ruta}, línea {i}: mal formada; tiene que ser «<64 hex>  <ruta relativa>»")
        elif any(parte in ("", ".", "..") for parte in m[2].split("/")):
            fallos.append(f"{ruta}, línea {i}: la ruta «{m[2]}» tiene que ser relativa y sin «..»")
        elif m[2] in sumas:
            fallos.append(f"{ruta}, línea {i}: la ruta «{m[2]}» está repetida")
        else:
            sumas[m[2]] = m[1]
    return sumas, crudo, fallos


def _agrupar(rutas):
    """«fondo: 0-3, 7; video.mp4» de unas rutas, por carpeta."""
    grupos, sueltas = {}, []
    for ruta in sorted(rutas):
        m = re.fullmatch(r"(.+)/([0-9]{4,6})\.png", ruta)
        if m and f"{int(m[2]):04d}" == m[2]:
            grupos.setdefault(m[1], []).append(int(m[2]))
        else:
            sueltas.append(ruta)
    return "; ".join([f"{capa}: {rangos(sorted(n))}" for capa, n in grupos.items()] + sueltas)


def _esperadas(ficha):
    """({ruta relativa: color del PNG, o None para el vídeo}, capas sin tramo válido, fallos de las capas)."""
    rutas, sin_tramo, fallos = {}, set(), []
    for capa, datos in ficha["capas"].items():
        mal = _tramo(f"capas.{capa}", [datos["desde"], datos["hasta"]], ficha["frames"])
        fallos += mal
        if mal:  # no se sabe qué archivos tocan: ni se piden ni sobran
            sin_tramo.add(capa)
        else:
            for n in range(datos["desde"], datos["hasta"] + 1):
                rutas[f"{capa}/{n:04d}.png"] = COLOR[datos["color"]]
    rutas[ficha["video"]] = None
    return rutas, sin_tramo, fallos


def _colores(ficha):
    """Los fallos de color de las capas contra el fondo: `plano` es el cuadro entero."""
    fondo = ficha["background"]
    quiere = "RGBA" if fondo == "transparent" else "RGB"
    fallos = []
    for capa, datos in ficha["capas"].items():
        if capa == "plano" and datos["color"] != quiere:
            fallos.append(f"capas.plano: con background {fondo} tiene que ser {quiere}, y es {datos['color']}")
        elif fondo == "transparent" and datos["color"] == "RGB":
            fallos.append(f"capas.{capa}: con background transparent no puede ser RGB: tiene que ser RGBA o gris")
    return fallos


def _carpeta_de(ficha):
    quiere = f"entregas/{ficha['escena']}/{ficha['plano']}/{ficha['nivel']}-{ficha['huella']}"
    return [] if ficha["carpeta"] == quiere else [f"carpeta: tiene que ser {quiere}, y es {ficha['carpeta']}"]


def _cumple(ficha, pedido):
    """Los fallos de la Ficha contra el Plano pedido («Cumple el Encargo cuando», docs/tasks/GVAG-9.md)."""
    fallos = [f"no cumple el Encargo: «{c}» es {ficha[c]} y se pidió {pedido[c]}"
              for c in ("frames", "fps", "size", "background") if ficha[c] != pedido[c]]
    hay = ficha["capas"]
    if "capas" not in pedido and set(hay) != {"plano"}:
        fallos.append(f"no cumple el Encargo: sin «capas» pedidas va una sola, «plano», y hay {', '.join(hay)}")
    for capa in pedido.get("capas", [{"nombre": "plano"}]):
        nombre, tramo = capa["nombre"], capa.get("tramo", [0, pedido["frames"] - 1])
        if nombre not in hay:
            fallos.append(f"no cumple el Encargo: falta la capa «{nombre}»")
        elif [hay[nombre]["desde"], hay[nombre]["hasta"]] != tramo:
            fallos.append(f"no cumple el Encargo: la capa «{nombre}» va de {hay[nombre]['desde']} a "
                          f"{hay[nombre]['hasta']} y se pidió de {tramo[0]} a {tramo[1]}")
    zonas = {z["nombre"]: z for z in ficha["zonas"]}
    for z in pedido.get("zonas", []):
        aqui = f"no cumple el Encargo: la zona «{z['nombre']}»"
        entregada = zonas.get(z["nombre"])
        if entregada is None:
            fallos.append(f"{aqui} no está en la Ficha")
            continue
        caja, tramo = entregada["caja"], entregada["tramo"]
        if not (all(caja[i] <= z["caja"][i] for i in (0, 1)) and all(caja[i] >= z["caja"][i] for i in (2, 3))):
            fallos.append(f"{aqui} tiene la caja {caja}, que no contiene la pedida, {z['caja']}")
        if not (tramo[0] <= z["tramo"][0] and tramo[1] >= z["tramo"][1]):
            fallos.append(f"{aqui} tiene el tramo {tramo}, que no contiene el pedido, {z['tramo']}")
        if entregada["maximo"] > z["maximo"]:
            fallos.append(f"{aqui} admite {entregada['maximo']} de luz y se pidió {z['maximo']} como mucho")
    return fallos


def _dentro(raiz, ruta):
    """Si `ruta`, seguidos los enlaces, sigue dentro de `raiz` (que ya viene resuelta)."""
    return Path(os.path.realpath(ruta)).is_relative_to(raiz)


def _mirar_archivo(ruta, raiz, color, suma, size):
    """El motivo por el que el archivo no vale, o None."""
    if not _dentro(raiz, ruta):
        return "salen de la carpeta por un enlace simbólico"
    try:
        try:
            datos = ruta.stat()  # is_file() se calla un permiso denegado
        except (FileNotFoundError, NotADirectoryError):
            return "faltan"
        if not stat.S_ISREG(datos.st_mode):
            return "faltan"
        if color is not None:
            with open(ruta, "rb") as f:
                cabeza = f.read(26)
            if len(cabeza) < 26 or cabeza[12:16] != b"IHDR" or not png_completo(ruta):
                return "no son un PNG entero"
            real, quiere = struct.unpack(">IIBB", cabeza[16:]), (*size, 8, color)
            if real != quiere:
                return f"son (ancho, alto, bits, color) {real} y tienen que ser {quiere}"
        elif not datos.st_size:
            return "están vacíos"
        if suma is not None:
            with open(ruta, "rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != suma:
                    return "no tienen su suma"
    except OSError as e:
        return f"no se pueden leer ({e.strerror})"
    return None


def _listar(carpeta, fallos):
    try:
        return list(carpeta.iterdir())
    except OSError as e:
        fallos.append(f"no se puede leer {carpeta}: {e.strerror}")
        return []


def _comprobar_carpeta(carpeta, ficha, rutas, sin_tramo, sumas, crudo):
    raiz = Path(os.path.realpath(carpeta))
    if not os.path.isdir(raiz):
        return [f"no existe la carpeta {carpeta}"]
    fallos, motivos = [], {}
    with ThreadPoolExecutor(HILOS) as hilos:
        mirados = hilos.map(lambda uno: (uno[0], _mirar_archivo(raiz / uno[0], raiz, uno[1], (sumas or {}).get(uno[0]),
                                                                  ficha["size"])), rutas.items())
        for rel, motivo in mirados:
            if motivo:
                motivos.setdefault(motivo, []).append(rel)
    fallos += [f"en {carpeta}, {motivo}: {_agrupar(cuales)}" for motivo, cuales in motivos.items()]

    sobran = []
    for hijo in _listar(raiz, fallos):
        if hijo.name in ficha["capas"]:
            # Una capa que sale por un enlace ya se ha dicho, y no se lista.
            if hijo.name in sin_tramo or not _dentro(raiz, hijo):
                continue
            if os.path.isdir(hijo):
                dentro = [f"{hijo.name}/{f.name}" for f in _listar(hijo, fallos)]
                sobran += [rel for rel in dentro if rel not in rutas]
            else:
                sobran.append(hijo.name)
        elif hijo.name not in (ficha["video"], ".trabajo", "sumas.sha256"):
            sobran.append(hijo.name)
    if sobran:
        fallos.append(f"en {carpeta}, sobran: {_agrupar(sobran)}")

    copia = raiz / "sumas.sha256"
    if crudo is not None and os.path.lexists(copia):
        try:
            igual = _dentro(raiz, copia) and os.path.isfile(copia) and copia.read_bytes() == crudo
        except OSError as e:
            fallos.append(f"no se puede leer {copia}: {e.strerror}")
        else:
            if not igual:
                fallos.append(f"{copia} no es igual que las sumas que van con la Ficha")
    return fallos


def _sin_comprobar(pedido, carpeta):
    faltan = [] if carpeta else ["los archivos (sin --carpeta)"]
    if pedido is None:
        faltan.append("lo pedido (sin --encargo)")
    else:
        for hay, que in ((pedido.get("marcas"), "las marcas de tiempo"), (pedido.get("bucle"), "el bucle"),
                         (pedido.get("zonas"), "la luz de las zonas"), (pedido.get("escrito"), "el texto escrito")):
            if hay:
                faltan.append(que)
    faltan.append("lo que se ve, «prohibido» incluido (lo mira una persona)")
    return f"Sin comprobar aquí: {', '.join(faltan)}."


def entrega(ruta, origen=None, carpeta=None):
    """Las líneas que se dicen de una Entrega buena; `origen` es el del Encargo."""
    pedido_entero, fallos = None, []
    if origen is not None:
        try:
            pedido_entero, del_encargo = _leer_encargo(origen)
        except Fallos as e:
            del_encargo = e.lineas
        if del_encargo:
            pedido_entero = None
            fallos += [f"Encargo: {f}" for f in del_encargo]
    try:
        ficha, repetidas = _leer(ruta)
    except Fallos as e:
        _fallar(fallos + e.lineas)
    fallos += repetidas
    del_esquema = _segun_esquema("entrega", ruta, ficha)
    if del_esquema:
        _fallar(fallos + del_esquema)

    plano, ruta = ficha["plano"], Path(ruta)
    if ruta.name != f"{plano}.json":
        fallos.append(f"la Ficha del Plano «{plano}» tiene que llamarse {plano}.json, y se llama {ruta.name}")
    fallos += _zonas("zonas", ficha["zonas"], ficha["frames"], ficha["size"])
    rutas, sin_tramo, de_las_capas = _esperadas(ficha)
    fallos += de_las_capas + _colores(ficha) + _carpeta_de(ficha)
    sumas, crudo, de_las_sumas = _leer_sumas(ruta.with_name(f"{plano}.sha256"), ficha["sumas_sha256"])
    fallos += de_las_sumas
    if sumas is not None:
        de_mas = {r for r in sumas.keys() - rutas.keys() if r.split("/")[0] not in sin_tramo}
        diferencias = (("no nombran", rutas.keys() - sumas.keys()), ("nombran de más", de_mas))
        for que, cuales in diferencias:
            if cuales:
                fallos.append(f"las sumas {que}: {_agrupar(cuales)}")

    pedido = None
    if pedido_entero is not None:
        pedidos = {p["id"]: p for p in pedido_entero["planos"]}
        pedido = pedidos.get(plano)
        if pedido is None:
            fallos.append(f"el Encargo no pide el Plano «{plano}»; pide: {', '.join(pedidos)}")
        else:
            fallos += _cumple(ficha, pedido)
    if carpeta is not None:
        fallos += _comprobar_carpeta(carpeta, ficha, rutas, sin_tramo, sumas, crudo)
    if fallos:
        _fallar(fallos)

    ancho, alto = ficha["size"]
    hecho = [f"{plano}: {ficha['frames']} fotogramas de {ancho}x{alto}, capas {', '.join(ficha['capas'])}"]
    if pedido:
        hecho.append("cumple el Encargo")
    if carpeta:
        hecho.append(f"{len(rutas)} archivos bien")
    avisos = [_aviso(plano)] if pedido and not pedido["duracion_cerrada"] else []
    return ["; ".join(hecho), *avisos, _sin_comprobar(pedido, carpeta)]
