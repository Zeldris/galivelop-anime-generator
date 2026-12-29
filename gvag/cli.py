"""Las órdenes."""
import argparse
import re
import sys

from . import biblioteca
from . import capas
from . import contrato
from . import hoja
from . import limpieza
from . import marcador
from . import medidas
from . import plano as p
from . import tandas
from . import zona
from .config import Fallo, cargar, comprobar_montaje
from .serie import Serie

SEGUNDOS_POR_TANDA = 300
NIVEL = "alto"  # sin --nivel
SUELTOS_SIN_SIES = 5  # fotogramas por Serie en estable y alto


def _pedir(serie, numeros, tanda, video=False):
    """Saca los fotogramas que falten (y el vídeo) con la Serie en exclusiva."""
    pendientes = len(set(numeros) - serie.hechos())
    comprobar_montaje(serie.cfg)
    serie.comprobar_sitio(pendientes)
    with serie.en_uso() as cerrojo:
        serie.preparar()
        tandas.renderizar(serie, numeros, tanda, cerrojo)
        if video:
            tandas.hacer_video(serie, cerrojo)


def _en_rango(plano, numeros):
    for n in numeros:
        if not 0 <= n < plano.frames:
            raise Fallo(f"fotograma {n} fuera de rango: {plano.id} va de 0 a {plano.frames - 1}")


def _faltan_sies(serie):
    """Los síes que le faltan a esta Serie para un Render, con las órdenes que los dan."""
    plano, nivel = serie.plano, serie.nivel
    opcion = "" if nivel == NIVEL else f" --nivel {nivel}"
    faltan = []
    estado = p.si_previo(plano)
    if estado != "válido":
        faltan.append(f"el sí del Previo ({estado}): bin/gvag previo {plano.id} y, con el sí de la persona, "
                      f"bin/gvag aprobar {plano.id} previo")
    estado = p.si_fotograma(plano, nivel, serie.huella)
    if estado != "válido":
        faltan.append(f"el sí del fotograma en {nivel} ({estado}): bin/gvag fotograma {plano.id} <n>{opcion} y, con "
                      f"el sí de la persona, bin/gvag aprobar {plano.id} fotograma <n>{opcion}")
    return "\n".join("- " + f for f in faltan)


def _comprobar_tope(serie, numeros):
    """Sin los dos síes, los fotogramas sueltos no pueden acabar siendo un Render."""
    faltan = _faltan_sies(serie)
    hechos = serie.hechos()
    tope = max(1, min(SUELTOS_SIN_SIES, serie.plano.frames - 1))
    if faltan and len(hechos | set(numeros)) > tope:
        raise Fallo(f"sin los dos síes, {serie.plano.id} admite {tope} fotogramas sueltos en {serie.nivel}, y con los "
                    f"{len(hechos)} ya hechos serían {len(hechos | set(numeros))}; falta:\n{faltan}")


def o_fotograma(cfg, plano, a):
    _en_rango(plano, a.n)
    serie = Serie(cfg, plano, a.nivel)
    if a.nivel != "previo":
        _comprobar_tope(serie, a.n)
    _pedir(serie, a.n, a.tanda)
    for n in sorted(set(a.n)):
        print(serie.fotograma(n))


def o_previo(cfg, plano, a):
    serie = Serie(cfg, plano, "previo")
    _pedir(serie, range(plano.frames), a.tanda, video=True)
    print(f"Previo de {plano.id}: {serie.video}")


def o_render(cfg, plano, a):
    if a.nivel == "previo":
        raise Fallo(f"`render` no hace el Nivel previo: usa bin/gvag previo {plano.id}")
    serie = Serie(cfg, plano, a.nivel)
    faltan = _faltan_sies(serie)
    if faltan:
        raise Fallo(f"no se hace el Render; falta:\n{faltan}")
    _pedir(serie, range(plano.frames), a.tanda, video=True)
    print(f"Render de {plano.id} en {a.nivel}: {serie.ruta}\nVídeo: {serie.video}")


