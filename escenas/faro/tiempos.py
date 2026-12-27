"""De los `tiempos` del Plano y de `n`, lo que vale cada cosa en ese fotograma. Solo biblioteca estándar.

Tramos en fotogramas, con los dos extremos incluidos. Ángulos en pantalla: 0° es la derecha, en sentido horario.

Con `baja`, el haz gira como el de un faro: `desde` y `hasta` son hacia dónde mira la lente vista desde arriba (0° a la
derecha, 90° al fondo, -90° hacia la cámara) y `baja`, lo que cae hacia el agua. La lente gira siempre a la misma
velocidad, también antes y después del `barrido`.
"""
from collections import namedtuple

# Dónde está fija la linterna en la lámina de 1920×1080, en cada toma.
LINTERNA = {"entrada": (321, 270), "cierre": (1446, 236)}

OBLIGATORIAS = {"toma", "linterna", "barrido", "haz", "ola"}
OPCIONALES = {"apaga", "anochece", "gaviotas"}

DERIVA = 0.03  # grados por fotograma a los que tiende el haz tras el barrido
ARRANQUE = 15  # fotogramas que tarda, más o menos, en llegar a esa deriva
OLA_LLENA = (0.45, 0.55)  # parte del tramo de la ola en que llena el cuadro ella sola
OLA_MINIMA = 10  # más corta, puede no haber fotograma de cuadro lleno
GAVIOTAS_MINIMO = 60  # más corto, las gaviotas pasan como un rayo
BAJA_MAXIMA = 27  # `baja` más `medio`, en grados: con más, el haz que gira cruza la galería

# De 0 a 1 todos, menos `angulo`, `medio` y `baja`, en grados; `baja` es None si el haz no gira. `ola`: parte hecha de su tramo, o None fuera de él;
# `ola_delante` y `ola_detras`: camino hecho por cada borde.
Valores = namedtuple("Valores", "linterna haz angulo medio baja noche ola ola_delante ola_detras camara")


def suave(x):
    """De 0 a 1 sin tirones: arranca y llega parado."""
    x = min(max(x, 0.0), 1.0)
    return x * x * x * (10 - 15 * x + 6 * x * x)


def avance(tramo, n):
    return (n - tramo[0]) / (tramo[1] - tramo[0])


def _numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def comprobar(plano):
    """Los `tiempos` del Plano, o ValueError con lo que está mal."""
    tiempos, ultimo = plano["tiempos"], plano["frames"] - 1
    faltan, sobran = OBLIGATORIAS - tiempos.keys(), tiempos.keys() - OBLIGATORIAS - OPCIONALES
    if faltan or sobran:
        raise ValueError(f"tiempos: faltan {sorted(faltan)} y sobran {sorted(sobran)}")
    if tiempos["toma"] not in LINTERNA:
        raise ValueError(f"tiempos: toma {tiempos['toma']!r} no es una de {sorted(LINTERNA)}")
    for clave in sorted(tiempos.keys() - {"toma", "haz"}):
        tramo = tiempos[clave]
        if not (isinstance(tramo, list) and len(tramo) == 2 and all(type(x) is int for x in tramo)
                and 0 <= tramo[0] < tramo[1] <= ultimo):
            raise ValueError(f"tiempos: {clave} es {tramo!r} y tiene que ser [primero, último], entre 0 y {ultimo}")
    if tiempos["ola"][1] - tiempos["ola"][0] < OLA_MINIMA:
        raise ValueError(f"tiempos: ola es {tiempos['ola']} y necesita {OLA_MINIMA} fotogramas o más")
    # El vídeo está al final de `entrada` y al principio de `cierre`: fuera de la ola no puede volver a verse el faro.
    if tiempos["toma"] == "entrada" and tiempos["ola"][1] != ultimo:
        raise ValueError(f"tiempos: ola es {tiempos['ola']} y en entrada tiene que acabar en el {ultimo}")
    if tiempos["toma"] == "cierre" and tiempos["ola"][0] != 0:
        raise ValueError(f"tiempos: ola es {tiempos['ola']} y en cierre tiene que empezar en el 0")
    if "gaviotas" in tiempos:
        if tiempos["toma"] != "cierre":
            raise ValueError(f"tiempos: gaviotas solo las hay en cierre, no en {tiempos['toma']}")
        if tiempos["gaviotas"][1] - tiempos["gaviotas"][0] < GAVIOTAS_MINIMO:
            raise ValueError(f"tiempos: gaviotas es {tiempos['gaviotas']} y necesita {GAVIOTAS_MINIMO} fotogramas o más")
    if "apaga" in tiempos and tiempos["apaga"][0] < tiempos["barrido"][1]:
        raise ValueError(f"tiempos: apaga es {tiempos['apaga']} y empieza antes de acabar el barrido")
    haz = tiempos["haz"]
    if not (isinstance(haz, dict) and haz.keys() - {"baja"} == {"desde", "hasta", "medio"} and all(map(_numero, haz.values()))):
        raise ValueError(f"tiempos: haz es {haz!r} y tiene que llevar desde, hasta y medio, y si gira también baja, en grados")
    if not 0 < haz["medio"] < 45 or haz["desde"] == haz["hasta"]:
        raise ValueError(f"tiempos: haz es {haz!r}: medio va entre 0 y 45, y desde no es hasta")
    if "baja" in haz:
        if tiempos["toma"] != "entrada":
            raise ValueError(f"tiempos: baja solo la hay en entrada, no en {tiempos['toma']}")
        if not (haz["baja"] > 0 and haz["baja"] + haz["medio"] <= BAJA_MAXIMA):
            raise ValueError(f"tiempos: haz es {haz!r}: baja va por encima de 0 y, con medio, no pasa de {BAJA_MAXIMA}")
        if "apaga" not in tiempos:
            raise ValueError("tiempos: con baja el haz gira sin pararse y necesita apaga")
    return tiempos


def valores(plano, n):
    t = comprobar(plano)
    haz, giro = t["haz"], t["haz"]["hasta"] - t["haz"]["desde"]
    despues = max(0, n - t["barrido"][1])
    deriva = DERIVA * despues * despues / (despues + ARRANQUE)
    if "baja" in haz:
        angulo = haz["desde"] + giro * avance(t["barrido"], n)
    else:
        angulo = haz["desde"] + giro * suave(avance(t["barrido"], n)) + (deriva if giro > 0 else -deriva)
    linterna = suave(avance(t["linterna"], n))
    ola = avance(t["ola"], n)
    return Valores(
        linterna=linterna,
        haz=linterna * linterna * (1 - suave(avance(t["apaga"], n)) if "apaga" in t else 1),
        angulo=angulo,
        medio=haz["medio"],
        baja=haz.get("baja"),
        noche=suave(avance(t["anochece"], n)) if "anochece" in t else 1.0,
        ola=ola if 0 <= ola <= 1 else None,
        ola_delante=suave(ola / OLA_LLENA[0]),
        ola_detras=suave((ola - OLA_LLENA[1]) / (1 - OLA_LLENA[1])),
        camara=n / (plano["frames"] - 1),
    )
