"""Las piezas de la Biblioteca y sus licencias (docs/tasks/GVAG-11.md). Sin Blender ni `gvrun`; solo `bajar` usa la configuración y la red."""
import hashlib
import http.client
import os
import re
import subprocess
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from . import contrato
from .config import comprobar_montaje

REPO = Path(__file__).resolve().parent.parent
CARPETA = "biblioteca"
DESCARGAS = "descargas"  # dentro de la carpeta de salida
TOPE = 1_000_000  # bytes por archivo en git
# Lo que es un Modelo, una textura o un movimiento (o una letra) por su nombre.
RECURSO = re.compile(r"\.(blend|glb|gltf|fbx|obj|stl|usd[a-z]*|bvh|png|jpe?g|exr|hdr|tiff?|svg|ttf|otf|ply|dae|abc|vdb|webp|gif|bmp|tga|psd|woff2?|zip)$", re.I)
HTTPS = re.compile(r"https://[^\s/]\S*")


def _seguidos(repo):
    """Las rutas que git sigue."""
    # Dentro de un gancho, git exporta su repo, que no tiene por qué ser este.
    entorno = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    try:
        hecho = subprocess.run(["git", "-C", str(repo), "ls-files", "-z"], capture_output=True, env=entorno)
    except OSError as e:
        raise contrato.Fallos([f"no se puede preguntar a git qué sigue: {e}"])
    if hecho.returncode:
        raise contrato.Fallos([f"no se puede preguntar a git qué sigue: {os.fsdecode(hecho.stderr).strip()}"])
    return {os.fsdecode(r) for r in hecho.stdout.split(b"\0") if r}


def _en_git(repo, ruta, seguidos):
    """Los fallos de un archivo que va en git."""
    raiz = Path(os.path.realpath(repo))
    real = Path(os.path.realpath(raiz / ruta))
    if not real.is_relative_to(raiz):
        return [f"«{ruta}» sale del repo por un enlace simbólico"]
    if not os.path.isfile(real):
        return [f"no existe el archivo «{ruta}»"]
    if ruta not in seguidos:
        return [f"git no sigue «{ruta}»"]
    destino = real.relative_to(raiz).as_posix()
    if destino not in seguidos:
        return [f"«{ruta}» lleva a «{destino}», que git no sigue"]
    peso = real.stat().st_size
    return [f"«{ruta}» pesa {peso} bytes y el tope en git es {TOPE}"] if peso > TOPE else []


def _archivo(repo, archivo, seguidos):
    ruta = archivo["ruta"]
    if "\0" in ruta or any(parte in ("", ".", "..") for parte in ruta.split("/")):
        return [f"la ruta «{ruta}» tiene que ser relativa al repo, sin «.» ni «..»"]
    if "url" not in archivo and "sha256" not in archivo:
        return _en_git(repo, ruta, seguidos)
    fallos = [f"«{ruta}» va en una release y le falta «{c}»" for c in ("url", "sha256") if c not in archivo]
    if "url" in archivo and not HTTPS.fullmatch(archivo["url"]):
        fallos.append(f"la url «{archivo['url']}» tiene que ser https://")
    if ruta in seguidos:
        fallos.append(f"«{ruta}» va en una release y git la sigue")
    return fallos


def _pieza(repo, nombre, dato, seguidos):
    """Lo que el esquema no puede decir de una ficha que ya lo cumple."""
    fallos = []
    origen, licencia = dato["origen"], dato["licencia"]
    if dato["id"] != nombre:
        fallos.append(f"el id «{dato['id']}» tiene que ser el nombre del archivo, «{nombre}»")
    if origen == "propio":
        if licencia != "propio":
            fallos.append(f"el origen «propio» va con la licencia «propio», y es {licencia}")
    else:
        if licencia == "propio":
            fallos.append(f"la licencia «propio» va con el origen «propio», y es «{origen}»")
        if not HTTPS.fullmatch(origen):
            fallos.append(f"el origen «{origen}» tiene que ser «propio» o una dirección https://")
    if licencia == "CC-BY-4.0" and "autor" not in dato:
        fallos.append("la licencia CC-BY-4.0 pide «autor»")
    for archivo in dato["archivos"]:
        fallos += _archivo(repo, archivo, seguidos)
    return fallos


def _nombradas(dato):
    """Las rutas que nombra una ficha, aunque tenga otros fallos."""
    archivos = dato.get("archivos") if isinstance(dato, dict) else None
    if not isinstance(archivos, list):
        return set()
    return {a["ruta"] for a in archivos if isinstance(a, dict) and isinstance(a.get("ruta"), str)}


def _sumas_distintas(dato, donde, sumas):
    """Dos archivos de release con la misma ruta se pisarían al bajarlos. `sumas`: ruta -> (suma, ficha)."""
    fallos = []
    for archivo in dato["archivos"]:
        if "url" not in archivo or "sha256" not in archivo:
            continue
        suma, otra = sumas.setdefault(archivo["ruta"], (archivo["sha256"], donde))
        if suma != archivo["sha256"]:
            fallos.append(f"«{archivo['ruta']}» va en una release con dos sumas distintas: {otra} y {donde}")
    return fallos


