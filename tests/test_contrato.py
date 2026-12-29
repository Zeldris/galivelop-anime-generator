"""`gvag encargo` y `gvag entrega`: cada regla, con su motivo."""
import contextlib
import copy
import hashlib
import io
import json
import os
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from gvag import cli, contrato, tandas  # noqa: E402
from gvag.config import Fallo  # noqa: E402

PLANO = {"id": "uno", "para": "la web", "que_se_ve": "una luz", "sensacion": "calma", "frames": 3, "fps": 12,
         "size": [8, 6], "background": "opaque", "duracion_cerrada": True}
ENCARGO = {"schema": "gvag.encargo/1", "para": "una prueba", "marca": {"nombre": "Galivelop"}, "planos": [PLANO]}
FICHA = {
    "schema": "gvag.entrega/1", "escena": "demo", "plano": "uno", "motor": {"version": "1", "controlador": "vulkan"},
    "huella": "0123456789ab", "nivel": "estable", "valores": {"porcentaje": 100, "muestras": 16}, "semilla": 1,
    "size": [8, 6], "fps": 12, "frames": 3, "background": "opaque", "tiempos": {}, "segundos_por_fotograma": None,
    "carpeta": "entregas/demo/uno/estable-0123456789ab", "capas": {"plano": {"desde": 0, "hasta": 2, "color": "RGB"}},
    "video": "video.mp4", "montaje": {"orden": ["plano"], "alfa": "recto", "mezcla": "sRGB"}, "zonas": [],
    "medidas": {}, "sumas_sha256": "0" * 64, "origen": ["propio"],
}


PERSONA = "lo que se ve, «prohibido» incluido (lo mira una persona)"


def png(ancho=8, alto=6, color=2, gris=0):
    canales = {0: 1, 2: 3, 6: 4}[color]

    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))

    filas = (b"\0" + bytes([gris]) * (ancho * canales)) * alto
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, color, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(filas)) + trozo(b"IEND", b""))


def con(base, **cambios):
    """Copia de `base` con claves cambiadas; `None` la quita."""
    nuevo = copy.deepcopy(base)
    for clave, valor in cambios.items():
        if valor is None:
            del nuevo[clave]
        else:
            nuevo[clave] = valor
    return nuevo


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gvag-contrato-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def archivo(self, nombre, contenido):
        ruta = self.tmp / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(contenido, bytes):
            ruta.write_bytes(contenido)
        else:
            ruta.write_text(contenido if isinstance(contenido, str) else json.dumps(contenido), encoding="utf-8")
        return str(ruta)

    def falla(self, funcion, *args, motivos=()):
        with self.assertRaises(Fallo) as e:
            funcion(*args)
        for motivo in motivos:
            self.assertIn(motivo, str(e.exception))
        return str(e.exception)