def o_capas(cfg, plano, a):
    if a.nivel == "previo":
        raise Fallo("las capas salen de un Render: `estable` o `alto`")
    serie = Serie(cfg, plano, a.nivel)
    faltan = _faltan_sies(serie)
    if faltan:
        raise Fallo(f"no se sacan las capas; falta:\n{faltan}")
    capas.hacer(serie, a.tanda)


def o_hoja(cfg, plano, a):
    _en_rango(plano, a.n)
    print(hoja.hacer(Serie(cfg, plano, a.nivel), a.n, a.zona))


def o_zona(cfg, plano, a):
    zona.medir(Serie(cfg, plano, a.nivel))


def o_medidas(cfg, plano, a):
    medidas.medir(Serie(cfg, plano, a.nivel))


def _apuntar(serie, comprobar, que, **si):
    comprobar()  # antes del cerrojo, que crearía la carpeta
    with serie.en_uso():
        comprobar()
        serie.marcar_si(que)
        return p.apuntar_si(serie.plano, que, serie.huella, **si)


def o_aprobar(cfg, plano, a):
    if a.que == "previo":
        if a.n is not None or a.nivel is not None:
            raise Fallo("`aprobar <plano> previo` no lleva número ni --nivel")
        serie = Serie(cfg, plano, "previo")

        def comprobar():
            faltan = plano.frames - len(serie.hechos())
            if faltan:
                raise Fallo(f"el Previo de esta versión no está entero (faltan {faltan} en {serie.ruta}): "
                            f"bin/gvag previo {plano.id}")
            if not serie.video.is_file():
                raise Fallo(f"falta el vídeo del Previo, que es donde se juzga el movimiento ({serie.video}): "
                            f"bin/gvag previo {plano.id}")

        aprobado = serie.video
        ruta = _apuntar(serie, comprobar, "previo")
    else:
        if a.n is None:
            raise Fallo("falta el número: aprobar <plano> fotograma <n>")
        _en_rango(plano, [a.n])
        nivel = a.nivel or NIVEL
        if nivel == "previo":
            raise Fallo("el sí del fotograma es de `estable` o `alto`")
        serie = Serie(cfg, plano, nivel)
        aprobado = serie.fotograma(a.n)

        def comprobar():
            if a.n not in serie.hechos():
                raise Fallo(f"no existe {aprobado}: bin/gvag fotograma {plano.id} {a.n} --nivel {nivel}")

        ruta = _apuntar(serie, comprobar, "fotograma", n=a.n, nivel=nivel)
    print(f"apuntado en {ruta} el sí a {aprobado}")


def o_estado(cfg, plano, a):
    for nombre in [plano.id] if plano else p.todos():
        uno = plano or p.cargar(nombre)
        print(f"{uno.id}: {uno.frames} fotogramas; sí del Previo: {p.si_previo(uno)}")
        for nivel in p.niveles():
            serie = Serie(cfg, uno, nivel)
            hechos = len(serie.hechos())
            quedan = uno.frames - hechos
            s = serie.segundos()
            linea = f"  {nivel}: {hechos} hechos, {quedan} pendientes"
            if s is not None:
                linea += f"; {s:.2f} s por fotograma, faltan {s * quedan:.0f} s"
            if nivel != "previo":
                linea += f"; sí del fotograma: {p.si_fotograma(uno, nivel, serie.huella)}"
            if hechos:
                linea += f"; {serie.ruta}"
            print(linea)


def _mb(peso):
    return f"{peso / 1e6:.1f} MB"


