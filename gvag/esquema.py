"""El subconjunto de JSON Schema que usan gvag/esquemas/; lo que no conoce es un error, nunca se calla."""
import json
import re

SIN_COMPROBAR = {"$schema", "$id", "$defs", "title", "description"}
PALABRAS = SIN_COMPROBAR | {"type", "const", "enum", "pattern", "minimum", "maximum", "required", "properties",
                            "additionalProperties", "propertyNames", "items", "minItems", "maxItems", "minProperties",
                            "$ref"}
# Un booleano no es un número, y 30.0 no es un entero.
TIPOS = {"object": (dict,), "array": (list,), "string": (str,), "integer": (int,), "number": (int, float),
         "boolean": (bool,), "null": (type(None),)}
NOMBRES = {"object": "un objeto", "array": "una lista", "string": "un texto", "integer": "un entero",
           "number": "un número", "boolean": "true o false", "null": "null"}


class EsquemaNoAdmitido(Exception):
    """El esquema usa algo que este intérprete no sabe comprobar: es un error del programa."""


def _revisar(esquema, defs, donde):
    """Mira el esquema entero, también las partes que el dato no toca."""
    if not isinstance(esquema, dict):
        raise EsquemaNoAdmitido(f"{donde}: un esquema tiene que ser un objeto")
    desconocidas = set(esquema) - PALABRAS
    if desconocidas:
        raise EsquemaNoAdmitido(f"{donde}: palabras que no se conocen: {', '.join(sorted(desconocidas))}")
    if "type" in esquema:
        tipos = esquema["type"] if isinstance(esquema["type"], list) else [esquema["type"]]
        if not all(isinstance(t, str) and t in TIPOS for t in tipos):
            raise EsquemaNoAdmitido(f"{donde}: «type» desconocido: {esquema['type']}")
    if "$ref" in esquema:
        ref = esquema["$ref"]
        if not (ref.startswith("#/$defs/") and ref[len("#/$defs/"):] in defs):
            raise EsquemaNoAdmitido(f"{donde}: «$ref» que no se sabe seguir: {ref}")
    for clave in ("properties", "$defs"):
        for nombre, hijo in esquema.get(clave, {}).items():
            _revisar(hijo, defs, f"{donde}/{clave}/{nombre}")
    for clave in ("propertyNames", "items"):
        if clave in esquema:
            _revisar(esquema[clave], defs, f"{donde}/{clave}")
    if esquema.get("additionalProperties", False) is not False:
        _revisar(esquema["additionalProperties"], defs, f"{donde}/additionalProperties")


def _patron(patron):
    # El `$` de Python admite un salto de línea detrás; el de JSON Schema, no.
    return re.sub(r"(\\.|\[(?:\\.|[^\]\\])*\])|\$", lambda m: m[1] or r"\Z", patron)


def _igual(a, b):
    numeros = (int, float)
    return a == b and (type(a) is type(b) or (type(a) in numeros and type(b) in numeros))


def _ver(valor):
    try:
        texto = json.dumps(valor, ensure_ascii=False)
    except RecursionError:  # al leerlo cupo, al escribirlo ya no
        return "algo demasiado anidado"
    return texto if len(texto) <= 60 else texto[:57] + "..."


def _mirar(esquema, dato, ruta, defs, fallos):
    aqui = ruta or "el documento"
    if "$ref" in esquema:
        _mirar(defs[esquema["$ref"][len("#/$defs/"):]], dato, ruta, defs, fallos)
    if "type" in esquema:
        tipos = esquema["type"] if isinstance(esquema["type"], list) else [esquema["type"]]
        if not any(type(dato) in TIPOS[t] for t in tipos):
            fallos.append(f"{aqui}: tiene que ser {' o '.join(NOMBRES[t] for t in tipos)}, y es {_ver(dato)}")
            return
    if "const" in esquema and not _igual(dato, esquema["const"]):
        fallos.append(f"{aqui}: tiene que ser {_ver(esquema['const'])}, y es {_ver(dato)}")
    if "enum" in esquema and not any(_igual(dato, v) for v in esquema["enum"]):
        fallos.append(f"{aqui}: tiene que ser uno de {', '.join(map(_ver, esquema['enum']))}, y es {_ver(dato)}")
    if type(dato) is str and "pattern" in esquema and not re.search(_patron(esquema["pattern"]), dato):
        fallos.append(f"{aqui}: {_ver(dato)} no tiene la forma {esquema['pattern']}")
    if type(dato) in (int, float):
        if "minimum" in esquema and dato < esquema["minimum"]:
            fallos.append(f"{aqui}: tiene que ser {esquema['minimum']} o más, y es {_ver(dato)}")
        if "maximum" in esquema and dato > esquema["maximum"]:
            fallos.append(f"{aqui}: tiene que ser {esquema['maximum']} o menos, y es {_ver(dato)}")
    if type(dato) is list:
        if len(dato) < esquema.get("minItems", 0):
            fallos.append(f"{aqui}: tiene que llevar {esquema['minItems']} elementos o más, y lleva {len(dato)}")
        if "maxItems" in esquema and len(dato) > esquema["maxItems"]:
            fallos.append(f"{aqui}: tiene que llevar {esquema['maxItems']} elementos o menos, y lleva {len(dato)}")
        if "items" in esquema:
            for i, uno in enumerate(dato):
                _mirar(esquema["items"], uno, f"{ruta}[{i}]", defs, fallos)
    if type(dato) is dict:
        _mirar_objeto(esquema, dato, ruta, defs, fallos)


def _mirar_objeto(esquema, dato, ruta, defs, fallos):
    aqui = ruta or "el documento"
    if len(dato) < esquema.get("minProperties", 0):
        fallos.append(f"{aqui}: tiene que llevar {esquema['minProperties']} claves o más, y lleva {len(dato)}")
    for clave in esquema.get("required", []):
        if clave not in dato:
            fallos.append(f"{aqui}: falta «{clave}»")
    propiedades, resto = esquema.get("properties", {}), esquema.get("additionalProperties")
    for clave, valor in dato.items():
        hijo = f"{ruta}.{clave}" if ruta else clave
        if "propertyNames" in esquema:
            _mirar(esquema["propertyNames"], clave, f"{aqui}, clave «{clave}»", defs, fallos)
        if clave in propiedades:
            _mirar(propiedades[clave], valor, hijo, defs, fallos)
        elif resto is False:
            fallos.append(f"{aqui}: clave desconocida «{clave}»")
        elif resto is not None:
            _mirar(resto, valor, hijo, defs, fallos)


def validar(esquema, dato):
    """Todos los fallos de `dato`, cada uno con su ruta."""
    defs = esquema.get("$defs", {})
    _revisar(esquema, defs, "#")
    fallos = []
    _mirar(esquema, dato, "", defs, fallos)
    return fallos
