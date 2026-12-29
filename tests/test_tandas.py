import fcntl
import json
import os
import shutil
import signal
import subprocess
import time
import unittest

from dobles import ENTRADA, ESCENA, Arbol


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
        self.assertEqual(tanda["bloqueadas"], 0)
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

    def test_una_senal_mientras_arranca_el_hijo_lo_para(self):
        self.addCleanup(self.matar_vivos)
        r = self.parcheado("""
arrancar = subprocess.Popen._execute_child
def y_cortar(self, *a, **k):
    arrancar(self, *a, **k)
    os.kill(os.getpid(), signal.SIGTERM)
subprocess.Popen._execute_child = y_cortar""", "previo", "demo/uno", GVAG_FALSO="cuelga")
        self.assertEqual(self.vivos(), {})
        self.assertIn("cortado", r.stderr)
        self.assertEqual(r.returncode, 143)

    def test_una_senal_con_el_hijo_ya_recogido(self):
        r = self.parcheado("""
esperar = subprocess.Popen.wait
def y_cortar(self, *a):
    rc = esperar(self, *a)
    os.kill(os.getpid(), signal.SIGTERM)
    return rc
subprocess.Popen.wait = y_cortar""", "previo", "demo/uno")
        self.assertIn("cortado", r.stderr)
        self.assertEqual(r.returncode, 143)

    def test_si_matan_a_gvag_la_serie_sigue_en_uso(self):
        self.addCleanup(self.matar_vivos)
        p = subprocess.Popen(self.orden("previo", "demo/uno"), env=dict(self.env, GVAG_FALSO="cuelga"),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        limite = time.monotonic() + 30
        while not list(self.salida.glob("planos/demo/uno/*/0000.png")):
            self.assertLess(time.monotonic(), limite)
            time.sleep(0.05)
        p.kill()
        p.wait()
        self.falla("está en uso", "previo", "demo/uno")
        # También sin gvrun: el cerrojo llega hasta Blender.
        gvrun, = [pid for pid, args in self.vivos().items() if str(self.tmp / "fakes" / "gvrun") in args[:2]]
        os.kill(gvrun, signal.SIGKILL)
        while gvrun in self.vivos():
            self.assertLess(time.monotonic(), limite)
            time.sleep(0.02)
        self.falla("está en uso", "previo", "demo/uno")
        self.assertIn(self.apuntes("tanda")[0]["pid"], self.vivos())
        self.matar_vivos()
        while self.vivos():
            self.assertLess(time.monotonic(), limite)
            time.sleep(0.02)
        self.bien("previo", "demo/uno")

    def test_el_azar_de_frame_set_no_depende_del_corte(self):
        (self.escena / "escena.py").write_text(
            ESCENA + "\n\ndef fotograma(n):\n    import random\n    for _ in range(n + 1):\n        random.random()\n")
        self.falla("falló con código 11", "previo", "demo/uno", GVAG_FALSO="muere:3")
        self.bien("previo", "demo/uno")
        cortado = {d["n"]: d["valor"] for d in self.apuntes("azar")}
        shutil.rmtree(self.salida)
        self.registro.unlink()
        self.bien("previo", "demo/uno")
        self.assertEqual(cortado, {d["n"]: d["valor"] for d in self.apuntes("azar")})

    def test_una_copia_tocada_no_se_mezcla(self):
        self.bien("fotograma", "demo/uno", "0")
        serie, = self.series(nivel="alto")
        copia, ficha = serie / "escena" / "escena.py", serie / "serie.json"
        buena = ficha.read_text()
        copia.write_text(ESCENA.replace("'1'", "'tocada'"))
        error = self.falla("la copia de la Escena", "fotograma", "demo/uno", "1")
        self.assertIn(f"Mueve o borra {serie}", error)
        copia.write_text(ESCENA)
        for texto, motivo in (("", "no se puede leer"), ("[]", "no es de esta versión"),
                              (buena.replace('"semilla": 1', '"semilla": 2'), "no es de esta versión")):
            ficha.write_text(texto)
            self.falla(motivo, "fotograma", "demo/uno", "1")
        self.assertEqual(self.pedidos(), [[0]])
        # Sin fotogramas no hay nada que mezclar: se copia otra vez.
        (serie / "0000.png").unlink()
        ficha.write_text("")
        copia.write_text("rota")
        self.bien("fotograma", "demo/uno", "1")
        self.assertEqual(copia.read_text(), ESCENA)
        self.assertEqual(json.loads(ficha.read_text())["huella"], serie.name.split("-")[1])

    def test_lo_guardado_llega_al_disco_antes_de_contar(self):
        registro = self.tmp / "disco.txt"
        r = self.parcheado(f"""
def apuntar(que, ruta):
    with open({str(registro)!r}, "a") as f:
        f.write(que + " " + os.path.basename(str(ruta)) + "\\n")
fsync, replace = os.fsync, os.replace
def fsync_apuntado(fd):
    apuntar("fsync", os.readlink("/proc/self/fd/%d" % fd))
    fsync(fd)
def replace_apuntado(a, b):
    apuntar("replace", b)
    replace(a, b)
os.fsync, os.replace = fsync_apuntado, replace_apuntado""", "fotograma", "demo/uno", "0")
        self.assertEqual(r.returncode, 0, r.stderr)
        serie, = self.series(nivel="alto")
        self.assertEqual(registro.read_text().splitlines(), [
            "fsync escena.py", "fsync dentro.py", "fsync escena", f"fsync {serie.name}", "fsync serie.parcial.json",
            "replace serie.json", f"fsync {serie.name}"])
        # El fotograma, todavía con su nombre provisional.
        self.assertEqual([d["ruta"] for d in self.apuntes("fsync")], [str(serie / "0000.parcial.png")])

    # En el CI no se omite: allí lo instala `ciInstall`, y si falta tiene que fallar.
    @unittest.skipUnless(os.environ.get("CI") or shutil.which("ffmpeg") and shutil.which("ffprobe"),
                         "falta el ffmpeg de verdad")
    def test_video_con_el_ffmpeg_de_verdad(self):
        (self.tmp / "fakes" / "ffmpeg").unlink()
        impar = dict(ENTRADA, size=[66, 38])  # 33×19 en previo
        self.planos({"uno": impar, "velo": dict(impar, background="transparent")})
        for plano in ("uno", "velo"):
            self.bien("previo", f"demo/{plano}")
            video = self.series(plano)[0] / "video.mp4"
            datos = json.loads(subprocess.run(
                ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(video)],
                capture_output=True, check=True, timeout=30).stdout)["streams"][0]
            self.assertEqual([datos[k] for k in ("codec_name", "width", "height", "pix_fmt", "color_space",
                                                 "r_frame_rate", "nb_read_frames")],
                             ["h264", 34, 20, "yuv420p", "bt709", "12/1", "6"])
            crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-frames:v", "1", "-f", "rawvideo",
                                    "-pix_fmt", "rgb24", "-"], capture_output=True, check=True, timeout=30).stdout
            centro = crudo[(10 * 34 + 16) * 3:][:3]
            # Rojo si es opaco; el gris de fondo si el fotograma es transparente.
            for valor, bien in zip(centro, (255, 0, 0) if plano == "uno" else (128, 128, 128)):
                self.assertAlmostEqual(valor, bien, delta=12, msg=f"{plano}: {tuple(centro)}")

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
