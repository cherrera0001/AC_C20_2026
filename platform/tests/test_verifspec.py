"""S12 — pruebas de verifspec con una spec SINTÉTICA (FIXTURE SINTÉTICO — no es el ejercicio)."""
import json
import tempfile
import unittest
from pathlib import Path

from c4a import verifspec as vs
from c4a.cli import main

SPEC = """# Spec sintética
- **FR-001**: La herramienta MUST escribir solo en `out/`
  y MUST NOT leer secretos.
- **FR-002**: Se recomienda un resumen.
- **SC-001**: El 100 % de los casos pasa.
- **FR-003**: Otra regla MUST cumplirse.
"""
TASKS = "- T1 test_sint (FR-001, SC-001, FR-002)\n- T2 menciona FR-009\n"
PRUEBA = "def test_fr001_solo_out(): pass\n# SC-001\n"


def montar(td: Path) -> Path:
    d = td / "specs" / "099-sint"
    d.mkdir(parents=True)
    (d / "spec.md").write_text(SPEC, encoding="utf-8")
    (d / "tasks.md").write_text(TASKS, encoding="utf-8")
    t = td / "platform" / "tests"
    t.mkdir(parents=True)
    (t / "test_sint.py").write_text(PRUEBA, encoding="utf-8")
    return td


class TestVerifSpec(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.raiz = montar(Path(self._td.name))

    def tearDown(self):
        self._td.cleanup()

    def test_extraer_multilinea_e_invariantes(self):
        doc = vs.extraer(self.raiz, "099")
        por_id = {i["id"]: i for i in doc["invariantes"]}
        self.assertIn("MUST NOT leer secretos", por_id["FR-001"]["texto"])
        self.assertTrue(por_id["FR-001"]["invariante"])
        self.assertFalse(por_id["FR-002"]["invariante"])
        self.assertEqual({i["estado"] for i in doc["invariantes"]}, {"borrador"})

    def test_verificar_clasifica_y_detecta_huerfanos(self):
        r = vs.verificar(self.raiz, "099")
        est = {f["id"]: f["estado"] for f in r["filas"]}
        self.assertEqual(est, {"FR-001": "cubierto", "FR-002": "declarado-sin-prueba",
                               "SC-001": "cubierto", "FR-003": "sin-cobertura"})
        self.assertEqual(r["discrepancias"], [{"tipo": "id-no-definido-en-spec", "id": "FR-009"}])

    def test_tabla_cobertura_vincula_requisito_a_prueba_existente(self):
        d = self.raiz / "specs" / "099-sint"
        (d / "tasks.md").write_text(
            "- [X] T001 [P] Escribir `platform/tests/test_sint.py`\n- [X] T002 `platform/tests/test_falta.py`\n\n"
            "| Requisito | Tareas | Verificación |\n|---|---|---|\n"
            "| FR-002 | T005 | T001 |\n| FR-003 | T005 | T002 |\n", encoding="utf-8")
        r = vs.verificar(self.raiz, "099")
        est = {f["id"]: f["estado"] for f in r["filas"]}
        self.assertEqual(est["FR-002"], "cubierto-por-tabla")
        self.assertEqual(est["FR-003"], "declarado-sin-prueba")
        self.assertIn({"tipo": "tabla-apunta-a-prueba-inexistente", "id": "FR-003",
                       "modulos": ["test_falta"]}, r["discrepancias"])

    def test_estricto_devuelve_3(self):
        self.assertEqual(main(["verifspec", "verificar", "099", "--raiz", str(self.raiz), "--estricto"]), 3)
        self.assertEqual(main(["verifspec", "verificar", "099", "--raiz", str(self.raiz)]), 0)

    def test_revision_humana_y_contraejemplo_bloquea(self):
        vs.extraer(self.raiz, "099")
        with self.assertRaises(vs.VerifSpecError):
            vs.revisar(self.raiz, "099", "FR-001", "revisado", "", "x")  # sin quién
        vs.contraejemplo(self.raiz, "099", "FR-001", "lee un secreto con ruta relativa", "auditora")
        with self.assertRaises(vs.VerifSpecError) as c:
            vs.revisar(self.raiz, "099", "FR-001", "revisado", "auditora", "ok")
        self.assertEqual(c.exception.codigo, 3)
        i = vs.revisar(self.raiz, "099", "FR-003", "revisado", "auditora", "texto correcto")
        self.assertEqual(i["estado"], "revisado")

    def test_cambio_de_texto_invalida_la_revision(self):
        vs.extraer(self.raiz, "099")
        vs.revisar(self.raiz, "099", "FR-003", "firmado", "auditora", "ok")
        p = self.raiz / "specs" / "099-sint" / "spec.md"
        p.write_text(SPEC.replace("Otra regla", "Regla modificada"), encoding="utf-8")
        doc = vs.extraer(self.raiz, "099")
        fr3 = next(i for i in doc["invariantes"] if i["id"] == "FR-003")
        self.assertEqual(fr3["estado"], "borrador")
        self.assertEqual(fr3["historial"][-1]["evento"], "texto-cambiado")

    def test_spec_inexistente_codigo_2(self):
        self.assertEqual(main(["verifspec", "verificar", "777", "--raiz", str(self.raiz)]), 2)

    def test_verificar_no_escribe(self):
        antes = sorted(p.as_posix() for p in self.raiz.rglob("*"))
        vs.verificar(self.raiz, "099")
        self.assertEqual(antes, sorted(p.as_posix() for p in self.raiz.rglob("*")))


if __name__ == "__main__":
    unittest.main()
