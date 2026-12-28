import json
import os
import random
import shutil
import struct
import sys
import unittest
import zlib

from dobles import ENTRADA, ESCENA, REPO, Arbol

sys.path.insert(0, str(REPO))
from gvag import plano as p  # noqa: E402

FFMPEG = shutil.which("ffmpeg")
ANCHO, ALTO = [v * p.niveles()["previo"]["porcentaje"] // 100 for v in ENTRADA["size"]]
# Seis grises que suben de uno en uno: pasan todas las Medidas.
BUENOS = (100, 101, 102, 103, 104, 105)


def png(pixel, ancho=ANCHO, alto=ALTO):
    """RGB o RGBA; `pixel` es un color o una función (x, y) -> color."""
    de = pixel if callable(pixel) else lambda x, y: pixel
    crudo = b"".join(b"\0" + b"".join(bytes(de(x, y)) for x in range(ancho)) for y in range(alto))

    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))

    cabecera = struct.pack(">IIBBBBB", ancho, alto, 8, 2 if len(de(0, 0)) == 3 else 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", cabecera) + trozo(b"IDAT", zlib.compress(crudo)) + trozo(b"IEND", b"")


def grises(*niveles):
    return [png((v, v, v)) for v in niveles]


class Base(Arbol):
    def medidas_json(self, datos):
        (self.escena / "medidas.json").write_text(datos if isinstance(datos, str) else json.dumps(datos))

    def serie_con(self, fotogramas, plano="uno"):
        """La Serie en previo (6 fotogramas) con estos PNG, y el ffmpeg de verdad."""
        self.bien("previo", f"demo/{plano}")
        serie, = self.series(plano)
        for n, datos in enumerate(fotogramas):
            (serie / f"{n:04d}.png").write_bytes(datos)
        (self.tmp / "fakes" / "ffmpeg").unlink()
        return serie

    def medir(self, plano="uno"):
        r = self.gvag("medidas", f"demo/{plano}", "--nivel", "previo")
        return r.returncode, r.stdout, r.stderr

    def pasa(self, plano="uno"):
        codigo, salida, error = self.medir(plano)
        self.assertEqual(codigo, 0, salida + error)
        self.assertNotIn("MAL", salida)
        return salida

    def no_pasa(self, que, linea, plano="uno"):
        codigo, salida, error = self.medir(plano)
        self.assertIn(linea, salida, error)
        self.assertIn(f"no pasa las Medidas: {que}\n", error, salida)
        self.assertEqual(codigo, 1)

    def restos(self, serie):
        return [f.name for f in serie.glob("*.parcial*")]


# En el CI no se omite: allí lo instala `ciInstall`, y si falta tiene que fallar.
@unittest.skipUnless(os.environ.get("CI") or FFMPEG, "no hay ffmpeg en esta máquina")
class DeVerdad(Base):
    def test_una_serie_buena_pasa_y_no_deja_parciales(self):
        serie = self.serie_con(grises(*BUENOS))
        salida = self.pasa()
        self.assertIn(f"fotogramas: 6 a {ANCHO}x{ALTO}, 0 repetidos (límite 0): bien", salida)
        self.assertIn("saltos: máximo 1.00 (límite 30)", salida)
        self.assertIn("parpadeo: máximo 0.00", salida)
        self.assertIn("ruido: máximo 0.00", salida)
        self.assertNotIn("restos", salida)
        self.assertNotIn("bucle", salida)
        self.assertEqual(self.restos(serie), [])

    def test_fotogramas_repetidos_o_de_otro_tamano(self):
        serie = self.serie_con(grises(100, 101, 101, 102, 103, 104))
        self.no_pasa("fotogramas", "1 repetidos (límite 0), iguales al anterior: 2: MAL")
        (serie / "0003.png").write_bytes(png((0, 0, 0), ANCHO * 2, ALTO))
        self.no_pasa("fotogramas", f"1 de otro tamaño, 3 (el 3 es {ANCHO * 2}x{ALTO} y se esperaba {ANCHO}x{ALTO})")

    def test_un_repetido_excluido_pasa_y_solo_ese(self):
        serie = self.serie_con(grises(100, 100, 101, 102, 103, 104))
        self.medidas_json({"uno": {"excluidos": {"saltos": [[1, 1]]}}})  # lo de otra medida no lo excusa
        self.no_pasa("fotogramas", "1 repetidos (límite 0), iguales al anterior: 1: MAL")
        self.medidas_json({"uno": {"excluidos": {"repetidos": [[1, 1]]}}})
        self.assertIn("0 repetidos (límite 0); excluidos, 1: bien", self.pasa())
        (serie / "0004.png").write_bytes(grises(102)[0])
        self.no_pasa("fotogramas", "iguales al anterior: 4; excluidos, 1: MAL")

    def test_un_png_roto_por_dentro_falla(self):
        serie = self.serie_con(grises(*BUENOS))
        b = bytearray((serie / "0002.png").read_bytes())
        fin = b.index(b"IEND") - 8
        b[fin:fin + 4] = b"abcd"  # el CRC de IDAT
        (serie / "0002.png").write_bytes(bytes(b))
        self.falla("medidas.log", "medidas", "demo/uno", "--nivel", "previo")
        self.assertEqual(self.restos(serie), [])

    def test_un_salto_de_luz_y_el_tramo_que_lo_excusa(self):
        self.serie_con(grises(100, 101, 102, 140, 141, 142))
        self.no_pasa("saltos", "saltos: máximo 38.00 (límite 30), peor el 3: MAL")
        self.medidas_json({"uno": {"excluidos": {"saltos": [[3, 3]]}}})
        self.assertIn("saltos: máximo 1.00", self.pasa())

    def test_parpadeo(self):
        self.serie_con(grises(100, 102, 100, 103, 101, 104))
        self.no_pasa("parpadeo", "parpadeo: máximo 2.00 (límite 0.5)")
        self.medidas_json({"uno": {"limites": {"parpadeo": 2}}})
        self.pasa()

    def test_ruido(self):
        dado = random.Random(1)
        ruidosos = [png(lambda x, y: (max(0, min(255, round(dado.gauss(100 + n, 20)))),) * 3) for n in range(6)]
        self.serie_con(ruidosos)
        self.medidas_json({"uno": {"limites": {"saltos": 50, "parpadeo": 50}}})
        self.no_pasa("ruido", "(límite 3), peor el ")
        self.medidas_json({"uno": {"limites": {"saltos": 50, "parpadeo": 50, "ruido": 100}}})
        self.pasa()

    def test_restos_de_alfa_en_un_transparente(self):
        def con(alfa, n):
            return png(lambda x, y: (100 + n, 100, 100, alfa if (x, y) == (3, 3) else 255 if x < 8 else 0))

        serie = self.serie_con([con(8, n) for n in range(6)], plano="velo")
        self.medidas_json({"velo": {"limites": {"restos": 0}}})
        self.assertIn("restos: máximo 0.0000", self.pasa("velo"))
        (serie / "0004.png").write_bytes(con(7, 4))
        self.no_pasa("restos", f"restos: máximo {1 / (ANCHO * ALTO):.4f} (límite 0), peor el 4: MAL", plano="velo")

    def test_bucle_que_cierra_y_que_no(self):
        serie = self.serie_con(grises(100, 101, 102, 103, 102, 101))
        self.medidas_json({"uno": {"bucle": True}})
        self.assertIn("bucle: del 5 al 0 cambian 1.00 (límite 1.20", self.pasa())
        for n, datos in enumerate(grises(*BUENOS)):
            (serie / f"{n:04d}.png").write_bytes(datos)
        self.no_pasa("bucle", "bucle: del 5 al 0 cambian 5.00 (límite 1.20: 1.2 veces el mayor entre seguidos): MAL")
        (serie / "0005.png").write_bytes(grises(100)[0])
        self.no_pasa("fotogramas", "iguales al anterior: 0: MAL")

    def test_un_pico_de_un_solo_fotograma(self):
        self.serie_con(grises(100, 101, 102, 131, 102, 101))
        self.no_pasa("pico", "pico: máximo 29.00 (límite 10), peor el 3: MAL")
        self.medidas_json({"uno": {"excluidos": {"pico": [[3, 3]]}}})
        self.assertIn("pico: máximo 0.00", self.pasa())

    def test_el_primer_o_el_ultimo_fotograma_en_negro(self):
        self.serie_con(grises(0, 3, 4, 5, 6, 0))
        self.no_pasa("vacios", "vacios: 2 (límite 0), negros o sin nada: 0, 5: MAL")
        self.medidas_json({"uno": {"excluidos": {"vacios": [[0, 0], [5, 5]]}}})
        self.assertIn("vacios: 0 (límite 0); excluidos, 0, 5: bien", self.pasa())

    def test_un_transparente_sin_nada_que_ver(self):
        def con(alfa, n):
            return png(lambda x, y: (100 + n, 100, 100, alfa if x < 4 else 0))

        self.serie_con([con(0 if n == 2 else 255, n) for n in range(6)], plano="velo")
        self.no_pasa("vacios", "negros o sin nada: 2: MAL", plano="velo")


class SinFfmpeg(Base):
    def test_limpiar_borra_una_serie_medida(self):
        self.bien("previo", "demo/uno")
        serie, = self.series()
        self.falla("fallo de ffmpeg de prueba", "medidas", "demo/uno", "--nivel", "previo", GVAG_FFMPEG="falla")
        self.assertTrue((serie / "medidas.log").is_file())
        (serie / "medidas-luz.parcial.txt").write_text("a medias")  # lo que deja un corte a lo bruto
        (self.escena / "escena.py").write_text(ESCENA.replace("'1'", "'2'"))
        salida = self.bien("limpiar")
        self.assertNotIn("que gvag no escribe", salida)
        self.assertIn(f"{serie}: versión vieja", salida)

    def test_bucle_no_cambia_la_huella(self):
        self.bien("previo", "demo/uno")
        self.medidas_json({"uno": {"bucle": True}})
        self.bien("previo", "demo/uno")
        self.assertEqual(len(self.series()), 1)
        self.planos({"uno": dict(ENTRADA, bucle=True)})
        self.falla("planos.json, «uno»: claves desconocidas: bucle", "medidas", "demo/uno")

    def test_faltar_un_fotograma_es_fallo(self):
        self.bien("previo", "demo/uno")
        serie, = self.series()
        (serie / "0004.png").unlink()
        self.falla("faltan en previo los fotogramas 4 de demo/uno: bin/gvag previo demo/uno",
                   "medidas", "demo/uno", "--nivel", "previo")

    def test_si_ffmpeg_falla_no_quedan_parciales(self):
        self.bien("previo", "demo/uno")
        serie, = self.series()
        self.falla("fallo de ffmpeg de prueba", "medidas", "demo/uno", "--nivel", "previo", GVAG_FFMPEG="falla")
        self.assertEqual(self.restos(serie), [])
        self.assertEqual(self.apuntes("gvrun")[-1]["recurso"], "cpu")

    def test_un_medidas_json_mal_escrito_dice_que_falla(self):
        casos = (([], "tiene que ser un objeto"), ({"otro": {}}, "no tiene el plano «otro»"),
                 ({"uno": {"sobra": 1}}, "claves desconocidas: sobra"),
                 ({"uno": {"limites": {"brillo": 1}}}, "límites desconocidos: brillo"),
                 ({"uno": {"limites": {"ruido": -1}}}, "el límite «ruido»"),
                 ({"uno": {"excluidos": [[3, 3]]}}, "«excluidos» tiene que ser un objeto"),
                 ({"uno": {"excluidos": {"ruido": [[1, 1]]}}}, "no admite ruido"),
                 ({"uno": {"excluidos": {"repetidos": [[3, 6]]}}}, "«repetidos»: tiene que ser una lista"))
        for datos, motivo in casos:
            with self.subTest(motivo=motivo):
                self.medidas_json(datos)
                self.falla(motivo, "medidas", "demo/uno", "--nivel", "previo")

    def test_bucle_tiene_que_ser_true_o_false(self):
        self.medidas_json({"uno": {"bucle": 1}})
        self.falla("«bucle» tiene que ser true o false", "medidas", "demo/uno")

    def test_medidas_json_no_entra_en_la_huella(self):
        antes = self.bien("previo", "demo/uno")
        self.medidas_json({"uno": {}})
        self.assertEqual(self.bien("previo", "demo/uno").splitlines()[-1], antes.splitlines()[-1])
        self.assertEqual(len(self.series()), 1)


if __name__ == "__main__":
    unittest.main()
