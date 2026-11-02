"""#25, #27, #28 y #11 de punta a punta sobre un objetivo sintético.

- #28: 03_hallazgos/matriz_cumplimiento.csv tiene exactamente las columnas canónicas
  de docs/AUDIT_PROMPT.md y cada hallazgo se sigue hasta control, ley y acción; la
  vista por control queda en 04_informe/matriz_controles.csv.
- #25: la ficha y la matriz muestran el artículo legal cuando el catálogo lo respalda
  y «VALIDAR» cuando no; nunca un artículo sin fuente.
- #27: cada hallazgo conserva CVSS v3.1 rotulado y recibe un bloque v4.0; sin el
  paquete opcional no hay puntaje v4.0 inventado.
- #11: con un perfil normativo, solo sus normativas aparecen en las matrices.
- #29: el resumen ejecutivo ya no dice «Controles con incumplimiento».

Los datos son un fixture sintético: demuestran la herramienta, no auditan nada.
"""
import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from c4a import config as config_mod
from c4a import correlation, cvss4, orchestrator

FIXTURE = {
    "Dockerfile": "FROM ubuntu:latest\nRUN curl http://x.test/install.sh | sh\nCMD [\"/app\"]\n",
    ".env": "API_TOKEN=abc123secretvalue9Zq\nDB_PASSWORD=supersecret123XyZ\n",
    "app.py": "import hashlib\nh = hashlib.md5(b'x')\nurl = 'http://api.example.com/v1'\n",
    "package.json": json.dumps({"name": "fx", "dependencies": {"express": "latest"}}),
}


def _correr(extra, parche_cvss=None):
    td = tempfile.TemporaryDirectory()
    raiz = Path(td.name)
    target, out = raiz / "target", raiz / "out"
    target.mkdir()
    out.mkdir()
    for rel, txt in FIXTURE.items():
        (target / rel).write_text(txt, encoding="utf-8")
    raw = {"audit_name": "matriz", "auditor": "test", "target": str(target),
           "output_root": str(out), "detectors": ["all"], "fecha_referencia": "2026-11-02",
           "scope": {"read_only": True}}
    raw.update(extra)
    p = raiz / "audit.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    cfg = config_mod.load(p)
    if parche_cvss is not None:
        with mock.patch.object(cvss4, "disponible", return_value=parche_cvss):
            run, findings, extra_out = orchestrator.run_audit(cfg)
    else:
        run, findings, extra_out = orchestrator.run_audit(cfg)
    return td, out, cfg, findings


