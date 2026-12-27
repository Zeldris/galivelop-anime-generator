"""Las zonas del texto (zonas.json) y la luz que hay en ellas."""
import math

from . import plano as p
from . import tandas
from .config import Fallo, comprobar_montaje

CLAVES = {"nombre", "caja", "tramo", "maximo"}
# `geq` calcula en coma flotante; `colorchannelmixer` redondea canal a canal (un blanco le sale 254).
LUZ = ".2126*r(X,Y)+.7152*g(X,Y)+.0722*b(X,Y)"


def _enteros(v, cuantos):
    return isinstance(v, list) and len(v) == cuantos and all(type(n) is int for n in v)


def _validar(donde, z, entrada):
    if not isinstance(z, dict):
        raise Fallo(f"{donde}: tiene que ser un objeto")
    sobran = set(z) - CLAVES
    if sobran:
        raise Fallo(f"{donde}: claves desconocidas: {', '.join(sorted(sobran))}")
    faltan = CLAVES - set(z)
    if faltan:
        raise Fallo(f"{donde}: faltan claves: {', '.join(sorted(faltan))}")
    if not (isinstance(z["nombre"], str) and z["nombre"].strip() and z["nombre"].isprintable()):
        raise Fallo(f"{donde}: «nombre» tiene que ser un texto de una línea, no vacío")
    ancho, alto = entrada["size"]
    caja = z["caja"]
    if not (_enteros(caja, 4) and 0 <= caja[0] < caja[2] <= ancho and 0 <= caja[1] < caja[3] <= alto):
        raise Fallo(f"{donde}: «caja» tiene que ser [x0, y0, x1, y1], enteros, no vacía y dentro de {ancho}x{alto}")
    tramo, ultimo = z["tramo"], entrada["frames"] - 1
    if not (_enteros(tramo, 2) and 0 <= tramo[0] <= tramo[1] <= ultimo):
        raise Fallo(f"{donde}: «tramo» tiene que ser [primero, último], enteros entre 0 y {ultimo}, en ese orden")
    if not (type(z["maximo"]) in (int, float) and 0 <= z["maximo"] <= 255):
        raise Fallo(f"{donde}: «maximo» tiene que ser un número entre 0 y 255")


def zonas_apuntadas(plano):
    """Las zonas del Plano, o [] si no hay `zonas.json` o no está en él; valida el archivo entero."""
    ruta = plano.carpeta / "zonas.json"
    if not ruta.exists():
        return []
    datos = p.leer_json(ruta)
    if not isinstance(datos, dict):
        raise Fallo(f"{ruta}: tiene que ser un objeto")
    planos = p.planos_de(plano.escena)
    for nombre, zonas in datos.items():
        if nombre not in planos:
            raise Fallo(f"{ruta}: la escena no tiene el plano «{nombre}»")
        donde = f"{ruta}, «{nombre}»"
        p.validar(f"{plano.carpeta / 'planos.json'}, «{nombre}»", planos[nombre])
        if not isinstance(zonas, list) or not zonas:
            raise Fallo(f"{donde}: tiene que ser una lista de zonas, no vacía")
        for i, z in enumerate(zonas, 1):
            _validar(f"{donde}, zona {i}", z, planos[nombre])
        nombres = [z["nombre"] for z in zonas]
        if len(set(nombres)) != len(nombres):
            raise Fallo(f"{donde}: hay dos zonas con el mismo nombre")
    return datos.get(plano.nombre, [])


def zonas_de(plano):
    """Las zonas del Plano, que tiene que tenerlas."""
    zonas = zonas_apuntadas(plano)
    if not zonas:
        raise Fallo(f"{plano.id} no tiene zonas del texto: se apuntan en {plano.carpeta / 'zonas.json'}")
    return zonas