def o_limpiar(cfg, _plano, a):
    sobran, quedan, ajenos = limpieza.mirar(cfg)
    codigo = limpieza.codigo(sobran)
    if a.borrar is not None:
        if not sobran:
            raise Fallo("no sobra nada: no hay qué borrar")
        if a.borrar != codigo:
            raise Fallo(f"el código {a.borrar} no es el de la lista de ahora: mírala con bin/gvag limpiar")
        limpieza.borrar(cfg, sobran)
        return
    for titulo, lista in (("Sobra", sobran), ("Se queda", quedan), ("Ajeno, no se toca", ajenos)):
        if lista:
            print(f"{titulo} ({_mb(sum(uno[1] for uno in lista))}):")
            for ruta, peso, cuantos, motivo in lista:
                print(f"  {ruta}: {motivo + ', ' if motivo else ''}{cuantos} archivos, {_mb(peso)}")
    if sobran:
        print(f"Para borrar lo que sobra, y solo eso: bin/gvag limpiar --borrar {codigo}")
    else:
        print("No sobra nada.")


def o_encargo(a):
    print("\n".join(contrato.encargo(a.archivo)))


def o_entrega(a):
    print("\n".join(contrato.entrega(a.ficha, a.encargo, a.carpeta)))


def o_biblioteca(a):
    print("\n".join(biblioteca.biblioteca()))


def o_bajar(cfg, _plano, a):
    biblioteca.bajar(cfg, a.id)


def o_marcador(a):
    marcador.marcador()


def o_apuntar(cfg, plano, a):
    marcador.apuntar(cfg, plano, a.nivel, a.tipo, a.trabajo, a.vueltas, a.nota)


def _segundos(texto):
    valor = float(texto)
    if not 0 <= valor <= 86400:
        raise argparse.ArgumentTypeError("entre 0 y 86400")
    return valor


