"""Las capas de un Render aprobado: sacarlas, comprobarlas y escribir sus sumas y su Ficha (docs/tasks/GVAG-7.md)."""
import hashlib
import json
import os
import shutil
import struct

from . import contrato
from . import plano as p
from . import tandas
from . import zona
from .config import Fallo, comprobar_montaje
from .dentro import asegurar, png_completo

CRUDAS = ("fondo", "ola", "ola-mascara", "ola-borde")  # las que saca Blender
DE_LA_OLA = ("ola", "ola-mascara", "ola-borde")
CAPAS = ("fondo", "haz", *DE_LA_OLA)
# Color type del PNG: 0, gris; 2, RGB; 6, RGBA.
COLOR = {"fondo": 2, "haz": 6, "ola": 6, "ola-mascara": 0, "ola-borde": 0}
NOMBRE_DEL_COLOR = {n: nombre for nombre, n in contrato.COLOR.items()}  # el que lleva la Ficha
# Un Plano sin ola va en una sola capa, `plano`: el Render tal cual.
COLOR_DEL_RENDER = {"opaque": 2, "transparent": 6}
MONTAJE = {"orden": ["fondo", "haz", "vídeo, donde ola-mascara es blanca", "ola"], "alfa": "recto",
           "mezcla": "sRGB", "ola sobre el vídeo": "sus bordes a medias casan con el Render en luz lineal",
           "ola-borde": "blanco en el canto, para teñirlo"}
GUIONES = ("dentro_capas.py", "mezcla_capas.py")
TOPE_PCT = 0.05  # % de píxeles que el montaje puede llevar a más de 2 niveles del Render
TOPE_OLA = 0.999  # parte del cuadro que la ola tiene que tapar para que cambie la máscara


def fotogramas_de(capa, frames, ola):
    return range(ola[0], ola[1] + 1) if capa in DE_LA_OLA else range(frames)


def _entregas():
    return p.PAQUETE.parent / "entregas"


def _tramo_de_la_ola(plano):
    """[primero, último] de la ola, o None si el Plano no la tiene."""
    tiempos = plano.entrada.get("tiempos", {})
    if "ola" not in tiempos:
        return None
    tramo = tiempos["ola"]
    if not (isinstance(tramo, list) and len(tramo) == 2 and all(type(x) is int for x in tramo)
            and 0 <= tramo[0] < tramo[1] < plano.frames):
        raise Fallo(f"{plano.id} no tiene capas: «tiempos.ola» está mal escrita; es [primero, último], dos enteros con "
                    f"0 <= primero < último <= {plano.frames - 1}")
    if plano.entrada["background"] != "opaque":
        raise Fallo(f"{plano.id} no tiene capas: solo se sacan de un Plano opaco")
    return tramo


def _origen(escena):
    ruta = _entregas() / escena / "origen.json"
    if not ruta.is_file():
        raise Fallo(f"falta {ruta}: el origen y la licencia de lo que sale en la Escena")
    datos = p.leer_json(ruta)
    if not (isinstance(datos, list) and datos and all(isinstance(x, str) and x.strip() for x in datos)):
        raise Fallo(f"{ruta}: tiene que ser una lista de uno o más textos, no vacíos")
    return datos


def _render_entero(serie):
    faltan = serie.plano.frames - len(serie.hechos())
    if faltan or not serie.video.is_file():
        que = f"faltan {faltan} fotogramas" if faltan else "falta el vídeo"
        raise Fallo(f"el Render de {serie.plano.id} en {serie.nivel} no está entero ({que} en {serie.ruta}): "
                    f"bin/gvag render {serie.plano.id} --nivel {serie.nivel}")


def _copiar(origen, destino):
    parcial = destino.with_name(destino.stem + ".parcial" + destino.suffix)
    shutil.copyfile(origen, parcial)
    asegurar(parcial)
    os.replace(parcial, destino)
    asegurar(destino.parent)


def _escribir(ruta, texto):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    parcial = ruta.with_name(ruta.name + ".parcial")
    parcial.write_text(texto, encoding="utf-8")
    asegurar(parcial)
    os.replace(parcial, ruta)
    asegurar(ruta.parent)


