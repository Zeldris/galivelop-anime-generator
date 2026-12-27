"""Las cuentas de `gvag/mezcla_capas.py`, con numpy: el del Python que corre los tests o, si no, el de Blender."""
import importlib.util
import json
import struct
import subprocess
import sys
import tempfile
import types
import unittest
import zlib
from pathlib import Path
from unittest import mock

AQUI = Path(__file__).resolve().parent


def python_de_blender():
    try:
        config = json.loads((Path.home() / ".config" / "galivelop-anime" / "config.json").read_text(encoding="utf-8"))
        ejecutables = sorted(Path(config["blender"]).parent.glob("*/python/bin/python3*"))
    except (OSError, ValueError, KeyError):
        return None
    return next((e for e in ejecutables if not e.name.endswith("-config")), None)


if importlib.util.find_spec("numpy"):
    import numpy as np

    sys.path.insert(0, str(AQUI.parent / "gvag"))
    import mezcla_capas as mezcla

    def lleno(color, alto=2, ancho=2):
        return np.full((alto, ancho, len(color)), color, np.uint8)

    def leer_png(ruta):
        """(color type, puntos) de un PNG escrito con el filtro «Up», deshecho a mano."""
        datos, i, idat = ruta.read_bytes(), 8, b""
        while i < len(datos):
            largo, tipo = struct.unpack(">I4s", datos[i:i + 8])
            cuerpo = datos[i + 8:i + 8 + largo]
            if tipo == b"IHDR":
                ancho, alto, _, color = struct.unpack(">IIBB", cuerpo[:10])
            elif tipo == b"IDAT":
                idat += cuerpo
            i += 12 + largo
        canales = {0: 1, 6: 4}[color]
        paso, crudo = ancho * canales + 1, zlib.decompress(idat)
        arriba, filas = bytes(paso - 1), []
        for y in range(alto):
            filtro, fila = crudo[y * paso], crudo[y * paso + 1:(y + 1) * paso]
            assert filtro == 2, filtro
            arriba = bytes((a + b) % 256 for a, b in zip(fila, arriba))
            filas.append(list(arriba))
        forma = (alto, ancho) if canales == 1 else (alto, ancho, canales)
        return color, np.array(filas, np.uint8).reshape(forma)

    class Cuentas(unittest.TestCase):
        def haz(self, render, fondo):
            render, fondo = lleno(render), lleno(fondo)
            haz = mezcla.sacar_haz(render, fondo)
            return haz[0, 0].tolist(), mezcla.medir(render, fondo, haz)["max"]

        def test_el_haz_que_aclara(self):
            haz, error = self.haz((138, 10, 10), (10, 10, 10))
            self.assertEqual(haz[3], 133)  # ceil(127 / 245 * 255)
            self.assertLessEqual(error, 1)

        def test_el_haz_que_oscurece(self):
            haz, error = self.haz((100, 200, 200), (200, 200, 200))
            self.assertEqual(haz[3], 127)  # ceil(99 / 200 * 255)
            self.assertLessEqual(error, 1)

        def test_un_nivel_junto_a_los_extremos_no_es_haz(self):
            for render, fondo in (((0, 30, 50), (1, 30, 50)), ((255, 30, 50), (254, 30, 50)),
                                  ((31, 30, 50), (30, 31, 50))):
                haz, error = self.haz(render, fondo)
                self.assertEqual(haz, [0, 0, 0, 0], (render, fondo))
                self.assertLessEqual(error, 1)

        def test_la_ola_se_ajusta_a_la_mezcla_en_srgb(self):
            fondo, canto = (20, 30, 40), (220, 230, 240)
            visto = [round((178 * c + 77 * f) / 255) for c, f in zip(canto, fondo)]
            ola = mezcla.ajustar_ola(lleno(visto), lleno(fondo), lleno((*canto, 128)), lleno((0, 0, 0, 0)))
            self.assertEqual(int(ola[0, 0, 3]), 179)  # 178 y el redondeo del píxel visto
            self.assertLessEqual(int(np.abs(ola[0, 0, :3].astype(int) - canto).max()), 2)
            sobre_video = mezcla.ajustar_ola(lleno(visto), lleno(fondo), lleno((*canto, 128)), lleno((0, 0, 0, 255)))
            self.assertEqual(sobre_video[0, 0].tolist(), [*canto, 128])

        def test_medir_cuenta_lo_que_no_casa(self):
            render = lleno((10, 10, 10), 1, 4)
            render[0, 0] = (19, 10, 10)
            vacio = lleno((0, 0, 0, 0), 1, 4)
            self.assertEqual(mezcla.medir(render, lleno((10, 10, 10), 1, 4), vacio), {"pct": 25.0, "max": 9})
            tapa = mezcla.medir(lleno((10, 10, 10)), lleno((10, 10, 10)), lleno((0, 0, 0, 0)),
                                lleno((0, 0, 0, 0)), np.zeros((2, 2), np.uint8), lleno((60, 10, 10, 255)))
            self.assertEqual(tapa, {"pct": 100.0, "max": 50})

        def test_el_borde_de_la_ola_sobre_el_video_se_mide_en_luz_lineal(self):
            video, ola = (207, 216, 221), (20, 40, 60)
            # A medias en luz lineal, como Blender; en sRGB saldría (113, 128, 140).
            casa, no_casa = lleno((152, 160, 166)), lleno((113, 128, 140))
            capas = (lleno((9, 9, 9)), lleno((0, 0, 0, 0)), lleno((*video, 255)))
            blanca, negra = np.full((2, 2), 255, np.uint8), np.zeros((2, 2), np.uint8)
            borde = lleno((*ola, 128))
            self.assertEqual(mezcla.medir(casa, *capas, blanca, borde)["pct"], 0.0)
            self.assertEqual(mezcla.medir(no_casa, *capas, blanca, borde)["pct"], 100.0)
            # Sobre la Escena, en sRGB, que es como se ajusta la ola.
            self.assertEqual(mezcla.medir(lleno((15, 25, 35)), *capas, negra, borde)["max"], 0)

        def test_el_png_se_lee_como_se_escribio(self):
            azar = np.random.default_rng(7)
            with tempfile.TemporaryDirectory() as tmp:
                for forma, color in (((5, 3), 0), ((5, 3, 4), 6)):
                    puntos = azar.integers(0, 256, forma, np.uint8)
                    mezcla.escribir_png(Path(tmp) / "a.png", puntos)
                    leido, vuelta = leer_png(Path(tmp) / "a.png")
                    self.assertEqual(leido, color)
                    self.assertEqual(vuelta.tolist(), puntos.tolist())

    class Mezclar(unittest.TestCase):
        """Un fotograma de la ola entero, con las capas crudas puestas a mano en vez de leídas por Blender."""

        def mezclar(self, visto, ola, borde, conos):
            fondo = (20, 30, 40)
            puestos = {"serie": lleno((*visto, 255)), "fondo": lleno((*fondo, 255)), "ola": lleno(ola),
                       "ola-mascara": lleno((0, 0, 0, 0)), "ola-borde": lleno(borde)}
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            tmp = Path(tmp.name)
            for c in ("fondo", "haz", "ola", "ola-mascara", "ola-borde"):
                (tmp / "destino" / c).mkdir(parents=True)
            (tmp / "trabajo" / "fondo").mkdir(parents=True)
            (tmp / "trabajo" / "fondo" / "0000.png").write_bytes(b"crudo")
            (tmp / "trabajo" / "cono.jsonl").write_text(conos)
            pedido = {"serie": str(tmp / "serie"), "trabajo": str(tmp / "trabajo"), "destino": str(tmp / "destino"),
                      "ola": [0, 0]}
            dentro = types.SimpleNamespace(asegurar=lambda ruta: None)
            with mock.patch.object(mezcla, "leer", lambda ruta: puestos[Path(ruta).parent.name]), \
                    mock.patch.object(mezcla, "dentro", dentro, create=True):
                medida = mezcla.mezclar(pedido, 0)
            return medida, leer_png(tmp / "destino" / "ola-borde" / "0000.png")[1]

        def test_el_borde_y_la_medida_van_con_el_alfa_de_la_ola_entregada(self):
            fondo, canto = (20, 30, 40), (220, 230, 240)
            visto = [round((178 * c + 77 * f) / 255) for c, f in zip(canto, fondo)]
            medida, borde = self.mezclar(visto, (*canto, 128), (255, 255, 255, 128),
                                         '{"n": 0, "cono": false}\n{"n": 0, "co')
            self.assertEqual(borde.tolist(), [[179, 179], [179, 179]])  # el alfa de `ola`, no los 128 de Blender
            self.assertEqual((medida.get("cono"), medida.get("ola_se_ve"), medida.get("borde_vacio")),
                             (False, True, False))

        def test_cubre_con_el_alfa_entregado(self):
            # Blender deja 250, por debajo de «tapa»; en sRGB el píxel es del todo de la ola.
            canto = (220, 230, 240)
            medida, _ = self.mezclar(canto, (*canto, 250), (0, 0, 0, 250), '{"n": 0, "cono": true}\n')
            self.assertEqual(medida["cubre"], 1.0)

else:
    PYTHON = python_de_blender()
    MOTIVO = "sin numpy y sin el Python de Blender de ~/.config/galivelop-anime/config.json"
    if PYTHON is None:
        print(f"test_mezcla OMITIDO: {MOTIVO}", file=sys.stderr)

    class ConElPythonDeBlender(unittest.TestCase):
        @unittest.skipIf(PYTHON is None, MOTIVO)
        def test_las_cuentas(self):
            fin = subprocess.run([str(PYTHON), "-B", "-m", "unittest", "test_mezcla"], cwd=AQUI, text=True,
                                 stdin=subprocess.DEVNULL, capture_output=True)
            self.assertEqual(fin.returncode, 0, fin.stdout + fin.stderr)
            self.assertNotIn("Ran 0 tests", fin.stderr)


if __name__ == "__main__":
    unittest.main()