class Encargo(Base):
    def malo(self, datos, *motivos):
        return self.falla(contrato.encargo, self.archivo("e.json", datos), motivos=motivos)

    def plano(self, *motivos, **cambios):
        return self.malo(con(ENCARGO, planos=[con(PLANO, **cambios)]), *motivos)

    def test_bueno_una_linea_por_plano_y_aviso(self):
        datos = con(ENCARGO, fecha="2027-01-02", planos=[PLANO, con(PLANO, id="dos", duracion_cerrada=False)])
        lineas = contrato.encargo(self.archivo("e.json", datos))
        self.assertEqual(lineas[0], "uno: 8x6, 3 fotogramas a 12 fps (0.25 s), opaque")
        self.assertEqual(len(lineas), 3)
        self.assertIn("aviso: dos lleva duracion_cerrada false", lineas[2])

    def test_el_del_repo_pasa(self):
        self.assertEqual(len(contrato.encargo(str(REPO / "encargos" / "P-m0jhh7.json"))), 2)

    def test_lectura(self):
        self.falla(contrato.encargo, str(self.tmp / "no.json"), motivos=["no existe el archivo"])
        self.malo(b"\xff\xfe{", "no es UTF-8")
        self.malo('{"a": ', "el JSON está roto")
        self.malo("[" * 100000, "el JSON está roto")
        self.malo('{"a": NaN}', "NaN no es un número")
        self.malo('{"a": -Infinity}', "-Infinity no es un número")
        self.malo('{"a": 1e999}', "1e999 no es un número")
        self.malo("[]", "formato desconocido")

    def test_clave_repetida_y_los_demas_fallos_a_la_vez(self):
        texto = json.dumps(con(ENCARGO, sobra=1)).replace('"para": "una prueba"', '"para": "a", "para": "b"')
        self.malo(texto, "la clave «para» está repetida", "clave desconocida «sobra»")

    def test_markdown(self):
        bloque = f"```json\n{json.dumps(ENCARGO)}\n```\n"
        for texto in (f"# Petición\n\n{bloque}\nGracias.", bloque.replace("\n", "\r\n"), f"```sh\nls\n```\n{bloque}"):
            self.assertEqual(len(contrato.encargo(self.archivo("p.md", texto))), 1)
        self.malo("# Petición sin nada", "único bloque ```json, y hay 0")
        self.malo(bloque + bloque, "y hay 2")
        self.malo(f"````markdown\n{bloque}````\n", "y hay 0")
        self.malo("```json\n{}\n", "no se cierra")

    def test_la_entrada(self):
        crudo = io.BytesIO(json.dumps(ENCARGO).encode())
        with mock.patch.object(sys, "stdin", mock.Mock(buffer=crudo)):
            self.assertEqual(len(contrato.encargo("-")), 1)

    def test_markdown_con_codigo_en_linea_de_tres_comillas(self):
        texto = f"```a``` es código en línea\n\n```json\n{json.dumps(ENCARGO)}\n```\n"
        self.assertEqual(len(contrato.encargo(self.archivo("p.md", texto))), 1)

    def test_carpeta_tuberia_y_entrada_cerrada(self):
        self.falla(contrato.encargo, str(self.tmp), motivos=["es una carpeta, no un archivo"])
        lee, escribe = os.pipe()
        self.addCleanup(os.close, lee)
        os.write(escribe, json.dumps(ENCARGO).encode())
        os.close(escribe)
        self.assertEqual(len(contrato.encargo(f"/dev/fd/{lee}")), 1)
        with mock.patch.object(sys, "stdin", None):
            self.falla(contrato.encargo, "-", motivos=["está cerrada"])

    def test_nombre_de_zona_de_una_linea(self):
        zona = {"nombre": "a\nb", "caja": [0, 0, 2, 2], "tramo": [0, 1], "maximo": 1}
        self.plano("tiene que ser de una línea", zonas=[zona])

    def test_formato(self):
        self.malo(con(ENCARGO, schema=None), "se admite: gvag.encargo/1")
        self.malo(con(ENCARGO, schema="gvag.encargo/2"), "se admite: gvag.encargo/1")
        self.malo(con(ENCARGO, schema=["x"]), "formato desconocido")
        self.malo(FICHA, "es una Entrega y aquí va un Encargo")

    def test_esquema_con_todos_los_fallos_y_sin_petar(self):
        self.plano("planos[0].size: tiene que ser una lista", "planos[0].fps: tiene que ser un entero",
                   size=8, fps="12")

    def test_un_nombre_con_salto_de_linea_no_parte_el_fallo(self):
        salida = self.plano("a\\nb", **{"a\nb": 1})
        self.assertEqual(salida.count("\n"), 0, salida)

    def test_repetidos(self):
        self.malo(con(ENCARGO, planos=[PLANO, PLANO]), "el id «uno» está repetido")
        zona = {"nombre": "n", "caja": [0, 0, 2, 2], "tramo": [0, 1], "maximo": 40}
        self.plano("la zona «n» está repetido", zonas=[zona, zona])
        self.plano("la capa «a» está repetido", capas=[{"nombre": "a", "que": "x"}] * 2)

    def test_tramos(self):
        for tramo in ([2, 1], [0, 3]):
            zona = {"nombre": "n", "caja": [0, 0, 2, 2], "tramo": tramo, "maximo": 40}
            self.plano(f"planos[0].zonas[0]: el tramo {tramo}", zonas=[zona])
            self.plano(f"planos[0].marcas[0]: el tramo {tramo}", marcas=[{"tramo": tramo, "que": "x"}])
            self.plano(f"planos[0].capas[0]: el tramo {tramo}", capas=[{"nombre": "a", "que": "x", "tramo": tramo}])

    def test_cajas(self):
        for caja in ([2, 0, 2, 2], [0, 2, 2, 2], [0, 0, 9, 2], [0, 0, 2, 7], [3, 0, 2, 2]):
            self.plano("no vacía y dentro de 8x6", zonas=[{"nombre": "n", "caja": caja, "tramo": [0, 1], "maximo": 1}])

    def test_fecha(self):
        self.malo(con(ENCARGO, fecha="2027-02-30"), "no es una fecha real")


