import json
import unittest
from unittest import mock

from dobles import ENTRADA, ESCENA, REPO, Arbol


class Sies(Arbol):
    def aprobar_ambos(self):
        self.bien("previo", "demo/uno")
        self.bien("aprobar", "demo/uno", "previo")
        self.bien("fotograma", "demo/uno", "3")
        self.bien("aprobar", "demo/uno", "fotograma", "3")

    def test_render_sin_los_sies(self):
        error = self.falla("el sí del Previo (falta)", "render", "demo/uno")
        self.assertIn("el sí del fotograma en alto (falta)", error)
        self.assertIn("bin/gvag aprobar demo/uno previo", error)
        self.assertEqual(self.apuntes("tanda"), [])
        self.bien("previo", "demo/uno")
        self.bien("aprobar", "demo/uno", "previo")
        error = self.falla("el sí del fotograma en alto (falta)", "render", "demo/uno")
        self.assertNotIn("Previo", error)

    def test_render_con_los_sies_no_repite_la_fija(self):
        self.aprobar_ambos()
        self.bien("render", "demo/uno")
        self.assertEqual(self.pedidos()[-1], [0, 1, 2, 4, 5])
        serie, = self.series(nivel="alto")
        self.assertTrue((serie / "video.mp4").exists())
        self.falla("el sí del fotograma en estable (falta)", "render", "demo/uno", "--nivel", "estable")
        self.falla("no hace el Nivel previo", "render", "demo/uno", "--nivel", "previo")

    def test_sin_los_sies_pocos_fotogramas_sueltos(self):
        todos = [str(n) for n in range(6)]
        for nivel in ("alto", "estable"):
            error = self.falla(f"admite 5 fotogramas sueltos en {nivel}", "fotograma", "demo/uno", *todos,
                               "--nivel", nivel)
            self.assertIn("el sí del Previo (falta)", error)
            self.assertIn("bin/gvag aprobar demo/uno previo", error)
            self.assertIn("bin/gvag aprobar demo/uno fotograma <n>", error)
        self.assertEqual(self.apuntes("tanda"), [])
        self.bien("fotograma", "demo/uno", *todos[:5], "0")
        self.falla("con los 5 ya hechos serían 6", "fotograma", "demo/uno", "5")
        self.bien("fotograma", "demo/uno", *todos, "--nivel", "previo")
        self.bien("previo", "demo/uno")
        self.bien("aprobar", "demo/uno", "previo")
        self.falla("el sí del fotograma en alto (falta)", "fotograma", "demo/uno", "5")
        self.bien("aprobar", "demo/uno", "fotograma", "3")
        self.bien("fotograma", "demo/uno", "5")

    def test_el_tope_de_sueltos_segun_el_plano(self):
        self.planos({"uno": dict(ENTRADA, frames=1), "dos": dict(ENTRADA, frames=2), "diez": dict(ENTRADA, frames=10)})
        self.bien("fotograma", "demo/uno", "0")
        self.falla("admite 1 fotogramas", "fotograma", "demo/dos", "0", "1")
        self.falla("admite 5 fotogramas", "fotograma", "demo/diez", *map(str, range(6)))

    def test_render_no_usa_otra_version_que_la_del_si(self):
        self.aprobar_ambos()
        antes = len(self.apuntes("render"))
        r = self.parcheado(f"""
mirar = plano.si_fotograma
def y_editar(*a):
    estado = mirar(*a)
    with open({str(self.escena / "escena.py")!r}, "a") as f:
        f.write("VERSION = 'sin aprobar'\\n")
    return estado
plano.si_fotograma = y_editar""", "render", "demo/uno")
        self.assertEqual({d["version"] for d in self.apuntes("render")[antes:]}, {"1"})
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_los_restos_no_cambian_la_version(self):
        self.aprobar_ambos()
        (self.escena / ".oculta").mkdir()
        (self.escena / "sub").mkdir()
        for resto in ("x.blend1", "x.blend32", "escena.py~", ".escena.py.swp", "aprobado.json.parcial", "sub/x.blend2",
                      ".oculta/x.py"):
            (self.escena / resto).write_text("x")
        salida = self.bien("estado", "demo/uno")
        self.assertIn("previo: 6 hechos", salida)
        self.assertIn("sí del fotograma: válido", salida)
        for propio in ("x.blend", "x.blend33"):
            (self.escena / propio).write_text("x")
            self.assertIn("sí del fotograma: caducado", self.bien("estado", "demo/uno"))
            (self.escena / propio).unlink()

    def test_aprobar_previo_pide_el_video_y_dice_que_aprueba(self):
        self.falla("el vídeo no salió", "previo", "demo/uno", GVAG_FFMPEG="falla")
        self.falla("falta el vídeo del Previo", "aprobar", "demo/uno", "previo")
        self.assertFalse((self.escena / "aprobado.json").exists())
        self.bien("previo", "demo/uno")
        self.assertIn(str(self.series()[0] / "video.mp4"), self.bien("aprobar", "demo/uno", "previo"))
        self.bien("fotograma", "demo/uno", "2")
        self.assertIn(str(self.series(nivel="alto")[0] / "0002.png"),
                      self.bien("aprobar", "demo/uno", "fotograma", "2"))

    def test_sies_caducados(self):
        self.aprobar_ambos()
        (self.escena / "escena.py").write_text(ESCENA + "# otra\n")
        error = self.falla("el sí del fotograma en alto (caducado)", "render", "demo/uno")
        self.assertNotIn("Previo", error)
        self.planos({"uno": dict(ENTRADA, tiempos={"a": 2})})
        self.falla("el sí del Previo (caducado)", "render", "demo/uno")

    def test_aprobar_pide_lo_aprobado_en_disco(self):
        self.falla("no está entero (faltan 6", "aprobar", "demo/uno", "previo")
        self.falla("no existe", "aprobar", "demo/uno", "fotograma", "0")
        self.bien("previo", "demo/uno")
        (self.escena / "escena.py").write_text(ESCENA + "# otra\n")
        self.falla("no está entero", "aprobar", "demo/uno", "previo")
        self.assertFalse((self.escena / "aprobado.json").exists())

    def test_formato_de_aprobado(self):
        self.aprobar_ambos()
        texto = (self.escena / "aprobado.json").read_text()
        datos = json.loads(texto)
        self.assertEqual(texto, json.dumps(datos, sort_keys=True, indent=2, ensure_ascii=False) + "\n")
        self.assertEqual(sorted(datos["uno"]["previo"]), ["entrada", "fecha", "huella"])
        self.assertEqual(sorted(datos["uno"]["fotograma"]["alto"]), ["fecha", "huella", "n"])


