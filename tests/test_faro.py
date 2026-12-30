"""Los tiempos de la Escena del faro, sin Blender."""
import ast
import copy
import functools
import itertools
import json
import math
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

FARO = Path(__file__).resolve().parent.parent / "escenas" / "faro"
sys.path.insert(0, str(FARO))
import borde  # noqa: E402
import dia  # noqa: E402
import encuadre  # noqa: E402
import optica  # noqa: E402
import tiempos  # noqa: E402
import vuelo  # noqa: E402

DATOS = json.loads((FARO / "planos.json").read_text(encoding="utf-8"))
ENTRADA, CIERRE = DATOS["entrada"], DATOS["cierre"]
CIERRE_8S = {"frames": 240, "fps": 30, "tiempos": {
    "toma": "cierre", "linterna": [100, 120], "barrido": [110, 160], "haz": {"desde": 205, "hasta": 124, "medio": 6},
    "apaga": [205, 228], "ola": [0, 23], "anochece": [100, 135], "gaviotas": [20, 110]}}
# El haz que gira, a 5 s y a los 3,2 s de P-m0jhh7: fijos, para que cambiar de largo sea solo cambiar `planos.json`.
GIRA = {"desde": -60, "hasta": 108, "medio": 3.5, "baja": 10}
CINCO = {"frames": 150, "fps": 30, "tiempos": {
    "toma": "entrada", "linterna": [0, 14], "barrido": [12, 84], "haz": GIRA, "apaga": [84, 98], "ola": [114, 149]}}
CORTA = {"frames": 96, "fps": 30, "tiempos": {
    "toma": "entrada", "linterna": [0, 8], "barrido": [7, 50], "haz": GIRA, "apaga": [50, 60], "ola": [72, 95]}}
# La lámina de `cierre`, que en `entrada` ya no se usa.
LAMINA = {"frames": 96, "fps": 30, "tiempos": {
    "toma": "entrada", "linterna": [0, 8], "barrido": [9, 49], "haz": {"desde": -62, "hasta": 72, "medio": 8.5}, "ola": [72, 95]}}
PLANOS = {"entrada": ENTRADA, "entrada de 5 s": CINCO, "entrada de 3,2 s": CORTA, "entrada con lámina": LAMINA, "cierre": CIERRE, "cierre de 8 s": CIERRE_8S}


def tonos_que_pide(fuente):
    """Los nombres que `tinta.py` pide a `tono` o a `_de_tono`, también los de un `f"agua_{i}" for i in range(n)`."""
    nombres = set()
    arbol = ast.parse(fuente)
    series = {}
    for lista in (n for n in ast.walk(arbol) if isinstance(n, ast.ListComp) and isinstance(n.elt, ast.Call)):
        for argumento in lista.elt.args:
            if isinstance(argumento, ast.JoinedStr):
                veces = lista.generators[0].iter.args[0].value
                series[argumento] = {f"{argumento.values[0].value}{i}" for i in range(veces)}
    # El que `_de_tono` pasa a `tono` es su parámetro: se mira en sus llamadas.
    suyo = {n for f in ast.walk(arbol) if isinstance(f, ast.FunctionDef) and f.name == "_de_tono" for n in ast.walk(f)}
    for llamada in (n for n in ast.walk(arbol) if isinstance(n, ast.Call)):
        quien = getattr(llamada.func, "attr", getattr(llamada.func, "id", None))
        if quien not in ("tono", "_de_tono") or (llamada in suyo and quien == "tono"):
            continue
        argumento = llamada.args[0 if quien == "tono" else 1]
        nombres |= series[argumento] if argumento in series else {ast.literal_eval(argumento)}
    return nombres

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
    def test_la_lamina_deja_libre_el_texto_desde_el_49(self):
        _, abajo = angulos(LAMINA, TEXTO)
        for n in range(49, LAMINA["frames"]):
            v = tiempos.valores(LAMINA, n)
            self.assertGreater(v.angulo - v.medio, abajo, f"fotograma {n}")

    def test_la_lamina_cruza_el_texto_durante_el_barrido(self):
        arriba, abajo = angulos(LAMINA, TEXTO)
        antes, durante = tiempos.valores(LAMINA, 9), tiempos.valores(LAMINA, 32)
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
            if "baja" in plano["tiempos"]["haz"]:
                continue  # el que gira no se para: se apaga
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


def llena_el_cuadro(v):
    """Si en ese fotograma la ola tapa el cuadro ella sola."""
    return v.ola is not None and all(borde.cima(x, v.ola) < 0 for x in range(0, borde.ANCHO + 1, 160))


class Tramos(unittest.TestCase):
    def test_la_ola_solo_existe_en_su_tramo_y_llena_el_cuadro(self):
        for nombre, plano in PLANOS.items():
            a, b = plano["tiempos"]["ola"]
            vs = todos(plano)
            for n, v in enumerate(vs):
                self.assertEqual(v.ola is not None, a <= n <= b, f"{nombre}, fotograma {n}")
            self.assertTrue(any(map(llena_el_cuadro, vs)), nombre)

    def test_la_ola_minima_llena_el_cuadro_empiece_donde_empiece(self):
        for a in range(5):
            plano = copy.deepcopy(LAMINA)
            plano["frames"] = a + tiempos.OLA_MINIMA + 1  # en `entrada` la ola acaba con el Plano
            plano["tiempos"].update(linterna=[0, 1], barrido=[1, 2], ola=[a, a + tiempos.OLA_MINIMA])
            self.assertTrue(any(map(llena_el_cuadro, todos(plano))), a)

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
        topes = {"angulo": (6.5, 0.6), "linterna": (0.25, 0.1), "haz": (0.35, 0.2), "baja": (0.3, 0.3)}
        for nombre, plano in PLANOS.items():
            vs = todos(plano)
            for campo in tiempos.Valores._fields:
                serie = [x for x in (getattr(v, campo) for v in vs) if x is not None]
                if not serie:
                    continue  # `baja`, sin giro
                pasos = [b - a for a, b in zip(serie, serie[1:])]
                tirones = [b - a for a, b in zip(pasos, pasos[1:])]
                paso, tiron = topes.get(campo, (0.2, 0.07))
                self.assertLessEqual(max(map(abs, pasos)), paso, f"{nombre}, {campo}")
                self.assertLessEqual(max(map(abs, tirones)), tiron, f"{nombre}, {campo}")


def proyecta(toma, x, punto):
    """El píxel de un punto de la Escena, con la cámara del faro en `x`: lente desplazada, mirando a +y."""
    lejos = punto[1] + optica.DISTANCIA
    return (optica.ANCHO / 2 - optica.desvio(toma, x) + optica.FOCAL * (punto[0] - x) / lejos,
            optica.horizonte(toma) - optica.FOCAL * (punto[2] - optica.OJO) / lejos)


def cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def por(a, b):
    return sum(i * j for i, j in zip(a, b))


def unitario(a):
    return tuple(i / math.hypot(*a) for i in a)


def bordes_del_cono(toma, x, eje, medio):
    """Los ángulos en pantalla de los dos bordes del cono de la linterna, sacados en 3D."""
    ve = [a - b for a, b in zip((x, -optica.DISTANCIA, optica.OJO), optica.LAMPARA)]
    # Cada borde es el roce del cono con un plano que pasa por el ojo y la linterna: su normal `n` es
    # perpendicular a `ve` y forma con el eje el complemento de `medio`.
    e1 = unitario(cruz(ve, (0, 0, 1)))
    e2 = unitario(cruz(ve, e1))
    a, b = por(eje, e1), por(eje, e2)
    centro, abre = math.atan2(b, a), math.acos(math.sin(medio) / math.hypot(a, b))
    lx, ly = proyecta(toma, x, optica.LAMPARA)
    angulos = []
    for t in (centro - abre, centro + abre):
        n = [math.cos(t) * i + math.sin(t) * j for i, j in zip(e1, e2)]
        roce = unitario([i - math.sin(medio) * j for i, j in zip(eje, n)])
        px, py = proyecta(toma, x, [i + j for i, j in zip(optica.LAMPARA, roce)])
        angulos.append(math.degrees(math.atan2(py - ly, px - lx)))
    return angulos