def _preparar(destino, trabajo):
    """Las carpetas y la copia de los guiones; lo que saca Blender con otro código no se mezcla con lo que haya."""
    codigo = _sha(p.PAQUETE / "dentro_capas.py")
    marca = trabajo / "codigo"
    if marca.is_file():
        igual = marca.read_text(encoding="utf-8").strip() == codigo
    else:
        igual = not destino.is_dir() or all(f.name == trabajo.name for f in destino.iterdir())
    if not igual:
        raise Fallo(f"las capas de {destino} se empezaron con otro código: no se mezclan. Mueve esa carpeta y repite "
                    "la orden")
    # La marca, antes que las carpetas de las capas: un corte en medio no las deja sin dueño.
    _escribir(marca, codigo + "\n")
    for carpeta in [_mezcla(trabajo) / c for c in CAPAS] + [trabajo / c for c in CRUDAS]:
        carpeta.mkdir(parents=True, exist_ok=True)
    _sin_restos(destino)
    for guion in GUIONES:
        _copiar(p.PAQUETE / guion, trabajo / guion)


def _sin_restos(destino):
    for resto in [*destino.rglob("*.parcial.*"), *destino.rglob("*.parcial")]:
        resto.unlink()


def _mezcla(trabajo):
    """Donde mezcla este código, con sus PNG y sus medidas: si cambia, se mezcla todo otra vez, sin volver a sacar nada
    de Blender ni tocar lo entregado."""
    return trabajo / f"mezcla-{_sha(p.PAQUETE / 'mezcla_capas.py')[:12]}"


def _medidas(trabajo):
    return _mezcla(trabajo) / "medidas.jsonl"


def leer_medidas(ruta):
    """{n: medida}; vale la última, y una línea cortada no cuenta."""
    medidas = {}
    try:
        lineas = ruta.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return medidas
    for linea in lineas:
        try:
            dato = json.loads(linea)
            medidas[dato["n"]] = dato
        except (ValueError, KeyError, TypeError):
            pass
    return medidas


def _mezclados(trabajo, ola):
    def entero(n):
        return all(png_completo(_mezcla(trabajo) / c / f"{n:04d}.png")
                   for c in CAPAS if c not in DE_LA_OLA or ola[0] <= n <= ola[1])

    return {n for n in leer_medidas(_medidas(trabajo)) if entero(n)}


def _sacar(serie, trabajo, ola, tanda, cerrojo):
    plano = serie.plano
    pedido = {"serie": str(serie.ruta), "trabajo": str(trabajo), "destino": str(_mezcla(trabajo)),
              "nivel": serie.nivel,
              "plano": dict(plano.entrada, escena=plano.escena, nombre=plano.nombre), "valores": serie.valores,
              "motor": p.motor(), "ola": ola, "medidas": str(_medidas(trabajo))}
    for capa in CRUDAS:
        def hechos(carpeta=trabajo / capa):
            return {n for n in range(plano.frames) if png_completo(carpeta / f"{n:04d}.png")}

        pendientes = sorted(set(fotogramas_de(capa, plano.frames, ola)) - hechos())
        tandas.en_tandas(serie.cfg, pendientes, hechos, tanda, cerrojo, trabajo, trabajo / "dentro_capas.py",
                         dict(pedido, capa=capa), rotulo=f" de {capa}")
    pendientes = sorted(set(range(plano.frames)) - _mezclados(trabajo, ola))
    tandas.en_tandas(serie.cfg, pendientes, lambda: _mezclados(trabajo, ola), tanda, cerrojo, trabajo,
                     trabajo / "mezcla_capas.py", pedido, recurso="cpu", rotulo=" de mezcla")


def _cabecera(ruta):
    """(ancho, alto, bits, color type) del IHDR."""
    with open(ruta, "rb") as f:
        return struct.unpack(">IIBB", f.read(26)[16:])


def _fallo_de_png(ruta, quiere):
    """Por qué no es un PNG entero con la (ancho, alto, bits, color) que `quiere`, o None si lo es."""
    if not png_completo(ruta):
        return "no es un PNG entero"
    if _cabecera(ruta) != quiere:
        return f"es (ancho, alto, bits, color) {_cabecera(ruta)} y tiene que ser {quiere}"
    return None


