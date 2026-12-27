"""Una imagen con varios fotogramas ya hechos, cada uno con su número."""
import math
import os

from . import tandas
from . import zona
from .config import Fallo, comprobar_montaje

REPARTIDOS = 16  # sin números
TOPE = 36  # pedidos por número: 6 x 6 todavía se ve
ANCHO = 480  # de cada casilla, como mucho


def elegir(serie, numeros):
    hechos = sorted(serie.hechos())
    opcion = f"{serie.plano.id} en {serie.nivel}"
    if numeros:
        pedidos = sorted(set(numeros))
        if len(pedidos) > TOPE:
            raise Fallo(f"una hoja admite {TOPE} fotogramas como mucho, y pides {len(pedidos)}")
        faltan = [n for n in pedidos if n not in hechos]
        if faltan:
            raise Fallo(f"no están hechos los fotogramas {zona.rangos(faltan)} de {opcion}")
        return pedidos
    if not hechos:
        raise Fallo(f"no hay ningún fotograma hecho de {opcion}")
    if len(hechos) <= REPARTIDOS:
        return hechos
    return [hechos[round(i * (len(hechos) - 1) / (REPARTIDOS - 1))] for i in range(REPARTIDOS)]


def _grafo(serie, numeros, cajas):
    ancho, alto = serie.tamano()
    w = min(ANCHO, ancho)
    h = max(1, round(alto * w / ancho))
    grosor = max(1, ancho // 320)
    cadenas = []
    for i, n in enumerate(numeros):
        entrada, pasos = f"[{i}:v]", []
        if serie.plano.entrada["background"] == "transparent":
            cadenas.append(f"color=c={tandas.color_detras()}:s={ancho}x{alto}:r=1:d=1,format=rgb24[f{i}]")
            entrada = f"[f{i}][{i}:v]"
            pasos.append("overlay=format=rgb")
        pasos.append("format=rgb24")
        pasos += [f"drawbox=x={x}:y={y}:w={cw}:h={ch}:color=red:t={grosor}" for x, y, cw, ch in cajas]
        pasos += [f"scale={w}:{h}", "setsar=1",
                  f"drawtext=text='{n}':x=6:y=6:fontsize={max(8, h // 10)}:fontcolor=white:box=1:boxcolor=black@0.7"]
        cadenas.append(f"{entrada}{','.join(pasos)}[v{i}]")
    columnas = math.ceil(math.sqrt(len(numeros)))
    filas = math.ceil(len(numeros) / columnas)
    juntas = "".join(f"[v{i}]" for i in range(len(numeros)))
    cadenas.append(f"{juntas}concat=n={len(numeros)}:v=1:a=0,tile={columnas}x{filas}[hoja]")
    return ";".join(cadenas)


def hacer(serie, numeros, con_zonas):
    """Escribe `hoja.png` en la Serie y devuelve su ruta."""
    zonas = zona.zonas_de(serie.plano) if con_zonas else []
    numeros = elegir(serie, numeros)  # si hay alguno hecho, la carpeta existe: `en_uso` no crea ninguna
    cajas = [zona.caja_en(serie, z["caja"]) for z in zonas]
    ruta, parcial = serie.ruta / "hoja.png", serie.ruta / "hoja.parcial.png"
    entradas = [a for n in numeros for a in (*tandas.ESTRICTO, "-i", str(serie.fotograma(n)))]
    comprobar_montaje(serie.cfg)
    with serie.en_uso() as cerrojo:
        parcial.unlink(missing_ok=True)
        try:
            tandas.con_ffmpeg(serie, cerrojo,
                              [*entradas, "-filter_complex", _grafo(serie, numeros, cajas), "-map", "[hoja]",
                               "-fps_mode", "passthrough", "-frames:v", "1", "-update", "1", str(parcial)],
                              serie.ruta / "hoja.log", [parcial])
            os.replace(parcial, ruta)
        finally:
            parcial.unlink(missing_ok=True)
    return ruta
