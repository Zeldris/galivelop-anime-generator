import hashlib
import json
import shutil
import struct
import sys
import tempfile
import unittest
import zlib
from unittest import mock
from pathlib import Path

from dobles import ENTRADA, REPO, Arbol

sys.path.insert(0, str(REPO))
from gvag import capas  # noqa: E402

ORIGEN = ["Todo propio del proyecto.", "Uso comercial permitido."]
CON_OLA = dict(ENTRADA, tiempos={"ola": [3, 5]})
NIVEL = ["--nivel", "estable"]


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

    def sumas_casan(self):
        sumas = (self.destino() / "sumas.sha256").read_text()
        for linea in sumas.splitlines():
            suma, rel = linea.split("  ")
            self.assertEqual(hashlib.sha256((self.destino() / rel).read_bytes()).hexdigest(), suma, rel)
        self.assertEqual((self.entregas / "uno.sha256").read_text(), sumas)


class Capas(Entrega):
    def setUp(self):
        super().setUp()
        self.planos({"uno": CON_OLA})

    def test_sin_los_sies_se_niega(self):
        self.no_capas("el sí del Previo (falta)")
        self.assertFalse(self.salida.exists())

    def test_sin_render_entero_se_niega(self):
        self.aprobar()
        self.no_capas("no está entero (faltan 5 fotogramas")
        self.assertFalse((self.salida / "entregas").exists())
        self.sin_entrega()

    def test_sin_origen_se_niega_antes_de_sacar_nada(self):
        self.con_render()
        (self.entregas / "origen.json").unlink()
        self.no_capas("origen.json: el origen y la licencia")
        self.assertEqual(self.apuntes("gvrun"), [])
        self.assertFalse((self.salida / "entregas").exists())

    def test_saca_las_capas_la_ficha_y_las_sumas(self):
        self.con_render()
        serie, = self.series(nivel="estable")
        antes = self.foto(serie)
        salida = self.capas()
        destino = self.destino()
        self.assertEqual(destino.name, serie.name)
        self.assertIn(str(destino), salida)
        self.assertIn(str(self.entregas / "uno.json"), salida)
        todos, ola = [f"{n:04d}.png" for n in range(6)], [f"{n:04d}.png" for n in (3, 4, 5)]
        self.assertEqual(sorted(f.name for f in destino.iterdir()),
                         [".trabajo", "fondo", "haz", "ola", "ola-borde", "ola-mascara", "sumas.sha256", "video.mp4"])
        for capa, esperados in (("fondo", todos), ("haz", todos), ("ola", ola), ("ola-mascara", ola),
                                ("ola-borde", ola)):
            self.assertEqual(sorted(f.name for f in (destino / capa).iterdir()), esperados, capa)
        self.assertEqual([d["recurso"] for d in self.apuntes("gvrun")], ["gpu"] * 4 + ["cpu"])
        self.assertEqual(self.foto(serie), antes)
        self.assertIn("sí del fotograma: válido", self.bien("estado", "demo/uno"))
        self.assertIn("sí del Previo: válido", self.bien("estado", "demo/uno"))

        sumas = (destino / "sumas.sha256").read_text()
        rutas = [linea.split("  ")[1] for linea in sumas.splitlines()]
        self.assertEqual(rutas, sorted(rutas))
        self.assertEqual(len(rutas), 6 + 6 + 3 * 3 + 1)
        for linea in sumas.splitlines():
            suma, rel = linea.split("  ")
            self.assertEqual(hashlib.sha256((destino / rel).read_bytes()).hexdigest(), suma, rel)
        self.assertEqual((self.entregas / "uno.sha256").read_text(), sumas)

        texto = (self.entregas / "uno.json").read_text()
        ficha = json.loads(texto)
        self.assertEqual(ficha["origen"], ORIGEN)
        self.assertEqual((ficha["nivel"], ficha["semilla"], ficha["size"], ficha["frames"]),
                         ("estable", 1, [64, 36], 6))
        self.assertEqual(ficha["capas"]["ola"], {"desde": 3, "hasta": 5, "color": "RGBA"})
        self.assertEqual(ficha["motor"], json.loads((self.repo / "gvag" / "motor.json").read_text()))
        self.assertEqual(ficha["sumas_sha256"], hashlib.sha256(sumas.encode()).hexdigest())
        self.assertGreaterEqual(ficha["segundos_por_fotograma"], 0)
        for ruta in (str(self.tmp), str(Path.home())):
            self.assertNotIn(ruta, texto + sumas)

    def test_cada_capa_oculta_lo_suyo(self):
        self.con_render()
        self.capas()
        vistos = {capa: self.renders(capa) for capa in capas.CRUDAS}
        self.assertEqual({capa: len(v) for capa, v in vistos.items()},
                         {"fondo": 6, "ola": 3, "ola-mascara": 3, "ola-borde": 3})
        for capa, visibles, transparente in (
                ("fondo", ["foco", "halo", "hueco"], False), ("ola", ["agua", "agua_canto", "espuma"], True),
                ("ola-mascara", ["hueco.001"], True), ("ola-borde", ["agua", "agua_canto", "espuma"], True)):
            for d in vistos[capa]:
                self.assertEqual((d["visibles"], d["transparente"]), (visibles, transparente), capa)
        for d in vistos["ola-borde"]:
            # El canto mezclado en el agua sale blanco, con su factor; la mezcla con otro color, negra.
            self.assertEqual(d["colores"], {"agua": {"a": [0, 0, 0, 1], "b": [1, 1, 1, 1], "factor": True},
                                            "agua_canto": [1, 1, 1, 1], "espuma": [0, 0, 0, 1]})
        self.assertIsNotNone(vistos["ola"][0]["colores"]["agua"]["factor"])
        self.assertIsNone(vistos["ola"][0]["colores"]["agua"]["a"])

    def medidas(self):
        return capas.leer_medidas(next((self.destino() / ".trabajo").glob("mezcla-*/medidas.jsonl")))

    def test_apunta_si_habia_cono(self):
        self.con_render()
        self.capas(GVAG_SIN_CONO="1,4")
        self.assertEqual({n: m.get("cono") for n, m in self.medidas().items()},
                         {n: n not in (1, 4) for n in range(6)})

    def test_cortada_tras_el_png_no_pierde_el_dato_del_cono(self):
        self.con_render()
        self.no_capas("falló con código 11", GVAG_FALSO="corta:fondo/0002.png", GVAG_SIN_CONO="2")
        self.capas(GVAG_SIN_CONO="2")
        self.assertIs(self.medidas()[2].get("cono"), False)

    def test_un_corte_al_crear_las_carpetas_no_deja_la_orden_negandose(self):
        destino, trabajo = self.tmp / "d", self.tmp / "d" / ".trabajo"
        crear = Path.mkdir

        def cortar(ruta, *args, **kwargs):
            crear(ruta, *args, **kwargs)
            if ruta.name == "fondo":
                raise KeyboardInterrupt

        with mock.patch.object(Path, "mkdir", cortar), self.assertRaises(KeyboardInterrupt):
            capas._preparar(destino, trabajo)
        mezcla, = trabajo.glob("mezcla-*")
        self.assertTrue((mezcla / "fondo").is_dir())
        capas._preparar(destino, trabajo)
        self.assertTrue((mezcla / "haz").is_dir())
        self.assertEqual([f.name for f in destino.iterdir()], [".trabajo"])

    def test_capas_sin_marca_siguen_sin_mezclarse(self):
        destino = self.tmp / "d"
        (destino / "fondo").mkdir(parents=True)
        with self.assertRaisesRegex(capas.Fallo, "se empezaron con otro código"):
            capas._preparar(destino, destino / ".trabajo")

    def test_cortada_no_rehace_lo_hecho(self):
        self.con_render()
        self.no_capas("falló con código 11", GVAG_FALSO="muere:4")
        self.sin_entrega()
        self.no_capas("falló con código 11", GVAG_MEZCLA="muere:2")
        self.assertEqual([d["n"] for d in self.apuntes("mezcla")], [0, 1])
        self.capas()
        self.assertEqual([Path(d["ruta"]).name for d in self.renders("fondo")],
                         [f"{n:04d}.parcial.png" for n in range(6)])
        self.assertEqual([d["n"] for d in self.apuntes("mezcla")], list(range(6)))
        hecho = self.foto(self.destino() / "fondo")
        self.registro.unlink()
        self.capas()
        self.assertEqual(self.apuntes("gvrun"), [])
        self.assertEqual(self.foto(self.destino() / "fondo"), hecho)

    def test_si_no_pasa_la_comprobacion_no_hay_ficha_ni_sumas(self):
        self.con_render()
        error = self.no_capas("montaje: en el 1, el 1.500 %", GVAG_MEZCLA="mal")
        self.assertIn("no se escriben la Ficha ni las sumas", error)
        self.sin_entrega()

    def test_con_otra_mezcla_se_mezcla_todo_y_no_se_vuelve_a_blender(self):
        self.con_render()
        self.no_capas("montaje: en el 1, el 1.500 %", GVAG_MEZCLA="mal")
        crudas = self.foto(self.destino() / ".trabajo" / "fondo")
        with open(self.repo / "gvag" / "mezcla_capas.py", "a") as f:
            f.write("# otro\n")
        self.registro.unlink()
        self.capas()
        self.assertEqual(self.renders("fondo") + self.renders("ola"), [])
        self.assertEqual([d["n"] for d in self.apuntes("mezcla")], list(range(6)))
        self.assertEqual(self.foto(self.destino() / ".trabajo" / "fondo"), crudas)

    def otra_mezcla(self):
        """Cambia el código de mezcla; devuelve cómo volver al de antes."""
        guion = self.repo / "gvag" / "mezcla_capas.py"
        antes = guion.read_text(encoding="utf-8")
        guion.write_text(antes + "# otra\n", encoding="utf-8")
        return lambda: guion.write_text(antes, encoding="utf-8")

    def mezclas(self):
        return sorted(f.name for f in (self.destino() / ".trabajo").glob("mezcla-*") if f.is_dir())

    def test_otra_mezcla_que_no_pasa_no_toca_lo_entregado(self):
        self.con_render()
        self.capas()
        antes = self.entregado()
        self.otra_mezcla()
        self.no_capas("montaje: en el 1, el 1.500 %", GVAG_MEZCLA="mal", GVAG_HAZ="9")
        self.assertEqual(self.entregado(), antes)

    def test_otra_mezcla_cortada_no_toca_lo_entregado(self):
        self.con_render()
        self.capas()
        antes = self.entregado()
        self.otra_mezcla()
        self.no_capas("falló con código 11", GVAG_MEZCLA="muere:2", GVAG_HAZ="9")
        self.assertEqual(self.entregado(), antes)

    def test_volver_a_la_mezcla_de_antes_entrega_lo_que_ella_escribio(self):
        self.con_render()
        self.capas()
        antes, _ = self.entregado()
        volver = self.otra_mezcla()
        self.no_capas("montaje: en el 1", GVAG_MEZCLA="mal", GVAG_HAZ="9")
        volver()
        self.registro.unlink()
        self.capas()
        despues, _ = self.entregado()
        self.assertEqual({k: v[1] for k, v in despues.items()}, {k: v[1] for k, v in antes.items()})
        self.assertEqual(self.apuntes("mezcla"), [])
        self.sumas_casan()
        self.assertEqual(len(self.mezclas()), 1)

    def test_un_corte_al_copiar_deja_la_entrega_sin_sumas(self):
        self.con_render()
        self.capas()
        vieja = (self.destino() / "haz" / "0000.png").read_bytes()
        self.otra_mezcla()
        corte = ("from gvag import capas\nreal = capas._copiar\n"
                 "def cortar(origen, destino):\n"
                 "    if destino.parts[-2:] == ('haz', '0004.png'):\n        os._exit(11)\n"
                 "    real(origen, destino)\n"
                 "capas._copiar = cortar")
        r = self.parcheado(corte, "capas", "demo/uno", *NIVEL, GVAG_HAZ="9")
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
        self.assertNotEqual((self.destino() / "haz" / "0000.png").read_bytes(), vieja)
        self.assertFalse((self.destino() / "sumas.sha256").exists())
        self.registro.unlink()
        self.capas()
        self.assertEqual(self.apuntes("gvrun"), [])
        self.assertNotEqual((self.destino() / "haz" / "0005.png").read_bytes(), vieja)
        self.sumas_casan()
        self.assertEqual(len(self.mezclas()), 1)

    def test_una_entrega_antigua_se_repite_sin_cambiar_nada(self):
        self.con_render()
        self.capas()
        trabajo = self.destino() / ".trabajo"
        # Como la dejaba la mezcla sobre la entrega: las medidas sueltas y sin carpeta de mezcla.
        suelta = trabajo / f"medidas-{capas._sha(self.repo / 'gvag' / 'mezcla_capas.py')[:12]}.jsonl"
        for mezcla in trabajo.glob("mezcla-*"):
            if mezcla.is_dir():
                (mezcla / "medidas.jsonl").rename(suelta)
                shutil.rmtree(mezcla)
        entrega, git = self.entregado()
        self.registro.unlink()
        self.capas()
        self.assertEqual([d["n"] for d in self.apuntes("mezcla")], list(range(6)))
        self.assertEqual(self.renders("fondo") + self.renders("ola"), [])
        nueva, git_nuevo = self.entregado()
        del entrega["sumas.sha256"]  # se vuelve a escribir, igual
        self.assertEqual({k: nueva[k] for k in entrega}, entrega)
        self.assertEqual({k: v[1] for k, v in git_nuevo.items()}, {k: v[1] for k, v in git.items()})
        self.sumas_casan()
        self.assertTrue(suelta.is_file())

    def test_un_render_sin_video_no_esta_entero(self):
        self.con_render()
        serie, = self.series(nivel="estable")
        (serie / "video.mp4").unlink()
        self.no_capas("no está entero (falta el vídeo")
        self.sin_entrega()

    def test_la_copia_de_la_escena_cambiada_no_se_usa(self):
        self.con_render()
        serie, = self.series(nivel="estable")
        with open(serie / "escena" / "escena.py", "a") as f:
            f.write("# otra\n")
        self.no_capas("ha cambiado: no se usa")
        self.assertEqual(self.apuntes("gvrun"), [])
        self.sin_entrega()

    def test_un_plano_que_no_es_opaco_no_tiene_capas(self):
        self.planos({"uno": dict(CON_OLA, background="transparent")})
        self.con_render()
        self.no_capas("solo se sacan de un Plano opaco")
        self.sin_entrega()

    def test_una_ola_mal_escrita_es_un_fallo(self):
        for mala in (None, [], [3], [5, 3], [3, 6], "3-5"):
            with self.subTest(mala=mala):
                self.planos({"uno": dict(ENTRADA, tiempos={"ola": mala})})
                self.con_render()
                self.no_capas("le falta «tiempos.ola»")
                self.sin_entrega()

    def test_la_ficha_lleva_las_claves_del_esquema_y_las_zonas(self):
        zonas = [{"nombre": "titulo", "caja": [8, 4, 40, 20], "tramo": [1, 3], "maximo": 100}]
        (self.escena / "zonas.json").write_text(json.dumps({"uno": zonas}))
        self.con_render()
        self.capas()
        ficha = json.loads((self.entregas / "uno.json").read_text())
        self.assertEqual(set(ficha), requeridas())
        self.assertEqual((ficha["schema"], ficha["background"], ficha["zonas"]), ("gvag.entrega/1", "opaque", zonas))
        self.assertEqual(ficha["carpeta"], f"entregas/demo/uno/{self.destino().name}")

    def test_del_previo_no_salen_capas(self):
        self.falla("las capas salen de un Render", "capas", "demo/uno", "--nivel", "previo")
        self.assertFalse(self.salida.exists())

    def test_con_otro_codigo_no_se_mezcla(self):
        self.con_render()
        self.capas()
        antes = self.foto(self.destino())
        with open(self.repo / "gvag" / "dentro_capas.py", "a") as f:
            f.write("# otro\n")
        self.registro.unlink()
        self.no_capas("se empezaron con otro código")
        self.assertEqual(self.foto(self.destino()), antes)
        self.assertEqual(self.apuntes("gvrun"), [])