def _comprobar_archivos(destino, frames, tamano, ola, colores=COLOR):
    fallos = []
    for capa, color in colores.items():
        esperados = {f"{n:04d}.png" for n in fotogramas_de(capa, frames, ola)}
        hay = {f.name for f in (destino / capa).iterdir()} if (destino / capa).is_dir() else set()
        for que, lista in (("faltan", esperados - hay), ("sobran", hay - esperados)):
            if lista:
                fallos.append(f"{capa}: {que} {len(lista)}: {', '.join(sorted(lista)[:5])}")
        quiere = (*tamano, 8, color)
        for nombre in sorted(esperados & hay):
            fallo = _fallo_de_png(destino / capa / nombre, quiere)
            if fallo:
                fallos.append(f"{capa}/{nombre}: {fallo}")
    return fallos


def _comprobar_mascara(medidas, frames, ola):
    primero, ultimo = medidas[ola[0]]["mascara"], medidas[ola[1]]["mascara"]

    def extremo(m):
        return "negra" if m[1] == 0 else "blanca" if m[0] == 255 else "a medias"

    extremos = extremo(primero), extremo(ultimo)
    # El vídeo está donde la ola toca un cabo del Plano: al final, aparece; al principio, se va.
    validos = [("negra", "blanca"), ("blanca", "negra")]
    if ola[1] == frames - 1 and ola[0] > 0:
        validos = validos[:1]
    elif ola[0] == 0 and ola[1] < frames - 1:
        validos = validos[1:]
    fallos = []
    if extremos not in validos:
        debe = " o ".join(f"de {a} a {b}" for a, b in validos)
        fallos.append(f"ola-mascara: empieza {extremos[0]} y acaba {extremos[1]}; tiene que ir {debe}")
    sube = ultimo[2] >= primero[2]
    for n in range(ola[0] + 1, ola[1] + 1):
        antes, ahora = medidas[n - 1], medidas[n]
        if (ahora["mascara"][2] - antes["mascara"][2]) * (1 if sube else -1) < 0:
            fallos.append(f"ola-mascara: en el {n} lo blanco da marcha atrás")
        if ahora["huellas"]["ola-mascara"] != antes["huellas"]["ola-mascara"] and ahora["cubre"] < TOPE_OLA:
            tapa = f"{ahora['cubre'] * 100:.2f} %"
            fallos.append(f"ola-mascara: cambia en el {n} y la ola solo tapa el {tapa} del cuadro")
    return fallos


def comprobar(destino, frames, tamano, ola, medidas):
    """Todo lo que no cumplen las capas de `destino`; lista vacía si pasan."""
    fallos = _comprobar_archivos(destino, frames, tamano, ola)
    sin = [n for n in range(frames) if n not in medidas]
    if sin:
        return fallos + [f"sin medidas {len(sin)} fotogramas, desde el {sin[0]}"]
    for n in range(1, frames):
        antes, ahora = medidas[n - 1], medidas[n]
        if ahora["huellas"]["fondo"] == antes["huellas"]["fondo"]:
            fallos.append(f"fondo: el {n} es igual que el anterior")
        if not ahora["haz_vacio"] and ahora["huellas"]["haz"] == antes["huellas"]["haz"]:
            fallos.append(f"haz: el {n} es igual que el anterior y no está vacío")
    for n in range(frames):
        if not medidas[n]["cono"] and not medidas[n]["haz_vacio"]:
            fallos.append(f"haz: en el {n} no hay cono y no está vacío: a `fondo` le falta algo del Render")
    for n in range(ola[0], ola[1] + 1):
        m = medidas[n]
        if m["ola_se_ve"] and m["cubre"] < TOPE_OLA and m["borde_vacio"]:
            fallos.append(f"ola-borde: en el {n} la ola se ve y el borde está vacío")
    for n in range(frames):
        if medidas[n]["pct"] > TOPE_PCT:
            fallos.append(f"montaje: en el {n}, el {medidas[n]['pct']:.3f} % de los píxeles se va más de 2 niveles del "
                          f"Render (tope {TOPE_PCT} %; máximo {medidas[n]['max']})")
    return fallos + _comprobar_mascara(medidas, frames, ola)