def _csv(p):
    with open(p, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


class TestMatrizCanonica(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td, cls.out, cls.cfg, cls.findings = _correr(
            {"normativas": ["ISO-27001", "LEY-21663", "LEY-21719", "NIST-800-218"]})

    @classmethod
    def tearDownClass(cls):
        cls.td.cleanup()

    def test_columnas_canonicas_exactas(self):
        p = self.out / "03_hallazgos" / "matriz_cumplimiento.csv"
        with open(p, encoding="utf-8", newline="") as fh:
            cab = next(csv.reader(fh))
        self.assertEqual(cab, ["id", "hallazgo", "control_iso", "ley_articulo", "brecha",
                               "severidad", "prioridad", "accion"])

    def test_cada_hallazgo_se_sigue_hasta_control_ley_y_accion(self):
        filas = _csv(self.out / "03_hallazgos" / "matriz_cumplimiento.csv")
        vivos = {f.id for f in self.findings if f.status != "false-positive"}
        self.assertEqual({r["id"] for r in filas}, vivos)
        self.assertTrue(filas)
        for r in filas:
            self.assertTrue(r["control_iso"])
            self.assertTrue(r["ley_articulo"])
            self.assertTrue(r["accion"])
            self.assertTrue((self.out / "03_hallazgos" / f"{r['id']}.md").exists())

    def test_vista_por_control_en_informe(self):
        filas = _csv(self.out / "04_informe" / "matriz_controles.csv")
        self.assertTrue(filas)
        self.assertEqual({r["cumplimiento"] for r in filas}, {"no-evaluado"})

    def test_articulo_respaldado_y_validar(self):
        # md5 → CWE-327 → A.8.24 + LEY-21719 → art. 14 quinquies (respaldado por el catálogo)
        cripto = [f for f in self.findings if "CWE-327" in f.cwe]
        self.assertTrue(cripto)
        f = cripto[0]
        arts = [e for e in f.ley_articulo if e["articulo"] != "VALIDAR"]
        self.assertTrue(arts)
        self.assertEqual(arts[0]["articulo"], "14 quinquies")
        self.assertIn("bcn.cl", arts[0]["url"])
        self.assertEqual(arts[0]["aplicabilidad"], "VALIDAR")  # el encargo no la declaró
        ficha = (self.out / "03_hallazgos" / f"{f.id}.md").read_text(encoding="utf-8")
        self.assertIn("14 quinquies", ficha)
        self.assertIn("Deber de adoptar medidas de seguridad", ficha)
        fila = {r["id"]: r for r in _csv(self.out / "03_hallazgos" / "matriz_cumplimiento.csv")}[f.id]
        self.assertIn("14 quinquies", fila["ley_articulo"])

        # Hallazgo sin ley respaldada por el catálogo → VALIDAR, sin artículo inventado.
        sin_ley = [x for x in self.findings if not x.ley_articulo and x.status != "false-positive"]
        self.assertTrue(sin_ley, "el fixture debe producir al menos un hallazgo sin ley")
        g = sin_ley[0]
        ficha = (self.out / "03_hallazgos" / f"{g.id}.md").read_text(encoding="utf-8")
        self.assertIn("**Artículo legal afectado:** VALIDAR", ficha)
        fila = {r["id"]: r for r in _csv(self.out / "03_hallazgos" / "matriz_cumplimiento.csv")}[g.id]
        self.assertTrue(fila["ley_articulo"].startswith("VALIDAR"))
        self.assertNotRegex(fila["ley_articulo"], r"art\. \d")

    def test_ley_sin_correspondencia_queda_validar(self):
        e = correlation.articulos_ley(["A.8.4"], ["LEY-21719"], self.cfg)
        self.assertEqual(len(e), 1)
        self.assertEqual(e[0]["articulo"], "VALIDAR")

    def test_aplicabilidad_declarada_por_el_encargo(self):
        self.cfg.aplicabilidad_legal = {"LEY-21719": "trata datos personales (acta de inicio)"}
        try:
            e = correlation.articulos_ley(["A.8.24"], ["LEY-21719"], self.cfg)
        finally:
            self.cfg.aplicabilidad_legal = {}
        self.assertEqual(e[0]["aplicabilidad"], "trata datos personales (acta de inicio)")

    def test_cvss_conserva_v31_y_agrega_v40(self):
        con = [f for f in self.findings if f.cvss]
        self.assertTrue(con)
        for f in con:
            self.assertEqual(f.cvss["version"], "3.1")
            self.assertTrue(f.cvss["vector"].startswith("CVSS:3.1/"))
            self.assertEqual(f.cvss_v4["version"], "4.0")
            self.assertTrue(f.cvss_v4["vector"].startswith("CVSS:4.0/"))
            self.assertEqual(f.cvss_v4["vector_origen"], f.cvss["vector"])
            self.assertEqual(f.cvss_v4["estado"], "VALIDAR")
        ficha = (self.out / "03_hallazgos" / f"{con[0].id}.md").read_text(encoding="utf-8")
        self.assertIn("## CVSS v4.0 (versión objetivo)", ficha)
        self.assertIn("## CVSS v3.1 (línea base del detector", ficha)

    def test_resumen_sin_incumplimiento_derivado(self):
        txt = (self.out / "04_informe" / "resumen_ejecutivo.md").read_text(encoding="utf-8")
        self.assertNotIn("Controles con incumplimiento", txt)
        self.assertIn("pendiente de validación", txt)
        self.assertIn("Ley 21.719", txt)
        tec = (self.out / "04_informe" / "informe_tecnico.md").read_text(encoding="utf-8")
        self.assertIn("CVSS v4.0", tec)


class TestCvss4SinPaquete(unittest.TestCase):
    def test_no_inventa_puntaje_v4(self):
        td, out, cfg, findings = _correr({"normativas": ["ISO-27001"]}, parche_cvss=False)
        self.addCleanup(td.cleanup)
        con = [f for f in findings if f.cvss]
        self.assertTrue(con)
        for f in con:
            self.assertIsNone(f.cvss_v4["base_score"])
            self.assertEqual(f.cvss_v4["estado"], "VALIDAR")
            self.assertIsNotNone(f.cvss["base_score"])  # v3.1 se mantiene, rotulado
        ficha = (out / "03_hallazgos" / f"{con[0].id}.md").read_text(encoding="utf-8")
        self.assertIn("no calculado", ficha)
        tec = (out / "04_informe" / "informe_tecnico.md").read_text(encoding="utf-8")
        self.assertIn("NO instalado", tec)


class TestPerfilEnMatrices(unittest.TestCase):
    def test_solo_normativas_del_perfil(self):
        td, out, cfg, findings = _correr({"perfil_normativo": "iso-nist"})
        self.addCleanup(td.cleanup)
        self.assertEqual(cfg.normativas, ["ISO-27001", "NIST-CSF"])
        for nombre in ("03_hallazgos/matriz_cumplimiento.csv", "04_informe/matriz_controles.csv",
                       "04_informe/matriz_normativas.md"):
            txt = (out / nombre).read_text(encoding="utf-8")
            self.assertNotIn("21.719", txt, nombre)
            self.assertNotIn("21.663", txt, nombre)
            self.assertNotIn("LEY-", txt, nombre)
        for r in _csv(out / "03_hallazgos" / "matriz_cumplimiento.csv"):
            self.assertTrue(r["ley_articulo"].startswith("n/a"))
        for f in findings:
            self.assertTrue(set(f.norma) <= {"ISO-27001", "NIST-CSF"})

    def test_perfil_sin_iso_vacia_la_matriz_por_control(self):
        td, out, cfg, findings = _correr({"normativas": ["NIST-CSF"]})
        self.addCleanup(td.cleanup)
        self.assertEqual(_csv(out / "04_informe" / "matriz_controles.csv"), [])
        for r in _csv(out / "03_hallazgos" / "matriz_cumplimiento.csv"):
            self.assertIn("fuera del perfil", r["control_iso"])


if __name__ == "__main__":
    unittest.main()