class Guardas(Arbol):
    def test_sin_montar_no_se_crea_nada(self):
        tarjeta = self.tmp / "tarjeta"
        tarjeta.mkdir()
        self.config(montaje=str(tarjeta), salida=str(tarjeta / "gvag"))
        for args in (("previo", "demo/uno"), ("fotograma", "demo/uno", "0"), ("estado",), ("limpiar",),
                     ("aprobar", "demo/uno", "previo"), ("render", "demo/uno")):
            self.falla("no está montado", *args)
        self.assertEqual(list(tarjeta.iterdir()), [])
        self.assertEqual(self.apuntes("gvrun"), [])

    def test_salida_fuera_del_montaje(self):
        self.config(montaje="/proc")
        self.falla("no está dentro del montaje", "previo", "demo/uno")
        self.assertFalse(self.salida.exists())

    def test_nombres_y_rangos(self):
        for nombre in ("../demo/uno", "demo/../uno", "demo", "demo/Uno", "/demo/uno"):
            self.falla("nombre no válido", "previo", nombre)
        self.falla("no tiene el plano «dos»", "previo", "demo/dos")
        self.falla("no existe la escena", "previo", "otra/uno")
        self.falla("fuera de rango", "fotograma", "demo/uno", "6")
        self.falla("fuera de rango", "fotograma", "demo/uno", "-1")
        self.assertFalse(self.salida.exists())

    def test_planos_no_validos(self):
        for cambio, motivo in (({"frames": 0}, "«frames»"), ({"fps": 0}, "«fps»"), ({"size": [64]}, "«size»"),
                               ({"background": "verde"}, "«background»"), ({"semilla": -1}, "«semilla»"),
                               ({"texto": "x"}, "claves desconocidas")):
            self.planos({"uno": dict(ENTRADA, **cambio)})
            self.falla(motivo, "previo", "demo/uno")

    def test_no_cabe(self):
        import sys

        sys.path.insert(0, str(REPO))
        from gvag.config import Fallo
        from gvag.plano import Plano
        from gvag.serie import Serie

        cfg = {"salida": self.salida, "montaje": None}
        serie = Serie.__new__(Serie)
        serie.cfg, serie.ruta = cfg, self.salida
        serie.plano, serie.valores = Plano("demo", "uno", ENTRADA), {"porcentaje": 100}
        with mock.patch("shutil.disk_usage", return_value=mock.Mock(free=499_000_000)):
            with self.assertRaisesRegex(Fallo, "no cabe"):
                serie.comprobar_sitio(6)
        with mock.patch("shutil.disk_usage", return_value=mock.Mock(free=600_000_000)):
            serie.comprobar_sitio(6)


if __name__ == "__main__":
    unittest.main()
