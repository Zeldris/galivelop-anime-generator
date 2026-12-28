"""Qué Series sobran en la salida, y borrarlas."""
import contextlib
import fcntl
import hashlib
import json
import os
import re
import shutil
from pathlib import Path

from . import plano as p
from .config import Fallo, comprobar_montaje
from .serie import mismo_archivo

# Una Serie a medio borrar pierde `serie.json` lo primero: nadie la reanuda, y `limpiar` la sigue reconociendo.
MARCAS = ("serie.json", "borrando.json")
# Lo que `gvag` escribe en una Serie; con cualquier otra cosa dentro, no se borra.
PROPIOS = re.compile(r"[0-9]{4,}(\.parcial)?\.png|(video|serie|si)\.parcial\.(mp4|json)|video\.(mp4|log)|dentro\.py|escena"
                     r"|(serie|borrando|si|pedido)\.json|tandas\.jsonl|tanda\.log|cerrojo"
                     r"|hoja(\.parcial)?\.png|zona[0-9]+\.parcial\.gris|medidas-[a-z0-9]+\.parcial\.txt|(hoja|zona|medidas)\.log")


def _peso(ruta):
    """(bytes, archivos), sin seguir enlaces ni contar el cerrojo."""
    if ruta.is_symlink() or not ruta.is_dir():
        archivos = [ruta]
    else:
        archivos = [os.path.join(raiz, f) for raiz, _, files in os.walk(ruta) for f in files if f != "cerrojo"]
    total = cuantos = 0
    for archivo in archivos:
        with contextlib.suppress(FileNotFoundError):  # un render en marcha renombra los suyos
            total += os.lstat(archivo).st_size
            cuantos += 1
    return total, cuantos


def _es_serie(ruta, escena, plano):
    if ruta.is_symlink() or not ruta.is_dir():
        return False
    for marca in MARCAS:
        with contextlib.suppress(OSError, ValueError, KeyError, TypeError):
            d = json.loads((ruta / marca).read_text(encoding="utf-8"))
            return (d["escena"], d["plano"], f"{d['nivel']}-{d['huella']}") == (escena, plano, ruta.name)
    return False


@contextlib.contextmanager
def _cerrojo(ruta, crear=False):
    """True si la Serie es nuestra mientras dure; False si la usa otra orden."""
    try:
        fd = os.open(ruta / "cerrojo", os.O_RDWR | os.O_NOFOLLOW | (os.O_CREAT if crear else 0), 0o644)
    except FileNotFoundError:
        yield not crear  # si había que crearlo, la Serie ya no está
        return
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
        else:
            yield mismo_archivo(fd, ruta / "cerrojo")
    finally:
        os.close(fd)


def _por_que_se_queda(ruta):
    """El motivo para conservarla, o None si sobra. Una Escena que no se puede leer para la orden entera."""
    escena, nombre = ruta.parts[-3:-1]
    if os.path.lexists(ruta / "si.json"):  # quizá en otra rama
        return "tiene el sí de la persona"
    extranos = [f.name for f in _hijos(ruta) if not PROPIOS.fullmatch(f.name)]
    if extranos:
        return f"tiene dentro algo que gvag no escribe ({', '.join(extranos)})"
    # Puede estar en otra rama: sin su Escena delante no se sabe si es vieja ni si está aprobada.
    if not (p.ESCENAS / escena / "planos.json").is_file() or nombre not in p.planos_de(escena):
        return "su Plano no está en esta rama"
    plano = p.cargar(f"{escena}/{nombre}")
    nivel, huella = ruta.name.rsplit("-", 1)
    if nivel in p.niveles() and huella == p.huella_actual(plano, nivel):
        return "es la versión actual"
    sies = p.leer_sies(plano).get(nombre, {})
    aprobadas = [sies.get("previo", {}), *sies.get("fotograma", {}).values()]
    if huella in [si.get("huella") for si in aprobadas]:
        return "tiene el sí de la persona"
    return None


def _hijos(ruta):
    return sorted(ruta.iterdir()) if ruta.is_dir() and not ruta.is_symlink() else []


def mirar(cfg):
    """(sobran, se quedan, ajenos): listas de (ruta, bytes, archivos, motivo)."""
    sobran, quedan, ajenos = [], [], []

    def apuntar(lista, ruta, motivo=""):
        lista.append((ruta, *_peso(ruta), motivo))

    # `salida` puede ser un enlace, como para las demás órdenes; por debajo no se sigue ninguno.
    for arriba in _hijos(Path(os.path.realpath(cfg["salida"]))):
        if arriba.name != "planos" or arriba.is_symlink() or not arriba.is_dir():
            apuntar(ajenos, arriba)
            continue
        for escena in _hijos(arriba):
            for plano in _hijos(escena):
                for ruta in _hijos(plano):
                    if not _es_serie(ruta, escena.name, plano.name):
                        apuntar(ajenos, ruta)
                        continue
                    motivo = _por_que_se_queda(ruta)
                    if motivo is None:
                        with _cerrojo(ruta) as libre:
                            motivo = None if libre else "está en uso"
                    apuntar(sobran if motivo is None else quedan, ruta, motivo or "versión vieja")
                if plano.is_symlink() or not plano.is_dir():
                    apuntar(ajenos, plano)
            if escena.is_symlink() or not escena.is_dir():
                apuntar(ajenos, escena)
    return sobran, quedan, ajenos


def codigo(sobran):
    """Cambia si cambia la lista o lo que hay dentro."""
    lista = [(str(ruta), peso, cuantos) for ruta, peso, cuantos, _ in sobran]
    return hashlib.sha256(json.dumps(lista).encode()).hexdigest()[:8]


def borrar(cfg, sobran):
    for ruta, peso, cuantos, _ in sobran:
        comprobar_montaje(cfg)
        with _cerrojo(ruta, crear=True) as libre:
            if not libre:
                raise Fallo(f"{ruta} está en uso: no se borra; lo anterior de la lista, sí")
            # La lista es de hace un rato: con el cerrojo ya nadie la cambia, y se mira otra vez.
            motivo = _por_que_se_queda(ruta)
            if motivo or _peso(ruta) != (peso, cuantos):
                raise Fallo(f"{ruta} ha cambiado desde la lista ({motivo or 'no pesa lo mismo'}): no se borra; "
                            "lo anterior de la lista, sí")
            if (ruta / "serie.json").exists():
                os.replace(ruta / "serie.json", ruta / "borrando.json")
            for hijo in _hijos(ruta):
                if hijo.name in ("borrando.json", "cerrojo"):
                    continue
                if hijo.is_dir() and not hijo.is_symlink():
                    shutil.rmtree(hijo)
                else:
                    hijo.unlink()
            Path(ruta / "cerrojo").unlink(missing_ok=True)
            (ruta / "borrando.json").unlink()
            ruta.rmdir()
        print(f"borrada {ruta}", flush=True)