def requeridas():
    return set(json.loads((REPO / "gvag" / "esquemas" / "entrega.1.schema.json").read_text())["required"])


class SinOla(Entrega):
    """Un Plano sin `tiempos.ola`: su Render, en la capa `plano`."""

    def setUp(self):
        super().setUp()
        self.planos({"uno": ENTRADA})

    def ficha(self):
        return json.loads((self.entregas / "uno.json").read_text())

    def test_entrega_el_render_sin_blender(self):
        self.con_render()
        serie, = self.series(nivel="estable")
        salida = self.capas()
        destino = self.destino()
        self.assertEqual(self.apuntes("gvrun") + self.apuntes("tanda"), [])
        self.assertEqual(sorted(f.name for f in destino.iterdir()), ["plano", "sumas.sha256", "video.mp4"])
        self.assertEqual(self.pngs(destino / "plano"), self.pngs(serie))
        for rel, origen in [("video.mp4", "video.mp4"), *((f"plano/{n}", n) for n in self.pngs(serie))]:
            self.assertEqual((destino / rel).read_bytes(), (serie / origen).read_bytes(), rel)
        self.sumas_casan()
        self.assertEqual(len((destino / "sumas.sha256").read_text().splitlines()), 7)
        ficha = self.ficha()
        self.assertEqual(set(ficha), requeridas())
        self.assertEqual(ficha["capas"], {"plano": {"desde": 0, "hasta": 5, "color": "RGB"}})
        self.assertEqual(ficha["montaje"], {"orden": ["plano"], "alfa": "recto", "mezcla": "sRGB"})
        self.assertEqual((ficha["zonas"], ficha["background"], ficha["tiempos"]), ([], "opaque", {"a": 1}))
        self.assertEqual(ficha["carpeta"], f"entregas/demo/uno/{serie.name}")
        # El Blender de mentira pinta todos los fotogramas iguales.
        self.assertEqual(ficha["medidas"], {"repetidos": [1, 2, 3, 4, 5]})
        self.assertIn("son iguales que el anterior los fotogramas 1-5", salida)

    def test_solo_avisa_de_los_repetidos(self):
        self.con_render()
        serie, = self.series(nivel="estable")
        for n, rojo in ((0, 1), (1, 2), (2, 3), (3, 3), (4, 4), (5, 4)):
            (serie / f"{n:04d}.png").write_bytes(png(64, 36, 2, rojo))
        self.assertIn("los fotogramas 3, 5\n", self.capas())
        self.assertEqual(self.ficha()["medidas"], {"repetidos": [3, 5]})

    def test_un_plano_transparente_va_en_rgba(self):
        self.planos({"uno": dict(ENTRADA, background="transparent")})
        self.con_render()
        self.capas()
        self.assertEqual(self.ficha()["capas"]["plano"]["color"], "RGBA")
        self.assertEqual(self.ficha()["background"], "transparent")
        self.sumas_casan()

    def test_un_plano_de_un_fotograma_y_sin_tiempos(self):
        entrada = {k: v for k, v in ENTRADA.items() if k != "tiempos"}
        self.planos({"uno": dict(entrada, frames=1)})
        self.con_render()
        self.assertNotIn("Aviso", self.capas())
        ficha = self.ficha()
        self.assertEqual(ficha["capas"]["plano"], {"desde": 0, "hasta": 0, "color": "RGB"})
        self.assertEqual((ficha["tiempos"], ficha["medidas"]), ({}, {"repetidos": []}))

    def test_repetir_no_copia_nada(self):
        self.con_render()
        self.capas()
        antes, _ = self.entregado()
        (self.entregas / "uno.json").unlink()
        self.capas()
        despues, _ = self.entregado()
        del antes["sumas.sha256"], despues["sumas.sha256"]
        self.assertEqual(despues, antes)
        self.assertEqual(set(self.ficha()), requeridas())
        self.sumas_casan()

    def test_un_corte_a_mitad_de_copia_deja_la_entrega_sin_sumas(self):
        self.con_render()
        corte = ("from gvag import capas\nreal = capas._copiar\n"
                 "def cortar(origen, destino):\n"
                 "    if destino.name == '0003.png':\n"
                 "        destino.with_name('0003.parcial.png').write_bytes(b'medio')\n        os._exit(11)\n"
                 "    real(origen, destino)\n"
                 "capas._copiar = cortar")
        for hecha in (False, True):
            with self.subTest(hecha=hecha):
                if hecha:
                    self.capas()
                    (self.destino() / "plano" / "0003.png").unlink()
                r = self.parcheado(corte, "capas", "demo/uno", *NIVEL)
                self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
                self.assertFalse((self.destino() / "sumas.sha256").exists())
        self.capas()
        self.assertEqual(len(self.pngs(self.destino() / "plano")), 6)
        self.sumas_casan()

    def test_un_fotograma_de_otro_tamano_no_se_entrega(self):
        self.con_render()
        serie, = self.series(nivel="estable")
        (serie / "0002.png").write_bytes(png(8, 4, 2))
        error = self.no_capas("plano/0002.png: es (ancho, alto, bits, color) (8, 4, 8, 2)")
        self.assertIn("no se escriben la Ficha ni las sumas", error)
        self.sin_entrega()

    def test_sin_video_no_se_entrega(self):
        self.con_render()
        serie, = self.series(nivel="estable")
        (serie / "video.mp4").unlink()
        self.no_capas("no está entero (falta el vídeo")
        self.sin_entrega()

    def test_sin_origen_no_se_entrega(self):
        self.con_render()
        (self.entregas / "origen.json").unlink()
        self.no_capas("origen.json: el origen y la licencia")
        self.assertFalse((self.salida / "entregas").exists())

    def test_unas_zonas_mal_escritas_paran_antes_de_sacar_nada(self):
        self.con_render()
        (self.escena / "zonas.json").write_text(json.dumps({"uno": []}))
        self.no_capas("tiene que ser una lista de zonas, no vacía")
        self.assertFalse((self.salida / "entregas").exists())
        self.sin_entrega()

    def test_unas_zonas_de_otro_plano_dejan_la_lista_vacia(self):
        self.planos({"uno": ENTRADA, "otro": ENTRADA})
        zona = {"nombre": "titulo", "caja": [8, 4, 40, 20], "tramo": [1, 3], "maximo": 100}
        (self.escena / "zonas.json").write_text(json.dumps({"otro": [zona]}))
        self.con_render()
        self.capas()
        self.assertEqual(self.ficha()["zonas"], [])