def argumentos(argv):
    ap = argparse.ArgumentParser(prog="gvag", description="Planos de galivelop-anime-generator.")
    sub = ap.add_subparsers(dest="orden", required=True, metavar="orden")

    def orden(nombre, ayuda, funcion, tanda=False, plano=None):
        s = sub.add_parser(nombre, help=ayuda)
        s.add_argument("plano", help="<escena>/<plano>", nargs=plano)
        if tanda:
            s.add_argument("--tanda", type=_segundos, default=SEGUNDOS_POR_TANDA, help="segundos por tanda")
        s.set_defaults(funcion=funcion)
        return s

    s = orden("fotograma", "saca fotogramas sueltos", o_fotograma, tanda=True)
    s.add_argument("n", type=int, nargs="+")
    s.add_argument("--nivel", choices=list(p.niveles()), default=NIVEL)
    orden("previo", "todos los fotogramas en previo y un vídeo", o_previo, tanda=True)
    s = orden("render", "todos los fotogramas y un vídeo", o_render, tanda=True)
    s.add_argument("--nivel", choices=list(p.niveles()), default=NIVEL)
    s = orden("capas", "las capas de un Render aprobado, con su Ficha y sus sumas", o_capas, tanda=True)
    s.add_argument("--nivel", choices=list(p.niveles()), default=NIVEL)
    s = orden("hoja", "una imagen con los fotogramas ya hechos", o_hoja)
    s.add_argument("n", type=int, nargs="*")
    s.add_argument("--nivel", choices=list(p.niveles()), default=NIVEL)
    s.add_argument("--zona", action="store_true", help="dibuja las zonas del texto")
    s = orden("zona", "la luz de las zonas del texto", o_zona)
    s.add_argument("--nivel", choices=list(p.niveles()), default=NIVEL)
    s = orden("medidas", "las Medidas de una Serie entera", o_medidas)
    s.add_argument("--nivel", choices=list(p.niveles()), default=NIVEL)
    s = orden("aprobar", "apunta el sí de la persona", o_aprobar)
    s.add_argument("que", choices=["previo", "fotograma"])
    s.add_argument("n", type=int, nargs="?")
    s.add_argument("--nivel", choices=list(p.niveles()))
    orden("estado", "hechos, pendientes, tiempos y síes", o_estado, plano="?")
    s = sub.add_parser("limpiar", help="enseña las Series que sobran; las borra con su código")
    s.add_argument("--borrar", metavar="código")
    s.set_defaults(funcion=o_limpiar, plano=None)
    s = sub.add_parser("encargo", help="comprueba un Encargo (docs/contrato.md)")
    s.add_argument("archivo", help="JSON, o Markdown con un bloque ```json; «-» lee la entrada")
    s.set_defaults(funcion=o_encargo, sin_config=True)
    s = sub.add_parser("entrega", help="comprueba una Entrega (docs/contrato.md)")
    s.add_argument("ficha", help="<plano>.json, con <plano>.sha256 a su lado")
    s.add_argument("--encargo", metavar="archivo", help="el Encargo que tiene que cumplir")
    s.add_argument("--carpeta", metavar="carpeta", help="la de los PNG y el vídeo")
    s.set_defaults(funcion=o_entrega, sin_config=True)
    s = sub.add_parser("biblioteca", help="lista las piezas de biblioteca/ y comprueba sus licencias")
    s.set_defaults(funcion=o_biblioteca, sin_config=True, plano=None)
    s = s.add_subparsers(metavar="bajar").add_parser("bajar", help="baja los archivos de release a <salida>/descargas/")
    s.add_argument("id", nargs="?", help="una pieza; sin él, todas")
    s.set_defaults(funcion=o_bajar, sin_config=False)
    s = sub.add_parser("marcador", help="comprueba e imprime el Marcador; `marcador apuntar` escribe en él")
    s.set_defaults(funcion=o_marcador, sin_config=True, plano=None)
    s = s.add_subparsers(metavar="apuntar").add_parser("apuntar", help="añade o actualiza la fila de un Plano aprobado")
    s.add_argument("plano", help="<escena>/<plano>")
    s.add_argument("--tipo", required=True, help="tipo de pieza: entrada, cierre, bucle…")
    s.add_argument("--nivel", choices=list(p.niveles()), required=True)
    s.add_argument("--trabajo", metavar="horas")
    s.add_argument("--vueltas", metavar="n", help="Visionados hasta el sí")
    s.add_argument("--nota", metavar="1-10", help="solo la pone la persona")
    s.set_defaults(funcion=o_apuntar, sin_config=False)
    a, sueltos = ap.parse_known_args(argv)
    # Hasta Python 3.12, argparse no recoge los números puestos después de las opciones.
    if sueltos:
        if not (isinstance(getattr(a, "n", None), list) and all(re.fullmatch("-?[0-9]+", s) for s in sueltos)):
            ap.error(f"unrecognized arguments: {' '.join(sueltos)}")
        a.n += map(int, sueltos)
    return a


def main(argv=None):
    a = argumentos(argv)
    tandas.atender_senales()
    sin_config = getattr(a, "sin_config", False)
    try:
        if sin_config:  # las corre quien pide, en un equipo sin nada de esto
            sys.stdout.reconfigure(errors="backslashreplace")  # una terminal sin tildes no lo pone en rojo
            a.funcion(a)
        else:
            cfg = cargar()
            comprobar_montaje(cfg)
            a.funcion(cfg, p.cargar(a.plano) if a.plano else None, a)
    except Fallo as e:
        print(f"gvag: {e}", file=sys.stderr)
        return e.codigo
    except OSError as e:
        print(f"gvag: {e}", file=sys.stderr)
        return 1
    except tandas.Cortado as e:
        if sin_config:
            queda = "no se ha comprobado entero"
        elif a.orden == "limpiar":
            queda = "si una Serie quedó a medio borrar, se termina repitiendo bin/gvag limpiar"
        elif a.orden == "biblioteca":
            queda = "los archivos acabados se quedan"
        else:
            queda = "los fotogramas acabados se quedan"
        print(f"gvag: cortado; {queda}", file=sys.stderr)
        return 128 + e.sig
    return 0