def mirar(repo):
    """(una línea por pieza buena, todos los fallos)."""
    lineas, fallos, nombradas, sumas = [], [], set(), {}
    try:
        seguidos = _seguidos(repo)
    except contrato.Fallos as e:
        return lineas, e.lineas
    for ficha in sorted((Path(repo) / CARPETA).glob("*.json")):
        donde = f"{CARPETA}/{ficha.name}"
        if donde not in seguidos:
            fallos.append(f"git no sigue la ficha «{donde}»")
            continue
        try:
            dato, suyos = contrato._leer(str(ficha))
        except contrato.Fallos as e:
            fallos += e.lineas
            continue
        nombradas |= _nombradas(dato)
        del_esquema = contrato._segun_esquema("pieza", donde, dato)
        suyos += del_esquema or [f"{donde}: {f}" for f in _pieza(repo, ficha.stem, dato, seguidos)]
        if not del_esquema:
            suyos += _sumas_distintas(dato, donde, sumas)
        fallos += suyos
        if not suyos:
            lineas.append(f"{dato['id']}: {dato['tipo']}, {dato['licencia']}, {dato['nombre']}")
    fallos += [f"«{r}» no está en ninguna ficha de {CARPETA}/"
               for r in sorted(seguidos - nombradas) if RECURSO.search(r)]
    if not (lineas or fallos):
        lineas.append(f"no hay piezas en {CARPETA}/")
    return lineas, fallos


class _SoloHttps(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.lower().startswith("https://"):
            raise urllib.error.URLError(f"la redirección a «{newurl}» no es https://")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _suma(ruta):
    suma = hashlib.sha256()
    with open(ruta, "rb") as f:
        for trozo in iter(lambda: f.read(1 << 20), b""):
            suma.update(trozo)
    return suma.hexdigest()


def _traer(url, salida):
    """Escribe en `salida` lo que hay en `url` y devuelve su sha256."""
    suma, llegados = hashlib.sha256(), 0
    peticion = urllib.request.Request(url, headers={"User-Agent": "gvag/1"})
    with urllib.request.build_opener(_SoloHttps).open(peticion, timeout=60) as respuesta:
        for trozo in iter(lambda: respuesta.read(1 << 20), b""):
            salida.write(trozo)
            suma.update(trozo)
            llegados += len(trozo)
        total = respuesta.headers.get("Content-Length")
    # Leída a trozos, una respuesta truncada acaba sin error.
    if total is not None and llegados < int(total):
        raise OSError(f"se cortó: han llegado {llegados} bytes de {total}")
    return suma.hexdigest()


def _bajar_archivo(salida, archivo):
    """Deja en `<salida>/descargas/<ruta>` el archivo de la suma; bajo ese nombre nunca queda otro."""
    carpeta = salida / DESCARGAS
    destino = carpeta / archivo["ruta"]
    raiz = Path(os.path.realpath(salida)) / DESCARGAS
    if not Path(os.path.realpath(destino)).is_relative_to(raiz):
        raise OSError("sale de la carpeta de descargas por un enlace simbólico")
    if destino.is_file():
        if _suma(destino) == archivo["sha256"]:
            return f"ya estaba {destino}"
        destino.unlink()
    destino.parent.mkdir(parents=True, exist_ok=True)
    fd, parte = tempfile.mkstemp(prefix=".bajando-", dir=destino.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            suma = _traer(archivo["url"], f)
        if suma != archivo["sha256"]:
            raise OSError(f"la suma no es la de la ficha: ha llegado {suma}")
        os.replace(parte, destino)
    finally:
        Path(parte).unlink(missing_ok=True)
    return f"bajado {destino}"


def bajar(cfg, cual=None):
    """Baja los archivos de release de todas las piezas, o de `cual`. Con la Biblioteca mal no baja nada."""
    fallos = mirar(REPO)[1]
    if fallos:
        raise contrato.Fallos(fallos)
    fichas = {f.stem: f for f in sorted((REPO / CARPETA).glob("*.json"))}
    if cual is not None and cual not in fichas:
        raise contrato.Fallos([f"no hay ninguna pieza «{cual}» en {CARPETA}/"])
    archivos = [a for fid, f in fichas.items() if cual in (None, fid)
                for a in contrato._leer(str(f))[0]["archivos"] if "url" in a]
    if not archivos:
        if cual is not None:
            raise contrato.Fallos([f"la pieza «{cual}» no tiene archivos en una release"])
        print("no hay archivos en una release que bajar")
    for archivo in archivos:
        comprobar_montaje(cfg)  # la SD puede desmontarse a mitad
        try:
            hecho = _bajar_archivo(cfg["salida"], archivo)
        except (OSError, ValueError, http.client.HTTPException) as e:
            fallos.append(f"«{archivo['ruta']}»: no se ha podido bajar: {getattr(e, 'reason', e)}")
        else:
            print(hecho, flush=True)
    if fallos:
        raise contrato.Fallos(fallos)


def biblioteca():
    """Las líneas de las piezas, o las dice y falla con todo lo que está mal."""
    lineas, fallos = mirar(REPO)
    if fallos:
        for linea in lineas:
            print(linea)
        raise contrato.Fallos(fallos)
    return lineas
