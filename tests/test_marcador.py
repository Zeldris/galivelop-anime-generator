"""`gvag marcador`: cada regla, con su motivo."""
import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from dobles import NIVEL, Arbol

REPO = Path(__file__).resolve().parent.parent
HOY = datetime.date.today().isoformat()
CABECERA = "| Plano | Tipo | Nivel | s/fotograma | Trabajo | Vueltas | Nota | Fecha |\n|---|---|---|---|---|---|---|---|\n"
FILA = "| demo/uno | entrada | estable | 1.50 | — | — | — | 2026-12-28 |\n"


class Base(Arbol):
    def setUp(self):
        super().setUp()
        self.ruta = self.repo / "docs" / "records" / "marcador.md"

    def tabla(self, texto):
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self.ruta.write_text(texto, encoding="utf-8")


class Mirar(Base):
    def mal(self, texto, *motivos):
        self.tabla(texto)
        r = self.gvag("marcador")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        for motivo in motivos:
            self.assertIn(motivo, r.stderr)
        return r

    def test_la_buena_se_imprime_sin_configuracion(self):
        texto = "# Marcador\n\n" + CABECERA + FILA + FILA.replace("estable", "alto").replace("— | — | —", "1.5 | 2 | 5")
        self.tabla(texto)
        self.assertEqual(self.bien("marcador", GVAG_CONFIG=str(self.tmp / "no-hay.json")), texto)

    def test_cada_columna_tiene_su_regla(self):
        buena = ["demo/uno", "entrada", "estable", "1.50", "—", "—", "—", "2026-12-28"]
        casos = (
            (0, "Demo", "Plano «Demo»: es <escena>/<plano>"),
            (1, "—", "Tipo «—»: es un texto"),
            (1, "x" * 31, "es un texto de 1 a 30 caracteres"),
            (2, "previo", "Nivel «previo»: es estable o alto"),
            (3, "1.5", "s/fotograma «1.5»: son segundos con dos decimales"),
            (4, "dos", "Trabajo «dos»: son horas"),
            (4, "", "Trabajo «»: son horas"),
            (5, "0", "Vueltas «0»: es un entero de 1 o más"),
            (6, "11", "Nota «11»: es de 1 a 10"),
            (7, "28-12-2026", "Fecha «28-12-2026»: es AAAA-MM-DD"),
            (7, "2026-02-30", "Fecha «2026-02-30»: es AAAA-MM-DD"),
        )
        for columna, valor, motivo in casos:
            celdas = list(buena)
            celdas[columna] = valor
            with self.subTest(motivo):
                self.mal(CABECERA + "| " + " | ".join(celdas) + " |\n", "línea 3: ", motivo)

    def test_dice_todos_los_fallos(self):
        r = self.mal(CABECERA + FILA + FILA + "| a | b |\n" + FILA.replace("demo/uno", "demo/dos").replace("1.50", "x"),
                     "línea 4: demo/uno en estable está repetido", "línea 5: una fila son 8 celdas",
                     "línea 6: s/fotograma «x»")
        self.assertIn(FILA, r.stdout)

    def test_la_forma_de_la_tabla(self):
        self.mal("# Marcador\n", "no hay tabla")
        self.mal(CABECERA.replace("Nota", "Puntos"), "línea 1: la cabecera tiene que ser")
        self.mal(CABECERA.split("\n")[0] + "\n" + FILA, "línea 2: falta la línea de guiones")
        self.mal(CABECERA + FILA + "\n" + FILA.replace("uno", "dos"), "línea 5: va tras una línea en blanco")
        self.mal(CABECERA + FILA[2:], "línea 3: una fila son 8 celdas")

    def test_sin_el_archivo_falla(self):
        self.falla("no se puede leer", "marcador")