class Optica(unittest.TestCase):
    TOMAS = {"entrada": LAMINA, "cierre": CIERRE}

    def test_un_pixel_llevado_al_plano_del_haz_vuelve_a_su_sitio(self):
        for toma in self.TOMAS:
            for x in optica.PASEO[toma]:
                for px, py in (tiempos.LINTERNA[toma], (100, 500), (1800, 200)):
                    p = optica.en_plano(toma, x, px, py)
                    self.assertAlmostEqual(por(optica.PLANO, resta(p, optica.LAMPARA)), 0, delta=1e-9)
                    for real, propio, debido in zip(proyecta(toma, x, p), optica.proyecta(toma, x, p), (px, py)):
                        self.assertAlmostEqual(real, debido, delta=1e-6)
                        self.assertAlmostEqual(propio, debido, delta=1e-6)

    def test_los_bordes_del_haz_van_en_angulo_mas_menos_medio_y_nacen_a_lo_ancho_de_la_lente(self):
        for s in (-1, 1):
            (px, py), hacia = optica.rayo_del_haz((321, 270), 30, 8.5, 6, s)
            self.assertAlmostEqual(hacia, 30 + 8.5 * s)
            self.assertAlmostEqual((px - 321) * math.cos(math.radians(120)) + (py - 270) * math.sin(math.radians(120)), 6 * s)

    def test_la_lampara_cae_en_su_sitio_en_todo_el_paseo(self):
        for toma in self.TOMAS:
            desde, hasta = optica.PASEO[toma]
            for x in (desde, (desde + hasta) / 2, hasta):
                for real, fijo in zip(proyecta(toma, x, optica.LAMPARA), tiempos.LINTERNA[toma]):
                    self.assertAlmostEqual(real, fijo, delta=1e-6, msg=f"{toma}, cámara en {x}")

    def test_los_bordes_del_cono_caen_en_angulo_mas_menos_medio(self):
        for toma, plano in self.TOMAS.items():
            desde, hasta = optica.PASEO[toma]
            a, b = plano["tiempos"]["barrido"]
            for n in (a, (a + b) // 2, b, (b + plano["frames"]) // 2, plano["frames"] - 1):
                v = tiempos.valores(plano, n)
                x = desde + (hasta - desde) * v.camara
                eje, medio = optica.cono((x, -optica.DISTANCIA, optica.OJO), lambda px, py: optica.rayo(toma, x, px, py),
                                         tiempos.LINTERNA[toma], v.angulo, v.medio)
                caen = sorted((g - v.angulo + 180) % 360 - 180 for g in bordes_del_cono(toma, x, eje, medio))
                for real, debido in zip(caen, (-v.medio, v.medio)):
                    self.assertAlmostEqual(real, debido, delta=0.01, msg=f"{toma}, fotograma {n}")

    def test_el_agua_llega_por_debajo_del_cuadro(self):
        self.assertEqual(optica.horizonte("entrada"), 880)
        self.assertEqual(optica.pie_del_agua("entrada"), 235)
        for toma in self.TOMAS:
            self.assertGreaterEqual(optica.horizonte(toma) + optica.pie_del_agua(toma), optica.ALTO + 35, toma)


class Ola(unittest.TestCase):
    """Una ola que cruza el cuadro: por delante, lo que había; por detrás, lo que viene. Sin espejo, va hacia la derecha."""

    COLUMNAS = range(0, borde.ANCHO + 1, 160)

    def cimas(self, ola):
        return [borde.cima(x, ola) for x in self.COLUMNAS]

    def test_el_labio_rompe_mas_con_el_tiempo(self):
        for c in (0.0, 0.5):
            rotos = [borde.rotura(c, borde.paso(k / 100)[2]) for k in range(101)]
            self.assertEqual(rotos, sorted(rotos), c)
            self.assertGreater(rotos[-1] - rotos[0], 0.5, c)

    def test_al_desplomarse_la_pared_no_deja_escalon_en_el_hombro(self):
        for ola in (0.3, 0.7, 1.0):
            self.assertAlmostEqual(borde.alto_pared(1e-9, ola), borde.alto_pared(-1e-9, ola), places=6, msg=ola)
        self.assertLess(borde.alto_pared(1.0, 1.0), borde.alto_pared(1.0, 0.3))

    def test_solo_hay_ola_en_su_tramo(self):
        for nombre, plano in PLANOS.items():
            a, b = plano["tiempos"]["ola"]
            con = [n for n, v in enumerate(todos(plano)) if v.ola is not None]
            self.assertEqual(con, list(range(a, b + 1)), nombre)

    def test_empieza_y_acaba_fuera_del_cuadro(self):
        for ola in (0, 1):
            self.assertGreater(min(self.cimas(ola)), borde.ALTO, ola)
        # Ni el pie de la espuma, que va por delante de la cresta, ni los borbotones que sobresalen de él, de hasta
        # unos 300 px: lo que asome desaparece de golpe.
        sitio, escala, _ = borde.paso(1)
        for i in range(1, 25):
            c = borde.COLA + 0.1 * i
            pie = borde.proyecta(c, 0, borde.pie_espuma(c), sitio, escala)[0]
            self.assertGreater(pie, borde.ANCHO + 300, c)

    def test_tapa_el_cuadro_entero_mientras_se_cambia_de_lado(self):
        """También lo que baja la cima al ondular y al romperse el labio: por eso el margen."""
        a, b = borde.LLENA
        for k in range(21):
            self.assertLess(max(self.cimas(a + (b - a) * k / 20)), -250, k)
        self.assertLess(borde.frontera(a), 0)
        self.assertGreater(borde.frontera(b), borde.ANCHO)

    def test_con_cualquier_largo_hay_un_fotograma_de_cuadro_lleno_y_ninguno_ensena_la_frontera(self):
        for largo in (*range(tiempos.OLA_MINIMA, 32), 45, 60, 90):
            llenos = 0
            for n in range(largo + 1):
                lleno = max(self.cimas(n / largo)) < 0
                llenos += lleno
                self.assertTrue(lleno or not 0 < borde.frontera(n / largo) < borde.ANCHO, (largo, n))
            self.assertTrue(llenos, largo)

    def test_por_debajo_de_la_espuma_no_asoma_nada(self):
        for largo in (*range(tiempos.OLA_MINIMA, 32), 45, 60, 90):
            for n in range(largo + 1):
                sitio, escala, _ = borde.paso(n / largo)
                for i in range(-215, -99, 5):  # donde la espuma es más alta que el cuadro o está cerca de serlo
                    x, fila, _ = borde.proyecta(i / 100, 0, borde.pie_espuma(i / 100), sitio, escala)
                    if 0 <= x <= borde.ANCHO:
                        self.assertGreater(fila, borde.ALTO + 40, (largo, n, i))

    def test_avanza_siempre_y_sin_tirones(self):
        for largo in (23, 60):
            sitios = [borde.paso(n / largo)[0] for n in range(largo + 1)]
            pasos = [b - a for a, b in zip(sitios, sitios[1:])]
            self.assertGreater(min(pasos), 0)
            tirones = [abs(b - a) for a, b in zip(pasos, pasos[1:])]
            self.assertLess(max(tirones), 0.4 * max(pasos), largo)

    def test_la_curva_pasa_por_sus_puntos(self):
        for ola, *valores in borde.PASO:
            for sale, pide in zip(borde.paso(ola), valores):
                self.assertAlmostEqual(sale, pide)

    def test_el_labio_rompe_por_detras_y_el_hombro_sigue_entero(self):
        for rota in (0.0, 0.5):
            self.assertEqual(borde.rotura(borde.HOMBRO, rota), 0)
            self.assertEqual(borde.rotura(borde.ROTO, rota), 1)
            enteras = [borde.rotura(c / 10, rota) for c in range(-15, 21)]
            self.assertEqual(enteras, sorted(enteras, reverse=True))

    def test_la_espuma_tapa_por_detras_el_final_de_la_pared(self):
        for ola in (0.3, 0.5, 0.8, 1):
            for c in range(-275, -120, 5):
                self.assertGreaterEqual(borde.alto_espuma(c / 100, ola), borde.alto_pared(c / 100, ola) - 1e-9, (ola, c))

    def test_lo_que_viene_hacia_quien_mira_se_ve_mas_grande(self):
        lejos, cerca = (borde.proyecta(0, 1, z, 960, 800) for z in (0, 1))
        self.assertGreater(cerca[2], lejos[2])
        self.assertLess(cerca[1], lejos[1])


def visto(color):
    """El color lineal, como se ve: canales de 0 a 255."""
    return [255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055) for c in color[:3]]


def claridad(color):
    return sum(k * c for k, c in zip((0.2126, 0.7152, 0.0722), visto(color)))


class Anochecer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tonos = [dia.tonos(v.noche) for v in todos(CIERRE)]

    def test_de_dia_papel_y_tinta_y_de_noche_cielo_liso(self):
        de_dia, de_noche = self.tonos[77], self.tonos[110]
        self.assertEqual((de_dia["alto"], de_dia["bajo"], de_dia["contorno"]), (*[dia.rgb("#fbfcfd")] * 2, dia.rgb("#13212b")))
        noche = dia.rgb("#0d171e")
        self.assertEqual((de_noche["alto"], de_noche["bajo"], de_noche["ambiente"]), (noche,) * 3)

    def test_el_sol_solo_baja_y_acaba_de_luna(self):
        alturas = [-dia.sol(v.noche)[0][2] / math.hypot(*dia.sol(v.noche)[0]) for v in todos(CIERRE)]
        self.assertEqual(alturas, sorted(alturas, reverse=True))
        self.assertEqual(dia.sol(1), (dia.LUNA, dia.FUERZA[1]))

    def test_la_zona_del_texto_llega_oscura(self):
        for n, tope in [(100, 70)] + [(n, 40) for n in range(110, CIERRE["frames"])]:
            self.assertLessEqual(claridad(self.tonos[n]["alto"]), tope, f"fotograma {n}")

    def test_la_linea_solo_se_pierde_un_instante_y_nunca_en_todo_el_cielo(self):
        def separa(t, cielo):
            return abs(claridad(t["contorno"]) - claridad(t[cielo]))

        for cielo in ("alto", "bajo"):
            perdida = [n for n, t in enumerate(self.tonos) if separa(t, cielo) < 40]
            self.assertLessEqual(len(perdida), 2, f"{cielo}: {perdida}")
        for n, t in enumerate(self.tonos):
            self.assertGreaterEqual(max(separa(t, "alto"), separa(t, "bajo")), 40, f"fotograma {n}")

    def test_ningun_tono_salta(self):
        for n, (a, b) in enumerate(zip(self.tonos, self.tonos[1:])):
            for nombre in dia.TONOS:
                salto = max(abs(i - j) for i, j in zip(visto(a[nombre]), visto(b[nombre])))
                self.assertLessEqual(salto, 60, f"{nombre}, del {n} al {n + 1}")


def bandadas(plano):
    """Las gaviotas de cada fotograma."""
    return [vuelo.gaviotas(plano["tiempos"]["gaviotas"], n, plano["fps"]) for n in range(plano["frames"])]


def a_la_vista(g):
    """Algo de la gaviota cae dentro del cuadro."""
    medio = g.envergadura / 2
    return -medio < g.x < optica.ANCHO + medio and -medio < g.y < optica.ALTO + medio


def entera(g):
    medio = g.envergadura / 2
    return medio <= g.x <= optica.ANCHO - medio and medio <= g.y <= optica.ALTO - medio


def importa_torre():
    """La torre sin Blender."""
    with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in ("bpy", "bmesh", "mathutils", "numpy")}):
        import torre
    return torre


def en_pantalla(toma, puntos):
    """Los píxeles de esos puntos de la torre en los dos extremos del paseo y en el centro."""
    desde, hasta = optica.PASEO[toma]
    torre = importa_torre()
    puntos = [torre.girado(toma, p) for p in puntos]
    return [proyecta(toma, x, p) for x in (desde, (desde + hasta) / 2, hasta) for p in puntos]