class Entrega(Base):
    def montar(self, sumas=None, nombre="uno.json", pngs=None, **cambios):
        """Escribe la carpeta, las sumas y la Ficha; devuelve la ruta de la Ficha."""
        ficha = con(FICHA, **cambios)
        self.carpeta = self.tmp / "carpeta"
        shutil.rmtree(self.carpeta, True)
        contenidos = {"video.mp4": b"video"}
        for capa, datos in ficha["capas"].items():
            color = contrato.COLOR[datos["color"]]
            for n in range(datos["desde"], datos["hasta"] + 1):
                contenidos[f"{capa}/{n:04d}.png"] = png(*ficha["size"], color, gris=n)
        contenidos.update(pngs or {})
        for rel, datos in contenidos.items():
            self.archivo(f"carpeta/{rel}", datos)
        if sumas is None:
            sumas = "".join(f"{hashlib.sha256(d).hexdigest()}  {r}\n" for r, d in sorted(contenidos.items()))
        self.sumas = sumas
        self.archivo("ficha/uno.sha256", sumas)
        ficha["sumas_sha256"] = ficha["sumas_sha256"] if "sumas_sha256" in cambios else \
            hashlib.sha256(sumas.encode()).hexdigest()
        return self.archivo(f"ficha/{nombre}", ficha)

    def encargo(self, **cambios):
        return self.archivo("encargo.json", con(ENCARGO, planos=[con(PLANO, **cambios)]))

    def mala(self, ficha, *motivos, encargo=None, carpeta=False):
        return self.falla(contrato.entrega, ficha, encargo, str(self.carpeta) if carpeta else None, motivos=motivos)

    def test_buena_con_encargo_y_carpeta(self):
        ficha = self.montar()
        self.archivo("carpeta/.trabajo/x", "resto")
        self.archivo("carpeta/sumas.sha256", self.sumas)
        lineas = contrato.entrega(ficha, self.encargo(), str(self.carpeta))
        self.assertEqual(lineas, ["uno: 3 fotogramas de 8x6, capas plano; cumple el Encargo; 4 archivos bien",
                                  f"Sin comprobar aquí: {PERSONA}."])

    def test_dice_lo_que_no_comprueba(self):
        ficha = self.montar(zonas=[{"nombre": "n", "caja": [0, 0, 8, 6], "tramo": [0, 2], "maximo": 1}])
        self.assertEqual(contrato.entrega(ficha)[1],
                         f"Sin comprobar aquí: los archivos (sin --carpeta), lo pedido (sin --encargo), {PERSONA}.")
        pedido = self.encargo(bucle=True, marcas=[{"tramo": [0, 1], "que": "x"}],
                              escrito=[{"donde": "a", "texto": "b"}],
                              zonas=[{"nombre": "n", "caja": [1, 1, 2, 2], "tramo": [0, 1], "maximo": 2}])
        self.assertEqual(contrato.entrega(ficha, pedido, str(self.carpeta))[1],
                         "Sin comprobar aquí: las marcas de tiempo, el bucle, la luz de las zonas, el texto escrito, "
                         f"{PERSONA}.")

    def test_ficha_contra_esquema(self):
        self.mala(self.montar(huella="x", sobra=1), "huella", "clave desconocida «sobra»")
        self.falla(contrato.entrega, self.encargo(), motivos=["es un Encargo y aquí va una Entrega"])

    def test_clave_repetida_en_la_ficha(self):
        ficha = self.montar(nombre="otro.json")
        texto = Path(ficha).read_text(encoding="utf-8").replace('"escena": ', '"escena": "x", "escena": ', 1)
        self.mala(self.archivo("ficha/otro.json", texto), "la clave «escena» está repetida", "tiene que llamarse")

    def test_nombre_de_la_ficha(self):
        self.mala(self.montar(nombre="otro.json"), "tiene que llamarse uno.json")

    def test_tramos_cajas_y_zonas_de_la_ficha(self):
        zona = {"nombre": "n", "caja": [0, 0, 9, 6], "tramo": [2, 3], "maximo": 1}
        self.mala(self.montar(zonas=[zona, zona]), "la zona «n» está repetido", "zonas[0]: el tramo [2, 3]",
                  "zonas[1]: la caja")
        ficha = self.montar(capas={"plano": {"desde": 0, "hasta": 3, "color": "RGB"}})
        self.mala(ficha, "capas.plano: el tramo [0, 3]")

    def test_sumas(self):
        ficha = self.montar()
        buenas = self.sumas
        self.mala(self.montar(sumas_sha256="a" * 64), "no es el «sumas_sha256»")
        Path(ficha).with_suffix(".sha256").unlink()
        self.mala(ficha, "faltan las sumas: no existe ")
        Path(ficha).with_suffix(".sha256").mkdir()
        self.mala(ficha, "faltan las sumas: ", "uno.sha256 no es un archivo")
        Path(ficha).with_suffix(".sha256").rmdir()
        h = "a" * 64
        for linea, motivo in (("corta  x", "mal formada"), (f"{h} video.mp4", "mal formada"), ("", "mal formada"),
                              (f"{h}  a\r", "mal formada"), (f"{h}  a\0", "mal formada"),
                              (f"{h}  /etc/passwd", "relativa y sin"), (f"{h}  plano/../../x", "relativa y sin"),
                              (f"{h}  video.mp4", "«video.mp4» está repetida")):
            self.mala(self.montar(sumas=buenas + linea + "\n"), "línea 5", motivo)

    def test_sumas_nombran_justo_lo_que_toca(self):
        lineas = self.montar() and self.sumas.splitlines(True)
        self.mala(self.montar(sumas="".join(lineas[2:])), "las sumas no nombran: plano: 0-1")
        extra = f"{'a' * 64}  plano/0003.png\n{'a' * 64}  otra.txt\n"
        self.mala(self.montar(sumas="".join(lineas) + extra), "las sumas nombran de más: plano: 3; otra.txt")

    def test_encargo_malo_se_dice_y_no_se_compara(self):
        salida = self.mala(self.montar(nombre="otro.json"), "Encargo: ", "clave desconocida «sobra»",
                           "tiene que llamarse", encargo=self.encargo(sobra=1, fps=24))
        self.assertNotIn("no cumple", salida)

    def test_cumple_lo_basico(self):
        self.mala(self.montar(), "«frames» es 3 y se pidió 4", "«fps» es 12 y se pidió 24",
                  "«size» es [8, 6] y se pidió [16, 6]", "«background» es opaque y se pidió transparent",
                  encargo=self.encargo(frames=4, fps=24, size=[16, 6], background="transparent"))
        self.mala(self.montar(), "no pide el Plano «uno»; pide: dos", encargo=self.encargo(id="dos"))

    def test_cumple_las_capas(self):
        rgb = {"desde": 0, "hasta": 2, "color": "RGB"}
        dos = {"fondo": rgb, "ola": {"desde": 1, "hasta": 2, "color": "RGBA"}}
        self.mala(self.montar(capas=dos), "va una sola, «plano», y hay fondo, ola", "falta la capa «plano»",
                  encargo=self.encargo())
        pedido = self.encargo(capas=[{"nombre": "fondo", "que": "x"}])  # la ola está de más, y vale
        self.assertIn("cumple el Encargo", contrato.entrega(self.montar(capas=dos), pedido)[0])
        self.mala(self.montar(capas=dos), "la capa «ola» va de 1 a 2 y se pidió de 0 a 2", "falta la capa «haz»",
                  encargo=self.encargo(capas=[{"nombre": "ola", "que": "x"}, {"nombre": "haz", "que": "x"}]))
        self.mala(self.montar(capas=dos), "se pidió de 0 a 1",
                  encargo=self.encargo(capas=[{"nombre": "ola", "que": "x", "tramo": [0, 1]}]))

    def test_cumple_las_zonas(self):
        pedida = {"nombre": "n", "caja": [2, 2, 4, 4], "tramo": [1, 1], "maximo": 40}
        pedido = self.encargo(zonas=[pedida])
        mejor = {"nombre": "n", "caja": [1, 1, 5, 5], "tramo": [0, 2], "maximo": 30}
        contrato.entrega(self.montar(zonas=[mejor]), pedido)
        self.mala(self.montar(), "la zona «n» no está en la Ficha", encargo=pedido)
        for caja in ([3, 2, 4, 4], [2, 3, 4, 4], [2, 2, 3, 4], [2, 2, 4, 3]):
            self.mala(self.montar(zonas=[dict(pedida, caja=caja)]), "no contiene la pedida", encargo=pedido)
        self.mala(self.montar(zonas=[dict(pedida, tramo=[2, 2])]), "no contiene el pedido", encargo=pedido)
        self.mala(self.montar(zonas=[dict(pedida, maximo=40.5)]), "admite 40.5 de luz", encargo=pedido)

    def test_color_segun_el_fondo(self):
        def capas(**colores):
            return {nombre: {"desde": 0, "hasta": 2, "color": color} for nombre, color in colores.items()}

        transparente = dict(background="transparent")
        ficha = self.montar(**transparente)
        self.mala(ficha, "capas.plano: con background transparent tiene que ser RGBA, y es RGB",
                  encargo=self.encargo(**transparente), carpeta=True)
        self.mala(self.montar(capas=capas(plano="gris"), **transparente), "tiene que ser RGBA, y es gris")
        self.mala(self.montar(capas=capas(haz="RGB"), **transparente), "capas.haz: con background transparent no puede")
        contrato.entrega(self.montar(capas=capas(plano="RGBA", mascara="gris"), **transparente))
        self.mala(self.montar(capas=capas(plano="RGBA")), "con background opaque tiene que ser RGB, y es RGBA")

    def test_la_carpeta_de_la_ficha(self):
        for carpeta in ("entregas/otra/uno/estable-0123456789ab", "entregas/demo/otro/estable-0123456789ab",
                        "entregas/demo/uno/alto-0123456789ab", "entregas/demo/uno/estable-000000000000"):
            self.mala(self.montar(carpeta=carpeta), "tiene que ser entregas/demo/uno/estable-0123456789ab")

    def test_miles_de_cifras_en_las_sumas(self):
        self.montar()
        nombre = f"plano/{'1' * 5000}.png"
        self.mala(self.montar(sumas=f"{self.sumas}{'a' * 64}  {nombre}\n"), f"las sumas nombran de más: {nombre}")

    def test_un_tramo_mal_no_hace_sobrar_sus_png(self):
        ficha = self.montar()
        datos = json.loads(Path(ficha).read_text(encoding="utf-8"))
        datos["capas"]["plano"]["hasta"] = 3
        self.archivo("ficha/uno.json", datos)
        salida = self.mala(ficha, "capas.plano: el tramo [0, 3]", carpeta=True)
        self.assertNotIn("de más", salida)
        self.assertNotIn("sobran", salida)

    def test_los_fallos_de_los_dos_archivos_a_la_vez(self):
        ficha = self.montar(nombre="otro.json")
        self.mala(ficha, "Encargo: no existe el archivo", "tiene que llamarse", encargo=str(self.tmp / "no.json"))
        self.mala(ficha, "Encargo: ", "el JSON está roto", "tiene que llamarse", encargo=self.archivo("roto", "{"))
        rota = self.archivo("rota.json", "{")
        self.mala(rota, "Encargo: ", "clave desconocida «sobra»", "rota.json: el JSON está roto",
                  encargo=self.encargo(sobra=1))

    @unittest.skipIf(os.geteuid() == 0, "root lee sin permisos")
    def test_sin_permiso_de_lectura_se_dice_con_los_demas(self):
        for rel, motivo in (("plano", "no se pueden leer (Permission denied)"), ("", "no se puede leer "),
                            ("sumas.sha256", "sumas.sha256: Permission denied")):
            ficha = self.montar(nombre="otro.json")
            self.archivo("carpeta/sumas.sha256", self.sumas)
            cerrada = self.carpeta / rel
            modo = cerrada.stat().st_mode
            cerrada.chmod(0o100 if not rel else 0)  # la raíz deja entrar, pero no listar
            try:
                self.mala(ficha, "tiene que llamarse", motivo, carpeta=True)
            finally:
                cerrada.chmod(modo)
        ficha = self.montar(nombre="otro.json")
        sumas = Path(ficha).with_name("uno.sha256")
        sumas.chmod(0)
        self.mala(ficha, "tiene que llamarse", "uno.sha256: Permission denied")
        for ruta, orden in ((self.encargo(), contrato.encargo), (ficha, contrato.entrega)):
            Path(ruta).chmod(0)
            self.falla(orden, ruta, motivos=[f"no se puede leer {ruta}: Permission denied"])

    def test_repite_el_aviso_de_la_duracion(self):
        lineas = contrato.entrega(self.montar(), self.encargo(duracion_cerrada=False))
        self.assertIn("aviso: uno lleva duracion_cerrada false", lineas[1])

    def test_archivos_que_faltan_rotos_o_cambiados(self):
        ficha = self.montar(frames=6, capas={"plano": {"desde": 0, "hasta": 5, "color": "RGB"}})
        plano = self.carpeta / "plano"
        (plano / "0000.png").unlink()
        (plano / "0001.png").unlink()
        (plano / "0002.png").write_bytes(png(gris=2)[:-3])
        (plano / "0003.png").write_bytes(png(gris=99))
        (plano / "0004.png").write_bytes(png(16, 6))
        (plano / "0005.png").write_bytes(png(color=6))
        (self.carpeta / "video.mp4").write_bytes(b"")
        salida = self.mala(ficha, "faltan: plano: 0-1", "no son un PNG entero: plano: 2", "no tienen su suma: plano: 3",
                           "son (ancho, alto, bits, color) (16, 6, 8, 2) y tienen que ser (8, 6, 8, 2): plano: 4",
                           "(8, 6, 8, 6) y tienen que ser (8, 6, 8, 2): plano: 5", "están vacíos: video.mp4",
                           carpeta=True)
        self.assertEqual(salida.count("\n"), 5, salida)

    def test_color_gris_y_rgba(self):
        capas = {"a": {"desde": 0, "hasta": 0, "color": "gris"}, "b": {"desde": 2, "hasta": 2, "color": "RGBA"}}
        ficha = self.montar(capas=capas)
        contrato.entrega(ficha, None, str(self.carpeta))

    def test_un_png_de_menos_de_26_bytes_con_su_firma(self):
        ficha = self.montar(pngs={"plano/0000.png": b"\x89PNG\r\n\x1a\n\0\0\0\0IEND\xaeB`\x82"})
        self.mala(ficha, "no son un PNG entero: plano: 0", carpeta=True)

    def test_sobra(self):
        ficha = self.montar()
        for rel in ("plano/0003.png", "plano/.oculto", "plano/dentro/x", "suelto.txt", "otra/0000.png"):
            self.archivo(f"carpeta/{rel}", "x")
        salida = self.mala(ficha, "sobran: ", "plano: 3", "plano/.oculto", "plano/dentro", "suelto.txt", "otra",
                           carpeta=True)
        self.assertEqual(salida.count("\n"), 0, salida)

    def test_una_capa_que_es_un_archivo(self):
        ficha = self.montar()
        shutil.rmtree(self.carpeta / "plano")
        self.archivo("carpeta/plano", "x")
        self.mala(ficha, "faltan: plano: 0-2", "sobran: plano", carpeta=True)

    def test_sin_carpeta_ni_sumas(self):
        ficha = self.montar()
        shutil.rmtree(self.carpeta)
        self.mala(ficha, "no existe la carpeta", carpeta=True)
        ficha = self.montar()
        Path(ficha).with_suffix(".sha256").unlink()
        (self.carpeta / "plano" / "0000.png").unlink()
        self.mala(ficha, "faltan las sumas", "faltan: plano: 0", carpeta=True)

    def test_copia_de_las_sumas_distinta(self):
        ficha = self.montar()
        self.archivo("carpeta/sumas.sha256", "otra cosa\n")
        self.mala(ficha, "no es igual que las sumas", carpeta=True)

    def test_un_enlace_no_saca_de_la_carpeta(self):
        fuera = self.tmp / "fuera"
        for rel in ("plano/0000.png", "plano", "video.mp4", "sumas.sha256"):
            ficha = self.montar()
            shutil.rmtree(fuera, True)
            fuera.mkdir()
            dentro, destino = self.carpeta / rel, fuera / "x"
            if rel == "sumas.sha256":
                destino.write_text(self.sumas)
            else:
                dentro.rename(destino)
            dentro.symlink_to(destino)
            abiertos, abrir = [], io.open

            def espia(ruta, *a, **k):
                abiertos.append(os.path.realpath(ruta))
                return abrir(ruta, *a, **k)

            with mock.patch("builtins.open", espia), mock.patch("io.open", espia):
                self.mala(ficha, "no es igual" if rel == "sumas.sha256" else "por un enlace simbólico", carpeta=True)
            self.assertEqual([r for r in abiertos if r.startswith(str(fuera))], [], rel)

    def test_la_carpeta_puede_ser_un_enlace_y_dentro_tambien(self):
        ficha = self.montar()
        plano = self.carpeta / "plano"
        (plano / "0000.png").rename(self.carpeta / "cero")
        (plano / "0000.png").symlink_to("../cero")
        (self.tmp / "enlace").symlink_to(self.carpeta)
        salida = self.falla(contrato.entrega, ficha, None, str(self.tmp / "enlace"), motivos=["sobran: cero"])
        self.assertNotIn("enlace simbólico", salida)