class Apuntar(Base):
    def aprobar(self, nivel="estable"):
        self.bien("fotograma", "demo/uno", "0", "--nivel", nivel)
        self.bien("aprobar", "demo/uno", "fotograma", "0", "--nivel", nivel)
        serie, = self.series(nivel=nivel)
        return serie

    def medir(self, serie, *segundos):
        (serie / "tandas.jsonl").write_text("".join(json.dumps({"n": n, "s": s}) + "\n" for n, s in enumerate(segundos)))

    def apuntar(self, *args, nivel=NIVEL):
        return self.bien("marcador", "apuntar", "demo/uno", "--tipo", "entrada", *nivel, *args)

    def filas(self):
        return [linea for linea in self.ruta.read_text(encoding="utf-8").splitlines() if linea.startswith("| demo/")]

    def no(self, motivo, *args, nivel=NIVEL, tipo="entrada"):
        antes = self.ruta.read_bytes() if self.ruta.exists() else None
        self.falla(motivo, "marcador", "apuntar", "demo/uno", "--tipo", tipo, *nivel, *args)
        self.assertEqual(self.ruta.read_bytes() if self.ruta.exists() else None, antes)

    def test_anade_con_la_media_y_lo_que_no_sabe(self):
        self.medir(self.aprobar(), 1, 2, 2)
        self.apuntar()
        self.assertEqual(self.filas(), [f"| demo/uno | entrada | estable | 1.67 | — | — | — | {HOY} |"])
        self.bien("marcador")

    def test_actualiza_y_conserva(self):
        serie = self.aprobar()
        self.medir(serie, 1)
        self.apuntar("--trabajo", "1.5", "--vueltas", "2")
        self.medir(serie, 3)
        self.apuntar("--nota", "4")
        self.assertEqual(self.filas(), [f"| demo/uno | entrada | estable | 3.00 | 1.5 | 2 | 4 | {HOY} |"])

    def test_cada_nivel_su_fila(self):
        self.medir(self.aprobar(), 1)
        self.medir(self.aprobar("alto"), 2)
        self.apuntar()
        self.apuntar(nivel=["--nivel", "alto"])
        self.assertEqual([f.split("|")[3].strip() for f in self.filas()], ["estable", "alto"])
        self.assertTrue(self.ruta.read_text(encoding="utf-8").startswith("# Marcador\n"))

    def test_sin_el_si_no_se_apunta(self):
        self.bien("fotograma", "demo/uno", "0", *NIVEL)
        self.no("no tiene un sí válido al fotograma en estable (falta)")

    def test_con_el_si_caducado_no_se_apunta(self):
        self.aprobar()
        (self.escena / "escena.py").write_text("VERSION = '2'\n\n\ndef montar(plano, nivel):\n    pass\n")
        self.no("no tiene un sí válido al fotograma en estable (caducado)")

    def test_sin_fotogramas_medidos_no_se_apunta(self):
        (self.aprobar() / "tandas.jsonl").unlink()
        self.no("no hay fotogramas medidos")

    def test_previo_no(self):
        self.no("el Marcador es de estable o alto, no de previo", nivel=["--nivel", "previo"])

    def test_lo_dado_cumple_la_regla_y_se_dicen_todos(self):
        self.medir(self.aprobar(), 1)
        self.no("Nota «0»: es de 1 a 10", "--nota", "0")
        self.no("Vueltas «1.5»", "--vueltas", "1.5", "--nota", "11")
        self.no("Trabajo «1,5»", "--trabajo", "1,5")
        self.no("sin «|»", tipo="a|b")
        self.no("sin «|»", tipo="a\nb")

    def test_no_reescribe_una_tabla_rota(self):
        self.medir(self.aprobar(), 1)
        self.tabla(CABECERA + FILA.replace("1.50", "x"))
        self.no("s/fotograma «x»")


class SobreElRepo(unittest.TestCase):
    def test_la_tabla_del_repo_vale_y_lleva_el_faro(self):
        with tempfile.TemporaryDirectory() as tmp:
            hecho = subprocess.run([sys.executable, str(REPO / "bin/gvag"), "marcador"], capture_output=True, text=True,
                                   env={**os.environ, "GVAG_CONFIG": str(Path(tmp) / "no-hay.json"), "PYTHONUTF8": "1"})
        self.assertEqual((hecho.returncode, hecho.stderr), (0, ""))
        for tipo in ("entrada", "cierre"):
            self.assertRegex(hecho.stdout, rf"(?m)^\| faro/{tipo} \| {tipo} \| estable \| [0-9]+\.[0-9]{{2}} \|")


if __name__ == "__main__":
    unittest.main()
