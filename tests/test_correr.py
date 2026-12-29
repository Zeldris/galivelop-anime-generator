import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEST = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.assertTrue({})\n"


class Correr(unittest.TestCase):
    def correr(self, **modulos):
        d = Path(tempfile.mkdtemp(prefix="gvag-test-"))
        self.addCleanup(shutil.rmtree, d, True)
        shutil.copy(Path(__file__).with_name("correr.py"), d)
        for nombre, texto in modulos.items():
            (d / f"test_{nombre}.py").write_text(texto)
        return subprocess.run([sys.executable, str(d / "correr.py")], capture_output=True, text=True, timeout=60)

    def test_verde(self):
        r = self.correr(a=TEST.format(True), b=TEST.format(True))
        self.assertEqual((r.returncode, r.stderr), (0, ""))

    def test_un_rojo_y_un_archivo_sin_tests_lo_ponen_en_rojo(self):
        r = self.correr(bien=TEST.format(True), mal=TEST.format(False), vacio="import unittest\n")
        self.assertEqual((r.returncode, r.stderr), (1, "en rojo: test_mal, test_vacio\n"))

    def test_sin_tests(self):
        r = self.correr()
        self.assertEqual((r.returncode, r.stderr), (1, "no hay tests\n"))


if __name__ == "__main__":
    unittest.main()
