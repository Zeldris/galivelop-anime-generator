import fcntl
import json
import os
import signal
import subprocess
import time
import unittest

from dobles import ENTRADA, Arbol


class Tandas(Arbol):
    def test_previo_hace_todo_y_el_video(self):
        salida = self.bien("previo", "demo/uno")
        serie, = self.series()
        self.assertEqual(self.pngs(serie), [f"{n:04d}.png" for n in range(6)])
        self.assertIn(str(serie / "video.mp4"), salida)
        self.assertEqual((serie / "video.mp4").read_bytes(), b"video")
        self.assertEqual([d["recurso"] for d in self.apuntes("gvrun")], ["gpu", "cpu"])
        tanda, = self.apuntes("tanda")
        self.assertEqual(tanda["pantalla"], [])
        self.assertEqual(tanda["guion"], str(serie / "dentro.py"))
        self.assertEqual(tanda["argv"][:4], ["--background", "--factory-startup", "--gpu-backend", "vulkan"])
        self.assertEqual(tanda["pedido"]["valores"], {"porcentaje": 50, "muestras": 8})

    def test_reanuda_tras_un_corte_solo_lo_pendiente(self):
        self.falla("falló con código 11", "previo", "demo/uno", GVAG_FALSO="muere:4")
        serie, = self.series()
        self.assertEqual(len(self.pngs(serie)), 4)
        self.assertFalse((serie / "video.mp4").exists())
        self.bien("previo", "demo/uno")
        self.assertEqual(self.pedidos()[-1], [4, 5])
        self.assertEqual(len(self.pngs(serie)), 6)

    def test_un_png_truncado_se_rehace(self):
        self.bien("previo", "demo/uno")
        serie, = self.series()
        png = serie / "0002.png"
        png.write_bytes(png.read_bytes()[:-5])
        (serie / "0003.png").write_bytes(b"")
        self.bien("previo", "demo/uno")
        self.assertEqual(self.pedidos()[-1], [2, 3])

    def test_sin_fotograma_nuevo_para_sin_reintentar(self):
        self.falla("sin ningún fotograma nuevo", "previo", "demo/uno", GVAG_FALSO="nada")
        self.assertEqual(len(self.apuntes("tanda")), 1)

    def test_un_fallo_de_blender_dice_la_linea(self):
        self.falla("Error: fallo de prueba en la Escena", "previo", "demo/uno", GVAG_FALSO="error")

    def test_fallos_de_gvrun(self):
        self.falla("no hubo turno", "previo", "demo/uno", codigo=75, GVAG_GVRUN="75")
        self.falla("gvrun falló", "previo", "demo/uno", codigo=125, GVAG_GVRUN="125")

    def test_motor_distinto(self):
        self.falla("Blender es 4.0.0", "previo", "demo/uno", GVAG_VERSION="4.0.0")
        self.falla("dibuja por software", "previo", "demo/uno", GVAG_GPU="llvmpipe (LLVM)")
        self.assertEqual(self.pngs(self.series()[0]), [])

    def test_tope_de_tanda(self):
        self.bien("previo", "demo/uno", "--tanda", "0")
        self.assertEqual([p[0] for p in self.pedidos()], [0, 1, 2, 3, 4, 5])
        self.bien("previo", "demo/velo", "--tanda", "60")
        self.assertEqual(len(self.pedidos()), 7)

    def test_editar_a_media_orden_sigue_con_la_copia(self):
        self.bien("previo", "demo/uno", "--tanda", "0", GVAG_FALSO="editar",
                  GVAG_EDITAR=str(self.escena / "escena.py"))
        self.assertEqual([d["version"] for d in self.apuntes("render")], ["1"] * 6)
        self.assertEqual(len(self.series()), 1)
        self.bien("previo", "demo/uno")
        self.assertEqual(len(self.series()), 2)
        self.assertEqual(self.apuntes("render")[-1]["version"], "editada")

    def test_dos_versiones_no_comparten_serie(self):
        self.bien("fotograma", "demo/uno", "0")
        self.planos({"uno": dict(ENTRADA, semilla=2)})
        self.bien("fotograma", "demo/uno", "1")
        primera, segunda = self.series(nivel="alto")
        self.assertEqual(sorted(len(self.pngs(s)) for s in (primera, segunda)), [1, 1])

    def test_serie_en_uso(self):
        self.bien("fotograma", "demo/uno", "0")
        serie, = self.series(nivel="alto")
        with open(serie / "cerrojo") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            self.falla("está en uso", "fotograma", "demo/uno", "1")
        self.assertEqual(self.pedidos(), [[0]])

    def test_sigterm_para_al_hijo_y_deja_lo_hecho(self):
        p = subprocess.Popen(self.orden("previo", "demo/uno"), env=dict(self.env, GVAG_FALSO="lento"),
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        limite = time.monotonic() + 30
        while not list(self.salida.glob("planos/demo/uno/*/0000.png")):
            self.assertLess(time.monotonic(), limite)
            time.sleep(0.05)
        p.send_signal(signal.SIGTERM)
        _, error = p.communicate(timeout=30)
        self.assertEqual(p.returncode, 143, error)
        self.assertIn("cortado", error)
        self.assertTrue(0 < len(self.pngs(self.series()[0])) < 6)
        with self.assertRaises(ProcessLookupError):
            os.kill(self.apuntes("tanda")[0]["pid"], 0)

    def test_si_ffmpeg_falla_quedan_los_fotogramas(self):
        self.falla("el vídeo no salió", "previo", "demo/uno", GVAG_FFMPEG="falla")
        serie, = self.series()
        self.assertEqual(len(self.pngs(serie)), 6)
        self.assertEqual(list(serie.glob("*.mp4")), [])

    def test_estado(self):
        self.bien("fotograma", "demo/uno", "2")
        salida = self.bien("estado", "demo/uno")
        self.assertIn("alto: 1 hechos, 5 pendientes; ", salida)
        self.assertIn("s por fotograma", salida)
        self.assertIn("sí del Previo: falta", salida)
        self.assertIn(str(self.series(nivel="alto")[0]), salida)
        self.assertIn("demo/velo", self.bien("estado"))


if __name__ == "__main__":
    unittest.main()
