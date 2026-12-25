"""Los tiempos de la Escena del faro, sin Blender."""
import copy
import json
import math
import sys
import unittest
from pathlib import Path

FARO = Path(__file__).resolve().parent.parent / "escenas" / "faro"
sys.path.insert(0, str(FARO))
import borde  # noqa: E402
import tiempos  # noqa: E402

ENTRADA = json.loads((FARO / "planos.json").read_text(encoding="utf-8"))["entrada"]
CIERRE = {"frames": 180, "tiempos": {
    "toma": "cierre", "linterna": [78, 96], "barrido": [87, 128], "haz": {"desde": 205, "hasta": 124, "medio": 6},
    "apaga": [147, 168], "ola": [0, 23], "anochece": [78, 110]}}
CIERRE_8S = {"frames": 240, "tiempos": {
    "toma": "cierre", "linterna": [100, 120], "barrido": [110, 160], "haz": {"desde": 205, "hasta": 124, "medio": 6},
    "apaga": [205, 228], "ola": [0, 23], "anochece": [100, 135]}}
PLANOS = {"entrada": ENTRADA, "cierre": CIERRE, "cierre de 8 s": CIERRE_8S}

TEXTO = (640, 270, 1800, 870)
ENLACE = (80, 372, 1200, 520)
DERIVA_MAXIMA = 0.05  # grados por fotograma: más ya se nota en un haz que tiene que parecer quieto


def todos(plano):
    return [tiempos.valores(plano, n) for n in range(plano["frames"])]


def angulos(plano, zona):
    """Entre qué ángulos se ve la zona desde la linterna."""
    lx, ly = tiempos.LINTERNA[plano["tiempos"]["toma"]]
    x0, y0, x1, y1 = zona
    esquinas = [math.degrees(math.atan2(y - ly, x - lx)) for x in (x0, x1) for y in (y0, y1)]
    return min(esquinas), max(esquinas)


class Haz(unittest.TestCase):
    def test_entrada_deja_libre_el_texto_desde_el_49(self):
        _, abajo = angulos(ENTRADA, TEXTO)
        for n in range(49, ENTRADA["frames"]):
            v = tiempos.valores(ENTRADA, n)
            self.assertGreater(v.angulo - v.medio, abajo, f"fotograma {n}")

    def test_entrada_cruza_el_texto_durante_el_barrido(self):
        arriba, abajo = angulos(ENTRADA, TEXTO)
        antes, durante = tiempos.valores(ENTRADA, 9), tiempos.valores(ENTRADA, 32)
        self.assertLess(antes.angulo + antes.medio, arriba)
        self.assertTrue(arriba < durante.angulo < abajo, durante)

    def test_cierre_pasa_el_enlace_en_el_117_y_lo_deja_en_el_128(self):
        abajo, _ = angulos(CIERRE, ENLACE)
        v = tiempos.valores(CIERRE, 117)
        self.assertLess(v.angulo - v.medio, abajo)
        for n in range(128, CIERRE["frames"]):
            v = tiempos.valores(CIERRE, n)
            self.assertLess(v.angulo + v.medio, abajo, f"fotograma {n}")

    def test_tras_el_barrido_solo_baja_y_muy_despacio(self):
        for nombre, plano in PLANOS.items():
            fin = plano["tiempos"]["barrido"][1]
            haz = plano["tiempos"]["haz"]
            sentido = 1 if haz["hasta"] > haz["desde"] else -1
            self.assertAlmostEqual(tiempos.valores(plano, fin).angulo, haz["hasta"])
            for n in range(fin, plano["frames"] - 1):
                paso = sentido * (tiempos.valores(plano, n + 1).angulo - tiempos.valores(plano, n).angulo)
                self.assertTrue(0 < paso <= DERIVA_MAXIMA, f"{nombre}, fotograma {n}: {paso}")

    def test_se_enciende_y_se_apaga_en_su_tramo(self):
        for nombre, plano in PLANOS.items():
            t, vs = plano["tiempos"], todos(plano)
            a, b = t["linterna"]
            self.assertEqual((vs[a].linterna, vs[a].haz, vs[b].linterna, vs[b].haz), (0, 0, 1, 1), nombre)
            fin = t["apaga"][1] if "apaga" in t else plano["frames"]
            self.assertTrue(all(v.haz == 0 for v in vs[fin:]), nombre)
            entero = vs[b:t["apaga"][0] + 1] if "apaga" in t else vs[b:]
            self.assertEqual({v.haz for v in entero}, {1}, nombre)
            self.assertEqual(vs[-1].linterna, 1, nombre)


