import fcntl
import json
import os
import shutil
import signal
import struct
import subprocess
import sys
import time
import unittest
import zlib
from unittest import mock

from dobles import ENTRADA, REPO, Arbol

sys.path.insert(0, str(REPO))
from gvag import plano as p  # noqa: E402

ZONA = {"nombre": "titulo", "caja": [8, 4, 40, 20], "tramo": [1, 3], "maximo": 100}
FFMPEG = shutil.which("ffmpeg")


def png(ancho, alto, pixel, puntos=()):
    """RGB o RGBA de un color, con algunos `puntos` {(x, y): color} distintos."""
    puntos = dict(puntos)
    crudo = b"".join(b"\0" + b"".join(bytes(puntos.get((x, y), pixel)) for x in range(ancho)) for y in range(alto))

    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))

    cabecera = struct.pack(">IIBBBBB", ancho, alto, 8, 2 if len(pixel) == 3 else 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", cabecera) + trozo(b"IDAT", zlib.compress(crudo)) + trozo(b"IEND", b"")


def danado(como):
    """Un PNG blanco que pasa `png_completo` y no se puede decodificar (datos) o trae mal el CRC (crc)."""
    b = bytearray(png(64, 36, (255, 255, 255)))
    fin = b.index(b"IEND") - 8  # el CRC de IDAT
    if como == "crc":
        b[fin:fin + 4] = b"abcd"
    else:
        i = b.index(b"IDAT")
        b[i + 6:fin] = b"\xff" * (fin - i - 6)
        b[fin:fin + 4] = struct.pack(">I", zlib.crc32(bytes(b[i:fin])))
    return bytes(b)


class Base(Arbol):
    def zonas(self, datos):
        (self.escena / "zonas.json").write_text(datos if isinstance(datos, str) else json.dumps(datos))

    def hechos(self, *n, plano="uno", nivel="alto"):
        self.bien("fotograma", f"demo/{plano}", *map(str, n), "--nivel", nivel)
        serie, = self.series(plano, nivel)
        return serie

    def enteros(self, plano="uno"):
        """Los 6 en previo, que no pide síes."""
        self.bien("previo", f"demo/{plano}")
        serie, = self.series(plano)
        self.registro.unlink()
        return serie

    def ffmpeg(self):
        orden, = self.apuntes("ffmpeg")
        return orden["argv"]

    def cortar(self, serie, parcial, *args):
        """Manda SIGTERM a la orden con su ffmpeg a medias."""
        self.addCleanup(self.matar_vivos)
        with subprocess.Popen(self.orden(*args), cwd=self.tmp, env=dict(self.env, GVAG_FFMPEG="duerme"),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as orden:
            limite = time.monotonic() + 30
            while not (serie / parcial).exists():
                self.assertLess(time.monotonic(), limite)
                time.sleep(0.02)
            orden.send_signal(signal.SIGTERM)
            _, error = orden.communicate(timeout=30)
        self.assertIn("cortado", error)
        self.assertEqual(orden.returncode, 128 + signal.SIGTERM)
        limite = time.monotonic() + 10
        while self.vivos() and time.monotonic() < limite:
            time.sleep(0.02)
        self.assertEqual(self.vivos(), {})
        self.assertEqual(self.restos(serie), [])

    def restos(self, serie):
        return sorted(f.name for f in serie.glob("*parcial*"))


class Zonas(Base):
    def test_en_verde_con_una_sola_orden_y_un_turno(self):
        self.zonas({"uno": [ZONA, dict(ZONA, nombre="pie", tramo=[4, 5])]})
        serie = self.enteros()
        salida = self.bien("zona", "demo/uno", "--nivel", "previo", GVAG_LUZ="40,2:90")
        self.assertIn("titulo: máximo 90 (límite 100), media 56.7, peor el 2: bien", salida)
        self.assertIn("pie: máximo 40 (límite 100), media 40.0, peor el 4: bien", salida)
        self.assertEqual([d["recurso"] for d in self.apuntes("gvrun")], ["cpu"])
        argv = self.ffmpeg()
        self.assertEqual([argv[i + 1] for i, a in enumerate(argv) if a == "-start_number"], ["1", "4"])
        self.assertIn("crop=16:8:4:2", argv[argv.index("-filter_complex") + 1])  # previo, al 50 %
        self.assertEqual(self.restos(serie), [])

    def test_en_rojo_dice_los_que_se_pasan(self):
        self.zonas({"uno": [ZONA]})
        serie = self.enteros()
        r = self.gvag("zona", "demo/uno", "--nivel", "previo", GVAG_LUZ="40,1:101,2:200,4:250")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("peor el 2: SE PASA en 1-2", r.stdout)
        self.assertIn("se pasan del máximo: titulo", r.stderr)
        self.assertEqual(self.restos(serie), [])

    def test_tramo_incompleto_dice_cuales_y_como_sacarlos(self):
        self.zonas({"uno": [dict(ZONA, tramo=[0, 5])]})
        self.falla("los fotogramas 0-5 de demo/uno: bin/gvag render demo/uno --nivel alto", "zona", "demo/uno")
        self.zonas({"uno": [ZONA]})
        self.hechos(2)
        self.registro.unlink()
        self.falla("los fotogramas 1, 3 de demo/uno: bin/gvag fotograma demo/uno 1 3 --nivel alto", "zona", "demo/uno")
        self.assertEqual(self.apuntes("gvrun"), [])
        self.falla("bin/gvag previo demo/uno", "zona", "demo/uno", "--nivel", "previo")
        self.assertEqual(self.series(), [])  # no crea la Serie

    def test_sin_zonas(self):
        self.falla("demo/uno no tiene zonas del texto", "zona", "demo/uno")
        self.zonas({"velo": [ZONA]})
        self.falla("demo/uno no tiene zonas del texto", "zona", "demo/uno")
        self.falla("demo/uno no tiene zonas del texto", "hoja", "demo/uno", "--zona")

    def test_un_zonas_json_mal_escrito_dice_que_falla(self):
        def con(**cambios):
            return {"uno": [dict(ZONA, **cambios)]}

        casos = [
            ("{", "no se puede leer"), ([ZONA], "tiene que ser un objeto"),
            ({"otro": [ZONA]}, "no tiene el plano «otro»"), ({"uno": []}, "lista de zonas, no vacía"),
            ({"uno": ZONA}, "lista de zonas, no vacía"), ({"uno": [3]}, "zona 1: tiene que ser un objeto"),
            (con(color=1), "claves desconocidas: color"), ({"uno": [{"nombre": "a"}]}, "faltan claves: caja, maximo"),
            (con(nombre=" "), "«nombre»"), (con(nombre=3), "«nombre»"), (con(nombre="a\nb"), "«nombre»"),
            ({"uno": [ZONA, ZONA]}, "dos zonas con el mismo nombre"),
            ({"uno": [ZONA], "velo": [dict(ZONA, maximo=300)]}, "«velo», zona 1: «maximo»"),
        ]
        casos += [(con(caja=c), "«caja»") for c in ([0, 0, 0, 4], [0, 4, 8, 4], [-1, 0, 8, 8], [0, 0, 65, 8],
                                                      [0, 0, 8, 37], [0, 0, True, 8], [0, 0, 8.0, 8], [0, 0, 8], "todo")]
        casos += [(con(tramo=t), "«tramo»") for t in ([3, 1], [-1, 2], [0, 6], [True, 2], [1], None)]
        casos += [(con(maximo=m), "«maximo»") for m in (-1, 256, True, "90", float("nan"))]
        planos = p.planos_de  # en el mismo proceso: la validación no necesita lanzar `gvag`
        from gvag import zona
        from gvag.config import Fallo
        uno = p.Plano("demo", "uno", ENTRADA)
        uno.carpeta = self.escena
        p.planos_de = lambda _: {"uno": ENTRADA, "velo": ENTRADA}
        self.addCleanup(setattr, p, "planos_de", planos)
        for datos, motivo in casos:
            with self.subTest(datos=datos):
                self.zonas(datos)
                with self.assertRaises(Fallo) as e:
                    zona.zonas_de(uno)
                self.assertIn(motivo, str(e.exception))
        self.zonas(con(caja=[0, 0, 64, 36], tramo=[0, 5], maximo=99.5))
        self.assertEqual(len(zona.zonas_de(uno)), 1)

    def test_la_caja_se_escala_hacia_fuera_sin_salir_del_cuadro(self):
        from gvag import zona
        from gvag.serie import Serie
        serie = Serie.__new__(Serie)
        serie.plano, serie.valores = p.Plano("demo", "uno", ENTRADA), {"porcentaje": 50}
        self.assertEqual(zona.caja_en(serie, [3, 3, 9, 9]), (1, 1, 4, 4))
        self.assertEqual(zona.caja_en(serie, [3, 3, 4, 4]), (1, 1, 1, 1))
        self.assertEqual(zona.caja_en(serie, [63, 35, 64, 36]), (31, 17, 1, 1))
        serie.plano = p.Plano("demo", "uno", dict(ENTRADA, size=[65, 37]))  # 32x18 en previo
        self.assertEqual(zona.caja_en(serie, [64, 36, 65, 37]), (31, 17, 1, 1))

    def test_bytes_de_menos_y_fallo_de_ffmpeg(self):
        self.zonas({"uno": [ZONA]})
        serie = self.enteros()
        self.falla("bytes y se esperaban 384", "zona", "demo/uno", "--nivel", "previo", GVAG_FFMPEG="corto")
        self.falla("fallo de ffmpeg de prueba", "zona", "demo/uno", "--nivel", "previo", GVAG_FFMPEG="falla")
        self.assertEqual(self.restos(serie), [])

    def test_un_corte_no_deja_procesos_ni_restos(self):
        self.zonas({"uno": [ZONA]})
        self.cortar(self.enteros(), "zona0.parcial.gris", "zona", "demo/uno", "--nivel", "previo")

    def test_sin_sitio_no_pide_turno(self):
        self.zonas({"uno": [ZONA]})
        self.enteros()
        r = self.parcheado("import shutil, types\nshutil.disk_usage = lambda _: types.SimpleNamespace(free=10)",
                           "zona", "demo/uno", "--nivel", "previo")
        self.assertIn("no cabe", r.stderr, r.stdout)
        self.assertEqual(self.apuntes("gvrun"), [])

    def test_zonas_json_no_entra_en_la_huella(self):
        antes = p.huella(self.escena, REPO / "gvag" / "dentro.py", ENTRADA, {}, {})
        self.zonas({"uno": [ZONA]})
        self.assertEqual(p.huella(self.escena, REPO / "gvag" / "dentro.py", ENTRADA, {}, {}), antes)
        self.zonas({"uno": [dict(ZONA, maximo=1)]})
        self.assertEqual(p.huella(self.escena, REPO / "gvag" / "dentro.py", ENTRADA, {}, {}), antes)
        plano = p.Plano("demo", "uno", ENTRADA)
        plano.carpeta = self.escena
        actual = p.huella_actual(plano, "alto")
        (self.escena / "zonas.json").unlink()
        self.assertEqual(p.huella_actual(plano, "alto"), actual)


class Hoja(Base):
    def numeros(self):
        argv = self.ffmpeg()
        return [int(argv[i + 1][-8:-4]) for i, a in enumerate(argv) if a == "-i"]

    def grafo(self):
        argv = self.ffmpeg()
        return argv[argv.index("-filter_complex") + 1]

    def test_con_huecos_y_con_numeros_sueltos(self):
        serie = self.hechos(0, 2, 5)
        self.registro.unlink()
        self.assertEqual(self.bien("hoja", "demo/uno"), f"{serie / 'hoja.png'}\n")
        self.assertEqual(self.numeros(), [0, 2, 5])
        self.assertIn("tile=2x2", self.grafo())
        self.assertNotIn("drawbox", self.grafo())
        self.assertNotIn("overlay", self.grafo())
        self.assertEqual([d["recurso"] for d in self.apuntes("gvrun")], ["cpu"])
        self.assertTrue((serie / "hoja.png").is_file())
        self.assertEqual(self.restos(serie), [])
        self.registro.unlink()
        self.bien("hoja", "demo/uno", "5", "2", "5")
        self.assertEqual(self.numeros(), [2, 5])
        self.assertIn("text='5'", self.grafo())

    def test_pide_los_que_faltan_por_su_numero(self):
        self.falla("no hay ningún fotograma hecho", "hoja", "demo/uno")
        self.falla("no están hechos los fotogramas 1 de demo/uno en alto", "hoja", "demo/uno", "1")
        self.assertEqual(self.series(nivel="alto"), [])
        self.hechos(0)
        self.falla("no están hechos los fotogramas 1, 3-4", "hoja", "demo/uno", "0", "1", "3", "4")
        self.falla("fuera de rango", "hoja", "demo/uno", "6")

    def test_reparte_16_con_el_primero_y_el_ultimo_y_tiene_tope(self):
        self.planos({"uno": dict(ENTRADA, frames=40)})
        self.bien("previo", "demo/uno")
        self.registro.unlink()
        self.bien("hoja", "demo/uno", "--nivel", "previo")
        numeros = self.numeros()
        self.assertEqual((len(set(numeros)), numeros[0], numeros[-1]), (16, 0, 39))
        self.assertIn("tile=4x4", self.grafo())
        self.falla("36 fotogramas como mucho, y pides 37", "hoja", "demo/uno", "--nivel", "previo", *map(str, range(37)))

    def test_un_corte_no_deja_procesos_ni_restos(self):
        self.cortar(self.hechos(0), "hoja.parcial.png", "hoja", "demo/uno")

    def test_un_corte_antes_de_ponerla_en_su_sitio_no_deja_restos(self):
        serie = self.hechos(0)
        r = self.parcheado("_c = tandas.con_ffmpeg\ndef c(*a):\n    _c(*a)\n    raise tandas.Cortado(signal.SIGTERM)\n"
                           "tandas.con_ffmpeg = c", "hoja", "demo/uno")
        self.assertIn("cortado", r.stderr, r.stdout)
        self.assertEqual(self.restos(serie), [])

    def test_los_numeros_valen_antes_y_despues_de_las_opciones(self):
        self.hechos(0, 1, 2)
        for args in (["0", "2", "--nivel", "alto"], ["--nivel", "alto", "0", "2"], ["0", "--nivel", "alto", "2"]):
            with self.subTest(args=args):
                self.registro.unlink()
                self.bien("hoja", "demo/uno", *args)
                self.assertEqual(self.numeros(), [0, 2])
        self.bien("fotograma", "demo/uno", "--nivel", "alto", "0", "1")
        self.bien("fotograma", "demo/uno", "0", "--nivel", "alto", "1")
        self.falla("unrecognized arguments: --nada", "hoja", "demo/uno", "--nivel", "alto", "--nada", codigo=2)
        self.falla("unrecognized arguments: 3", "estado", "demo/uno", "3", codigo=2)

    def test_las_casillas_se_reducen(self):
        self.planos({"uno": dict(ENTRADA, size=[960, 540])})
        self.hechos(0)
        self.registro.unlink()
        self.bien("hoja", "demo/uno")
        self.assertIn("scale=480:270", self.grafo())

    def test_el_gris_de_detras_es_el_mismo_en_los_tres(self):
        from gvag import hoja, tandas, zona
        from gvag.serie import Serie
        serie = Serie.__new__(Serie)
        serie.plano, serie.valores = p.Plano("demo", "velo", dict(ENTRADA, background="transparent")), {"porcentaje": 100}
        with mock.patch.object(tandas, "GRIS", 64):
            self.assertIn("0x404040", hoja._grafo(serie, [0], []))
            self.assertIn("+64*(1-", zona._filtro(serie, 100, 0, 0, 4, 4))
        self.enteros("velo")
        self.bien("previo", "demo/velo")
        self.assertIn("color=c=0x808080:s=32x18:r=12", self.ffmpeg())
        self.registro.unlink()
        self.parcheado("tandas.GRIS = 64", "previo", "demo/velo")
        self.assertIn("color=c=0x404040:s=32x18:r=12", self.ffmpeg())

    def test_transparente_con_zonas(self):
        self.zonas({"velo": [ZONA]})
        self.enteros("velo")
        self.bien("hoja", "demo/velo", "--nivel", "previo", "--zona")
        self.assertIn("color=c=0x808080:s=32x18", self.grafo())
        self.assertIn("drawbox=x=4:y=2:w=16:h=8", self.grafo())

    def test_no_toca_lo_aprobado_y_limpiar_lo_reconoce(self):
        self.bien("previo", "demo/uno")
        self.bien("aprobar", "demo/uno", "previo")
        serie, = self.series()
        antes = {f.name: f.stat().st_mtime_ns for f in serie.iterdir() if f.is_file()}
        self.bien("hoja", "demo/uno", "--nivel", "previo")
        self.assertEqual({n: (serie / n).stat().st_mtime_ns for n in antes}, antes)
        (serie / "si.json").unlink()
        (self.escena / "aprobado.json").unlink()
        (self.escena / "escena.py").write_text("VERSION = '2'\n")
        for nombre in ("hoja.parcial.png", "zona0.parcial.gris", "zona.log"):
            (serie / nombre).write_bytes(b"x")
        self.assertIn(f"{serie}: versión vieja", self.bien("limpiar"))

    def test_un_fallo_no_toca_la_hoja_anterior_ni_deja_restos(self):
        serie = self.hechos(0)
        (serie / "hoja.png").write_bytes(b"anterior")
        for modo, motivo in (("falla", "fallo de ffmpeg de prueba"), ("vacio", "ffmpeg no dejó su salida")):
            with self.subTest(modo=modo):
                self.falla(motivo, "hoja", "demo/uno", GVAG_FFMPEG=modo)
                self.assertEqual(self.restos(serie), [])
                self.assertEqual((serie / "hoja.png").read_bytes(), b"anterior")
        with open(serie / "cerrojo") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            self.falla("está en uso", "hoja", "demo/uno")


# En el CI no se omite: allí lo instala `ciInstall`, y si falta tiene que fallar.
@unittest.skipUnless(os.environ.get("CI") or FFMPEG, "no hay ffmpeg en esta máquina")
class DeVerdad(Base):
    def real(self, plano, *fotogramas):
        serie = self.hechos(0, 1, plano=plano)
        for n, datos in enumerate(fotogramas):
            (serie / f"{n:04d}.png").write_bytes(datos)
        (self.tmp / "fakes" / "ffmpeg").unlink(missing_ok=True)
        return serie

    def test_la_luz_conocida(self):
        self.zonas({"uno": [dict(ZONA, tramo=[0, 1], maximo=254)],
                    "velo": [dict(ZONA, tramo=[0, 1], maximo=128)]})
        # (255, 0, 0) es 54.21; el punto blanco de dentro de la caja, 255; el de fuera no cuenta.
        self.real("uno", png(64, 36, (255, 0, 0)),
                  png(64, 36, (255, 0, 0), {(8, 4): (255, 255, 255), (40, 4): (0, 255, 0)}))
        r = self.gvag("zona", "demo/uno")
        self.assertIn("máximo 255 (límite 254), media 54.2, peor el 1: SE PASA en 1", r.stdout, r.stderr)
        # Transparente: gris detrás; a media opacidad, el blanco queda en 192.
        self.real("velo", png(64, 36, (255, 255, 255, 0)), png(64, 36, (255, 255, 255, 128)))
        r = self.gvag("zona", "demo/velo")
        self.assertIn("máximo 192 (límite 128), media 160.0, peor el 1: SE PASA en 1", r.stdout, r.stderr)

    def test_un_fotograma_danado_no_da_verde(self):
        self.zonas({"uno": [dict(ZONA, tramo=[0, 2])]})
        negro = png(64, 36, (0, 0, 0))
        serie = self.real("uno", negro, negro, negro)
        for como in ("datos", "crc"):
            with self.subTest(como=como):
                (serie / "0001.png").write_bytes(danado(como))
                self.falla("zona.log", "zona", "demo/uno")
                self.falla("hoja.log", "hoja", "demo/uno", "0", "1")
                self.assertEqual(self.restos(serie), [])

    def test_el_maximo_no_se_redondea_a_la_baja(self):
        # (255, 0, 0) es 54.213: pasa de 54 y no de 54.5.
        self.zonas({"uno": [dict(ZONA, tramo=[0, 0], maximo=54), dict(ZONA, nombre="pie", tramo=[0, 0], maximo=54.5)]})
        self.real("uno", png(64, 36, (255, 0, 0)), png(64, 36, (255, 0, 0)))
        r = self.gvag("zona", "demo/uno")
        self.assertIn("titulo: máximo 55 (límite 54), media 55.0, peor el 0: SE PASA en 0", r.stdout, r.stderr)
        self.assertIn("pie: máximo 54 (límite 54.5), media 54.0, peor el 0: bien", r.stdout, r.stderr)

    def test_la_hoja_tiene_su_tamano(self):
        self.zonas({"velo": [ZONA]})
        serie = self.real("velo", png(64, 36, (0, 0, 0, 0)), png(64, 36, (255, 255, 255, 255)))
        self.bien("hoja", "demo/velo", "--zona")
        self.assertEqual(struct.unpack(">II", (serie / "hoja.png").read_bytes()[16:24]), (128, 36))


if __name__ == "__main__":
    unittest.main()
