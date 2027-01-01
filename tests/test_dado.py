"""El d20 de la Escena del dado, sin Blender."""
import json
import math
import sys
import unittest
from pathlib import Path

DADO = Path(__file__).resolve().parent.parent / "escenas" / "dado"
sys.path.insert(0, str(DADO))
import caida  # noqa: E402
import d20  # noqa: E402

PLANOS = json.loads((DADO / "planos.json").read_text(encoding="utf-8"))


class Numeracion(unittest.TestCase):
    def test_lleva_del_1_al_20_y_las_caras_opuestas_suman_21(self):
        self.assertEqual(sorted(d20.CARAS), list(range(1, 21)))
        for numero, cara in d20.CARAS.items():
            opuesta = d20.CARAS[21 - numero]
            self.assertAlmostEqual(d20.punto(cara.normal, opuesta.normal), -1)

    def test_el_marco_de_cada_cara_no_sale_en_espejo(self):
        for numero, cara in d20.CARAS.items():
            with self.subTest(numero):
                for lado in (cara.derecha, cara.arriba, cara.normal):
                    self.assertAlmostEqual(d20.punto(lado, lado), 1)
                for a, b in zip(d20.cruz(cara.derecha, cara.arriba), cara.normal):
                    self.assertAlmostEqual(a, b)

    def test_los_trazos_de_cada_numero_caben_en_su_cara(self):
        for numero in d20.CARAS:
            for trazo in d20.trazos(numero):
                for punto in trazo:
                    self.assertGreater(d20.al_borde(punto), 0.06, f"el {numero} se acerca demasiado al filo")


class Pose(unittest.TestCase):
    def test_arriba_queda_el_numero_pedido_y_derecho_para_la_camara(self):
        for numero, cara in d20.CARAS.items():
            for giro in (-25, 0, 25):
                with self.subTest(numero=numero, giro=giro):
                    pose = d20.pose(numero, giro)
                    self.assertEqual(d20.arriba(pose), numero)
                    self.assertAlmostEqual(d20.girar(pose, cara.normal)[2], 1)
                    self.assertAlmostEqual(d20.girar(pose, cara.arriba)[1], math.cos(math.radians(giro)))

    def test_los_planos_son_las_tres_caidas_de_la_partida(self):
        self.assertEqual({n: p["tiempos"]["numero"] for n, p in PLANOS.items()},
                         {"dado-4": 4, "dado-3": 3, "dado-14": 14})
        for plano in PLANOS.values():
            self.assertEqual((plano["size"], plano["fps"]), ([1920, 1080], 30))
            self.assertLessEqual(abs(plano["tiempos"]["giro"]), 25)


class Caidas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.caidas = {n: caida.caer(p["tiempos"]["tirada"], p["tiempos"]["numero"], p["tiempos"]["giro"],
                                    p["tiempos"]["tercio"]) for n, p in PLANOS.items()}

    def test_cada_una_acaba_quieta_en_el_centro_con_su_numero_arriba(self):
        for nombre, c in self.caidas.items():
            with self.subTest(nombre):
                centro, giro = c.en(c.parada)
                self.assertEqual(centro, (0.0, 0.0, 1.0))
                self.assertEqual(d20.arriba(giro), PLANOS[nombre]["tiempos"]["numero"])
                self.assertEqual(c.en(c.parada + 2), (centro, giro))

    def test_no_da_un_salto_al_pararse(self):
        for nombre, c in self.caidas.items():
            with self.subTest(nombre):
                self.assertLess(math.dist(c.centros[-2], c.centros[-1]), 0.01)
                for a, b in zip(c.giros[-2], c.giros[-1]):
                    self.assertLess(math.dist(a, b), 0.015)

    def test_ponerle_los_numeros_no_cambia_la_forma_ni_el_dado_atraviesa_el_suelo(self):
        for nombre, c in self.caidas.items():
            with self.subTest(nombre):
                for k in range(0, len(c.centros), 40):
                    bajo = min(d20.girar(c.giros[k], p)[2] for p in caida.PUNTAS)
                    self.assertGreater(c.centros[k][2] + bajo, -0.05)

    def test_cae_en_un_segundo_y_deja_el_numero_a_la_vista(self):
        for nombre, c in self.caidas.items():
            plano = PLANOS[nombre]
            with self.subTest(nombre):
                self.assertTrue(0.9 <= c.parada <= 1.4, c.parada)
                self.assertLess(c.parada * plano["fps"], plano["tiempos"]["parada"])
                self.assertGreaterEqual(plano["frames"] - plano["tiempos"]["parada"], 1.5 * plano["fps"])

    def test_cada_una_llega_por_un_lado(self):
        lados = sorted(caida.desde(c) for c in self.caidas.values())
        huecos = [(b - a) % 360 for a, b in zip(lados, lados[1:] + lados[:1])]
        self.assertGreater(min(huecos), 45, lados)


class Temblor(unittest.TestCase):
    FPS = 30

    def _golpe(self, fotograma, fuerza=10.0):
        return caida.Golpe(fotograma / self.FPS, (0.0, 0.0), fuerza)

    def test_la_camara_no_se_mueve_antes_del_golpe(self):
        claves = caida.claves_temblor([self._golpe(16.1), self._golpe(40)], self.FPS)
        instantes = [t * self.FPS for t, _ in claves]
        self.assertAlmostEqual(instantes[0], 15.85)
        self.assertEqual(claves[0][1], 0.0)
        # Entre una sacudida y la siguiente, dos claves en la base: la recta que las une no sube.
        quietas = [d for f, (_, d) in zip(instantes, claves) if 22.1 - 1e-6 <= f <= 39.75 + 1e-6]
        self.assertEqual(quietas, [0.0, 0.0])

    def test_dos_golpes_juntos_se_suman(self):
        uno, otro = self._golpe(16.1), self._golpe(21.1, 8.0)
        claves = caida.claves_temblor([uno, otro], self.FPS)
        for t, sube in claves:
            solos = caida.temblor([uno], t, self.FPS) + caida.temblor([otro], t, self.FPS)
            self.assertAlmostEqual(sube, solos)
        self.assertAlmostEqual(caida.temblor([uno], uno.t, self.FPS), 0.016)
        self.assertEqual(caida.temblor([self._golpe(16.1, 6.9)], uno.t, self.FPS), 0.0)
        instantes = [t * self.FPS for t, _ in claves]
        self.assertLessEqual(max(b - a for a, b in zip(instantes, instantes[1:])), 0.5 + 1e-6)
        self.assertEqual(claves[-1][1], 0.0)

    def test_un_golpe_apunta_el_contacto_mas_fuerte_de_su_ventana(self):
        # En esta tirada el primer contacto del cuarto golpe es flojo y el fuerte llega 0,018 s después.
        t = PLANOS["dado-3"]["tiempos"]
        golpe = caida.caer(t["tirada"], t["numero"], t["giro"], t["tercio"]).golpes[3]
        self.assertAlmostEqual(golpe.t, 0.790, places=3)
        self.assertAlmostEqual(golpe.fuerza, 5.3, places=1)


if __name__ == "__main__":
    unittest.main()
