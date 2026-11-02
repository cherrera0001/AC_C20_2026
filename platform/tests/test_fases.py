"""Issue #21: sin 01_plan/plan.md la Fase 2 no avanza; la excepción del ciclo estático queda registrada.

Datos simulados: objetivo y salida en carpetas temporales.
"""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from c4a import cli, custodia, fases
from c4a.ledger import Ledger


class TestCompuertaDeFases(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        obj = base / "obj"
        obj.mkdir()
        (obj / "app.py").write_text("print('hola')\n", encoding="utf-8")
        self.out = base / "out"
        self.cfg = base / "audit.json"
        self.cfg.write_text(json.dumps({"target": str(obj), "output_root": str(self.out),
                                        "normativas": ["ISO-27001"]}), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def _cli(self, *args):
        so, se = io.StringIO(), io.StringIO()
        with redirect_stdout(so), redirect_stderr(se):
            code = cli.main(list(args))
        return code, so.getvalue(), se.getvalue()

    def test_sin_plan_la_fase_2_no_avanza(self):
        code, _o, err = self._cli("run", "--config", str(self.cfg))
        self.assertEqual(code, fases.FaseBloqueada.codigo)
        self.assertIn("Fase 2 bloqueada", err)
        self.assertIn("01_plan/plan.md", err)
        # nada se escribió: ni ledger ni evidencia
        self.assertFalse((self.out / ".c4a" / "runs.jsonl").exists())
        self.assertFalse((self.out / "evidence").exists())

    def test_plan_vacio_cuenta_como_ausente(self):
        (self.out / "01_plan").mkdir(parents=True)
        (self.out / "01_plan" / "plan.md").write_text("  \n", encoding="utf-8")
        code, _o, _e = self._cli("run", "--config", str(self.cfg))
        self.assertEqual(code, fases.FaseBloqueada.codigo)

    def test_excepcion_del_ciclo_estatico_queda_en_ledger_y_custodia(self):
        code, _o, _e = self._cli("run", "--config", str(self.cfg), "--person", "auditor-sintetico",
                                 "--sin-plan", "demostración sintética del ciclo estático")
        self.assertEqual(code, 0)
        run = Ledger(self.out / ".c4a").last()
        comp = run["params"]["compuerta_plan"]
        self.assertEqual(comp["estado"], fases.ESTADO_EXCEPCION)
        self.assertEqual(comp["motivo"], "demostración sintética del ciclo estático")
        self.assertEqual(comp["quien"], "auditor-sintetico")
        acciones = [e["accion"] for e in custodia.leer(self.out / "evidence")]
        self.assertIn("excepcion", acciones)

    def test_con_plan_avanza_y_registra_su_huella(self):
        (self.out / "01_plan").mkdir(parents=True)
        (self.out / "01_plan" / "plan.md").write_text("# Plan\n## 1. Objetivos\nx\n", encoding="utf-8")
        code, _o, _e = self._cli("run", "--config", str(self.cfg))
        self.assertEqual(code, 0)
        comp = Ledger(self.out / ".c4a").last()["params"]["compuerta_plan"]
        self.assertEqual(comp["estado"], fases.ESTADO_PRESENTE)
        self.assertEqual(len(comp["sha256"]), 64)
        self.assertIn("rango", comp["secciones_faltantes"])

    def test_reproduce_tambien_exige_plan(self):
        self._cli("run", "--config", str(self.cfg), "--sin-plan", "sintético")
        rid = Ledger(self.out / ".c4a").last()["run_id"]
        code, _o, err = self._cli("reproduce", "--config", str(self.cfg), "--run", rid)
        self.assertEqual(code, fases.FaseBloqueada.codigo)
        self.assertIn("Fase 2 bloqueada", err)


if __name__ == "__main__":
    unittest.main()
