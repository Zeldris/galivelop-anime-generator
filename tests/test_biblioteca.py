"""`gvag biblioteca`: cada regla, con su motivo."""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from gvag import biblioteca, cli, contrato  # noqa: E402
from gvag.config import Fallo  # noqa: E402

# Dentro de un gancho, git exporta su repo y se saltaría el temporal.
ENTORNO = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
PIEZA = {"schema": "gvag.pieza/1", "id": "faro", "nombre": "El faro", "descripcion": "Una torre",
         "tipo": "modelo", "origen": "propio", "licencia": "propio", "archivos": [{"ruta": "modelos/faro.py"}]}
AJENA = {**PIEZA, "origen": "https://ejemplo.org/faro", "licencia": "CC0-1.0"}
SUMA = "a" * 64
EN_RELEASE = {"ruta": "pesado/faro.glb", "url": "https://ejemplo.org/faro.glb", "sha256": SUMA}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gvag-biblioteca-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.archivo("modelos/faro.py", "# faro\n")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.repo), *args], check=True, env=ENTORNO, capture_output=True)

    def archivo(self, nombre, contenido="x", seguido=True):
        ruta = self.repo / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(contenido if isinstance(contenido, str) else json.dumps(contenido), encoding="utf-8")
        if seguido:
            self.git("add", "-f", "--", nombre)
        return ruta

    def pieza(self, fid="faro", base=PIEZA, **cambios):
        """Una ficha; `None` quita la clave."""
        dato = {k: v for k, v in {**base, "id": fid, **cambios}.items() if v is not None}
        self.archivo(f"biblioteca/{fid}.json", dato)

    def bien(self):
        lineas, fallos = biblioteca.mirar(self.repo)
        self.assertEqual(fallos, [])
        return lineas

    def mal(self, *motivos):
        fallos = "\n".join(biblioteca.mirar(self.repo)[1])
        for motivo in motivos:
            self.assertIn(motivo, fallos)
        return fallos


class Fichas(Base):
    def test_una_buena_se_lista(self):
        self.pieza()
        self.assertEqual(self.bien(), ["faro: modelo, propio, El faro"])

    def test_sin_biblioteca_no_hay_piezas(self):
        self.assertEqual(self.bien(), ["no hay piezas en biblioteca/"])

    def test_el_esquema(self):
        self.pieza(tipo="sonido", licencia="MIT", sobra=1, nombre=" ", archivos=[])
        self.mal("faro.json: tipo: tiene que ser uno de", "licencia: tiene que ser uno de",
                 "clave desconocida «sobra»", "nombre:", "archivos: tiene que llevar 1")

    def test_en_otra_orden_dice_cual_es(self):
        self.pieza()
        with self.assertRaisesRegex(Fallo, "es una ficha de la Biblioteca.*usa bin/gvag biblioteca$"):
            contrato.encargo(str(self.repo / "biblioteca/faro.json"))

    def test_el_json_roto_y_los_demas_se_miran(self):
        self.archivo("biblioteca/roto.json", "{")
        self.pieza(licencia="CC0-1.0")
        self.mal("roto.json: el JSON está roto", "faro.json: el origen «propio»")

    def test_la_clave_repetida(self):
        self.archivo("biblioteca/faro.json", json.dumps(PIEZA)[:-1] + ', "id": "faro"}')
        self.mal("la clave «id» está repetida")

    def test_el_id_es_el_nombre(self):
        self.pieza()
        self.pieza("otro")
        ruta = self.repo / "biblioteca/otro.json"
        ruta.write_text(json.dumps(PIEZA), encoding="utf-8")
        self.mal("otro.json: el id «faro» tiene que ser el nombre del archivo, «otro»")

    def test_origen_y_licencia_propios_van_juntos(self):
        self.pieza(licencia="CC0-1.0")
        self.mal("el origen «propio» va con la licencia «propio», y es CC0-1.0")
        self.pieza(origen="https://ejemplo.org/faro")
        self.mal("la licencia «propio» va con el origen «propio»")

    def test_el_origen_ajeno_es_https(self):
        for origen in ("http://ejemplo.org/faro", "una web", "https://"):
            self.pieza(base=AJENA, origen=origen)
            self.mal(f"el origen «{origen}» tiene que ser «propio» o una dirección https://")

    def test_cc_by_pide_autor(self):
        self.pieza(base=AJENA, licencia="CC-BY-4.0")
        self.mal("CC-BY-4.0 pide «autor»")
        self.pieza(base=AJENA, licencia="CC-BY-4.0", autor="Ana")
        self.bien()