class Ordenes(Base):
    def gvag(self, *args, entrada=None, **mas):
        entorno = {"PATH": os.environ["PATH"], "HOME": str(self.tmp / "sin-home"), **mas}
        return subprocess.run([sys.executable, str(REPO / "bin" / "gvag"), *args], env=entorno, cwd=self.tmp,
                              input=entrada, capture_output=True, text=True, timeout=60)

    def test_sin_configuracion(self):
        r = self.gvag("encargo", "-", entrada=json.dumps(ENCARGO))
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        self.assertIn("uno: 8x6", r.stdout)
        r = self.gvag("entrega", "no.json")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stderr, "gvag: no existe el archivo no.json\n")

    def test_una_terminal_sin_tildes(self):
        datos = con(ENCARGO, planos=[con(PLANO, duracion_cerrada=False)])
        r = self.gvag("encargo", "-", entrada=json.dumps(datos), PYTHONIOENCODING="ascii")
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        self.assertIn("la m\\xfasica", r.stdout)

    def test_cortar_no_habla_de_fotogramas(self):
        for orden, args in (("encargo", ["x"]), ("entrega", ["x"])):
            errores, salida = io.StringIO(), io.TextIOWrapper(io.BytesIO())
            with mock.patch.object(contrato, orden, side_effect=tandas.Cortado(signal.SIGINT)), \
                    mock.patch.object(tandas, "atender_senales"), mock.patch.object(sys, "stdout", salida), \
                    contextlib.redirect_stderr(errores):
                self.assertEqual(cli.main([orden, *args]), 130)
            self.assertEqual(errores.getvalue(), "gvag: cortado; no se ha comprobado entero\n")

    def test_cada_fallo_en_su_linea_de_stderr(self):
        r = self.gvag("encargo", "-", entrada=json.dumps(con(ENCARGO, a=1, b=2)))
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertEqual([linea[:6] for linea in r.stderr.splitlines()], ["gvag: "] * 2, r.stderr)


class Documento(Base):
    def test_los_ejemplos_pasan(self):
        texto = (REPO / "docs" / "contrato.md").read_text(encoding="utf-8")
        bloques = re.findall(r"^```json\n(.*?)^```$", texto, re.M | re.S)
        self.assertEqual(len(bloques), 2)
        web, tarkor = (json.loads(b)["planos"][0] for b in bloques)
        self.assertEqual((web["background"], web["bucle"]), ("transparent", True))
        self.assertEqual((tarkor["background"], tarkor["duracion_cerrada"], bool(tarkor["zonas"])),
                         ("opaque", False, True))
        for bloque in bloques:
            contrato.encargo(self.archivo("e.json", bloque))


if __name__ == "__main__":
    unittest.main()
