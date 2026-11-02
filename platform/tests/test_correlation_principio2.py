"""#29 — principio II: la severidad no produce un dictamen de cumplimiento.

`controls_matrix` deja cada control en `no-evaluado` («pendiente de validación»),
cuenta las observaciones técnicas, no cuenta falsos positivos y separa el riesgo
aceptado. La Ley 21.719 se rotula «brecha/preparación» mientras no rija.
"""
import json
import tempfile
import unittest
from pathlib import Path

from c4a import config as config_mod
from c4a import correlation
from c4a.model import Finding


_TDS = []


def tearDownModule():
    for td in _TDS:
        td.cleanup()


def _cfg(extra=None):
    td = tempfile.TemporaryDirectory()
    _TDS.append(td)
    raiz = Path(td.name)
    (raiz / "t").mkdir()
    raw = {"target": str(raiz / "t"), "output_root": str(raiz / "o"),
           "normativas": ["ISO-27001", "LEY-21663", "LEY-21719"],
           "fecha_referencia": "2026-11-02"}
    raw.update(extra or {})
    p = raiz / "audit.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    return config_mod.load(p)


def _f(fid, sev, cwe, status="detected"):
    return Finding(id=fid, title=f"hallazgo {fid}", description="d", component="x",
                   asset="a", scope="s", finding_type="technical", severity=sev,
                   probability="alta", impact="alto", status=status, cwe=[cwe],
                   evidence=[f"E-{fid}"], remediation="corregir")


class TestControlsMatrixSinDictamen(unittest.TestCase):
    def setUp(self):
        self.cfg = _cfg()

    def _matriz(self, findings):
        correlation.correlate(findings, self.cfg)
        return {r["control"]: r for r in correlation.controls_matrix(findings, self.cfg, "T")}

    def test_critico_no_produce_no_cumple(self):
        m = self._matriz([_f("F-1", "CRITICO", "CWE-327"), _f("F-2", "ALTO", "CWE-312")])
        for r in m.values():
            self.assertEqual(r["cumplimiento"], "no-evaluado")
            self.assertEqual(r["dictamen"], correlation.PENDIENTE)
            self.assertEqual(r["aprobacion"], "borrador")
            self.assertNotIn(r["cumplimiento"], ("no-cumple", "parcial", "cumple"))
        self.assertEqual(m["A.8.24"]["observaciones_tecnicas"], 2)
        self.assertIn("observaciones técnicas: 2", m["A.8.24"]["resultado"])
        self.assertEqual(m["A.8.24"]["riesgo"], "CRITICO")  # el riesgo va en su columna

    def test_sin_observaciones_no_implica_cumple(self):
        m = self._matriz([])
        self.assertTrue(m)
        for r in m.values():
            self.assertEqual(r["cumplimiento"], "no-evaluado")
            self.assertIn("no implica", r["resultado"])

    def test_falso_positivo_no_cuenta_y_confirmado_sigue_pendiente(self):
        m = self._matriz([_f("F-1", "CRITICO", "CWE-327", status="false-positive"),
                          _f("F-2", "ALTO", "CWE-327", status="validated"),
                          _f("F-3", "MEDIO", "CWE-327", status="accepted-risk")])
        r = m["A.8.24"]
        self.assertEqual(r["observaciones_tecnicas"], 2)
        self.assertIn("confirmadas por triaje: 1", r["resultado"])
        self.assertIn("riesgo aceptado: 1", r["resultado"])
        self.assertEqual(r["cumplimiento"], "no-evaluado")

    def test_matriz_canonica_tampoco_dictamina(self):
        fs = [_f("F-1", "CRITICO", "CWE-327"), _f("F-2", "BAJO", "CWE-312", status="accepted-risk"),
              _f("F-3", "ALTO", "CWE-798", status="false-positive")]
        correlation.correlate(fs, self.cfg)
        filas = {r["id"]: r for r in correlation.compliance_matrix(fs, self.cfg)}
        self.assertNotIn("F-3", filas)  # el falso positivo no acredita nada
        for r in filas.values():
            self.assertIn("no-evaluado", r["brecha"])
            self.assertNotIn("no-cumple", r["brecha"])
        self.assertIn("riesgo aceptado registrado aparte", filas["F-2"]["brecha"])


class TestLey21719Brecha(unittest.TestCase):
    def test_brecha_antes_de_regir(self):
        cfg = _cfg({"fecha_referencia": "2026-11-02"})
        self.assertTrue(correlation.estado_ley("LEY-21719", cfg).startswith("brecha/preparación"))
        fs = [_f("F-1", "ALTO", "CWE-327")]
        correlation.correlate(fs, cfg)
        fila = correlation.compliance_matrix(fs, cfg)[0]
        self.assertIn("Ley 21.719: brecha/preparación", fila["brecha"])
        self.assertIn("brecha/preparación", fila["ley_articulo"])

    def test_exigible_desde_la_vigencia_pero_con_validar(self):
        cfg = _cfg({"fecha_referencia": "2026-12-15"})
        txt = correlation.estado_ley("LEY-21719", cfg)
        self.assertTrue(txt.startswith("exigible desde 2026-12-01"))
        self.assertIn("VALIDAR", txt)


if __name__ == "__main__":
    unittest.main()
