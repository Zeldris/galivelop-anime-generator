import fcntl
import json
import os
import struct
import unittest
import zlib

from dobles import ENTRADA, NIVEL, Entrega, png, requeridas


def con_fecha(datos, fecha):
    """El PNG con un `tEXt` tras el IHDR, como la fecha que apunta Blender."""
    texto = b"tEXtDate\0" + fecha.encode()
    return datos[:33] + struct.pack(">I", len(texto) - 4) + texto + struct.pack(">I", zlib.crc32(texto)) + datos[33:]


class SinOla(Entrega):
    """Un Plano sin `tiempos.ola`: su Render, en la capa `plano`."""

    def setUp(self):
        super().setUp()
        self.planos({"uno": ENTRADA})

    def ficha(self):
        return json.loads((self.entregas / "uno.json").read_text())

    def test_entrega_el_render_sin_blender(self):
        self.con_render()
        serie, = self.series(nivel="estable")
        salida = self.capas()
        destino = self.destino()
        self.assertEqual(self.apuntes("gvrun") + self.apuntes("tanda"), [])
        self.assertEqual(sorted(f.name for f in destino.iterdir()), ["plano", "sumas.sha256", "video.mp4"])
        self.assertEqual(self.pngs(destino / "plano"), self.pngs(serie))
        for rel, origen in [("video.mp4", "video.mp4"), *((f"plano/{n}", n) for n in self.pngs(serie))]:
            self.assertEqual((destino / rel).read_bytes(), (serie / origen).read_bytes(), rel)
        self.sumas_casan()
        self.assertEqual(len((destino / "sumas.sha256").read_text().splitlines()), 7)
        ficha = self.ficha()
        self.assertEqual(set(ficha), requeridas())
        self.assertEqual(ficha["capas"], {"plano": {"desde": 0, "hasta": 5, "color": "RGB"}})
        self.assertEqual(ficha["montaje"], {"orden": ["plano"], "alfa": "recto", "mezcla": "sRGB"})
        self.assertEqual((ficha["zonas"], ficha["background"], ficha["tiempos"]), ([], "opaque", {"a": 1}))
        self.assertEqual(ficha["carpeta"], f"entregas/demo/uno/{serie.name}")
        # El Blender de mentira pinta todos los fotogramas iguales.
        self.assertEqual(ficha["medidas"], {"repetidos": [1, 2, 3, 4, 5]})
        self.assertIn("son iguales que el anterior los fotogramas 1-5", salida)
        self.pasa_el_comprobador()

    def test_la_fecha_del_png_no_esconde_un_repetido(self):
        self.con_render()
        serie, = self.series(nivel="estable")
        for n in range(6):
            (serie / f"{n:04d}.png").write_bytes(con_fecha(png(64, 36, 2), f"10:00:0{n}"))
        self.assertIn("los fotogramas 1-5\n", self.capas())
        self.assertEqual(self.ficha()["medidas"], {"repetidos": [1, 2, 3, 4, 5]})

    def test_un_render_estropeado_despues_no_pisa_la_entrega(self):
        self.con_render()
        self.capas()
        antes = self.entregado()
        serie, = self.series(nivel="estable")
        (serie / "0002.png").write_bytes(png(8, 4, 2))
        self.no_capas("0002.png: es (ancho, alto, bits, color) (8, 4, 8, 2)")
        self.assertEqual(self.entregado(), antes)

    def test_un_origen_mal_escrito_no_se_entrega(self):
        self.con_render()
        for malo in ({}, "x", [], [""], ["  "], ["bien", 1]):
            with self.subTest(malo=malo):
                (self.entregas / "origen.json").write_text(json.dumps(malo))
                self.no_capas("origen.json: tiene que ser una lista de uno o más textos, no vacíos")
                self.assertFalse((self.salida / "entregas").exists())
                self.assertFalse((self.entregas / "uno.json").exists())

    def test_con_la_serie_en_uso_no_se_entrega(self):
        self.con_render()
        serie, = self.series(nivel="estable")
        with open(serie / "cerrojo", "r+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            self.no_capas("está en uso por otra orden")
        self.sin_entrega()

    def test_sin_sitio_no_se_entrega(self):
        self.con_render()
        lleno = "import shutil, types\nshutil.disk_usage = lambda donde: types.SimpleNamespace(free=0)"
        r = self.parcheado(lleno, "capas", "demo/uno", *NIVEL)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("no cabe: hacen falta", r.stderr)
        self.sin_entrega()

    def test_con_la_copia_de_la_escena_cambiada_no_se_entrega(self):
        self.con_render()
        serie, = self.series(nivel="estable")
        with open(serie / "escena" / "escena.py", "a") as f:
            f.write("# otra\n")
        self.no_capas("ha cambiado: no se usa")
        self.sin_entrega()

    def test_solo_avisa_de_los_repetidos(self):
        self.con_render()
        serie, = self.series(nivel="estable")
        for n, rojo in ((0, 1), (1, 2), (2, 3), (3, 3), (4, 4), (5, 4)):
            (serie / f"{n:04d}.png").write_bytes(png(64, 36, 2, rojo))
        self.assertIn("los fotogramas 3, 5\n", self.capas())
        self.assertEqual(self.ficha()["medidas"], {"repetidos": [3, 5]})

    def test_un_plano_transparente_va_en_rgba(self):
        self.planos({"uno": dict(ENTRADA, background="transparent")})
        self.con_render()
        self.capas()
        self.assertEqual(self.ficha()["capas"]["plano"]["color"], "RGBA")
        self.assertEqual(self.ficha()["background"], "transparent")
        self.sumas_casan()
        self.pasa_el_comprobador()

    def test_un_plano_de_un_fotograma_y_sin_tiempos(self):
        entrada = {k: v for k, v in ENTRADA.items() if k != "tiempos"}
        self.planos({"uno": dict(entrada, frames=1)})
        self.con_render()
        self.assertNotIn("Aviso", self.capas())
        ficha = self.ficha()
        self.assertEqual(ficha["capas"]["plano"], {"desde": 0, "hasta": 0, "color": "RGB"})
        self.assertEqual((ficha["tiempos"], ficha["medidas"]), ({}, {"repetidos": []}))

    def test_repetir_no_copia_nada(self):
        self.con_render()
        self.capas()
        antes, _ = self.entregado()
        (self.entregas / "uno.json").unlink()
        self.capas()
        despues, _ = self.entregado()
        del antes["sumas.sha256"], despues["sumas.sha256"]
        self.assertEqual(despues, antes)
        self.assertEqual(set(self.ficha()), requeridas())
        self.sumas_casan()

    def test_un_corte_a_mitad_de_copia_deja_la_entrega_sin_sumas(self):
        self.con_render()
        corte = ("from gvag import capas\nreal = capas._copiar\n"
                 "def cortar(origen, destino):\n"
                 "    if destino.name == '0003.png':\n"
                 "        destino.with_name('0003.parcial.png').write_bytes(b'medio')\n        os._exit(11)\n"
                 "    real(origen, destino)\n"
                 "capas._copiar = cortar")
        for hecha in (False, True):
            with self.subTest(hecha=hecha):
                if hecha:
                    self.capas()
                    (self.destino() / "plano" / "0003.png").unlink()
                r = self.parcheado(corte, "capas", "demo/uno", *NIVEL)
                self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
                self.assertFalse((self.destino() / "sumas.sha256").exists())
        self.capas()
        self.assertEqual(len(self.pngs(self.destino() / "plano")), 6)
        self.sumas_casan()

    def test_un_fotograma_de_otro_tamano_no_se_entrega(self):
        self.con_render()
        serie, = self.series(nivel="estable")
        (serie / "0002.png").write_bytes(png(8, 4, 2))
        error = self.no_capas("- 0002.png: es (ancho, alto, bits, color) (8, 4, 8, 2)")
        self.assertIn("no se escriben la Ficha ni las sumas", error)
        self.sin_entrega()

    def test_sin_video_no_se_entrega(self):
        self.con_render()
        serie, = self.series(nivel="estable")
        (serie / "video.mp4").unlink()
        self.no_capas("no está entero (falta el vídeo")
        self.sin_entrega()

    def test_sin_origen_no_se_entrega(self):
        self.con_render()
        (self.entregas / "origen.json").unlink()
        self.no_capas("origen.json: el origen y la licencia")
        self.assertFalse((self.salida / "entregas").exists())

    def test_unas_zonas_mal_escritas_paran_antes_de_sacar_nada(self):
        self.con_render()
        (self.escena / "zonas.json").write_text(json.dumps({"uno": []}))
        self.no_capas("tiene que ser una lista de zonas, no vacía")
        self.assertFalse((self.salida / "entregas").exists())
        self.sin_entrega()

    def test_unas_zonas_de_otro_plano_dejan_la_lista_vacia(self):
        self.planos({"uno": ENTRADA, "otro": ENTRADA})
        zona = {"nombre": "titulo", "caja": [8, 4, 40, 20], "tramo": [1, 3], "maximo": 100}
        (self.escena / "zonas.json").write_text(json.dumps({"otro": [zona]}))
        self.con_render()
        self.capas()
        self.assertEqual(self.ficha()["zonas"], [])


if __name__ == "__main__":
    unittest.main()
