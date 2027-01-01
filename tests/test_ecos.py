"""El golpe de eco-1-piedras, sin Blender ni el dibujo."""
import importlib
import json
import math
import random
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ECOS = Path(__file__).resolve().parent.parent / "escenas" / "ecos"
PLANO = json.loads((ECOS / "planos.json").read_text(encoding="utf-8"))["eco-1-piedras"]
CORTE = 28  # fotogramas del golpe al corte del montaje
PIXEL = 0.0015  # metros que mide, más o menos, un píxel del dibujo junto a la cámara


def de_ecos(*nombres):
    """Los módulos de esta Escena: otras tienen alguno con el mismo nombre."""
    sys.path.insert(0, str(ECOS))
    try:
        modulos = [importlib.import_module(n) for n in nombres]
    finally:
        sys.path.remove(str(ECOS))
    for modulo in modulos:
        assert Path(modulo.__file__).parent == ECOS, modulo.__file__
    return modulos


lugar, movimiento = de_ecos("lugar", "movimiento")


OTRA_VEZ = "import sys; sys.path.insert(0, sys.argv[1]); import movimiento; print([c.poses[-1] for c in movimiento.todo(int(sys.argv[2]))])"


class Golpe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # El cálculo tarda: el segundo, para compararlos, va a la vez y en otro proceso.
        cls.otra = subprocess.Popen([sys.executable, "-B", "-c", OTRA_VEZ, str(ECOS), str(PLANO["semilla"])], stdout=subprocess.PIPE, text=True)
        for cierra in (cls.otra.stdout.close, cls.otra.wait, cls.otra.kill):  # del último al primero
            cls.addClassCleanup(cierra)
        cls.tramos = lugar.grieta(PLANO["semilla"])
        cls.cuerpos = movimiento.todo(PLANO["semilla"])
        cls.bloques = [c for c in cls.cuerpos if c.clase == "bloque"]
        cls.final = PLANO["frames"] - 1 - PLANO["tiempos"]["golpe"]

    def test_antes_del_golpe_nada_se_mueve(self):
        for n in range(-PLANO["tiempos"]["golpe"], 1):
            self.assertTrue(all(c.en(n) is None for c in self.cuerpos), f"algo ha salido {n} fotogramas tras el golpe")
            self.assertTrue(all(lugar.abierta(n - nudo.llega) == 0 for tramo in self.tramos for nudo in tramo))

    def test_cada_piedra_acaba_quieta_y_apoyada(self):
        for k, c in enumerate(self.cuerpos):
            with self.subTest(k, clase=c.clase):
                self.assertLess(c.parado, self.final - 3)
                fin = c.vertices(self.final)
                self.assertLess(max(map(math.dist, fin, c.vertices(c.parado))), 1e-9)
                altos = sorted(z for _, _, z in fin)
                self.assertAlmostEqual(altos[0], 0, places=6)
                # Tres puntos en el suelo, o casi: no se queda de canto.
                self.assertLess(altos[2], PIXEL + 0.13 * c.radio)

    def test_no_salta_al_quedarse_parada(self):
        for k, c in enumerate(self.cuerpos):
            with self.subTest(k, clase=c.clase):
                self.assertLess(math.dist(c.poses[-1][0], c.poses[-2][0]), 0.004)

    def test_al_caer_no_se_hunde_en_el_suelo(self):
        for k, c in enumerate(self.cuerpos):
            fuera = c.clase in ("bloque", "esquirla")
            n = c.sale
            while n <= c.parado:
                bajo = min(z for _, _, z in c.vertices(n))
                fuera = fuera or bajo > 0  # las del suelo nacen dentro de la grieta
                if fuera:
                    self.assertGreater(bajo, -min(0.018, 0.3 * c.radio), f"cuerpo {k} ({c.clase}), fotograma {n}")
                n += 0.5
            self.assertTrue(fuera, f"el cuerpo {k} no llega a salir de la grieta")

    def test_acaban_sobre_el_suelo_del_dibujo_y_no_sobre_la_grieta(self):
        for k, c in enumerate(self.cuerpos):
            x, y, _ = c.poses[-1][0]
            if y < 1.2:
                continue
            with self.subTest(k, clase=c.clase):
                u, v = lugar.en_dibujo((x, y, 0))
                self.assertGreater(v, lugar.filo(u))
                self.assertGreater(lugar.a_la_grieta((x, y, 0), self.tramos), 0)

    def test_la_grieta_crece_y_no_encoge(self):
        anchos = [[lugar.abierta(n / 2 - a.llega) for a, _ in self.tramos] for n in range(0, 2 * self.final)]
        for antes, luego in zip(anchos, anchos[1:]):
            self.assertTrue(all(x <= y for x, y in zip(antes, luego)))
        self.assertTrue(all(x == 1 for x in anchos[-1]))
        # Corre: a los 2 fotogramas ha roto parte, no todo; a los 6 ha llegado a todas partes.
        rotos = [sum(a.llega < n for a, _ in self.tramos) / len(self.tramos) for n in (2, 6)]
        self.assertTrue(0.1 < rotos[0] < 0.7, rotos)
        self.assertGreater(rotos[1], 0.97)

    def test_la_grieta_sube_a_la_pared_hasta_los_bloques(self):
        alto = max((nudo for tramo in self.tramos for nudo in tramo if nudo.p[1] > lugar.COLUMNA - 0.01), key=lambda nudo: nudo.p[2])
        pie = min(z for c in self.bloques for _, _, z in c.vertices(c.sale))
        self.assertGreater(alto.p[2], pie - 0.05)
        # Primero llega la grieta; después se abre el hueco, que se ve desde medio fotograma antes, y luego se sueltan.
        abre = movimiento.asoma(self.tramos)
        self.assertLess(alto.llega, abre - 0.5)
        self.assertLess(abre, alto.llega + 2)
        for c in self.bloques:
            self.assertEqual(c.sale, abre)
            self.assertGreater(c.suelta, abre)

    def test_los_bloques_tapan_el_hueco_hasta_soltarse(self):
        """Sus caras son el trozo de dibujo que falta: sin huecos ni solapes, y quietas en su sitio."""
        borde = [lugar.punto(u, v, lugar.COLUMNA) for u, v in movimiento.HUECO]
        trozos = [movimiento.de_frente(c) for c in movimiento.partir(random.Random(5))[0]]
        self.assertEqual(len(trozos), movimiento.BLOQUES)
        self.assertAlmostEqual(sum(map(movimiento.area, trozos)), movimiento.area(borde))
        caras = []
        for k, c in enumerate(self.bloques):
            with self.subTest(k):
                inicio = c.vertices(c.sale)
                self.assertEqual(inicio, c.vertices(c.suelta - 0.25))
                self.assertAlmostEqual(min(y for _, y, _ in inicio), lugar.COLUMNA)
                # La única cara en el plano de la pared, y del lado de dentro del borde del hueco.
                cara = movimiento.de_frente([[inicio[i] for i in suya] for suya in c.caras])
                caras.append(movimiento.area(cara))
                for x, _, z in cara:
                    for (ax, _, az), (bx, _, bz) in zip(borde, borde[1:] + borde[:1]):
                        self.assertGreater(((bx - ax) * (az - z) - (bz - az) * (ax - x)) * self.sentido(borde), -1e-9)
        # Tallar las esquinas apenas come de la cara.
        self.assertGreater(sum(caras), 0.85 * movimiento.area(borde))

    @staticmethod
    def sentido(borde):
        medio = [sum(x) / len(borde) for x in zip(*borde)]
        (ax, _, az), (bx, _, bz) = borde[:2]
        return math.copysign(1, (bx - ax) * (az - medio[2]) - (bz - az) * (ax - medio[0]))

    def test_los_bloques_son_de_tamanos_desiguales(self):
        radios = sorted(c.radio for c in self.bloques)
        self.assertEqual(len(radios), movimiento.BLOQUES)
        self.assertGreater(radios[-1], 3 * radios[0])
        self.assertLess(radios[len(radios) // 2], 0.5 * radios[-1])

    def test_los_bloques_no_quedan_en_escalera(self):
        for k in range(3):
            self.assertLess(movimiento.en_fila(movimiento.partir(random.Random(k))[0]), 9)

    def test_los_bloques_salen_de_la_pared_y_no_la_atraviesan(self):
        lados = [lugar.punto(u, v, lugar.COLUMNA)[0] for u, v in movimiento.HUECO]
        for k, c in enumerate(self.bloques):
            salio, n = False, c.sale
            while n <= self.final:
                puntas = c.vertices(n)
                detras = [x for x, y, _ in puntas if y > lugar.COLUMNA + 0.005]
                with self.subTest(k, n=n):
                    self.assertFalse(salio and detras, "vuelve a entrar en la pared")
                    for x in detras:
                        self.assertTrue(min(lados) - 0.03 < x < max(lados) + 0.03, "atraviesa el lado del hueco")
                    for p in puntas:
                        metido = max((h for h, _ in movimiento.choques(p)), default=0)
                        self.assertLess(metido, 0.03, "se mete en la roca")
                salio = salio or not detras
                n += 0.25
            self.assertTrue(salio, "no llega a salir")
            self.assertLess(c.golpes[0][0], CORTE - 3, "cae cuando el montaje ya ha cortado")

    def test_los_bloques_acaban_a_la_vista_y_sin_pisarse(self):
        for k, c in enumerate(self.bloques):
            with self.subTest(k):
                u, v = lugar.en_dibujo(c.poses[-1][0])
                self.assertTrue(0 < u < lugar.ANCHO and 0 < v < lugar.ALTO, (u, v))
                for o in self.bloques[:k]:
                    self.assertGreater(math.dist(c.poses[-1][0], o.poses[-1][0]), 0.7 * (c.radio + o.radio))

    def test_sale_igual_dos_veces(self):
        salida, _ = self.otra.communicate()
        self.assertEqual(self.otra.returncode, 0)
        self.assertEqual(salida.strip(), str([c.poses[-1] for c in self.cuerpos]))

    def test_alturas_muy_distintas(self):
        altos = sorted(max(p[0][2] for p in c.poses) for c in self.cuerpos if c.clase == "piedra")
        self.assertGreater(altos[-3], 4 * altos[3])


class Reparto(unittest.TestCase):
    """Si un bloque no encuentra empuje se pasa al siguiente reparto."""

    def test_pasa_al_siguiente_reparto(self):
        with mock.patch.object(movimiento, "partir", return_value=["malo", "bueno", "otro"]), \
                mock.patch.object(movimiento, "_soltar", side_effect=lambda reparto, *_: None if reparto == "malo" else [reparto]):
            self.assertEqual(movimiento._bloques([], random.Random(1)), ["bueno"])

    def test_si_no_queda_ninguno_pide_otra_semilla(self):
        with mock.patch.multiple(movimiento, REPARTOS=3, INTENTOS=2), mock.patch.object(movimiento, "simular", return_value=False) as simular:
            with self.assertRaisesRegex(SystemExit, "3 repartos.*cambia «semilla»"):
                movimiento._bloques(lugar.grieta(1), random.Random(1))
        self.assertEqual(simular.call_count, 3 * 2)  # en cada reparto, el primer trozo ya no encuentra empuje


class Plano(unittest.TestCase):
    def test_la_escena_esta_hecha_para_su_plano(self):
        movimiento.comprobar(PLANO)

    def test_otro_tamano_u_otros_fps_se_rechazan(self):
        for clave, vale in (("fps", 24), ("size", [1920, 1080])):
            with self.subTest(clave), self.assertRaisesRegex(SystemExit, f"planos.json pide «{clave}»"):
                movimiento.comprobar({**PLANO, clave: vale})

    def test_los_repetidos_de_antes_del_golpe_no_cuentan(self):
        medidas = json.loads((ECOS / "medidas.json").read_text(encoding="utf-8"))
        self.assertEqual(medidas["eco-1-piedras"]["excluidos"], {"repetidos": [[1, PLANO["tiempos"]["golpe"] - 1]]})


class Sitio(unittest.TestCase):
    def test_ida_y_vuelta_al_dibujo(self):
        for u, v in ((1500, 1500), (2100, 1150), (2400, 800), (2600, 400), (100, 1200)):
            for a, b in zip((u, v), lugar.en_dibujo(lugar.punto(u, v))):
                self.assertAlmostEqual(a, b)

    def test_el_suelo_esta_a_cero_y_la_pared_detras_del_penasco(self):
        self.assertAlmostEqual(lugar.punto(1500, 1500)[2], 0)
        self.assertLess(lugar.fondo(2100, 1150), lugar.PENASCO[1])
        self.assertEqual(lugar.fondo(2400, 800), lugar.COLUMNA)
        self.assertLess(lugar.fondo(2680, 800), lugar.COLUMNA)


if __name__ == "__main__":
    unittest.main()