class Tramos(unittest.TestCase):
    def test_la_ola_solo_existe_en_su_tramo_y_llena_el_cuadro(self):
        for nombre, plano in PLANOS.items():
            a, b = plano["tiempos"]["ola"]
            vs = todos(plano)
            for n, v in enumerate(vs):
                self.assertGreaterEqual(v.ola_delante, v.ola_detras)
                self.assertEqual(v.ola_delante > 0 and v.ola_detras < 1, a < n < b, f"{nombre}, fotograma {n}")
            self.assertTrue(any(v.ola_delante == 1 and v.ola_detras == 0 for v in vs), nombre)

    def test_la_ola_minima_llena_el_cuadro_empiece_donde_empiece(self):
        for a in range(5):
            plano = copy.deepcopy(ENTRADA)
            plano["tiempos"]["ola"] = [a, a + tiempos.OLA_MINIMA]
            self.assertTrue(any(v.ola_delante == 1 and v.ola_detras == 0 for v in todos(plano)), a)

    def test_anochece_en_su_tramo_y_la_entrada_es_siempre_de_noche(self):
        self.assertEqual({v.noche for v in todos(ENTRADA)}, {1})
        vs = todos(CIERRE)
        self.assertEqual({v.noche for v in vs[:79]}, {0})
        self.assertEqual({v.noche for v in vs[110:]}, {1})

    def test_la_camara_recorre_su_paseo_y_siempre_avanza(self):
        for nombre, plano in PLANOS.items():
            serie = [v.camara for v in todos(plano)]
            self.assertEqual((serie[0], serie[-1]), (0, 1), nombre)
            self.assertTrue(all(a < b for a, b in zip(serie, serie[1:])), nombre)

    def test_nada_salta_ni_da_tirones(self):
        # Cuánto puede cambiar cada valor en un fotograma, y cuánto puede cambiar ese cambio.
        topes = {"angulo": (6.5, 0.6), "linterna": (0.25, 0.1), "haz": (0.35, 0.2)}
        for nombre, plano in PLANOS.items():
            vs = todos(plano)
            for campo in tiempos.Valores._fields:
                serie = [x for x in (getattr(v, campo) for v in vs) if x is not None]
                pasos = [b - a for a, b in zip(serie, serie[1:])]
                tirones = [b - a for a, b in zip(pasos, pasos[1:])]
                paso, tiron = topes.get(campo, (0.2, 0.07))
                self.assertLessEqual(max(map(abs, pasos)), paso, f"{nombre}, {campo}")
                self.assertLessEqual(max(map(abs, tirones)), tiron, f"{nombre}, {campo}")


