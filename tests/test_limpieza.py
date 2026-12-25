import fcntl
import json
import re
import textwrap
import unittest

from dobles import ENTRADA, ESCENA, Arbol


class Limpieza(Arbol):
    def vieja(self):
        """Una Serie de una versión anterior y otra de la actual."""
        self.bien("fotograma", "demo/uno", "0")
        serie, = self.series(nivel="alto")
        (self.escena / "escena.py").write_text(ESCENA + "# otra\n")
        self.bien("fotograma", "demo/uno", "0")
        return serie

    def codigo(self):
        return re.search(r"--borrar ([0-9a-f]{8})", self.bien("limpiar"))[1]

    def test_ensena_y_solo_borra_con_su_codigo(self):
        vieja = self.vieja()
        salida = self.bien("limpiar")
        self.assertIn(f"{vieja}: versión vieja", salida)
        self.assertTrue(vieja.exists())
        self.falla("no es el de la lista de ahora", "limpiar", "--borrar", "00000000")
        self.assertTrue((vieja / "0000.png").exists())
        self.assertIn(f"borrada {vieja}", self.bien("limpiar", "--borrar", self.codigo()))
        self.assertFalse(vieja.exists())
        self.assertEqual(len(self.series(nivel="alto")), 1)
        self.assertIn("No sobra nada", self.bien("limpiar"))
        self.falla("no sobra nada", "limpiar", "--borrar", "00000000")

    def test_el_codigo_caduca_si_cambia_lo_que_hay(self):
        vieja = self.vieja()
        codigo = self.codigo()
        (vieja / "0001.png").write_bytes(b"nuevo")
        self.falla("no es el de la lista de ahora", "limpiar", "--borrar", codigo)
        self.assertTrue(vieja.exists())

    def test_lo_aprobado_se_queda(self):
        self.bien("previo", "demo/uno")
        self.bien("aprobar", "demo/uno", "previo")
        self.bien("fotograma", "demo/uno", "0")
        self.bien("aprobar", "demo/uno", "fotograma", "0")
        (self.escena / "escena.py").write_text(ESCENA + "# otra\n")
        salida = self.bien("limpiar")
        self.assertEqual(salida.count("tiene el sí de la persona"), 2)
        self.assertIn("No sobra nada", salida)

    def test_lo_aprobado_en_otra_rama_se_queda(self):
        self.bien("previo", "demo/uno")
        self.bien("aprobar", "demo/uno", "previo")
        self.bien("fotograma", "demo/uno", "0")
        self.bien("aprobar", "demo/uno", "fotograma", "0")
        # La otra rama: el mismo Plano, otra versión y sin esos síes.
        (self.escena / "aprobado.json").unlink()
        (self.escena / "escena.py").write_text(ESCENA + "# otra\n")
        salida = self.bien("limpiar")
        self.assertEqual(salida.count("tiene el sí de la persona"), 2)
        self.assertIn("No sobra nada", salida)

    def test_con_algo_puesto_a_mano_se_queda(self):
        vieja = self.vieja()
        (vieja / "mio.blend").write_bytes(b"x")
        self.assertIn(f"{vieja}: tiene dentro algo que gvag no escribe (mio.blend)", self.bien("limpiar"))

    def test_todo_lo_que_escribe_gvag_es_conocido(self):
        self.bien("previo", "demo/uno")
        self.bien("aprobar", "demo/uno", "previo")
        serie, = self.series()
        (serie / "si.json").unlink()
        (self.escena / "aprobado.json").unlink()
        (self.escena / "escena.py").write_text(ESCENA + "# otra\n")
        self.assertIn(f"{serie}: versión vieja", self.bien("limpiar"))

    def test_salida_puede_ser_un_enlace(self):
        vieja = self.vieja()
        (self.tmp / "enlace").symlink_to(self.salida)
        self.config(salida=str(self.tmp / "enlace"))
        self.assertIn(f"{vieja}: versión vieja", self.bien("limpiar"))

    def test_un_archivo_que_desaparece_no_para_la_lista(self):
        vieja = self.vieja()
        r = self.parcheado("""
viejo = os.lstat
def lstat(ruta, **k):
    if str(ruta).endswith("0000.png"):
        raise FileNotFoundError(ruta)
    return viejo(ruta, **k)
os.lstat = lstat
""", "limpiar")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"{vieja}: versión vieja", r.stdout)

    def al_borrar(self, antes):
        """`limpiar --borrar` con su código, y `antes` corrido entre la lista y el borrado."""
        r = self.parcheado(f"""
import fcntl, shutil
from gvag import limpieza
borrar = limpieza.borrar
def parche(cfg, sobran):
    serie = sobran[0][0]
{textwrap.indent(textwrap.dedent(antes), "    ")}
    borrar(cfg, sobran)
limpieza.borrar = parche
""", "limpiar", "--borrar", self.codigo())
        self.assertNotIn("borrada", r.stdout)
        return r

    def test_al_borrar_vuelve_a_mirar(self):
        vieja = self.vieja()
        for antes, motivo in (
                ('f = open(serie / "cerrojo"); fcntl.flock(f, fcntl.LOCK_EX)', "está en uso"),
                ('(serie / "0001.png").write_bytes(b"nuevo")', "no pesa lo mismo"),
                ('(serie / "si.json").write_text("{}")', "tiene el sí de la persona")):
            with self.subTest(motivo):
                r = self.al_borrar(antes)
                self.assertEqual(r.returncode, 1, r.stderr)
                self.assertIn(motivo, r.stderr)
                self.assertTrue((vieja / "serie.json").exists() and (vieja / "0000.png").exists())

    def test_si_se_va_la_tarjeta_no_borra(self):
        vieja = self.vieja()
        self.config(montaje=str(self.tmp))
        codigo = "os.path.ismount = lambda r: True\n"
        lista = self.parcheado(codigo, "limpiar")
        codigo += """
from gvag import limpieza
borrar = limpieza.borrar
def parche(cfg, sobran):
    os.path.ismount = lambda r: False
    borrar(cfg, sobran)
limpieza.borrar = parche
"""
        r = self.parcheado(codigo, "limpiar", "--borrar", re.search(r"--borrar ([0-9a-f]{8})", lista.stdout)[1])
        self.assertIn("no está montado", r.stderr)
        self.assertEqual(r.returncode, 1)
        self.assertTrue((vieja / "serie.json").exists())

    def test_un_corte_a_mitad_se_dice_y_se_termina(self):
        vieja = self.vieja()
        r = self.al_borrar("shutil.rmtree = lambda *a, **k: os.kill(os.getpid(), signal.SIGTERM)")
        self.assertEqual(r.returncode, 143, r.stderr)
        self.assertIn("se termina repitiendo bin/gvag limpiar", r.stderr)
        self.assertTrue((vieja / "borrando.json").exists() and (vieja / "escena").exists())
        self.assertFalse((vieja / "serie.json").exists() or (vieja / "0000.png").exists())
        self.bien("limpiar", "--borrar", self.codigo())
        self.assertFalse(vieja.exists())

    def test_un_cerrojo_borrado_no_vale(self):
        r = self.parcheado("""
import fcntl
viejo = fcntl.flock
def flock(fd, op):
    os.unlink(os.readlink(f"/proc/self/fd/{fd}"))
    viejo(fd, op)
fcntl.flock = flock
""", "fotograma", "demo/uno", "0")
        self.assertEqual(r.returncode, 1)
        self.assertIn("`limpiar` acaba de borrar", r.stderr)
        self.assertEqual(self.pedidos(), [])

    def test_no_se_aprueba_una_serie_en_uso(self):
        self.bien("fotograma", "demo/uno", "0")
        serie, = self.series(nivel="alto")
        with open(serie / "cerrojo") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            self.falla("está en uso", "aprobar", "demo/uno", "fotograma", "0")
        self.assertFalse((self.escena / "aprobado.json").exists() or (serie / "si.json").exists())

    def test_en_uso_se_queda(self):
        vieja = self.vieja()
        codigo = self.codigo()
        with open(vieja / "cerrojo") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            self.assertIn(f"{vieja}: está en uso", self.bien("limpiar"))
            self.falla("no sobra nada", "limpiar", "--borrar", codigo)
        self.assertTrue((vieja / "0000.png").exists())

    def test_sin_su_escena_en_la_rama_se_queda(self):
        vieja = self.vieja()
        self.planos({"velo": ENTRADA})
        self.assertIn(f"{vieja}: su Plano no está en esta rama", self.bien("limpiar"))
        (self.escena / "planos.json").unlink()
        self.assertIn("No sobra nada", self.bien("limpiar"))

    def test_una_escena_ilegible_para_la_orden(self):
        self.vieja()
        (self.escena / "planos.json").write_text("{")
        self.falla("no se puede leer", "limpiar")

    def test_lo_ajeno_no_se_toca(self):
        vieja = self.vieja()
        fuera = self.tmp / "fuera"
        fuera.mkdir()
        (fuera / "nota.txt").write_text("x")
        (self.salida / "gvag-1").mkdir()
        (vieja.parent / "a-mano").mkdir()
        (vieja.parent / "alto-000000000000").symlink_to(vieja)
        (vieja / "escena" / "enlace").symlink_to(fuera)
        copia = vieja.parent / "alto-111111111111"  # con la ficha de otra Serie
        copia.mkdir()
        (copia / "serie.json").write_text((vieja / "serie.json").read_text())
        salida = self.bien("limpiar")
        ajeno = salida[salida.index("Ajeno"):]
        for ruta in (self.salida / "gvag-1", vieja.parent / "a-mano", vieja.parent / "alto-000000000000", copia):
            self.assertIn(str(ruta), ajeno)
        self.bien("limpiar", "--borrar", self.codigo())
        self.assertFalse(vieja.exists())
        self.assertTrue((fuera / "nota.txt").exists())
        self.assertTrue((vieja.parent / "a-mano").is_dir() and copia.is_dir())

    def test_un_borrado_a_medias_se_termina(self):
        vieja = self.vieja()
        (vieja / "serie.json").rename(vieja / "borrando.json")
        (vieja / "dentro.py").unlink()
        self.bien("limpiar", "--borrar", self.codigo())
        self.assertFalse(vieja.exists())

    def test_un_borrado_a_medias_se_puede_volver_a_usar(self):
        vieja = self.vieja()
        (vieja / "serie.json").rename(vieja / "borrando.json")
        (vieja / "escena" / "escena.py").unlink()
        (self.escena / "escena.py").write_text(ESCENA)
        self.bien("fotograma", "demo/uno", "1")
        self.assertEqual(json.loads((vieja / "serie.json").read_text())["huella"], vieja.name.split("-")[1])
        self.assertIn(f"{vieja}: es la versión actual", self.bien("limpiar"))

    def test_sin_salida_todavia(self):
        self.assertIn("No sobra nada", self.bien("limpiar"))
        self.assertFalse(self.salida.exists())


if __name__ == "__main__":
    unittest.main()