class Archivos(Base):
    def rutas(self, *entradas):
        self.pieza(archivos=[{"ruta": e} if isinstance(e, str) else e for e in entradas])

    def test_la_ruta_es_relativa_y_no_sale(self):
        for ruta in ("/etc/passwd", "../fuera.py", "modelos/../../fuera.py", "./modelos/faro.py", "modelos//faro.py"):
            self.rutas(ruta)
            self.mal(f"la ruta «{ruta}» tiene que ser relativa al repo, sin «.» ni «..»")

    def test_un_enlace_no_saca_del_repo(self):
        (self.tmp / "fuera.py").write_text("x")
        os.symlink(self.tmp / "fuera.py", self.repo / "enlace.py")
        self.git("add", "enlace.py")
        self.rutas("enlace.py")
        self.mal("«enlace.py» sale del repo por un enlace simbólico")

    def test_un_enlace_a_algo_que_git_no_sigue(self):
        self.archivo("suelto.py", seguido=False)
        os.symlink("suelto.py", self.repo / "enlace.py")
        self.git("add", "enlace.py")
        self.rutas("enlace.py")
        self.mal("«enlace.py» lleva a «suelto.py», que git no sigue")

    def test_la_de_git_existe(self):
        self.rutas("modelos/no.py")
        self.mal("no existe el archivo «modelos/no.py»")

    def test_la_de_git_se_sigue(self):
        self.archivo("modelos/suelto.py", seguido=False)
        self.rutas("modelos/suelto.py")
        self.mal("git no sigue «modelos/suelto.py»")

    def test_la_de_git_tiene_tope(self):
        self.archivo("modelos/gordo.py", "x" * 1_000_000)
        self.rutas("modelos/gordo.py")
        self.bien()
        self.archivo("modelos/gordo.py", "x" * 1_000_001)
        self.mal("«modelos/gordo.py» pesa 1000001 bytes y el tope en git es 1000000")

    def test_la_de_release_buena_no_tiene_que_estar(self):
        self.rutas(EN_RELEASE)
        self.bien()

    def test_la_de_release_pide_url_y_suma(self):
        for falta in ("url", "sha256"):
            self.rutas({k: v for k, v in EN_RELEASE.items() if k != falta})
            self.mal(f"«pesado/faro.glb» va en una release y le falta «{falta}»")

    def test_la_url_es_https_y_la_suma_son_64_hex(self):
        self.rutas({**EN_RELEASE, "url": "http://ejemplo.org/faro.glb"})
        self.mal("la url «http://ejemplo.org/faro.glb» tiene que ser https://")
        self.rutas({**EN_RELEASE, "sha256": "abc"})
        self.mal("sha256:", "no tiene la forma")

    def test_la_de_release_no_va_en_git(self):
        self.archivo("pesado/faro.glb")
        self.rutas(EN_RELEASE)
        self.mal("«pesado/faro.glb» va en una release y git la sigue")


class SinFicha(Base):
    def test_cada_extension_pide_ficha(self):
        extensiones = ("blend glb gltf fbx obj stl usd usda usdc usdz bvh png jpg jpeg exr hdr tif tiff svg ttf otf ply dae abc vdb webp gif bmp tga psd woff woff2 zip"
                       .split() + ["PNG"])
        for e in extensiones:
            self.archivo(f"recursos/a.{e}")
        fallos = self.mal()
        for e in extensiones:
            self.assertIn(f"«recursos/a.{e}» no está en ninguna ficha de biblioteca/", fallos)

    def test_con_ficha_vale_aunque_el_nombre_sea_raro(self):
        self.archivo("recursos/año nuevo.png")
        self.pieza(archivos=[{"ruta": "recursos/año nuevo.png"}])
        self.bien()

    def test_lo_que_git_no_sigue_no_cuenta(self):
        self.archivo("work/a.png", seguido=False)
        self.bien()

    def test_una_ficha_con_otro_fallo_sigue_cubriendo(self):
        self.archivo("a.png")
        self.pieza(licencia="CC0-1.0", archivos=[{"ruta": "a.png"}])
        self.assertNotIn("no está en ninguna", self.mal("el origen «propio»"))

    def test_una_ficha_que_git_no_sigue_no_cubre(self):
        self.archivo("a.png")
        self.archivo("biblioteca/faro.json", {**PIEZA, "archivos": [{"ruta": "a.png"}]}, seguido=False)
        self.mal("git no sigue la ficha «biblioteca/faro.json»", "«a.png» no está en ninguna ficha")

    def test_sin_git_no_se_calla(self):
        shutil.rmtree(self.repo / ".git")
        with mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": str(self.tmp)}):
            self.mal("no se puede preguntar a git qué sigue")


class Orden(Base):
    def correr(self, repo):
        salida, error = io.TextIOWrapper(io.BytesIO(), encoding="utf-8"), io.StringIO()
        with mock.patch.object(biblioteca, "REPO", repo), contextlib.redirect_stdout(salida), \
                contextlib.redirect_stderr(error):
            codigo = cli.main(["biblioteca"])
        salida.flush()
        return codigo, salida.buffer.getvalue().decode(), error.getvalue()

    def test_lista_y_dice_todos_los_fallos(self):
        self.pieza()
        self.pieza("mala", licencia="CC0-1.0")
        self.archivo("a.png")
        codigo, salida, error = self.correr(self.repo)
        self.assertEqual(codigo, 1)
        self.assertEqual(salida, "faro: modelo, propio, El faro\n")
        self.assertIn("gvag: biblioteca/mala.json: el origen «propio»", error)
        self.assertIn("gvag: «a.png» no está en ninguna ficha", error)

    def test_sobre_el_repo(self):
        hecho = subprocess.run([sys.executable, str(REPO / "bin/gvag"), "biblioteca"], capture_output=True, text=True,
                               env={**ENTORNO, "GVAG_CONFIG": str(self.tmp / "no-hay.json"), "PYTHONUTF8": "1"})
        self.assertEqual((hecho.returncode, hecho.stderr), (0, ""))
        for nombre in ("torre-de-hercules", "gaviotas", "muelle", "mar", "ola"):
            self.assertIn(f"{nombre}: modelo, propio, ", hecho.stdout)


if __name__ == "__main__":
    unittest.main()
