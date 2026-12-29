"""Configuración local de la máquina y comprobación del montaje."""
import json
import os
from pathlib import Path

RUTA_POR_DEFECTO = "~/.config/galivelop-anime/config.json"


class Fallo(Exception):
    """Orden que no puede seguir: el mensaje dice por qué."""

    def __init__(self, mensaje, codigo=1):
        super().__init__(mensaje)
        self.codigo = codigo


def cargar():
    ruta = Path(os.environ.get("GVAG_CONFIG") or RUTA_POR_DEFECTO).expanduser()
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise Fallo(f"falta la configuración local {ruta} (ver README.md, «Uso»)")
    except (OSError, ValueError) as e:
        raise Fallo(f"no se puede leer {ruta}: {e}")
    if not isinstance(datos, dict):
        raise Fallo(f"{ruta}: tiene que ser un objeto JSON")
    claves = ("salida", "montaje", "blender", "usuario_blender")
    for clave in datos:
        if clave not in claves:
            raise Fallo(f"{ruta}: clave desconocida «{clave}»")
    cfg = {}
    for clave in claves:
        valor = datos.get(clave)
        if valor is None and clave == "montaje":
            cfg[clave] = None
            continue
        if not isinstance(valor, str) or not valor:
            raise Fallo(f"{ruta}: falta «{clave}» (una ruta)")
        valor = Path(valor).expanduser()
        if not valor.is_absolute():
            raise Fallo(f"{ruta}: «{clave}» tiene que ser una ruta absoluta")
        cfg[clave] = valor
    return cfg


def comprobar_montaje(cfg):
    """Con `montaje`, nada se escribe si no está montado: llenaría el disco interno."""
    montaje = cfg["montaje"]
    if montaje is None:
        return
    if not os.path.ismount(montaje):
        raise Fallo(f"{montaje} no está montado: no se escribe nada")
    base, salida = os.path.realpath(montaje), os.path.realpath(cfg["salida"])
    if os.path.commonpath([base, salida]) != base:
        raise Fallo(f"salida ({salida}) no está dentro del montaje ({base})")