def caja_en(serie, caja):
    """(x, y, ancho, alto) de la caja en los píxeles del Nivel: hacia fuera, para no dejar sin mirar ninguno que toque."""
    salida = []
    for eje, total in enumerate(serie.tamano()):
        por = serie.valores["porcentaje"]
        # El Nivel recorta `size` hacia abajo: con lados impares, el último píxel de la caja puede caer fuera.
        a = min(caja[eje] * por // 100, total - 1)
        b = min(-(-caja[eje + 2] * por // 100), total)
        salida.append((a, b - a))
    (x, ancho), (y, alto) = salida
    return x, y, ancho, alto


def rangos(numeros):
    """«0-3, 7» de una lista ordenada."""
    trozos = []
    for n in numeros:
        if trozos and n == trozos[-1][1] + 1:
            trozos[-1][1] = n
        else:
            trozos.append([n, n])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in trozos)


def _como_sacarlos(serie, faltan):
    plano, nivel = serie.plano.id, serie.nivel
    if nivel == "previo":
        return f"bin/gvag previo {plano}"
    if len(faltan) <= 5:
        return f"bin/gvag fotograma {plano} {' '.join(map(str, faltan))} --nivel {nivel}"
    return f"bin/gvag render {plano} --nivel {nivel}"


def _byte(luz, maximo):
    """El byte que sale de `geq`: pasa de `maximo` si y solo si pasa la luz sin redondear."""
    eps = 1e-7  # el error de coma flotante, muy por debajo del paso de la luz
    return f"if(gt({luz},{maximo + eps:.7f}),ceil({luz}-{eps:.7f}),min(floor({luz}+.5),{math.floor(maximo)}))"


def _filtro(serie, maximo, x, y, ancho, alto):
    if serie.plano.entrada["background"] == "transparent":
        formato, luz = "gbrap", f"({LUZ})*alpha(X,Y)/255+{tandas.GRIS}*(1-alpha(X,Y)/255)"
    else:
        formato, luz = "gbrp", LUZ
    return f"format={formato},crop={ancho}:{alto}:{x}:{y},geq=r='{_byte(luz, maximo)}':g=0:b=0,extractplanes=r"


def medir(serie):
    """Imprime una línea por zona; falla si alguna se pasa o si falta algún fotograma."""
    zonas = zonas_de(serie.plano)
    pedidos = {n for z in zonas for n in range(z["tramo"][0], z["tramo"][1] + 1)}
    faltan = sorted(pedidos - serie.hechos())
    if faltan:
        raise Fallo(f"faltan en {serie.nivel} los fotogramas {rangos(faltan)} de {serie.plano.id}: "
                    f"{_como_sacarlos(serie, faltan)}")
    entradas, cadenas, salidas, medidas = [], [], [], []
    for i, z in enumerate(zonas):
        primero, cuantos = z["tramo"][0], z["tramo"][1] - z["tramo"][0] + 1
        caja = caja_en(serie, z["caja"])
        parcial = serie.ruta / f"zona{i}.parcial.gris"
        entradas += ["-framerate", "1", "-start_number", str(primero), *tandas.ESTRICTO, "-i", str(serie.ruta / "%04d.png")]
        cadenas.append(f"[{i}:v]{_filtro(serie, z['maximo'], *caja)}[z{i}]")
        salidas += ["-map", f"[z{i}]", "-fps_mode", "passthrough", "-frames:v", str(cuantos), "-f", "rawvideo", "-pix_fmt", "gray", str(parcial)]
        medidas.append((z, primero, cuantos, caja[2] * caja[3], parcial))
    parciales = [m[4] for m in medidas]
    comprobar_montaje(serie.cfg)
    serie.hay_sitio(sum(cuantos * pixeles for _, _, cuantos, pixeles, _ in medidas))
    pasadas = []
    with serie.en_uso() as cerrojo:
        try:
            tandas.con_ffmpeg(serie, cerrojo, [*entradas, "-filter_complex", ";".join(cadenas), *salidas],
                              serie.ruta / "zona.log", parciales)
            for z, primero, cuantos, pixeles, parcial in medidas:
                if parcial.stat().st_size != cuantos * pixeles:
                    raise Fallo(f"zona «{z['nombre']}»: ffmpeg devolvió {parcial.stat().st_size} bytes y se esperaban "
                                f"{cuantos * pixeles}")
                maximos, suma = [], 0
                with open(parcial, "rb") as f:
                    for _ in range(cuantos):
                        b = f.read(pixeles)
                        maximos.append(max(b))
                        suma += sum(b)
                peor = max(maximos)
                se_pasan = [primero + i for i, m in enumerate(maximos) if m > z["maximo"]]
                veredicto = f"SE PASA en {rangos(se_pasan)}" if se_pasan else "bien"
                print(f"{z['nombre']}: máximo {peor} (límite {z['maximo']}), media {suma / (cuantos * pixeles):.1f}, "
                      f"peor el {primero + maximos.index(peor)}: {veredicto}")
                if se_pasan:
                    pasadas.append(z["nombre"])
        finally:
            for parcial in parciales:
                parcial.unlink(missing_ok=True)
    if pasadas:
        raise Fallo(f"se pasan del máximo: {', '.join(pasadas)}")
