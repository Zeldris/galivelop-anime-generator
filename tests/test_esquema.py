"""El intérprete de esquemas."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from gvag import contrato, esquema  # noqa: E402


class Esquema(unittest.TestCase):
    def fallos(self, reglas, dato, *motivos):
        salen = esquema.validar(reglas, dato)
        self.assertEqual(len(salen), len(motivos), salen)
        for motivo, fallo in zip(motivos, salen):
            self.assertIn(motivo, fallo)

    def test_tipos(self):
        self.fallos({"type": "integer"}, 30.0, "tiene que ser un entero, y es 30.0")
        self.fallos({"type": "integer"}, True, "tiene que ser un entero, y es true")
        self.fallos({"type": "number"}, False, "tiene que ser un número")
        self.fallos({"type": ["number", "null"]}, None)
        self.fallos({"type": ["number", "null"]}, "3", "un número o null")
        self.fallos({"type": "boolean"}, 0, "true o false")

    def test_const_y_enum(self):
        self.fallos({"const": 1}, True, "tiene que ser 1")
        self.fallos({"enum": ["a", "b"]}, "c", 'uno de "a", "b"')
        self.fallos({"enum": [0, 1]}, False, "uno de")

    def test_patron_no_ancla_y_el_dolar_no_admite_salto_de_linea(self):
        self.fallos({"pattern": "b"}, "abc")
        self.fallos({"pattern": "^[a-z]+$"}, "abc\n", "no tiene la forma")
        self.fallos({"pattern": "^a[$]b\\$$"}, "a$b$")

    def test_limites(self):
        self.fallos({"minimum": 1, "maximum": 3}, 0, "1 o más")
        self.fallos({"minimum": 1, "maximum": 3}, 4, "3 o menos")
        self.fallos({"minItems": 2}, [1], "2 elementos o más")
        self.fallos({"maxItems": 2}, [1, 2, 3], "2 elementos o menos")
        self.fallos({"minProperties": 1}, {}, "1 claves o más")

    def test_objetos_con_todos_los_fallos_y_su_ruta(self):
        reglas = {"type": "object", "required": ["a", "b"], "additionalProperties": False,
                  "properties": {"a": {}, "b": {}, "planos": {"items": {"$ref": "#/$defs/p"}}},
                  "$defs": {"p": {"properties": {"size": {"type": "array"}}}}}
        self.fallos(reglas, {"planos": [{}, {"size": 3}], "c": 1}, "falta «a»", "falta «b»",
                    "planos[1].size: tiene que ser una lista", "clave desconocida «c»")

    def test_claves_segun_esquema(self):
        reglas = {"propertyNames": {"pattern": "^x"}, "additionalProperties": {"type": "integer"}}
        self.fallos(reglas, {"y": "no"}, "clave «y»", "y: tiene que ser un entero")

    def test_palabra_desconocida_aunque_el_dato_no_la_toque(self):
        for reglas, motivo in (({"properties": {"a": {"format": "date"}}}, "palabras que no se conocen: format"),
                               ({"$defs": {"a": {"oneOf": []}}}, "palabras que no se conocen: oneOf"),
                               ({"items": {"uniqueItems": True}}, "palabras que no se conocen: uniqueItems"),
                               ({"additionalProperties": True}, "un esquema tiene que ser un objeto"),
                               ({"$ref": "otro.json"}, "«$ref» que no se sabe seguir: otro.json"),
                               ({"properties": {"a": {"type": "fecha"}}}, "«type» desconocido: fecha")):
            with self.subTest(motivo=motivo), self.assertRaises(esquema.EsquemaNoAdmitido) as e:
                esquema.validar(reglas, {})
            self.assertIn(motivo, str(e.exception))

    def test_los_esquemas_del_repo_solo_usan_lo_conocido(self):
        rutas = sorted((REPO / "gvag" / "esquemas").glob("*.json"))
        admitidos = {nombre for formatos in contrato.FORMATOS.values() for nombre in formatos.values()}
        self.assertTrue(admitidos)
        self.assertLessEqual(admitidos, {r.name for r in rutas})
        for ruta in rutas:
            esquema.validar(json.loads(ruta.read_text(encoding="utf-8")), {})

    def test_un_valor_demasiado_anidado_para_escribirlo(self):
        with mock.patch.object(esquema.json, "dumps", side_effect=RecursionError):
            self.fallos({"type": "object"}, [[]], "tiene que ser un objeto, y es algo demasiado anidado")


if __name__ == "__main__":
    unittest.main()