class Ola(unittest.TestCase):
    """Los bordes, en píxeles: la Escena por encima de la cresta, el vídeo por debajo del encaje."""

    X = range(-100, borde.ANCHO + 101, 20)

    def bordes(self):
        for nombre, plano in PLANOS.items():
            a, b = plano["tiempos"]["ola"]
            baja = plano["tiempos"]["toma"] == "cierre"
            lista = []
            for n in range(a, b + 1):
                ola, s = tiempos.valores(plano, n).ola, (n - a) / 30
                filas = [[borde.cresta(x, ola, s, i, baja) for x in self.X] for i in range(len(borde.FILAS))]
                lista.append((n, filas, [borde.encaje(x, ola, s, baja) for x in self.X]))
            yield nombre, baja, lista

    def test_solo_hay_ola_en_su_tramo(self):
        for nombre, plano in PLANOS.items():
            a, b = plano["tiempos"]["ola"]
            con = [n for n, v in enumerate(todos(plano)) if v.ola is not None]
            self.assertEqual(con, list(range(a, b + 1)), nombre)

    def test_empieza_y_acaba_fuera_del_cuadro(self):
        for nombre, baja, lista in self.bordes():
            abajo, arriba = (lista[-1], lista[0]) if baja else (lista[0], lista[-1])
            for i, fila in enumerate(abajo[1]):
                self.assertGreater(min(fila) - borde.GARRA[i], borde.ALTO, f"{nombre}: asoma la fila {i}")
            self.assertGreater(min(abajo[2]), borde.ALTO, f"{nombre}: asoma el encaje")
            self.assertLess(max(arriba[2]) + borde.FLECOS, 0, f"{nombre}: quedan flecos con el vídeo entero")

    def test_en_algun_fotograma_llena_el_cuadro_ella_sola(self):
        for nombre, _, lista in self.bordes():
            llenos = [n for n, filas, encaje in lista
                      if max(filas[0]) < 0 and min(encaje) - borde.TAPADO > borde.ALTO]
            self.assertTrue(llenos, nombre)

    def test_el_agua_tapa_el_borde_del_video_y_las_filas_van_en_orden(self):
        for nombre, _, lista in self.bordes():
            for n, filas, encaje in lista:
                for alta, baja in zip(filas, filas[1:]):
                    self.assertTrue(all(a < b + borde.FALDA for a, b in zip(alta, baja)), f"{nombre}, fotograma {n}")
                for pie, fin in zip(filas[-1], encaje):
                    alto = fin - borde.TAPADO  # desde aquí está pintado el vídeo
                    donde = f"{nombre}, fotograma {n}: {pie:.0f} y {fin:.0f}"
                    self.assertTrue(pie < alto or alto > borde.ALTO or pie < 0, f"el vídeo asoma sobre el agua, {donde}")
                    self.assertTrue(pie + borde.FALDA < max(alto, 0) or alto > borde.ALTO, f"la falda asoma entre los flecos, {donde}")

    def test_los_dos_bordes_ondulan(self):
        for turno in (borde.FILAS[0], borde.ENCAJE):
            quieta = [borde.linea(x, 0, turno) for x in self.X]
            self.assertGreater(max(quieta) - min(quieta), borde.VAIVEN)
            self.assertLessEqual(max(map(abs, quieta)), borde.VAIVEN)
            pasos = [abs(borde.linea(x, 0.1, turno) - y) for x, y in zip(self.X, quieta)]
            self.assertGreater(max(pasos), 3)

    def test_la_bajada_es_la_subida_al_reves(self):
        for turno in (*borde.FILAS, borde.ENCAJE):
            for k in range(11):
                self.assertAlmostEqual(borde.pasada(k / 10, turno, True), borde.pasada(1 - k / 10, turno))
        for n in range(72, 96):
            v = tiempos.valores(ENTRADA, n)
            self.assertAlmostEqual(borde.pasada(v.ola, 0), v.ola_delante)
            self.assertAlmostEqual(borde.pasada(v.ola, 1), v.ola_detras)

    def test_las_garras_van_seguidas_de_lado_a_lado_y_salen_de_la_semilla(self):
        for i in range(len(borde.FILAS)):
            lista = borde.garras(7, i)
            self.assertEqual(lista, borde.garras(7, i))
            self.assertNotEqual(lista, borde.garras(8, i))
            self.assertLess(lista[0].x - lista[0].sube, -borde.LADOS + 1)
            self.assertGreater(lista[-1].x + lista[-1].baja, borde.ANCHO + borde.LADOS)
            for una, otra in zip(lista, lista[1:]):
                self.assertAlmostEqual(una.x + una.baja, otra.x - otra.sube)
                self.assertGreater(borde.alzada(una.x, una), 0.94)
                self.assertEqual(borde.alzada(una.x + una.baja, una), 0)
                self.assertLessEqual(una.largo, borde.GARRA[i])


class Datos(unittest.TestCase):
    def falla(self, motivo, **cambios):
        plano = copy.deepcopy(ENTRADA)
        plano["tiempos"].update(cambios)
        with self.assertRaisesRegex(ValueError, motivo):
            tiempos.comprobar(plano)

    def test_dice_lo_que_esta_mal(self):
        self.falla("sobran .'olas'", olas=[1, 2])
        self.falla("toma 'otra' no es una de", toma="otra")
        self.falla(r"barrido es \[49, 9\]", barrido=[49, 9])
        self.falla("entre 0 y 95", ola=[72, 96])
        self.falla(r"linterna es \[0, 8.5\]", linterna=[0, 8.5])
        self.falla("necesita 10 fotogramas", ola=[72, 80])
        self.falla("antes de acabar el barrido", apaga=[40, 60])
        self.falla("desde, hasta y medio", haz={"desde": -62, "hasta": 69})
        self.falla("desde, hasta y medio", haz={"desde": -62, "hasta": "69", "medio": 6})
        self.falla("medio va entre 0 y 45", haz={"desde": -62, "hasta": 69, "medio": 0})
        plano = copy.deepcopy(ENTRADA)
        del plano["tiempos"]["barrido"]
        with self.assertRaisesRegex(ValueError, "faltan .'barrido'"):
            tiempos.comprobar(plano)


if __name__ == "__main__":
    unittest.main()