class Torre(unittest.TestCase):
    """Las medidas y el reparto de la Torre de Hércules."""

    @classmethod
    def setUpClass(cls):
        cls.torre = importa_torre()

    def test_la_banda_enlaza_en_las_esquinas(self):
        t = self.torre
        for cara, t0, t1, k in t.tramos_de_banda():
            if t1 < 1:
                continue
            otra = (cara + 1) % 4
            acaba = t.banda_z(cara, 1.0, k)
            self.assertTrue(any(c == otra and a == 0 and abs(t.banda_z(c, 0.0, j) - acaba) < 1e-9
                                for c, a, _, j in t.tramos_de_banda()), f"cara {cara}, línea {k}")
            for a, b in zip(t.en_cara(cara, t.MEDIO, t.MEDIO, acaba), t.en_cara(otra, -t.MEDIO, t.MEDIO, acaba)):
                self.assertAlmostEqual(a, b)
        for cara in range(4):
            self.assertGreater(t.banda_z(cara, 1.0, 0), t.banda_z(cara, 0.0, 0))  # sube hacia la derecha
            self.assertIn(sum(c == cara for c, *_ in t.tramos_de_banda()), (5, 6))
        # Inclinación de las fotos: entre 0,11 y 0,15 lados por cara, un solo hilo.
        self.assertAlmostEqual(t.SUBIDA / t.LADO, 0.13, delta=0.02)
        self.assertAlmostEqual(t.PASO, 4 * t.SUBIDA)

    def test_las_ventanas_no_pisan_la_banda_ni_los_cantos(self):
        t = self.torre
        lista = t.ventanas()
        self.assertEqual(lista, t.ventanas())  # un fotograma depende solo de `n`
        for cara in range(4):
            suyas = [v for v in lista if v[0] == cara]
            self.assertEqual(len(suyas), 8 if cara == 3 else 10)  # en `entrada`, 4 filas en la cara del sol y 5 en las demás
            self.assertEqual({v[4] for v in suyas}, {True, False})
        for cara, u, z, alto, _ in lista:
            medio = t.VENTANA_W / 2 + t.DINTEL_VUELO
            self.assertLess(abs(u) + medio, t.MEDIO - 0.2)
            abajo, arriba = z - alto / 2, z + alto / 2 + t.DINTEL_H
            self.assertTrue(t.PIE_Z < abajo and arriba < t.CORNISA_Z - 0.1, (cara, u, z))
            for k in range(-4, 8):
                for lado in (u - medio, u + medio):
                    linea = t.banda_z(cara, (lado / t.MEDIO + 1) / 2, k)
                    libre = (linea + t.BANDA_ALTO / 2 < abajo - 0.05
                             or linea - t.BANDA_ALTO / 2 - t.FILO > arriba + 0.05)
                    self.assertTrue(libre, (cara, u, z, k))

    def test_en_cada_fila_las_dos_ventanas_van_casi_a_la_par_y_suben_como_la_banda(self):
        t = self.torre
        for cara in range(4):
            suyas = [v for v in t.ventanas() if v[0] == cara]
            for izquierda, derecha in zip(suyas[:len(suyas) // 2], suyas[len(suyas) // 2:]):
                self.assertLess(izquierda[1], derecha[1])
                self.assertTrue(0 < derecha[2] - izquierda[2] < 0.25, f"cara {cara}: {izquierda[2]}, {derecha[2]}")

    def test_guarda_las_proporciones_de_las_fotos(self):
        t = self.torre

        def en_lados(z):
            return (z - t.PIE_Z) / t.LADO

        self.assertAlmostEqual(en_lados(optica.LAMPARA[2]), 4.105)  # la torre se mide desde su lámpara, que no se mueve
        self.assertAlmostEqual(en_lados(t.CUERPO[-1][0]), 2.80, delta=0.05)
        self.assertAlmostEqual((t.CUERPO_2[-1][0] - t.CUERPO[-1][0]) / t.LADO, 0.80, delta=0.03)
        self.assertAlmostEqual((t.GALERIA[-1][0] - t.CUERPO_2[-1][0]) / t.LADO, 0.36, delta=0.03)
        self.assertAlmostEqual(en_lados(t.PARARRAYOS), 55 / 11.75, delta=0.05)  # los 55 m, con lados de 11,75
        self.assertAlmostEqual(2 * t.RADIO_LINTERNA / t.LADO, 0.29, delta=0.03)  # el cristal: 0,32, 0,26 y 0,29 en las fotos
        self.assertAlmostEqual(2 * t.PLATAFORMA[-1][1] / t.LADO, 32.40 / 11.75, delta=0.05)
        rocas = max(z + sz for _, _, z, _, _, sz in t.ROCAS)
        self.assertLess(t.PLATAFORMA[0][0], rocas)  # el muro nace entre las rocas, no flota
        asoma = (t.PLATAFORMA[-1][0] - rocas) / t.LADO
        self.assertTrue(0.2 < asoma < 0.35, f"el muro asoma {asoma} lados sobre las rocas")

    def test_la_vuelta_de_la_toma_gira_la_torre_y_no_las_rocas(self):
        t = self.torre
        for toma in ("entrada", "cierre"):
            coleccion, piezas, rocas = mock.MagicMock(objects=[]), [], []

            def pone(lista):
                lista.append(mock.MagicMock())
                coleccion.objects.append(lista[-1])
                return lista[-1]

            with mock.patch.multiple(t, _torre=lambda *_: [pone(piezas)], _linterna=lambda *_: pone(piezas),
                                     _roca=lambda *_: pone(rocas), _contorno=mock.MagicMock()):
                t.construir(mock.MagicMock(), coleccion, 0, toma)
            self.assertEqual([p.rotation_euler.z for p in piezas], [t.VUELTA[toma]] * 2, toma)
            self.assertEqual(len(rocas), len(t.ROCAS))
            for roca in rocas:
                self.assertIsInstance(roca.rotation_euler.z, mock.MagicMock, toma)  # sin tocar

    def test_el_pinaculo_es_un_cono_liso_que_nace_de_la_terraza(self):
        t = self.torre
        radios = [r for r, _ in t.PINACULO_PERFIL]
        self.assertEqual(radios, sorted(radios, reverse=True))  # sin anillos ni molduras
        self.assertLessEqual(t.PINACULO_PERFIL[0][1], t.CUERPO_2[-1][0])
        self.assertLess(math.hypot(*t.PINACULO) - t.PINACULO_BASE, t.TERCERO)  # pegado al tercer cuerpo
        self.assertLess(math.hypot(*t.PINACULO) + t.PINACULO_BASE, t.CUERPO_2[-1][1])  # y dentro de la terraza
        self.assertGreater(t.PINACULO_Z - max(z for _, z in t.CUPULA), 0.12 * t.LADO)

    def test_el_faldon_va_de_cuadrado_a_octogono_con_una_cuna_en_cada_esquina(self):
        t = self.torre
        anillos = t.faldon()
        self.assertEqual({len(a) for a in anillos}, {20})

        def lejos(p):
            return math.hypot(p[0], p[1])

        for i in range(4):
            canto, pie, lomo, otro = (5 * i + j for j in (1, 2, 3, 4))
            self.assertAlmostEqual(lejos(anillos[0][lomo]), t.MEDIO * math.sqrt(2), delta=0.06)  # la esquina del cuadrado
            self.assertAlmostEqual(lejos(anillos[-1][lomo]), t.SEGUNDO)  # la cara del octógono
            self.assertAlmostEqual(math.dist(anillos[0][canto], anillos[0][pie]), 0)
            self.assertAlmostEqual(math.dist(anillos[-1][pie], anillos[-1][otro]), 0)  # acaba en punta
            medio = anillos[len(anillos) // 2]
            centro = [(a + b) / 2 for a, b in zip(medio[pie], medio[otro])]
            self.assertGreater(lejos(medio[lomo]) - lejos(centro), 0.05 * t.LADO)  # la cuña sale de la cara

    def test_el_pinaculo_no_tapa_la_lente_y_asoma_junto_a_la_cupula(self):
        t = self.torre
        for toma, lado in (("entrada", -1), ("cierre", 1)):  # al otro lado del haz, que va a la derecha y a la izquierda
            desde, hasta = optica.PASEO[toma]
            for x in (desde, hasta):
                lx, ly = proyecta(toma, x, optica.LAMPARA)
                lente = t.RADIO_LENTE * optica.PX
                sin_vara = t.pinaculo()[:-1]
                suyos = [proyecta(toma, x, t.girado(toma, p)) for p in t.pinaculo()]
                self.assertGreater(min(math.hypot(px - lx, py - ly) for px, py in suyos), lente + 5, toma)
                cupula = [proyecta(toma, x, p) for r, z in t.CUPULA for p in t._circulo(r, z)]
                self.assertGreater(max(lado * px for px, _ in suyos), max(lado * px for px, _ in cupula) + 3, toma)
                self.assertGreater(min(lado * (px - lx) for px, _ in suyos), 0, toma)
                punta = min(proyecta(toma, x, t.girado(toma, p))[1] for p in sin_vara)
                self.assertLess(punta, min(py for _, py in cupula) - 15, toma)  # la piedra, no el pararrayos

    def test_se_ven_dos_caras_y_la_torre_no_se_ensancha_de_mas(self):
        t = self.torre
        for toma in ("entrada", "cierre"):
            desde, hasta = optica.PASEO[toma]
            for x in (desde, hasta):
                for cara in {"entrada": (0, 3), "cierre": (2, 1)}[toma]:  # la de sombra y la del sol
                    ancho = (proyecta(toma, x, t.girado(toma, t.en_cara(cara, t.MEDIO, t.MEDIO, 4.0)))[0]
                             - proyecta(toma, x, t.girado(toma, t.en_cara(cara, -t.MEDIO, t.MEDIO, 4.0)))[0])
                    self.assertGreater(ancho, 60, (toma, x, cara))
            fijo = tiempos.LINTERNA[toma][0]
            self.assertLess(max(abs(px - fijo) for px, _ in en_pantalla(toma, t.silueta())), 135, toma)
            muro = en_pantalla(toma, [p for nivel in t.PLATAFORMA for p in t.anillo(*nivel)])
            self.assertGreater(max(abs(px - fijo) for px, _ in muro), 200, toma)  # mucho más ancha que la torre
            self.assertTrue(all(0 < px < optica.ANCHO and py > 0 for px, py in muro + en_pantalla(toma, t.silueta())), toma)


def modelada():
    """Las mallas que pone el modelado: (nombre, material, vértices, caras)."""
    torre, mallas = importa_torre(), []

    def malla(nombre, vertices, caras, material, coleccion, suave=None):
        mallas.append((nombre, material, list(vertices), list(caras)))
        return mock.MagicMock()

    materiales = {n: n for n in ("sillar", "marco", "filo", "hueco", "contorno", "hierro", "cupula", "cristal", "lente")}
    with mock.patch.object(torre.tinta, "malla", malla):
        torre._torre(materiales, mock.MagicMock())
        torre._linterna(materiales, mock.MagicMock())
    return torre, mallas


def triangulos(vertices, caras):
    return [(vertices[c[0]], vertices[c[i]], vertices[c[i + 1]]) for c in caras for i in range(1, len(c) - 1)]


def resta(a, b):
    return tuple(i - j for i, j in zip(a, b))


def cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def punto(a, b):
    return sum(i * j for i, j in zip(a, b))


def corta(origen, destino, triangulo):
    """El tramo de `origen` a `destino` atraviesa el triángulo."""
    a, b, c = triangulo
    d, e1, e2 = resta(destino, origen), resta(b, a), resta(c, a)
    p = cruz(d, e2)
    det = punto(e1, p)
    if abs(det) < 1e-12:
        return False
    s = resta(origen, a)
    u = punto(s, p) / det
    q = cruz(s, e1)
    v = punto(d, q) / det
    return u >= 0 and v >= 0 and u + v <= 1 and 0 < punto(e2, q) / det < 1


class Mallas(unittest.TestCase):
    """El modelado de la torre, con una `tinta.malla` que solo guarda lo que le dan."""

    @classmethod
    def setUpClass(cls):
        cls.torre, cls.mallas = modelada()

    def test_cerradas_y_con_las_caras_hacia_fuera_salvo_el_cristal(self):
        for nombre, material, vertices, caras in self.mallas:
            clave = [tuple(round(i, 6) for i in v) for v in vertices]
            aristas = {}
            for cara in caras:
                puntos = list(dict.fromkeys(clave[i] for i in cara))
                if len(puntos) < 3:  # la tapa de una punta
                    continue
                for a, b in zip(puntos, puntos[1:] + puntos[:1]):
                    aristas[a, b] = aristas.get((a, b), 0) + 1
            cerrada = all(veces == 1 and aristas.get((b, a)) == 1 for (a, b), veces in aristas.items())
            self.assertEqual(cerrada, material != "cristal", nombre)
            if cerrada:
                volumen = sum(punto(a, cruz(b, c)) for a, b, c in triangulos(vertices, caras))
                self.assertGreater(volumen, 0, nombre)

    @staticmethod
    def cerca_de(toma, x, triangulo, px, py, margen):
        """En pantalla, la caja del triángulo llega a `margen` del píxel."""
        xs, ys = zip(*(proyecta(toma, x, p) for p in triangulo))
        return min(xs) - margen <= px <= max(xs) + margen and min(ys) - margen <= py <= max(ys) + margen

    def test_la_lente_se_ve_entre_los_montantes_y_la_baranda(self):
        t = self.torre
        lente = [(t.RADIO_LENTE * i / 6, optica.LAMPARA[2] + t.RADIO_LENTE * j / 6)
                 for i in range(-6, 7) for j in range(-6, 7) if i * i + j * j <= 36]
        opacas = [(nombre, triangulos(v, c)) for nombre, material, v, c in self.mallas
                  if material not in ("cristal", "lente")]
        opacas = [(nombre, [tr for tr in lista if max(p[2] for p in tr) > t.TERRAZA_2]) for nombre, lista in opacas]  # los rayos pasan más altos
        for toma in ("entrada", "cierre"):
            desde, hasta = optica.PASEO[toma]
            giradas = [(nombre, [tuple(t.girado(toma, p) for p in tr) for tr in lista]) for nombre, lista in opacas]
            for x in (desde, (desde + hasta) / 2, hasta):
                ojo, tapados, baranda, quienes = (x, -optica.DISTANCIA, optica.OJO), 0, 0, set()
                lx, ly = tiempos.LINTERNA[toma]
                delante = [(nombre, [tr for tr in lista if self.cerca_de(toma, x, tr, lx, ly, t.RADIO_LENTE * optica.PX + 2)])
                           for nombre, lista in giradas]
                for px, z in lente:
                    suyos = {nombre for nombre, lista in delante
                             if any(corta(ojo, (px, 0.0, z), tri) for tri in lista)}
                    tapados += bool(suyos)
                    baranda += "baranda" in suyos
                    quienes |= suyos
                self.assertLessEqual(quienes, {"barra", "baranda"}, (toma, x))
                # El pasamanos, una raya de lado a lado, y lo que suman los montantes: nada de un disco.
                self.assertLess(baranda / len(lente), 0.15, (toma, x))
                self.assertLess(tapados / len(lente), 0.3, (toma, x, quienes))

    def test_el_haz_sale_por_el_cristal_sin_pisar_la_torre_ni_la_cupula(self):
        # Todo lo que no deja pasar la luz. Por entre los montantes y la baranda sí pasa.
        opacas = [(nombre, tri) for nombre, material, v, c in self.mallas
                  if material not in ("cristal", "lente") and nombre not in ("barra", "baranda") for tri in triangulos(v, c)]
        self.assertLessEqual({"cuerpo", "segundo", "tercero", "galeria", "garita", "pinaculo", "faldon", "cupula"},
                             {nombre for nombre, _ in opacas})
        for toma, plano in (("entrada", LAMINA), ("cierre", CIERRE)):
            suyas = [(nombre, [self.torre.girado(toma, p) for p in tri]) for nombre, tri in opacas]
            visibles, pisadas = 0, {}
            for n in range(plano["frames"]):
                x, contorno = haz_en_pantalla(self.torre, plano, n)
                if contorno is None:
                    continue
                visibles += 1
                for px, py in contorno[:2]:  # donde nace
                    lx, ly = tiempos.LINTERNA[toma]
                    self.assertLess(math.hypot(px - lx, py - ly), self.torre.RADIO_LENTE * optica.PX, (toma, n))
                pisa = {nombre for nombre, tri in suyas if se_pisan(contorno, [proyecta(toma, x, p) for p in tri])}
                if pisa:
                    pisadas[n] = sorted(pisa)
            self.assertEqual(pisadas, {}, f"{toma}: el haz pisa la torre")
            self.assertGreater(visibles, 10, toma)

    def test_el_recorte_del_haz_es_continuo_y_acaba_en_nada(self):
        for toma, plano, angulos in (("entrada", LAMINA, (-70, 80)), ("cierre", CIERRE, (240, 100))):
            medio = plano["tiempos"]["haz"]["medio"]
            desde, hasta = optica.PASEO[toma]
            for x in (desde, (desde + hasta) / 2, hasta):
                anchos, antes = [], None
                for i in range(501):
                    angulo = angulos[0] + (angulos[1] - angulos[0]) * i / 500  # pasos de 0,3 grados
                    sale = abertura(self.torre, toma, x, angulo, medio)
                    anchos.append(sale[1] - sale[0] if sale else 0.0)
                    if antes and sale:
                        self.assertLess(max(abs(a - b) for a, b in zip(antes, sale)), 0.15, (toma, x, angulo))
                    antes = sale
                self.assertLess(max(abs(a - b) for a, b in zip(anchos, anchos[1:])), 0.15, (toma, x))
                self.assertEqual((anchos[0], anchos[-1]), (0, 0), (toma, x))  # arriba lo tapa la cúpula; abajo, la galería
                self.assertAlmostEqual(max(anchos), 2, msg=f"{toma}, {x}")  # y en algún ángulo sale entero
                con = [i for i, ancho in enumerate(anchos) if ancho]
                self.assertEqual(con, list(range(con[0], con[-1] + 1)), (toma, x))  # ni se va ni vuelve


def importa_haz(torre):
    """El haz sin Blender, sobre esa torre."""
    with mock.patch.dict(sys.modules, {**{n: mock.MagicMock() for n in ("bpy", "bmesh", "mathutils", "numpy")}, "torre": torre}):
        import haz
    return haz


class Foco(unittest.TestCase):
    RECORTADOS = (("entrada", LAMINA, (24, 33)), ("cierre", CIERRE, (100, 111)))

    @classmethod
    def setUpClass(cls):
        cls.torre = importa_torre()
        cls.haz = importa_haz(cls.torre)

    def recortados(self):
        """(toma, n, cámara, valores, primero, último) de fotogramas en que la torre tapa parte del haz."""
        for toma, plano, fotogramas in self.RECORTADOS:
            desde, hasta = optica.PASEO[toma]
            for n in fotogramas:
                v = tiempos.valores(plano, n)
                x = desde + (hasta - desde) * v.camara
                primero, ultimo = abertura(self.torre, toma, x, v.angulo, v.medio)
                self.assertTrue(0.2 < ultimo - primero < 1.8, (toma, n))
                yield toma, n, x, v, primero, ultimo

    def test_la_lamina_solo_lleva_los_rayos_que_salen_por_el_cristal(self):
        haz = self.haz
        for toma, n, x, v, primero, ultimo in self.recortados():
            rayos = haz.rayos(toma, x, v, primero, ultimo)
            self.assertEqual(len(rayos), haz.RAYOS + 1)
            for (nace, otro, giro), s in ((rayos[0], primero), (rayos[-1], ultimo)):
                sitio, hacia = optica.rayo_del_haz(tiempos.LINTERNA[toma], v.angulo, v.medio, self.torre.radio_del_haz(), s)
                px, py = proyecta(toma, x, nace)
                self.assertAlmostEqual(px, sitio[0], delta=1e-6, msg=(toma, n, s))
                self.assertAlmostEqual(py, sitio[1], delta=1e-6, msg=(toma, n, s))
                # Un tramo corto: lejos, el rayo puede pasar por detrás de la cámara.
                cerca = [a + (b - a) / 100 for a, b in zip(nace, otro)]
                qx, qy = proyecta(toma, x, cerca)
                va = math.degrees(math.atan2(qy - py, qx - px))
                self.assertAlmostEqual((va - hacia + 180) % 360 - 180, 0, delta=1e-6, msg=(toma, n, s))
                self.assertAlmostEqual(giro, math.acos(-s) / math.pi)

    def test_el_foco_abre_lo_mismo_que_se_ve(self):
        haz = self.haz
        for toma, n, x, v, primero, ultimo in self.recortados():
            eje, abre, energia = haz.foco(toma, x, v, primero, ultimo)
            agua = min(optica.LAMPARA[2] / max(-eje[2], 1e-6), haz.LARGO)
            self.assertGreater(abre, haz.FOCO_MINIMO)
            medio = math.atan(math.tan(abre / 2) * (agua - optica.SALIDA) / agua)  # el que tiene al llegar al agua
            caen = sorted((g - v.angulo + 180) % 360 - 180 for g in bordes_del_cono(toma, x, eje, medio))
            for real, s in zip(caen, (primero, ultimo)):
                self.assertAlmostEqual(real, v.medio * s, delta=0.01, msg=(toma, n))
            self.assertAlmostEqual(energia, 5200 * v.haz, msg=(toma, n))
            # Más estrecho de lo que Blender sabe hacer: se queda en el mínimo y pierde fuerza.
            _, abre, energia = haz.foco(toma, x, v, 0.0, 0.01)
            self.assertEqual(abre, haz.FOCO_MINIMO)
            self.assertTrue(0 < energia < 1000 * v.haz, (toma, n, energia))

    def test_el_que_gira_lo_pone_la_bruma_y_apaga_la_lamina_y_el_foco(self):
        haz = self.haz
        v = tiempos.valores(CINCO, 40)
        foco = mock.MagicMock()
        foco.data.energy = 5200.0
        with mock.patch.multiple(haz, _haz=mock.MagicMock(hide_render=False), _halo=mock.MagicMock(), _foco=foco), \
                mock.patch.object(haz.bruma, "apuntar") as bruma:
            haz.apuntar(mock.MagicMock(), "entrada", 0.5, v, 1.25)
            bruma.assert_called_once_with("entrada", 0.5, v, 1.25)
            self.assertIs(haz._haz.hide_render, True)
            self.assertEqual(haz._foco.data.energy, 0)

    def test_alumbra_los_mismos_rayos_que_se_ven_y_sin_haz_no_alumbra(self):
        torre, haz = self.torre, self.haz
        for toma, plano, sin, con in (("entrada", LAMINA, (12, 60), (24, 29, 33)), ("cierre", CIERRE, (40, 117, 170), (100, 105, 111))):
            desde, hasta = optica.PASEO[toma]
            for n in sin + con:
                v = tiempos.valores(plano, n)
                x = desde + (hasta - desde) * v.camara
                with mock.patch.multiple(haz, _ventana=torre.ventana(toma), _haz=mock.MagicMock(), _halo=mock.MagicMock(),
                                         _foco=mock.MagicMock(), _extender=mock.MagicMock(), _alumbrar=mock.MagicMock()):
                    haz.apuntar(mock.MagicMock(), toma, x, v, 0.0)
                    self.assertEqual(haz._haz.hide_render, n in sin, (toma, n))
                    self.assertEqual(haz._foco.data.energy, 0)  # solo `_alumbrar` lo enciende
                    self.assertEqual(haz._alumbrar.call_args, haz._extender.call_args)
                    self.assertEqual(haz._alumbrar.called, n in con, (toma, n))


def puntos_del_giro(torre, plano, n, anchos):
    """[(px, py, se ve)] del haz que gira: por su eje y a tantos `anchos` a cada lado, hasta el agua o el borde del cuadro."""
    v, toma = tiempos.valores(plano, n), plano["tiempos"]["toma"]
    desde, hasta = optica.PASEO[toma]
    x = desde + (hasta - desde) * v.camara
    eje = optica.eje_del_giro(v.angulo, v.baja)
    cajas = []
    for prisma in (*torre.PRISMAS, torre.PLATAFORMA):
        for abajo, arriba in zip(prisma, prisma[1:]):
            xs, ys = zip(*(proyecta(toma, x, p) for nivel in (abajo, arriba) for p in torre.anillo(*nivel)))
            cajas.append((min(xs), min(ys), max(xs), max(ys)))
    lista = []
    for i in range(1, 101):
        s = 0.5 * i
        p = [a + s * b for a, b in zip(optica.LAMPARA, eje)]
        if p[2] < 0 or p[1] < 2 - optica.DISTANCIA:
            break
        lejos = p[1] + optica.DISTANCIA
        (px, py), (qx, qy) = proyecta(toma, x, p), proyecta(toma, x, [a + 0.01 * b for a, b in zip(p, eje)])
        largo = math.hypot(qx - px, qy - py)
        ancho = s * math.tan(math.radians(v.medio)) * optica.FOCAL / lejos
        for k in anchos:
            ux, uy = px - k * ancho * (qy - py) / largo, py + k * ancho * (qx - px) / largo
            tapado = p[1] > 0 and any(x0 <= ux <= x1 and y0 <= uy <= y1 for x0, y0, x1, y1 in cajas)
            lista.append((ux, uy, 0 <= ux < optica.ANCHO and 0 <= uy < optica.ALTO and not tapado))
    return lista


class Giro(unittest.TestCase):
    """El haz de `entrada`, que gira como el de un faro."""
    # La de `planos.json`, también, mientras su haz gire.
    PLANOS = (("de 5 s", CINCO), ("de 3,2 s", CORTA),
              *((("de planos.json", ENTRADA),) if "baja" in ENTRADA["tiempos"]["haz"] else ()))

    @classmethod
    def setUpClass(cls):
        cls.torre = importa_torre()

    def test_el_giro_va_en_grados_vistos_desde_arriba_y_cae_hacia_el_agua(self):
        for giro, debido in ((0, (1, 0)), (90, (0, 1)), (-90, (0, -1))):
            x, y, z = optica.eje_del_giro(giro, 30)
            self.assertAlmostEqual(x, debido[0] * math.cos(math.radians(30)))
            self.assertAlmostEqual(y, debido[1] * math.cos(math.radians(30)))
            self.assertAlmostEqual(z, -0.5)

    def test_se_ve_sin_huecos_de_que_se_enciende_a_que_acaba_el_barrido(self):
        for nombre, plano in self.PLANOS:
            for n in range(plano["tiempos"]["linterna"][1] // 2, plano["tiempos"]["barrido"][1] + 1):
                visto = sum(ve for _, _, ve in puntos_del_giro(self.torre, plano, n, (-1.5, -1, -0.5, 0, 0.5, 1, 1.5)))
                self.assertGreater(visto, 25, f"{nombre}, fotograma {n}")
                self.assertGreater(tiempos.valores(plano, n).haz, 0.1, f"{nombre}, fotograma {n}")

    def test_barre_toda_la_zona_del_texto_y_luego_la_deja(self):
        x0, y0, x1, y1 = TEXTO
        for nombre, plano in self.PLANOS:
            a, b = plano["tiempos"]["barrido"]
            quedan = {(i, j) for i in range(x0 // 40, x1 // 40) for j in range(y0 // 40 + 1, y1 // 40)}
            for n in range(a, b + 1):
                quedan -= {(int(px // 40), int(py // 40)) for px, py, ve in puntos_del_giro(
                    self.torre, plano, n, [k / 8 for k in range(-12, 13)]) if ve}
            self.assertEqual(quedan, set(), nombre)
            for n in range(b, plano["frames"]):
                if tiempos.valores(plano, n).haz:
                    dentro = [(px, py) for px, py, _ in puntos_del_giro(self.torre, plano, n, (-2.5, 0, 2.5))
                              if x0 <= px <= x1 and y0 <= py <= y1]
                    self.assertEqual(dentro, [], f"{nombre}, fotograma {n}")

    def test_no_atraviesa_la_piedra(self):
        t, mallas = modelada()
        opacas = [(nombre, tri) for nombre, material, v, c in mallas
                  if material not in ("cristal", "lente") and nombre not in ("barra", "baranda")
                  for tri in triangulos(v, c) if max(p[2] for p in tri) > t.TERRAZA_2]
        for nombre_plano, plano in self.PLANOS:
            for n in range(0, plano["tiempos"]["apaga"][1], 3):
                v = tiempos.valores(plano, n)
                for lado, sube in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
                    eje = optica.eje_del_giro(v.angulo + lado * v.medio, v.baja + sube * v.medio)
                    lejos = [a + 5 * b for a, b in zip(optica.LAMPARA, eje)]
                    pisa = {nombre for nombre, tri in opacas if corta(optica.LAMPARA, lejos, tri)}
                    self.assertEqual(pisa, set(), f"{nombre_plano}, fotograma {n}")

    def test_con_la_baja_maxima_el_haz_no_cruza_la_galeria(self):
        t, mallas = modelada()
        galeria = [tri for _, material, v, c in mallas if material not in ("cristal", "lente")
                   for tri in triangulos(v, c) if t.TERRAZA_2 < max(p[2] for p in tri) <= t.SUELO_GALERIA + 1e-6]
        self.assertTrue(galeria)
        for giro in range(0, 360, 3):
            eje = optica.eje_del_giro(giro, tiempos.BAJA_MAXIMA)  # el borde de abajo, con `baja` más `medio` en el tope
            lejos = [a + 5 * b for a, b in zip(optica.LAMPARA, eje)]
            self.assertFalse(any(corta(optica.LAMPARA, lejos, tri) for tri in galeria), giro)

    def test_el_texto_tiene_un_segundo_quieto_antes_de_la_ola(self):
        t = CINCO["tiempos"]  # a 3,2 s no cabe un segundo quieto
        self.assertGreaterEqual(t["ola"][0] - t["barrido"][1], 30)
        self.assertLess(t["apaga"][1], t["ola"][0])

    def test_el_cierre_conserva_sus_tiempos_y_su_haz(self):
        self.assertEqual(CIERRE["frames"], 180)
        self.assertEqual(CIERRE["tiempos"], {
            "toma": "cierre", "linterna": [78, 96], "barrido": [87, 128], "haz": {"desde": 205, "hasta": 124, "medio": 6},
            "apaga": [147, 168], "ola": [0, 23], "anochece": [78, 110], "gaviotas": [12, 85]})
        self.assertEqual({v.baja for v in todos(CIERRE)}, {None})


@functools.lru_cache(1)
def ventana_en_pantalla(torre, toma, x):
    return [[proyecta(toma, x, p) for p in puntos] for puntos in torre.ventana(toma)]


def abertura(torre, toma, x, angulo, medio):
    ventana = ventana_en_pantalla(torre, toma, x)
    return optica.abertura(tiempos.LINTERNA[toma], angulo, medio, torre.radio_del_haz(), *ventana)


def haz_en_pantalla(torre, plano, n):
    """(cámara, contorno en px del haz): los dos puntos en que nace y los dos lejanos; None si no se ve."""
    v, toma = tiempos.valores(plano, n), plano["tiempos"]["toma"]
    desde, hasta = optica.PASEO[toma]
    x = desde + (hasta - desde) * v.camara
    sale = abertura(torre, toma, x, v.angulo, v.medio) if v.haz else None
    if sale is None:
        return x, None
    bordes = [optica.rayo_del_haz(tiempos.LINTERNA[toma], v.angulo, v.medio, torre.radio_del_haz(), s) for s in sale]
    a, b = (sitio for sitio, _ in bordes)
    lejos = [(px + 3000 * math.cos(math.radians(g)), py + 3000 * math.sin(math.radians(g))) for (px, py), g in bordes]
    return x, [a, b, lejos[1], lejos[0]]


def se_pisan(uno, otro):
    """Dos polígonos convexos se tocan: ningún lado los separa."""
    for poligono in (uno, otro):
        for (ax, ay), (bx, by) in zip(poligono, poligono[1:] + poligono[:1]):
            nx, ny = ay - by, bx - ax
            if math.hypot(nx, ny) < 1e-9:
                continue
            u, o = ([nx * px + ny * py for px, py in p] for p in (uno, otro))
            if max(u) <= min(o) or max(o) <= min(u):
                return False
    return True


class Nombre(unittest.TestCase):
    """El haz de `entrada` nace por encima del nombre: si lo toca al encenderse, el montaje lo destapa de golpe."""

    @classmethod
    def setUpClass(cls):
        cls.torre = importa_torre()

    def test_el_haz_no_toca_la_zona_del_nombre_al_encenderse(self):
        x0, y0, x1, y1 = TEXTO
        encendido = ENTRADA["tiempos"]["linterna"][1]
        for n in range(encendido + 8):  # y un rato más, ya entero
            if tiempos.valores(ENTRADA, n).haz:
                puntos = puntos_del_giro(self.torre, ENTRADA, n, [k / 4 for k in range(-6, 7)])
                dentro = [(px, py) for px, py, ve in puntos if ve and x0 <= px <= x1 and y0 <= py <= y1]
                self.assertEqual(dentro, [], f"fotograma {n}")

    def test_nace_hacia_arriba_y_cae_hasta_baja(self):
        t = ENTRADA["tiempos"]
        a, b = t["cae"]
        bajas = [v.baja for v in todos(ENTRADA)]
        self.assertEqual((bajas[a], bajas[b], bajas[-1]), (t["haz"]["nace"], t["haz"]["baja"], t["haz"]["baja"]))
        self.assertEqual(bajas, sorted(bajas))

    def test_nace_sin_su_tramo_o_fuera_de_tope_no_vale(self):
        for cambia, motivo in (({"cae": None}, "nace va con el tramo cae"), ({"nace": 12}, "por debajo de baja"),
                               ({"nace": -25}, "por debajo de baja")):
            plano = copy.deepcopy(ENTRADA)
            if "cae" in cambia:
                del plano["tiempos"]["cae"]
            else:
                plano["tiempos"]["haz"].update(cambia)
            with self.assertRaisesRegex(ValueError, motivo):
                tiempos.comprobar(plano)


class Gaviotas(unittest.TestCase):
    CIERRES = (CIERRE, CIERRE_8S)

    def test_cruzan_de_dia_y_se_han_ido_antes_de_que_se_descubra_el_texto(self):
        for n, tres in enumerate(bandadas(CIERRE)):
            if 30 <= n <= 70:
                self.assertEqual(sum(map(entera, tres)), 3, f"fotograma {n}: {tres}")
            if n >= 87:
                self.assertFalse(any(map(a_la_vista, tres)), f"fotograma {n}: {tres}")

    def test_entran_y_salen_por_fuera_del_cuadro_y_no_tocan_la_torre(self):
        for plano in self.CIERRES:
            a, b = plano["tiempos"]["gaviotas"]
            lista = bandadas(plano)
            for n in (a, b):
                self.assertEqual(len(lista[n]), 3)
                self.assertFalse(any(map(a_la_vista, lista[n])), f"fotograma {n}: {lista[n]}")
            self.assertEqual(lista[a - 1] + lista[b + 1], [])
            torre = min(px for px, _ in en_pantalla("cierre", importa_torre().silueta()))
            t = importa_torre()
            muro = min(py for _, py in en_pantalla("cierre", [p for a in t.PLATAFORMA for p in t.anillo(*a)]))
            for n, tres in enumerate(lista):
                for g in tres:
                    self.assertLess(g.x + g.envergadura / 2, torre, f"fotograma {n}")
                    self.assertLess(g.y + g.envergadura / 2, muro, f"fotograma {n}")  # la plataforma, más ancha, queda debajo
                    self.assertTrue(90 <= g.envergadura <= 170, g)

    def test_no_se_pegan_unas_a_otras(self):
        for plano in self.CIERRES:
            for n, tres in enumerate(bandadas(plano)):
                for a, b in itertools.combinations(filter(a_la_vista, tres), 2):
                    hueco = math.hypot(b.x - a.x, b.y - a.y) - (a.envergadura + b.envergadura) / 2
                    self.assertGreater(hueco, 30, f"fotograma {n}: {a} y {b}")

    def test_ni_la_posicion_ni_el_ala_saltan(self):
        for plano in self.CIERRES:
            lista = [tres for tres in bandadas(plano) if tres]
            for antes, despues in zip(lista, lista[1:]):
                for a, b in zip(antes, despues):
                    self.assertLessEqual(math.hypot(b.x - a.x, b.y - a.y), 45)
                    self.assertLessEqual(abs(b.hombro - a.hombro), 22)
                    self.assertLessEqual(abs(b.codo - a.codo), 30)

    def test_las_tres_no_baten_a_la_vez(self):
        lista = [tres for tres in bandadas(CIERRE) if tres]
        for i, j in ((0, 1), (0, 2), (1, 2)):
            distintas = sum(abs(tres[i].hombro - tres[j].hombro) > 8 for tres in lista)
            self.assertGreater(distintas, len(lista) / 2, (i, j))

    def test_el_ala_baja_mas_deprisa_que_sube_y_la_punta_va_detras(self):
        fases = [i / 100 for i in range(100)]
        bajando = [f for f in fases if vuelo.ala(f + 0.01) < vuelo.ala(f)]
        self.assertLess(len(bajando), 45)
        self.assertEqual(max(fases, key=vuelo.ala), 0)
        # La punta (hombro + codo) toca arriba después que el hombro.
        tres = [vuelo.gaviotas([0, 900], n, 30)[0] for n in range(30, 62)]
        hombro = max(range(16), key=lambda i: tres[i].hombro)
        punta = max(range(hombro - 3, hombro + 8), key=lambda i: tres[i].hombro + tres[i].codo)
        self.assertGreater(punta, hombro)


class Muelle(unittest.TestCase):
    """Lo que se sabe del muelle sin Blender: las medidas de las tablas y los pilotes."""

    @classmethod
    def setUpClass(cls):
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in ("bpy", "bmesh", "mathutils", "torre")}):
            import muelle
        cls.muelle = muelle

    def test_cada_tabla_es_distinta_y_no_se_pisan(self):
        tablas = self.muelle.tablas()
        self.assertEqual(tablas, self.muelle.tablas())  # un fotograma depende solo de `n`
        for campo in ("ancho", "alto", "grueso", "delante", "ladeo"):
            self.assertEqual(len({getattr(t, campo) for t in tablas}), len(tablas), campo)
        self.assertEqual({t.rota for t in tablas}, {"", "mella", "raja"})
        for una, otra in zip(tablas, tablas[1:]):
            self.assertGreater(una.x - una.ancho / 2, otra.x + otra.ancho / 2)
        self.assertLess(abs(tablas[-1].x - self.muelle.IZQUIERDA), 0.6)

    def test_los_pilotes_son_conicos_y_quedan_bajo_el_texto(self):
        pilotes = self.muelle.pilotes()
        self.assertEqual(pilotes, self.muelle.pilotes())
        for p in pilotes:
            self.assertLess(p.punta, p.radio)
            self.assertNotEqual(p.vence, 0)
            x, radio = self.muelle.eje(p, p.alto)
            desde, hasta = optica.PASEO["cierre"]
            for camara in (desde, hasta):
                _, py = proyecta("cierre", camara, (x, p.y - radio, p.alto + 0.04))
                self.assertGreater(py, ENLACE[3], p)

    def test_hay_espuma_al_pie_de_cada_pilote_y_sin_muelle_ninguna(self):
        self.assertEqual(self.muelle.hincados("entrada"), [])
        hincados = self.muelle.hincados("cierre")
        for p, (x, y, radio) in zip(self.muelle.pilotes(), hincados, strict=True):
            self.assertEqual((x, radio, y), (*self.muelle.eje(p, 0.0), p.y))


    def en_la_lamina(self, puntos):
        """Los píxeles de esos puntos en todos los fotogramas de los dos cierres."""
        for plano in (CIERRE, CIERRE_8S):
            desde, hasta = optica.PASEO["cierre"]
            for v in todos(plano):
                for punto in puntos:
                    yield proyecta("cierre", desde + (hasta - desde) * v.camara, punto)

    def test_ni_el_muelle_ni_la_consola_entran_en_la_zona_del_texto(self):
        m = self.muelle
        puntos = [(t.x + lado * t.ancho / 2, y, t.alto) for t in m.tablas() for lado in (-1, 1)
                  for y in (t.delante, t.detras)]
        for p in m.pilotes():
            x, radio = m.eje(p, p.alto)
            puntos += [(x + lado * radio, p.y - radio, p.alto + 0.04) for lado in (-1, 1)]
        self.assertGreater(min(y for _, y in self.en_la_lamina(puntos)), ENLACE[3])
        consola = list(self.en_la_lamina(m.esquinas()))
        self.assertGreater(min(y for _, y in consola), ENLACE[3] + 100)
        self.assertGreater(min(x for x, _ in consola), 0)  # y se ve entera

    def test_la_consola_mide_como_la_real(self):
        """298 x 117 mm; los mandos, medidos en una foto de frente: mm desde el centro y desde abajo."""
        m = self.muelle
        x, z = zip(*m.silueta())
        ancho, alto = max(x) - min(x), max(z) - min(z)
        self.assertAlmostEqual(ancho / alto, 298 / 117, delta=0.02)
        self.assertAlmostEqual(ancho * m.MM, m.ANCHA, delta=0.01)
        real = {"cristal": (0, 58, 176, 108), "pantalla": (0, 58, 151, 94), "opcion_izquierda": (-116, 110, 9, 4),
                "opcion_derecha": (116, 110, 9, 4), "cruceta": (-133, 98, 23, 23), "stick_izquierda": (-104, 93, 27.5, 27.5),
                "stick_derecha": (104, 93, 27.5, 27.5), "panel_izquierda": (-107, 60, 33.5, 33.5),
                "panel_derecha": (107, 60, 33.5, 33.5), "boton_0": (133, 107, 9, 9), "boton_1": (142, 98, 9, 9),
                "boton_2": (133, 89, 9, 9), "boton_3": (124, 98, 9, 9), "menu_izquierda": (-99, 34, 17, 7),
                "menu_derecha": (99, 34, 17, 7)}
        for nombre, medidas in real.items():
            mando = m.MANDOS[nombre]
            for es, debe in zip(mando[1:], medidas):
                self.assertAlmostEqual(es, debe, delta=1, msg=nombre)
        self.assertAlmostEqual(m.MANDOS["pantalla"].ancho / m.MANDOS["pantalla"].alto, 16 / 10, delta=0.02)

    def test_ningun_mando_pisa_a_otro_ni_se_sale(self):
        m = self.muelle

        def caja(puntos):
            x, z = zip(*puntos)
            return min(x), max(x), min(z), max(z)

        def aparte(a, b):
            """Cajas (desde, hasta) por cada eje: separadas en alguno."""
            return any(a[i + 1] < b[i] or b[i + 1] < a[i] for i in range(0, len(a), 2))

        # De frente: los mandos, las ranuras de la rejilla y los botones de volumen.
        planos = {**{n: mando for n, mando in m.MANDOS.items() if n != "pantalla"},
                  **{f"ranura_{i}": r for i, r in enumerate(m.REJILLA)},
                  **{f"volumen_{i}": v for i, v in enumerate(m.VOLUMEN)}}
        for (uno, p), (otro, q) in itertools.combinations(planos.items(), 2):
            if uno.startswith("boton") and otro.startswith("boton"):  # en rombo: sus cajas se cruzan, ellos no
                self.assertGreater(math.dist(p[1:3], q[1:3]), p.ancho, (uno, otro))
            else:
                self.assertTrue(aparte(caja(m.forma(p)), caja(m.forma(q))), (uno, otro))

        silueta = m.silueta()
        lados = [(a, b) for a, b in zip(silueta, silueta[1:] + silueta[:1]) if math.dist(a, b) > 1e-6]

        def dentro(x, z):
            return all((c - a) * (z - b) - (d - b) * (x - a) < 0 for (a, b), (c, d) in lados)

        for nombre, mando in [*m.MANDOS.items(), *((n, p) for n, p in planos.items() if n.startswith("ranura"))]:
            for punto in m.forma(mando):
                self.assertTrue(dentro(*punto), nombre)

        # Los gatillos y el volumen van detrás del frente: nacen dentro del cuerpo y solo asoman por arriba.
        medio, arriba = sum(z for _, z in silueta) / len(silueta), max(z for _, z in silueta)
        detras = {f"gatillo_{i}_{lado}": (m.gatillo(g, lado), g.atras - g.grueso, g.atras)
                  for i, g in enumerate(m.GATILLOS) for lado in (-1, 1)}
        detras |= {f"volumen_{i}": (m.forma(v), m.VOLUMEN_SALE - 0.5, -2) for i, v in enumerate(m.VOLUMEN)}
        for nombre, (puntos, fondo, cara) in detras.items():
            self.assertLessEqual(cara, -2, nombre)  # los mandos del frente empiezan en -2
            self.assertTrue(any(dentro(x, z) for x, z in puntos), nombre)
            for x, z in puntos:  # fuera del cuerpo, solo si por debajo de ese punto está el cuerpo
                self.assertTrue(dentro(x, z) or (z > medio and dentro(x, medio)), (nombre, x, z))
                self.assertLess(z, arriba + 12, nombre)
        for (uno, a), (otro, b) in itertools.combinations(detras.items(), 2):
            self.assertTrue(aparte((*caja(a[0]), a[1], a[2]), (*caja(b[0]), b[1], b[2])), (uno, otro))

    def test_la_consola_apoya_en_el_piso_entre_los_dos_amarres(self):
        self.assertLess(self.muelle.DELANTE, self.muelle.APOYO[1])
        self.assertGreater(self.muelle.DETRAS, self.muelle.APOYO[1])
        cuerpo = [self.muelle.en_la_escena(x, sale, z) for sale, contorno in self.muelle.capas_cuerpo() for x, z in contorno]
        izquierda, derecha = min(x for x, _, _ in cuerpo), max(x for x, _, _ in cuerpo)
        debajo = [t for t in self.muelle.tablas() if t.x + t.ancho / 2 > izquierda and t.x - t.ancho / 2 < derecha]
        self.assertTrue(debajo)
        bajo = min(z for _, _, z in cuerpo)
        for t in debajo:  # ni se hunde en las tablas ni flota: menos de 7 mm de la real
            self.assertTrue(0 < bajo - t.alto < 0.1, (bajo - t.alto, t))
        amarres = [p for p in self.muelle.pilotes() if p.amarre]
        self.assertEqual(len(amarres), 2)
        for camara in optica.PASEO["cierre"]:  # en la lámina, ninguno de los dos la tapa
            consola = [proyecta("cierre", camara, punto)[0] for punto in self.muelle.esquinas()]
            izquierdo, derecho = (proyecta("cierre", camara, (p.x + lado * p.radio, p.y, p.alto))[0]
                                  for p, lado in zip(amarres, (1, -1)))
            self.assertLess(izquierdo, min(consola))
            self.assertGreater(derecho, max(consola))


class AguaDeDia(unittest.TestCase):
    """Lo que se sabe del agua de día sin Blender: sus tonos, lo que refleja y dónde le da el sol."""

    AZULES = [f"agua_{i}" for i in range(5)]

    @classmethod
    def setUpClass(cls):
        cls.torre = importa_torre()
        with mock.patch.dict(sys.modules, {**{n: mock.MagicMock() for n in ("bpy", "bmesh", "mathutils", "numpy", "tinta")},
                                           "torre": cls.torre}):
            import mar
        cls.mar = mar

    def test_de_dia_se_aclara_hacia_el_horizonte_con_pasos_que_se_distinguen(self):
        for noche in (0, 0.15, 0.3):
            claros = [claridad(dia.tono(nombre, noche)) for nombre in self.AZULES]
            for cerca, lejos in zip(claros, claros[1:]):
                self.assertGreater(lejos - cerca, 10, f"noche {noche}: {claros}")
        self.assertLess(claridad(dia.tono("agua_4", 0)), claridad(dia.tono("bajo", 0)) - 15)  # y no se pierde en el cielo

    def test_de_noche_los_tonos_del_dia_acaban_en_el_del_agua(self):
        for nombre in (*self.AZULES[1:], "reflejo_rocas"):
            self.assertEqual(dia.tono(nombre, 1), dia.tono("agua", 1), nombre)

    def test_la_lejania_va_de_cero_al_pie_del_cuadro_a_uno_en_el_horizonte(self):
        self.assertAlmostEqual(self.mar.lejania(optica.FOCAL * optica.OJO / (optica.ALTO - optica.horizonte("cierre"))), 0)
        distancias = [self.mar.lejania(d) for d in (20.6, 30, 60, 200, 1e6)]
        self.assertEqual(distancias, sorted(distancias))
        self.assertAlmostEqual(distancias[-1], 1, places=3)

    def test_el_sol_alumbra_la_cara_de_la_ola_que_lo_mira(self):
        x, y, _ = dia.SOL
        self.assertGreater(self.mar.al_sol(0.05 * x, 0.05 * y), 0.8)  # sube hacia donde va la luz: la ve de frente
        self.assertLess(self.mar.al_sol(-0.05 * x, -0.05 * y), -0.8)
        self.assertEqual(self.mar.al_sol(0, 0), 0)
        self.assertAlmostEqual(self.mar.al_sol(0.05 * y, -0.05 * x), 0)  # de lado, ni una cosa ni la otra

    def test_el_reflejo_nace_al_pie_y_queda_debajo_de_lo_que_refleja(self):
        for camara in optica.PASEO["cierre"]:
            for x in (-2.0, 0.0, 2.0):
                self.assertEqual(self.mar.reflejado(x, 0.0, 0.0, camara), (x, 0.0))
                equis, alto = self.mar.reflejado(x, -8.0, 0.0, camara)
                self.assertGreater(alto, 0)
                self.assertAlmostEqual(proyecta("cierre", camara, (equis, 0.0, alto))[0],
                                       proyecta("cierre", camara, (x, -8.0, 0.0))[0])
                self.assertLess(self.mar.reflejado(x, 5.0, 0.0, camara)[1], 0)  # detrás no hay reflejo

    def test_el_reflejo_de_las_rocas_es_mas_corto_que_en_un_espejo(self):
        # Una roca en y = -2,6 y de 0,8 de alto: su reflejo acaba 4,3 unidades más acá (en un espejo, 9,0).
        self.assertAlmostEqual(self.mar.reflejado(0.0, -2.6 - 4.3, -2.6, 0.0)[1], 0.8, delta=0.01)

    def test_los_tonos_de_la_tinta_son_los_de_dia(self):
        usados = tonos_que_pide((FARO / "tinta.py").read_text(encoding="utf-8"))
        definidos = set(dia.tonos(0)) - {"noche"}  # `noche` es un valor, no un color
        self.assertEqual(sorted(usados - definidos), [], "sin definir")
        self.assertEqual(sorted(definidos - usados), [], "nadie los usa")

    def test_de_la_torre_no_queda_reflejo_ocre(self):
        self.assertEqual([n for n in dia.TONOS if n.startswith("reflejo")], ["reflejo_rocas"], "vuelve a parecer arena")


class Datos(unittest.TestCase):
    def falla(self, motivo, plano=LAMINA, **cambios):
        plano = copy.deepcopy(plano)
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
        self.falla("y si gira también baja", haz={"desde": -62, "hasta": 69})
        plano = copy.deepcopy(LAMINA)
        del plano["tiempos"]["barrido"]
        with self.assertRaisesRegex(ValueError, "faltan .'barrido'"):
            tiempos.comprobar(plano)

    def test_el_haz_que_gira_mal_puesto_falla_por_su_motivo(self):
        gira = lambda medio, baja: {"desde": -62, "hasta": 69, "medio": medio, "baja": baja}
        self.assertTrue(tiempos.comprobar({**CINCO, "tiempos": {**CINCO["tiempos"], "haz": gira(3.5, 18)}}))
        for medio, baja in ((3.5, 25), (20, 10), (3.5, 0)):
            self.falla("con medio, no pasa de 27", plano=CINCO, haz=gira(medio, baja))
        self.falla("baja solo la hay en entrada, no en cierre", plano=CIERRE, haz=gira(6, 10))
        self.falla("necesita apaga", haz=gira(3.5, 10))

    def test_la_ola_toca_el_extremo_del_video(self):
        self.falla("tiene que acabar en el 119", plano={**LAMINA, "frames": 120})
        self.falla("tiene que acabar en el 95", ola=[72, 94])
        self.falla("tiene que empezar en el 0", plano=CIERRE, ola=[10, 33])

    def test_gaviotas_mal_puesta_falla_por_su_motivo(self):
        self.falla(r"gaviotas es \[85, 12\] y tiene que ser", plano=CIERRE, gaviotas=[85, 12])
        self.falla(r"gaviotas es \[12, 180\] y tiene que ser", plano=CIERRE, gaviotas=[12, 180])
        self.falla("necesita 60 fotogramas", plano=CIERRE, gaviotas=[12, 40])
        self.falla("solo las hay en cierre", gaviotas=[10, 85])


class Encuadres(unittest.TestCase):
    """Cada formato: el faro, la consola y las gaviotas caen dentro del cuadro y dejan el texto."""

    VERTICAL, CUADRADO = (1080, 1920), (1080, 1080)
    FORMATOS = (VERTICAL, CUADRADO)

    @classmethod
    def setUpClass(cls):
        cls.torre = importa_torre()
        with mock.patch.dict(sys.modules, {**{n: mock.MagicMock() for n in ("bpy", "bmesh", "mathutils")},
                                           "torre": cls.torre}):
            import muelle
        cls.muelle = muelle

    def tearDown(self):
        optica.encuadrar()

    def camaras(self, toma):
        desde, hasta = optica.PASEO[toma]
        return desde, (desde + hasta) / 2, hasta

    def faro(self, toma):
        """Los píxeles de la torre, su muro y lo alto de las rocas."""
        t = self.torre
        puntos = [t.girado(toma, p) for p in t.silueta() + [p for nivel in t.PLATAFORMA for p in t.anillo(*nivel)]]
        return [proyecta(toma, x, p) for x in self.camaras(toma) for p in puntos]

    def rocas(self, toma):
        """La fila más baja en que las rocas tocan el agua; a lo ancho pueden salirse del cuadro."""
        return max(proyecta(toma, x, (rx, y - sy, 0.0))[1]
                   for x in self.camaras(toma) for rx, y, _, _, sy, _ in self.torre.ROCAS)

    def dentro(self, puntos, caja, quien):
        x0, y0, x1, y1 = caja
        for px, py in puntos:
            self.assertTrue(x0 <= px <= x1 and y0 <= py <= y1, f"{quien}: ({px:.0f}, {py:.0f}) fuera de {caja}")

    def test_en_16_9_nada_cambia(self):
        optica.encuadrar((1920, 1080))
        self.assertEqual((optica.ANCHO, optica.ALTO, optica.PX, optica.FOCAL), (1920, 1080, 84.0, 84.0 * 31.8))
        self.assertEqual(optica.LINTERNA, tiempos.LINTERNA)
        self.assertEqual((optica.horizonte("entrada"), optica.horizonte("cierre")), (880, 846))
        self.assertEqual((optica.ENCUADRE.muelle, optica.ENCUADRE.gaviotas), ((0, 0), None))

    def test_un_formato_que_no_hay_se_dice_y_la_composicion_ya_no_se_elige(self):
        with self.assertRaisesRegex(ValueError, "no hay encuadre para 640"):
            optica.encuadrar((640, 480))
        plano = copy.deepcopy(ENTRADA)
        plano["tiempos"]["composicion"] = "b"
        with self.assertRaisesRegex(ValueError, "sobran .'composicion'"):
            tiempos.comprobar(plano)

    def test_los_planos_nuevos_solo_cambian_el_tamano(self):
        for toma in ("entrada", "cierre", "cierre-8s"):
            for nombre, size in (("vertical", self.VERTICAL), ("cuadrado", self.CUADRADO)):
                base = copy.deepcopy(DATOS[toma])
                # Solo la apaisada nace hacia arriba: en los estrechos el nombre queda por encima de la linterna.
                base["tiempos"].pop("cae", None)
                base["tiempos"]["haz"].pop("nace", None)
                self.assertEqual(DATOS[f"{toma}-{nombre}"], {**base, "size": list(size)})

    def test_el_cierre_de_8_s_tiene_los_tiempos_del_de_6(self):
        self.assertEqual(DATOS["cierre-8s"], {**CIERRE, "frames": 240})
        self.assertTrue(tiempos.comprobar(DATOS["cierre-8s"]))

    def test_cada_plano_tiene_su_zona_del_texto_en_su_caja(self):
        zonas = json.loads((FARO / "zonas.json").read_text(encoding="utf-8"))
        self.assertEqual(set(zonas), set(DATOS))
        for nombre, plano in DATOS.items():
            optica.encuadrar(plano["size"])
            toma = plano["tiempos"]["toma"]
            [zona] = zonas[nombre]
            self.assertEqual(tuple(zona["caja"]), optica.ENCUADRE.texto[toma], nombre)
            self.assertEqual(zona["maximo"], 40, nombre)
            self.assertEqual(zona["tramo"], [85, 113] if toma == "entrada" else [117, plano["frames"] - 1], nombre)

    def test_en_cierre_las_rocas_no_rozan_el_borde_derecho(self):
        for size in self.FORMATOS:
            optica.encuadrar(size)
            puntos = [(rx + sx * math.cos(math.radians(a)), y + sy * math.sin(math.radians(a)), 0.0)
                      for rx, y, _, sx, sy, _ in self.torre.ROCAS for a in range(0, 360, 5)]
            derecha = max(proyecta("cierre", x, p)[0] for x in self.camaras("cierre") for p in puntos)
            self.assertLess(derecha, optica.ANCHO - 15, size)

    def test_la_linterna_cae_en_su_pixel_en_todo_el_paseo(self):
        for size in self.FORMATOS:
            optica.encuadrar(size)
            for toma in ("entrada", "cierre"):
                for x in self.camaras(toma):
                    for real, fijo in zip(proyecta(toma, x, optica.LAMPARA), optica.LINTERNA[toma]):
                        self.assertAlmostEqual(real, fijo, delta=1e-6, msg=f"{size} {toma}")

    def test_el_texto_va_arriba_y_el_faro_debajo_sin_salirse(self):
        for size in self.FORMATOS:
            optica.encuadrar(size)
            ancho, alto = size
            suelo = alto - (encuadre.FRANJA if size == self.VERTICAL else 0)
            for toma in ("entrada", "cierre"):
                x0, y0, x1, y1 = optica.ENCUADRE.texto[toma]
                self.assertTrue(0 <= x0 < x1 <= ancho and 0 <= y0 < y1 < suelo and y1 - y0 >= alto * 0.2)
                self.dentro(self.faro(toma), (0, y1, ancho, suelo), f"faro, {size} {toma}")
                self.assertLess(self.rocas(toma), suelo, f"rocas, {size} {toma}")

    def test_el_muelle_y_la_consola_se_ven_bajo_el_texto(self):
        m = self.muelle
        for size in self.FORMATOS:
            optica.encuadrar(size)
            ancho, alto = size
            suelo = alto - (encuadre.FRANJA if size == self.VERTICAL else 0)
            puntos = [proyecta("cierre", x, p) for x in self.camaras("cierre") for p in m.esquinas()]
            self.dentro(puntos, (20, optica.ENCUADRE.texto["cierre"][3], ancho, suelo), f"consola, {size}")
            for x in self.camaras("cierre"):  # entra por la izquierda: no se le ve el cabo
                dx, dy = optica.ENCUADRE.muelle
                self.assertLess(proyecta("cierre", x, (m.IZQUIERDA + dx, m.DELANTE + dy, m.TABLERO))[0], 0)

    def test_las_gaviotas_caben_no_se_tocan_y_no_pisan_la_torre(self):
        for size in self.FORMATOS:
            optica.encuadrar(size)
            ancho, alto = size
            tramo = CIERRE["tiempos"]["gaviotas"]
            torre = [proyecta("cierre", x, self.torre.girado("cierre", p)) for x in self.camaras("cierre")
                     for p in self.torre.silueta()]
            izquierda, arriba = min(p[0] for p in torre), min(p[1] for p in torre)
            for n in range(tramo[0], tramo[1] + 1):
                tres = vuelo.gaviotas(tramo, n, 30)
                for a, b in itertools.combinations(tres, 2):
                    self.assertGreater(math.hypot(a.x - b.x, a.y - b.y), 0.5 * (a.envergadura + b.envergadura),
                                       f"{size}, {n}")
                for g in tres:
                    medio = g.envergadura / 2
                    self.assertFalse(g.x + medio > izquierda and g.y + medio * 0.6 > arriba, f"{size}, {n}: {g}")
            for n in tramo:
                for g in vuelo.gaviotas(tramo, n, 30):
                    self.assertTrue(g.x < -g.envergadura / 2 or g.y < -g.envergadura / 2, f"{size}, {n}: {g}")
            for g in vuelo.gaviotas(tramo, 70, 30):
                medio = g.envergadura / 2
                self.assertTrue(medio < g.x < ancho - medio and medio < g.y < alto - medio, f"{size}: {g}")

    def test_en_cuadrado_los_pilotes_de_delante_no_se_cortan_por_abajo(self):
        optica.encuadrar(self.CUADRADO)
        pies = [proyecta("cierre", x, (px, py, 0.0))[1]
                for x in self.camaras("cierre") for px, py, _ in self.muelle.hincados("cierre")]
        self.assertLess(max(pies), optica.ALTO - 5)

    def test_en_vertical_el_mar_sigue_por_debajo_del_cuadro_aunque_suban_las_olas(self):
        optica.encuadrar(self.VERTICAL)
        for toma in ("entrada", "cierre"):
            agua = optica.ALTO - optica.horizonte(toma)  # una ola sube lo que mide esto por 0,07
            self.assertGreater(optica.pie_del_agua(toma) - agua, 0.09 * agua, toma)


def importa_ola():
    """La malla de la ola sin Blender ni numpy: solo lo que no hace cuentas con matrices."""
    with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in ("bpy", "numpy", "tinta")}):
        import ola
    return ola


class MallaDeLaOla(unittest.TestCase):
    def setUp(self):
        self.ola = importa_ola()

    def test_el_canto_sale_por_el_lado_de_la_normal_tambien_en_espejo(self):
        np = types.SimpleNamespace(maximum=max, hypot=math.hypot)
        for espejo, lado in ((False, 1), (True, -1)):
            pieza = mock.Mock(atributos=())
            punto = {(..., i): 0.0 for i in range(3)}

            def camara(px, py, _):
                return optica.ANCHO - px if espejo else px, py

            with mock.patch.object(self.ola, "np", np), mock.patch.object(self.ola, "_espejo", espejo):
                self.ola._Pieza.poner(pieza, punto, {**punto, (..., 0): 1.0}, lambda *_: (100.0, 200.0, 1.0), camara)
            dentro, canto = (m.vertices.foreach_set.call_args.args[1] for m in (pieza.datos, pieza.canto))
            # En el cuadro, la normal (1, 0) apunta a la derecha; en espejo, a la izquierda.
            self.assertAlmostEqual(canto[0] - dentro[0], lado * self.ola.CANTO, msg=espejo)

    def test_los_borbotones_pasan_de_una_fila_a_otra_sin_saltos(self):
        tabla = {(3, 0): 10.0, (4, 0): 22.0}
        for parte, sale in ((0.0, 10.0), (0.25, 13.0), (1.0, 22.0)):
            self.assertEqual(self.ola._entre_filas(tabla, 3, parte, 0), sale)

    def test_el_tramo_de_cada_masa_cuenta_lo_que_la_espuma_se_tuerce(self):
        for r in (0.001, 0.15, 0.32):
            de, hasta = self.ola._tramo(-1.0, r)
            self.assertAlmostEqual(de, -1.0 - r - self.ola.TUERCE)
            self.assertAlmostEqual(hasta, -1.0 + r + self.ola.TUERCE)


class OlaPorFormato(unittest.TestCase):
    """En cada tamaño, la ola llena el cuadro en su tramo sin que se vea nunca el corte, y entra y sale como en 16:9."""

    TAMANOS = ((1920, 1080), (1080, 1920), (1080, 1080))
    LARGOS = (*range(tiempos.OLA_MINIMA, 32), 35, 45, 60)

    def tearDown(self):
        optica.encuadrar()

    def cimas(self, ola):
        return [borde.cima(x, ola) for x in range(0, optica.ANCHO + 1, 40)]

    def test_tapa_el_cuadro_entero_mientras_se_cambia_de_lado(self):
        a, b = borde.LLENA
        for size in self.TAMANOS:
            optica.encuadrar(size)
            for k in range(21):
                self.assertLess(max(self.cimas(a + (b - a) * k / 20)), -250 * size[1] / 1080, (size, k))
            self.assertLess(borde.frontera(a), 0, size)
            self.assertGreater(borde.frontera(b), size[0], size)

    def test_nunca_se_ve_el_corte_ni_asoma_nada_por_debajo(self):
        for size in self.TAMANOS:
            optica.encuadrar(size)
            for largo in self.LARGOS:
                llenos = 0
                for n in range(largo + 1):
                    lleno = max(self.cimas(n / largo)) < 0
                    llenos += lleno
                    self.assertTrue(lleno or not 0 < borde.frontera(n / largo) < size[0], (size, largo, n))
                    sitio, escala, _ = borde.paso(n / largo)
                    for i in range(-215, -99, 5):
                        x, fila, _ = borde.proyecta(i / 100, 0, borde.pie_espuma(i / 100), sitio, escala)
                        if 0 <= x <= size[0]:
                            self.assertGreater(fila, size[1] + 40, (size, largo, n, i))
                self.assertTrue(llenos, (size, largo))

    def test_empieza_y_acaba_fuera_del_cuadro(self):
        for size in self.TAMANOS:
            optica.encuadrar(size)
            for ola in (0, 1):
                self.assertGreater(min(self.cimas(ola)), size[1], (size, ola))
            sitio, escala, _ = borde.paso(1)
            for i in range(1, 25):
                c = borde.COLA + 0.1 * i
                pie = borde.proyecta(c, 0, borde.pie_espuma(c), sitio, escala)[0]
                self.assertGreater(pie, size[0] + 300 * size[1] / 1080, (size, c))

    def test_entra_y_sale_a_la_vez_en_todos_y_avanza_siempre(self):
        def a_la_vista():
            vistos = [k / 100 for k in range(101) if min(self.cimas(k / 100)) < optica.ALTO]
            return vistos[0], vistos[-1]

        optica.encuadrar()
        debido = a_la_vista()
        for size in self.TAMANOS[1:]:
            optica.encuadrar(size)
            for real, lamina in zip(a_la_vista(), debido):
                self.assertAlmostEqual(real, lamina, delta=0.051, msg=size)
            sitios = [borde.paso(k / 200)[0] for k in range(201)]
            self.assertEqual(sitios, sorted(sitios), size)

    def test_en_16_9_la_ola_no_se_mueve_ni_un_pixel(self):
        optica.encuadrar()
        self.assertEqual(borde.ventana(), (1.0, 0.0))
        for ola, *valores in borde.PASO:
            for sale, pide in zip(borde.paso(ola), valores):
                self.assertAlmostEqual(sale, pide)


if __name__ == "__main__":
    unittest.main()