def png(ancho, alto, color, valor=0):
    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))

    filas = (b"\0" + bytes([valor]) * (ancho * {0: 1, 2: 3, 6: 4}[color])) * alto
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, color, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(filas)) + trozo(b"IEND", b""))


class Comprobar(unittest.TestCase):
    """Ocho fotogramas, con la ola del 4 al 7: la máscara pasa de negra a blanca en el 6."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.destino = Path(tmp.name)
        for capa in capas.CAPAS:
            (self.destino / capa).mkdir()
            for n in capas.fotogramas_de(capa, 8, [4, 7]):
                (self.destino / capa / f"{n:04d}.png").write_bytes(png(8, 4, capas.COLOR[capa]))
        self.medidas = {n: {"n": n, "pct": 0.0, "max": 1, "haz_vacio": True, "cono": False,
                            "huellas": {"fondo": f"f{n}", "haz": "vacio"}} for n in range(8)}
        for n in range(4, 8):
            blanca = 255 if n >= 6 else 0
            self.medidas[n].update(cubre=1.0 if n >= 5 else 0.3, ola_se_ve=True, borde_vacio=False, mascara=[blanca, blanca, blanca / 255])
            self.medidas[n]["huellas"]["ola-mascara"] = str(blanca)

    def fallos(self, ola=(4, 7)):
        return capas.comprobar(self.destino, 8, [8, 4], list(ola), self.medidas)

    def falla(self, motivo):
        fallos = self.fallos()
        self.assertEqual(len(fallos), 1, fallos)
        self.assertIn(motivo, fallos[0])

    def mascara(self, n, minimo, maximo, media, huella=None, cubre=1.0):
        self.medidas[n].update(mascara=[minimo, maximo, media], cubre=cubre)
        self.medidas[n]["huellas"]["ola-mascara"] = huella or f"{minimo}-{media}"

    def test_bien(self):
        self.assertEqual(self.fallos(), [])

    def test_falta_un_fotograma(self):
        (self.destino / "ola" / "0005.png").unlink()
        self.falla("ola: faltan 1: 0005.png")

    def test_sobra_un_archivo(self):
        (self.destino / "ola-borde" / "0000.png").write_bytes(png(8, 4, 0))
        self.falla("ola-borde: sobran 1: 0000.png")

    def test_png_a_medias(self):
        (self.destino / "fondo" / "0002.png").write_bytes(png(8, 4, 2)[:-4])
        self.falla("fondo/0002.png: no es un PNG entero")

    def test_otro_tamano(self):
        (self.destino / "fondo" / "0002.png").write_bytes(png(4, 4, 2))
        self.falla("fondo/0002.png: es (ancho, alto, bits, color) (4, 4, 8, 2)")

    def test_haz_sin_alfa(self):
        (self.destino / "haz" / "0002.png").write_bytes(png(8, 4, 2))
        self.falla("haz/0002.png: es (ancho, alto, bits, color) (8, 4, 8, 2) y tiene que ser (8, 4, 8, 6)")

    def test_sin_medidas(self):
        del self.medidas[3]
        self.falla("sin medidas 1 fotogramas, desde el 3")

    def test_fondo_repetido(self):
        self.medidas[2]["huellas"]["fondo"] = "f1"
        self.falla("fondo: el 2 es igual que el anterior")

    def test_haz_repetido_sin_estar_vacio(self):
        for n in (1, 2):
            self.medidas[n].update(haz_vacio=False, cono=True)
            self.medidas[n]["huellas"]["haz"] = "cono"
        self.falla("haz: el 2 es igual que el anterior y no está vacío")

    def test_haz_con_algo_sin_haber_cono(self):
        self.medidas[2].update(haz_vacio=False)
        self.medidas[2]["huellas"]["haz"] = "estela"
        self.falla("haz: en el 2 no hay cono y no está vacío")

    def test_ola_a_la_vista_con_el_borde_vacio(self):
        self.medidas[4].update(borde_vacio=True)
        self.falla("ola-borde: en el 4 la ola se ve y el borde está vacío")

    def test_el_borde_puede_ir_vacio_sin_ola_o_tapandolo_todo(self):
        self.medidas[4].update(borde_vacio=True, ola_se_ve=False)
        self.medidas[5].update(borde_vacio=True)
        self.assertEqual(self.fallos(), [])

    def test_el_montaje_no_casa(self):
        self.medidas[3].update(pct=0.06, max=9)
        self.falla("montaje: en el 3, el 0.060 % de los píxeles")
        self.medidas[3].update(pct=0.05)
        self.assertEqual(self.fallos(), [])

    def test_la_mascara_no_acaba_del_todo(self):
        self.mascara(7, 0, 255, 1.0, huella="255")
        self.falla("empieza negra y acaba a medias")

    def test_la_mascara_va_al_reves(self):
        for n in range(4, 8):
            blanca = 0 if n >= 6 else 255
            self.mascara(n, blanca, blanca, blanca / 255, huella=str(blanca))
        self.falla("empieza blanca y acaba negra; tiene que ir de negra a blanca")

    def test_la_mascara_da_marcha_atras(self):
        self.mascara(5, 0, 255, 0.5)
        self.mascara(6, 0, 255, 0.2)
        self.falla("en el 6 lo blanco da marcha atrás")

    def test_la_mascara_cambia_a_la_vista(self):
        self.mascara(6, 255, 255, 1.0, huella="255", cubre=0.99)
        self.falla("cambia en el 6 y la ola solo tapa el 99.00 %")


if __name__ == "__main__":
    unittest.main()