def _sha(ruta):
    with open(ruta, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _sha_de_la_imagen(ruta):
    """La suma de la imagen de un PNG entero (IHDR y los IDAT): Blender apunta además en cada uno cuándo lo sacó."""
    datos, suma, i = ruta.read_bytes(), hashlib.sha256(), 8
    while i + 8 <= len(datos):
        largo, tipo = struct.unpack_from(">I4s", datos, i)
        if tipo in (b"IHDR", b"IDAT"):
            suma.update(datos[i + 8:i + 8 + largo])
        i += 12 + largo
    return suma.hexdigest()


def _ficha(serie, destino, ola, colores, montaje, medidas, sumas, origen, zonas):
    plano = serie.plano
    s = serie.segundos()
    capas = {c: {"desde": fotogramas_de(c, plano.frames, ola)[0], "hasta": fotogramas_de(c, plano.frames, ola)[-1],
                 "color": NOMBRE_DEL_COLOR[color]} for c, color in colores.items()}
    return {
        "schema": "gvag.entrega/1", "escena": plano.escena, "plano": plano.nombre, "motor": p.motor(),
        "huella": serie.huella, "nivel": serie.nivel, "valores": serie.valores, "semilla": plano.entrada["semilla"],
        "size": serie.tamano(), "fps": plano.entrada["fps"], "frames": plano.frames,
        "background": plano.entrada["background"], "tiempos": plano.entrada.get("tiempos", {}),
        "segundos_por_fotograma": None if s is None else round(s, 3),
        "carpeta": destino.relative_to(serie.cfg["salida"]).as_posix(), "capas": capas, "video": "video.mp4",
        "montaje": montaje, "zonas": zonas, "medidas": medidas,
        "sumas_sha256": hashlib.sha256(sumas.encode()).hexdigest(), "origen": origen,
    }


def _finales(frames, ola, colores=COLOR):
    return [f"{c}/{n:04d}.png" for c in colores for n in fotogramas_de(c, frames, ola)]


def _entregar(serie, destino, fuentes, ola, colores, montaje, medidas, origen, zonas):
    """Copia a `destino` lo de `fuentes` ({ruta en la entrega: archivo}) y el vídeo que falte o difiera, y escribe las
    sumas y la Ficha, al final."""
    plano = serie.plano
    fuentes = {"video.mp4": serie.video, **fuentes}
    huellas = {rel: _sha(fuente) for rel, fuente in fuentes.items()}
    sumas = "".join(f"{huellas[rel]}  {rel}\n" for rel in sorted(fuentes))
    distintos = [rel for rel in sorted(fuentes)
                 if not (destino / rel).is_file() or _sha(destino / rel) != huellas[rel]]
    if distintos:
        # Antes de tocar nada: un corte a mitad deja la entrega sin sumas, no con unas que ya no son las suyas.
        (destino / "sumas.sha256").unlink(missing_ok=True)
        asegurar(destino)
        for rel in distintos:
            (destino / rel).parent.mkdir(exist_ok=True)
            _copiar(fuentes[rel], destino / rel)
    fallos = _comprobar_archivos(destino, plano.frames, serie.tamano(), ola, colores)
    if fallos:
        raise Fallo(f"lo copiado en {destino} no está como tiene que estar; no se escriben la Ficha ni las sumas:\n"
                    + "\n".join("- " + f for f in fallos))
    _escribir(destino / "sumas.sha256", sumas)
    ficha = _entregas() / plano.escena / f"{plano.nombre}.json"
    _escribir(ficha.with_suffix(".sha256"), sumas)
    datos = _ficha(serie, destino, ola, colores, montaje, medidas, sumas, origen, zonas)
    _escribir(ficha, json.dumps(datos, indent=2, ensure_ascii=False) + "\n")
    print(f"Capas de {plano.id} en {serie.nivel}: {destino}\nFicha: {ficha}")


def _entregar_el_render(serie, destino, origen, zonas):
    """La entrega de un Plano sin ola: su Render, sin Blender ni mezcla. Se llama con el cerrojo."""
    plano = serie.plano
    colores = {"plano": COLOR_DEL_RENDER[plano.entrada["background"]]}
    fuentes = {rel: serie.fotograma(n) for n, rel in enumerate(_finales(plano.frames, None, colores))}
    # Antes de tocar `destino`: un Render estropeado no puede pisar una entrega buena.
    quiere = (*serie.tamano(), 8, colores["plano"])
    fallos = [f"{f.name}: {fallo}" for f in fuentes.values() if (fallo := _fallo_de_png(f, quiere))]
    if fallos:
        raise Fallo(f"el Render de {plano.id} en {serie.ruta} no está como tiene que estar; no se escriben la Ficha ni "
                    "las sumas:\n" + "\n".join("- " + f for f in fallos))
    destino.mkdir(parents=True, exist_ok=True)
    _sin_restos(destino)
    media = sum(f.stat().st_size for f in fuentes.values()) / plano.frames
    serie.hay_sitio(int(media * sum(not (destino / rel).is_file() for rel in fuentes)) + 500_000_000)
    huellas = [_sha_de_la_imagen(f) for f in fuentes.values()]
    repetidos = [n for n in range(1, plano.frames) if huellas[n] == huellas[n - 1]]
    montaje = {"orden": ["plano"], "alfa": "recto", "mezcla": "sRGB"}
    _entregar(serie, destino, fuentes, None, colores, montaje, {"repetidos": repetidos}, origen, zonas)
    if repetidos:  # aviso y no fallo: un Plano puede tener una pausa
        print(f"Aviso: en {plano.id} son iguales que el anterior los fotogramas {zona.rangos(repetidos)}")


def hacer(serie, tanda):
    """Las capas de una Serie con sus dos síes, que ya ha comprobado quien llama."""
    plano, cfg = serie.plano, serie.cfg
    ola = _tramo_de_la_ola(plano)
    origen = _origen(plano.escena)
    zonas = zona.zonas_apuntadas(plano)
    _render_entero(serie)  # antes del cerrojo, que crearía la carpeta
    destino = cfg["salida"] / "entregas" / plano.escena / plano.nombre / serie.ruta.name
    trabajo = destino / ".trabajo"
    with serie.en_uso() as cerrojo:
        _render_entero(serie)
        serie.comprobar_copia()
        comprobar_montaje(cfg)
        if ola is None:
            _entregar_el_render(serie, destino, origen, zonas)
            return
        _preparar(destino, trabajo)
        # Por fotograma, a ojo: tres Renders (fondo dos veces y haz), y ocho más en los de la ola.
        pendientes = set(range(plano.frames)) - _mezclados(trabajo, ola)
        media = sum(serie.fotograma(n).stat().st_size for n in range(plano.frames)) / plano.frames
        de_ola = len(pendientes & set(fotogramas_de("ola", plano.frames, ola)))
        # Y la copia en `destino` de cada capa final que no esté, aunque ya no quede nada que mezclar.
        sin_copia = sum(not (destino / rel).is_file() for rel in _finales(plano.frames, ola))
        serie.hay_sitio(int(media * (3 * len(pendientes) + 8 * de_ola + sin_copia)) + 500_000_000)
        _sacar(serie, trabajo, ola, tanda, cerrojo)
        medidas = leer_medidas(_medidas(trabajo))
        fallos = comprobar(_mezcla(trabajo), plano.frames, serie.tamano(), ola, medidas)
        if fallos:
            raise Fallo("las capas no pasan la comprobación; no se escriben la Ficha ni las sumas:\n"
                        + "\n".join("- " + f for f in fallos))
        mezcla = _mezcla(trabajo)
        peor = max(medidas, key=lambda n: medidas[n]["pct"])
        del_montaje = {"tope_pct_a_mas_de_2": TOPE_PCT, "peor_pct_a_mas_de_2": medidas[peor]["pct"],
                       "peor_fotograma": peor, "maximo": max(m["max"] for m in medidas.values())}
        fuentes = {rel: mezcla / rel for rel in _finales(plano.frames, ola)}
        _entregar(serie, destino, fuentes, ola, COLOR, MONTAJE, del_montaje, origen, zonas)
        for vieja in trabajo.glob("mezcla-*"):
            if vieja != mezcla and vieja.is_dir() and not vieja.is_symlink():
                shutil.rmtree(vieja)
