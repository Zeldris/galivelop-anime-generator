"""Un árbol del repo de usar y tirar, con `gvrun`, `ffmpeg` y Blender de mentira."""
import hashlib
import json
import os
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

GVRUN = """
import os, signal, subprocess, sys
with open(os.environ["GVAG_REGISTRO"], "a") as f:
    f.write('{"tipo": "gvrun", "recurso": "%s"}\\n' % sys.argv[2])
if os.environ.get("GVAG_GVRUN"):
    sys.exit(int(os.environ["GVAG_GVRUN"]))
hijo = subprocess.Popen(sys.argv[sys.argv.index("--") + 1:], close_fds=False)  # como el real
for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
    signal.signal(s, lambda sig, _: hijo.send_signal(sig))
rc = hijo.wait()
sys.exit(rc if rc >= 0 else 128 - rc)
"""

FFMPEG = """
import json, os, re, sys, time
with open(os.environ["GVAG_REGISTRO"], "a") as f:
    f.write(json.dumps({"tipo": "ffmpeg", "argv": sys.argv[1:]}) + "\\n")
modo = os.environ.get("GVAG_FFMPEG")
args = sys.argv[1:]
grises = [i for i, a in enumerate(args) if a.endswith(".gris")]
def acabar():
    if modo == "falla":  # deja a medias lo que iba escribiendo
        print("fallo de ffmpeg de prueba")
        sys.exit(1)
    if modo == "duerme":
        time.sleep(60)
    sys.exit()
if not grises:
    with open(args[-1], "wb") as f:
        f.write(b"" if modo == "vacio" else b"video")
    acabar()
# GVAG_LUZ: «fondo» o «fondo,fotograma:luz,...»
fondo, *otros = os.environ.get("GVAG_LUZ", "10").split(",")
luces = dict(tuple(map(int, o.split(":"))) for o in otros)
inicios = [int(args[i + 1]) for i, a in enumerate(args) if a == "-start_number"]
cajas = re.findall(r"crop=([0-9]+):([0-9]+):", args[args.index("-filter_complex") + 1])
for k, i in enumerate(grises):
    cuantos = int([args[j + 1] for j in range(i) if args[j] == "-frames:v"][-1])
    pixeles = int(cajas[k][0]) * int(cajas[k][1])
    with open(args[i], "wb") as f:
        for n in range(inicios[k], inicios[k] + cuantos):
            f.write(bytes([luces.get(n, int(fondo))]) * pixeles)
        if modo == "corto":
            f.truncate(f.tell() - 1)
acabar()
"""

ESCENA = "VERSION = '1'\n\n\ndef montar(plano, nivel):\n    pass\n"
ENTRADA = {"frames": 6, "fps": 12, "size": [64, 36], "background": "opaque", "semilla": 1, "tiempos": {"a": 1}}
ORIGEN = ["Todo propio del proyecto.", "Uso comercial permitido."]
NIVEL = ["--nivel", "estable"]


