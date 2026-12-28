"""`gvag biblioteca`: cada regla, con su motivo."""
import contextlib
import hashlib
import http.client
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.request
import urllib.response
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

    def test_la_ruta_de_release_repetida_con_otra_suma(self):
        otra = {**EN_RELEASE, "sha256": "b" * 64}
        motivo = "«pesado/faro.glb» va en una release con dos sumas distintas"
        self.rutas(EN_RELEASE, otra)
        self.mal(f"{motivo}: biblioteca/faro.json y biblioteca/faro.json")
        self.rutas(EN_RELEASE, EN_RELEASE)
        self.bien()
        self.pieza("otra", archivos=[otra])
        self.mal(f"{motivo}: biblioteca/faro.json y biblioteca/otra.json")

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


class Cortada(io.BytesIO):
    """Da un trozo y se corta con `error`."""

    def __init__(self, error):
        super().__init__(b"medio")
        self.error = error

    def read(self, n=-1):
        trozo = super().read(n)
        if not trozo:
            raise self.error
        return trozo


class Bajar(Base):
    DATOS = b"una torre de verdad"
    URL = "https://ejemplo.org/faro.glb"
    RUTA = "pesado/faro.glb"

    def setUp(self):
        super().setUp()
        self.salida = self.tmp / "salida"
        self.destino = self.salida / "descargas" / self.RUTA
        self.pedidas, self.web = [], {self.URL: (200, self.DATOS)}
        self.suelta()
        config = self.tmp / "config.json"
        self.config = {"salida": str(self.salida), "blender": "/no/hay", "usuario_blender": "/no/hay"}
        config.write_text(json.dumps(self.config))
        for parche in (mock.patch.dict(os.environ, {"GVAG_CONFIG": str(config)}),
                       mock.patch.object(biblioteca, "REPO", self.repo),
                       # La red entera: nada sale de aquí, y las redirecciones son las de urllib.
                       mock.patch.object(urllib.request.HTTPSHandler, "https_open", self.responder),
                       mock.patch.object(urllib.request.HTTPHandler, "http_open", self.responder)):
            parche.start()
            self.addCleanup(parche.stop)

    def responder(self, peticion):
        url = peticion.full_url
        self.pedidas.append(url)
        codigo, cuerpo, *resto = self.web[url]
        cabeceras = http.client.HTTPMessage()
        for clave, valor in (resto[0] if resto else {}).items():
            cabeceras[clave] = valor
        r = urllib.response.addinfourl(cuerpo if hasattr(cuerpo, "read") else io.BytesIO(cuerpo), cabeceras, url, codigo)
        r.msg = "respuesta"
        return r

    def suelta(self, fid="faro", ruta=RUTA, url=URL, datos=DATOS):
        self.pieza(fid, archivos=[{"ruta": ruta, "url": url, "sha256": hashlib.sha256(datos).hexdigest()}])

    def correr(self, *args):
        salida, error = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(salida), contextlib.redirect_stderr(error):
            codigo = cli.main(["biblioteca", "bajar", *args])
        return codigo, salida.getvalue(), error.getvalue()

    def falla(self, motivo, *args):
        codigo, _, error = self.correr(*args)
        self.assertEqual(codigo, 1, error)
        self.assertIn(motivo, error)

    def descargado(self):
        """Lo que hay en la carpeta de salida, sobras incluidas."""
        return sorted(r.relative_to(self.salida).as_posix() for r in self.salida.rglob("*") if not r.is_dir())

    def test_baja_y_lo_que_ya_esta_se_salta(self):
        self.assertEqual(self.correr(), (0, f"bajado {self.destino}\n", ""))
        self.assertEqual(self.destino.read_bytes(), self.DATOS)
        self.assertEqual(self.correr(), (0, f"ya estaba {self.destino}\n", ""))
        self.assertEqual((self.pedidas, self.descargado()), ([self.URL], [f"descargas/{self.RUTA}"]))

    def test_una_sola_pieza(self):
        self.suelta("otra", "pesado/otra.glb", "https://ejemplo.org/otra.glb")
        self.assertEqual(self.correr("faro")[0], 0)
        self.assertEqual(self.pedidas, [self.URL])

    def test_un_fallo_no_para_las_demas(self):
        self.suelta("antes", "pesado/antes.glb", "https://ejemplo.org/antes.glb")
        self.web["https://ejemplo.org/antes.glb"] = (404, b"")
        self.falla("«pesado/antes.glb»: no se ha podido bajar")
        self.assertEqual(self.descargado(), [f"descargas/{self.RUTA}"])

    def test_suma_distinta(self):
        self.web[self.URL] = (200, b"otra cosa")
        self.falla(f"«{self.RUTA}»: no se ha podido bajar: la suma no es la de la ficha")
        self.assertEqual(self.descargado(), [])

    def test_el_que_esta_mal_se_vuelve_a_bajar(self):
        self.destino.parent.mkdir(parents=True)
        self.destino.write_bytes(b"roto")
        self.assertEqual(self.correr()[0], 0)
        self.assertEqual(self.destino.read_bytes(), self.DATOS)

    def test_el_que_esta_mal_no_se_queda_si_no_se_puede_bajar(self):
        self.destino.parent.mkdir(parents=True)
        self.destino.write_bytes(b"roto")
        self.web[self.URL] = (404, b"")
        self.falla("no se ha podido bajar")
        self.assertEqual(self.descargado(), [])

    def test_la_descarga_cortada(self):
        for error, motivo in ((ConnectionResetError("se cayó la línea"), "se cayó la línea"),
                              (http.client.IncompleteRead(b""), "IncompleteRead")):
            self.web[self.URL] = (200, Cortada(error))
            self.falla(f"no se ha podido bajar: {motivo}")
            self.assertEqual(self.descargado(), [])

    def test_la_que_llega_corta_sin_error(self):
        self.web[self.URL] = (200, self.DATOS[:4], {"Content-Length": str(len(self.DATOS))})
        self.falla(f"se cortó: han llegado 4 bytes de {len(self.DATOS)}")
        self.assertEqual(self.descargado(), [])

    def test_cortada_por_una_senal(self):
        self.web[self.URL] = (200, Cortada(cli.tandas.Cortado(15)))
        codigo, _, error = self.correr()
        self.assertEqual(codigo, 143)
        self.assertIn("cortado; los archivos acabados se quedan", error)
        self.assertEqual(self.descargado(), [])

    def test_la_redireccion_https_se_sigue(self):
        self.web[self.URL] = (302, b"", {"Location": "https://otro.org/f"})
        self.web["https://otro.org/f"] = (200, self.DATOS)
        self.assertEqual(self.correr()[0], 0)
        self.assertEqual(self.destino.read_bytes(), self.DATOS)

    def test_la_redireccion_fuera_de_https_no(self):
        self.web[self.URL] = (302, b"", {"Location": "http://otro.org/f"})
        self.web["http://otro.org/f"] = (200, self.DATOS)
        self.falla("la redirección a «http://otro.org/f» no es https://")
        self.assertEqual((self.pedidas, self.descargado()), ([self.URL], []))

    def test_si_se_desmonta_a_mitad_no_sigue(self):
        self.suelta("otra", "pesado/otra.glb", "https://ejemplo.org/otra.glb")
        self.web["https://ejemplo.org/otra.glb"] = (200, self.DATOS)
        self.salida = self.tmp / "salida"
        (self.tmp / "config.json").write_text(json.dumps({**self.config, "montaje": str(self.tmp)}))
        with mock.patch.object(os.path, "ismount", lambda _: not self.pedidas):
            self.falla("no está montado: no se escribe nada")
        self.assertEqual((self.pedidas, self.descargado()), ([self.URL], [f"descargas/{self.RUTA}"]))

    def test_la_salida_cerrada_no_es_un_fallo_de_bajada(self):
        class Cerrada(io.StringIO):
            def write(self, _):
                raise BrokenPipeError(32, "Broken pipe")

        error = io.StringIO()
        with contextlib.redirect_stdout(Cerrada()), contextlib.redirect_stderr(error):
            self.assertEqual(cli.main(["biblioteca", "bajar"]), 1)
        self.assertIn("Broken pipe", error.getvalue())
        self.assertNotIn("no se ha podido bajar", error.getvalue())

    def test_sin_archivos_en_release(self):
        self.pieza("propia")
        self.falla("la pieza «propia» no tiene archivos en una release", "propia")
        self.assertEqual(self.pedidas, [])

    def test_sin_nada_que_bajar(self):
        self.pieza()
        self.assertEqual(self.correr(), (0, "no hay archivos en una release que bajar\n", ""))

    def test_id_desconocido(self):
        for fid in ("nada", "../faro"):
            self.falla(f"no hay ninguna pieza «{fid}» en biblioteca/", fid)
        self.assertEqual(self.pedidas, [])

    def test_con_la_biblioteca_mal_no_baja(self):
        self.pieza("mala", licencia="CC0-1.0")
        self.falla("el origen «propio» va con la licencia «propio»", "faro")
        self.assertEqual(self.pedidas, [])

    def test_salida_sin_montar(self):
        (self.tmp / "config.json").write_text(json.dumps({**self.config, "montaje": str(self.tmp)}))
        self.falla("no está montado: no se escribe nada")
        self.assertEqual((self.pedidas, self.salida.exists()), ([], False))

    def test_la_ruta_no_sale_con_puntos(self):
        self.suelta(ruta="../../fuera.glb")
        self.falla("tiene que ser relativa al repo, sin «.» ni «..»")
        self.assertEqual((self.pedidas, (self.tmp / "fuera.glb").exists()), ([], False))

    def test_un_enlace_no_saca_de_descargas(self):
        fuera = self.tmp / "fuera"
        fuera.mkdir()
        (fuera / "faro.glb").write_bytes(b"de otro")
        descargas = self.salida / "descargas"
        for enlace, hacia in ((descargas, fuera), (descargas / "pesado", fuera), (self.destino, fuera / "faro.glb")):
            enlace.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(hacia, enlace)
            self.falla("sale de la carpeta de descargas por un enlace simbólico")
            self.assertEqual(sorted(f.name for f in fuera.rglob("*")), ["faro.glb"])
            self.assertEqual((fuera / "faro.glb").read_bytes(), b"de otro")
            enlace.unlink()
        self.assertEqual(self.pedidas, [])


if __name__ == "__main__":
    unittest.main()