class Arbol(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gvag-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.repo = self.tmp / "repo"
        for d in ("bin", "gvag"):
            shutil.copytree(REPO / d, self.repo / d, ignore=shutil.ignore_patterns("__pycache__"))
        self.escena = self.repo / "escenas" / "demo"
        self.escena.mkdir(parents=True)
        (self.escena / "escena.py").write_text(ESCENA)
        self.planos({"uno": ENTRADA, "velo": dict(ENTRADA, background="transparent")})
        fakes = self.tmp / "fakes"
        fakes.mkdir()
        for nombre, texto in (("gvrun", GVRUN), ("ffmpeg", FFMPEG)):
            (fakes / nombre).write_text(f"#!{sys.executable}\n{texto}")
        shutil.copyfile(REPO / "tests" / "falso_blender.py", fakes / "blender")
        for f in fakes.iterdir():
            f.chmod(0o755)
        self.salida = self.tmp / "salida"
        self.registro = self.tmp / "registro.jsonl"
        self.config()
        self.env = dict(os.environ, PATH=f"{fakes}{os.pathsep}{os.environ['PATH']}", DISPLAY=":9",
                        GVAG_CONFIG=str(self.tmp / "config.json"), GVAG_REGISTRO=str(self.registro))

    def config(self, **cambios):
        datos = {"salida": str(self.salida), "blender": str(self.tmp / "fakes" / "blender"),
                 "usuario_blender": str(self.tmp / "usuario"), **cambios}
        (self.tmp / "config.json").write_text(json.dumps(datos))

    def planos(self, datos):
        (self.escena / "planos.json").write_text(json.dumps(datos))

    def orden(self, *args):
        return [sys.executable, str(self.repo / "bin" / "gvag"), *args]

    def gvag(self, *args, **env):
        return subprocess.run(self.orden(*args), env=dict(self.env, **env), cwd=self.tmp, capture_output=True,
                              text=True, timeout=60)

    def parcheado(self, parche, *args, **env):
        """gvag con `parche` corrido antes, para forzar lo que pasa en un hueco de milisegundos."""
        guion = self.tmp / "parcheado.py"
        guion.write_text(f"import os, signal, subprocess, sys\nsys.path.insert(0, {str(self.repo)!r})\n"
                         f"from gvag import cli, plano, tandas\n{parche}\nsys.exit(cli.main())\n")
        return subprocess.run([sys.executable, str(guion), *args], env=dict(self.env, **env), cwd=self.tmp,
                              capture_output=True, text=True, timeout=60)

    def vivos(self):
        """Los procesos de este árbol: {pid: argumentos}."""
        salida = {}
        for d in Path("/proc").glob("[0-9]*"):
            try:
                args = (d / "cmdline").read_bytes().decode("utf-8", "replace").split("\0")
            except OSError:
                continue
            if any(str(self.tmp) in a for a in args):
                salida[int(d.name)] = args
        return salida

    def matar_vivos(self):
        for pid in self.vivos():
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    def bien(self, *args, **env):
        r = self.gvag(*args, **env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def falla(self, motivo, *args, codigo=1, **env):
        r = self.gvag(*args, **env)
        self.assertIn(motivo, r.stderr, r.stdout)
        self.assertEqual(r.returncode, codigo, r.stderr)
        return r.stderr

    def apuntes(self, tipo):
        if not self.registro.exists():
            return []
        return [d for d in map(json.loads, self.registro.read_text().splitlines()) if d["tipo"] == tipo]

    def pedidos(self):
        return [d["pedido"]["fotogramas"] for d in self.apuntes("tanda")]

    def series(self, plano="uno", nivel="previo"):
        return sorted((self.salida / "planos" / "demo" / plano).glob(f"{nivel}-*"))

    def pngs(self, serie):
        return sorted(f.name for f in serie.glob("*.png"))


class Entrega(Arbol):
    """Lo común de las dos vías, sin tests."""

    def setUp(self):
        super().setUp()
        self.entregas = self.repo / "entregas" / "demo"
        self.entregas.mkdir(parents=True)
        (self.entregas / "origen.json").write_text(json.dumps(ORIGEN))

    def aprobar(self):
        self.bien("previo", "demo/uno")
        self.bien("aprobar", "demo/uno", "previo")
        self.bien("fotograma", "demo/uno", "0", *NIVEL)
        self.bien("aprobar", "demo/uno", "fotograma", "0", *NIVEL)

    def con_render(self):
        self.aprobar()
        self.bien("render", "demo/uno", *NIVEL)
        self.registro.unlink()

    def capas(self, **env):
        return self.bien("capas", "demo/uno", *NIVEL, **env)

    def no_capas(self, motivo, **env):
        return self.falla(motivo, "capas", "demo/uno", *NIVEL, **env)

    def destino(self):
        ruta, = (self.salida / "entregas" / "demo" / "uno").iterdir()
        return ruta

    def foto(self, carpeta):
        return {str(f.relative_to(carpeta)): (f.stat().st_mtime_ns, f.read_bytes())
                for f in carpeta.rglob("*") if f.is_file()}

    def renders(self, capa):
        return [d for d in self.apuntes("render") if Path(d["ruta"]).parent.name == capa]

    def sin_entrega(self):
        self.assertEqual([f.name for f in self.entregas.iterdir()], ["origen.json"])
        self.assertEqual(list(self.salida.glob("entregas/demo/uno/*/sumas.sha256")), [])

    def entregado(self):
        """Lo que ve vídeo: la entrega sin `.trabajo`, y la Ficha y las sumas de git."""
        entrega = {k: v for k, v in self.foto(self.destino()).items() if not k.startswith(".trabajo")}
        return entrega, self.foto(self.entregas)

    def pasa_el_comprobador(self):
        """Lo que escribe `gvag capas` lo acepta `gvag entrega`, con sus archivos."""
        self.bien("entrega", str(self.entregas / "uno.json"), "--carpeta", str(self.destino()))

    def sumas_casan(self):
        sumas = (self.destino() / "sumas.sha256").read_text()
        for linea in sumas.splitlines():
            suma, rel = linea.split("  ")
            self.assertEqual(hashlib.sha256((self.destino() / rel).read_bytes()).hexdigest(), suma, rel)
        self.assertEqual((self.entregas / "uno.sha256").read_text(), sumas)


def requeridas():
    return set(json.loads((REPO / "gvag" / "esquemas" / "entrega.1.schema.json").read_text())["required"])


def png(ancho, alto, color, valor=0):
    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))

    filas = (b"\0" + bytes([valor]) * (ancho * {0: 1, 2: 3, 6: 4}[color])) * alto
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, color, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(filas)) + trozo(b"IEND", b""))
