"""Pruebas de M2: línea base, diff entre corridas y tendencia (issues #5, #6, #7).

Corridas sintéticas escritas directamente en `.c4a/` (ledger + hallazgos) y un
escenario de punta a punta con `run_audit` para el Gherkin de #5.
"""
import io
import json
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from c4a import baseline, cli, orchestrator, triage
from c4a import config as config_mod
from c4a.ledger import Ledger
from c4a.model import Run


def _cfg(td: Path):
    target = td / "target"
    out = td / "out"
    target.mkdir()
    out.mkdir()
    cfgp = td / "a.json"
    cfgp.write_text(json.dumps({
        "audit_name": "baseline-test", "auditor": "t",
        "target": str(target), "output_root": str(out),
        "normativas": ["ISO-27001"], "detectors": ["all"],
        "scope": {"read_only": True},
    }), encoding="utf-8")
    return cfgp, config_mod.load(cfgp)


def _f(fid, sev="MEDIO", status="detected", control=("A.8.9",)):
    return {"id": fid, "title": f"t-{fid}", "component": f"c/{fid}", "source": "det",
            "severity": sev, "status": status, "control": list(control)}


def _register(cfg, run_id, findings, controls_evaluated=10, save_findings=True):
    """Registra una corrida sintética: entrada del ledger + hallazgos guardados."""
    Ledger(cfg.phase["state"]).append(Run(
        run_id=run_id, started_at=f"2026-01-0{run_id[-1]}T00:00:00Z",
        finished_at="", person="t", target=str(cfg.target), command="run", params={},
        result_summary={"findings": len(findings), "controls_evaluated": controls_evaluated},
        errors=[], duration_s=0.0, hash=f"h-{run_id}", status="completed",
        tool_versions={}, environment={}))
    if save_findings:
        d = cfg.phase["state"] / "findings"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{run_id}.json").write_text(json.dumps({"run_id": run_id, "findings": findings}),
                                          encoding="utf-8")


def _ids(rows):
    return {r["id"] for r in rows}


class TestClassify(unittest.TestCase):
    def test_nuevo_conocido_resuelto(self):
        base = [_f("A"), _f("B"), _f("C")]
        run = [_f("B"), _f("C"), _f("D", "ALTO")]
        g = baseline.classify(base, run)
        self.assertEqual(_ids(g["nuevos"]), {"D"})
        self.assertEqual(_ids(g["conocidos"]), {"B", "C"})
        self.assertEqual(_ids(g["resueltos"]), {"A"})

    def test_orden_por_severidad(self):
        g = baseline.classify([], [_f("z", "BAJO"), _f("a", "CRITICO"), _f("m", "ALTO")])
        self.assertEqual([r["id"] for r in g["nuevos"]], ["a", "m", "z"])


class TestDiffRegistrado(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.td = Path(self._td.name)
        self.cfgp, self.cfg = _cfg(self.td)

    def tearDown(self):
        self._td.cleanup()

    def test_diff_dos_corridas_del_ledger(self):
        _register(self.cfg, "RUN-1", [_f("A"), _f("B")])
        _register(self.cfg, "RUN-2", [_f("B"), _f("C")])
        d = baseline.diff_runs(self.cfg, "RUN-1", "RUN-2")
        self.assertEqual(d["counts"], {"nuevos": 1, "conocidos": 1, "resueltos": 1})
        self.assertEqual(_ids(d["nuevos"]), {"C"})
        self.assertEqual(_ids(d["resueltos"]), {"A"})
        md = (self.cfg.phase["informe"] / "diff_corridas.md").read_text(encoding="utf-8")
        self.assertIn("## Nuevos (1)", md)
        self.assertIn("`C`", md)
        self.assertTrue((self.cfg.phase["state"] / "diff" / "RUN-1_vs_RUN-2.json").exists())

    def test_triaje_se_conserva(self):
        _register(self.cfg, "RUN-1", [_f("A"), _f("B", status="false-positive")])
        _register(self.cfg, "RUN-2", [_f("A", status="accepted-risk"), _f("B", status="false-positive"), _f("N")])
        triage.append_decision(self.cfg, "A", "accepted-risk", "aceptado por dueño", "auditor")
        triage.append_decision(self.cfg, "B", "false-positive", "fixture", "auditor")
        tri_before = (self.cfg.output_root / "triage" / "triage.json").read_bytes()
        d = baseline.diff_runs(self.cfg, "RUN-1", "RUN-2")
        by_id = {r["id"]: r for r in d["conocidos"]}
        self.assertEqual(by_id["A"]["triage"], "accepted-risk")
        self.assertEqual(by_id["B"]["triage"], "false-positive")
        self.assertEqual(d["nuevos"][0]["triage"], baseline.SIN_TRIAR)
        # el diff no escribe en triage.json
        self.assertEqual((self.cfg.output_root / "triage" / "triage.json").read_bytes(), tri_before)

    def test_triaje_desde_estado_guardado_sin_triage_json(self):
        _register(self.cfg, "RUN-1", [_f("A", status="validated")])
        _register(self.cfg, "RUN-2", [_f("A", status="validated")])
        d = baseline.diff_runs(self.cfg, "RUN-1", "RUN-2")
        self.assertEqual(d["conocidos"][0]["triage"], "confirmed")

    def test_no_cambia_ledger_ni_hash(self):
        _register(self.cfg, "RUN-1", [_f("A")])
        _register(self.cfg, "RUN-2", [_f("A"), _f("B")])
        ledger_path = self.cfg.phase["state"] / "runs.jsonl"
        before = ledger_path.read_bytes()
        baseline.diff_runs(self.cfg, "RUN-1", "RUN-2")
        baseline.trend(self.cfg)
        baseline.set_baseline(self.cfg, "RUN-1", "auditor", "primera")
        self.assertEqual(ledger_path.read_bytes(), before)
        self.assertEqual(Ledger(self.cfg.phase["state"]).get("RUN-2")["hash"], "h-RUN-2")

    def test_corrida_no_registrada_se_rechaza(self):
        _register(self.cfg, "RUN-1", [_f("A")])
        with self.assertRaises(baseline.BaselineError):
            baseline.diff_runs(self.cfg, "RUN-1", "RUN-X")
        _register(self.cfg, "RUN-2", [_f("A")], save_findings=False)
        with self.assertRaises(baseline.BaselineError):
            baseline.diff_runs(self.cfg, "RUN-1", "RUN-2")

    def test_linea_base_fijada_y_seleccionable(self):
        _register(self.cfg, "RUN-1", [_f("A")])
        _register(self.cfg, "RUN-2", [_f("A"), _f("B")])
        _register(self.cfg, "RUN-3", [_f("B"), _f("C")])
        with self.assertRaises(baseline.BaselineError):
            baseline.diff_runs(self.cfg)  # sin base fijada ni --base
        with self.assertRaises(baseline.BaselineError):
            baseline.set_baseline(self.cfg, "RUN-NO")
        baseline.set_baseline(self.cfg, "RUN-1", "auditor", "inicio")
        d = baseline.diff_runs(self.cfg)  # base fijada vs última corrida
        self.assertEqual(d["base"]["run_id"], "RUN-1")
        self.assertTrue(d["base"]["fijada"])
        self.assertEqual(d["run"]["run_id"], "RUN-3")
        self.assertEqual(_ids(d["nuevos"]), {"B", "C"})
        # otra base elegida explícitamente prevalece sobre la fijada
        d2 = baseline.diff_runs(self.cfg, "RUN-2", "RUN-3")
        self.assertFalse(d2["base"]["fijada"])
        self.assertEqual(_ids(d2["resueltos"]), {"A"})
        # el historial no se borra
        baseline.set_baseline(self.cfg, "RUN-2", "auditor", "rebase")
        data = json.loads((self.cfg.phase["state"] / "baseline.json").read_text(encoding="utf-8"))
        self.assertEqual([e["run_id"] for e in data["historial"]], ["RUN-1", "RUN-2"])
        self.assertEqual(data["actual"]["run_id"], "RUN-2")

    def test_cli_diff_y_tendencia(self):
        _register(self.cfg, "RUN-1", [_f("A")])
        _register(self.cfg, "RUN-2", [_f("A"), _f("B")])
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["diff", "--config", str(self.cfgp), "--base", "RUN-1", "--run", "RUN-2"])
        self.assertEqual(rc, 0)
        self.assertIn("nuevos: 1 · conocidos: 1 · resueltos (ya no observados): 0", buf.getvalue())
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["tendencia", "--config", str(self.cfgp)])
        self.assertEqual(rc, 0)
        self.assertIn("2 corrida(s) registradas", buf.getvalue())
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            self.assertEqual(cli.main(["diff", "--config", str(self.cfgp), "--base", "NO", "--run", "RUN-2"]), 2)
        self.assertIn("no está registrada en el ledger", err.getvalue())
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["baseline", "--config", str(self.cfgp), "--fijar", "RUN-1"]), 0)
        self.assertEqual(baseline.get_baseline(self.cfg)["run_id"], "RUN-1")


class TestTendencia(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.cfgp, self.cfg = _cfg(Path(self._td.name))

    def tearDown(self):
        self._td.cleanup()

    def test_sin_corridas(self):
        t = baseline.trend(self.cfg)
        self.assertEqual(t["corridas"], 0)
        self.assertEqual(t["serie"], [])

    def test_conteos_observables_y_variacion(self):
        _register(self.cfg, "RUN-1", [_f("A", "ALTO"), _f("B", "MEDIO", control=("A.8.9", "A.8.28")),
                                      _f("C", "BAJO", status="false-positive")], controls_evaluated=10)
        _register(self.cfg, "RUN-2", [_f("B", "MEDIO"), _f("C", "BAJO", status="false-positive"),
                                      _f("D", "CRITICO", status="accepted-risk"),
                                      _f("E", "ALTO", status="validated")], controls_evaluated=10)
        t = baseline.trend(self.cfg)
        r1, r2 = t["serie"]
        self.assertEqual(r1["abiertos"], {"ALTO": 1, "MEDIO": 1})
        self.assertEqual(r1["abiertos_total"], 2)
        self.assertEqual(r1["triados"], {"false-positive": 1, "accepted-risk": 0, "confirmed": 0})
        self.assertEqual(r1["controles_con_observaciones"], 2)
        self.assertEqual(r1["controles_no_evaluados"], 8)
        self.assertIsNone(r1["nuevos"])           # la primera no tiene contra qué compararse
        self.assertIsNone(r1["delta_abiertos"])
        # confirmados siguen abiertos (pendientes de remediar); RA y FP no
        self.assertEqual(r2["abiertos"], {"ALTO": 1, "MEDIO": 1})
        self.assertEqual(r2["triados"], {"false-positive": 1, "accepted-risk": 1, "confirmed": 1})
        self.assertEqual(r2["nuevos"], 2)         # D, E
        self.assertEqual(r2["resueltos"], 1)      # A
        self.assertEqual(r2["delta_abiertos"], 0)
        # nunca dictamina cumplimiento
        md = (self.cfg.phase["informe"] / "tendencia_corridas.md").read_text(encoding="utf-8")
        blob = json.dumps(t, ensure_ascii=False) + md
        self.assertNotIn("cumple:", blob)
        self.assertNotIn("%", blob)
        self.assertNotIn("cumple", json.dumps(t["serie"], ensure_ascii=False))

    def test_sin_extrapolar_corrida_sin_datos(self):
        _register(self.cfg, "RUN-1", [_f("A"), _f("B")])
        _register(self.cfg, "RUN-2", [], save_findings=False)   # en el ledger, sin hallazgos guardados
        _register(self.cfg, "RUN-3", [_f("B")])
        t = baseline.trend(self.cfg)
        self.assertEqual(t["corridas"], 3)
        self.assertEqual(t["con_datos"], 2)
        r2 = t["serie"][1]
        self.assertFalse(r2["datos"])
        # sin valores inventados para la corrida sin datos
        self.assertEqual(set(r2), {"run_id", "started_at", "hash", "datos"})
        # la variación de RUN-3 es contra RUN-1 (la anterior con datos), no contra un relleno
        r3 = t["serie"][2]
        self.assertEqual(r3["resueltos"], 1)
        self.assertEqual(r3["delta_abiertos"], -1)
        # solo corridas registradas: no hay filas posteriores a la última
        self.assertEqual(t["serie"][-1]["run_id"], "RUN-3")
        md = (self.cfg.phase["informe"] / "tendencia_corridas.md").read_text(encoding="utf-8")
        self.assertIn("`RUN-2` | 2026-01-02T00:00:00Z | sin datos", md)

    def test_filas_matriz_inconsistentes_no_se_inventan(self):
        _register(self.cfg, "RUN-1", [_f("A", control=("X", "Y", "Z"))], controls_evaluated=1)
        r = baseline.trend(self.cfg)["serie"][0]
        self.assertIsNone(r["controles_no_evaluados"])


class TestGherkinPuntaAPunta(unittest.TestCase):
    """#5: Dada una línea base y una corrida posterior con un hallazgo adicional,
    cuando se comparan, entonces el hallazgo aparece como nuevo y los demás como conocidos."""

    def test_hallazgo_adicional_es_nuevo(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            cfgp, cfg = _cfg(td)
            (cfg.target / "Dockerfile").write_text("FROM ubuntu:latest\nCMD [\"/app\"]\n", encoding="utf-8")
            run1, f1, _ = orchestrator.run_audit(cfg)
            self.assertGreater(len(f1), 0)
            triage.append_decision(cfg, f1[0].id, "false-positive", "prueba", "auditor")
            baseline.set_baseline(cfg, run1.run_id, "auditor", "línea base")

            time.sleep(1.1)  # run_id con resolución de segundos
            (cfg.target / "app.py").write_text("url = 'http://api.example.com/v1'\n", encoding="utf-8")
            cfg2 = config_mod.load(cfgp)
            run2, f2, _ = orchestrator.run_audit(cfg2)
            self.assertNotEqual(run1.run_id, run2.run_id)
            hash2 = run2.hash

            d = baseline.diff_runs(cfg2)  # base fijada vs última
            ids1, ids2 = {f.id for f in f1}, {f.id for f in f2}
            self.assertTrue(ids2 - ids1, "el fixture debe producir al menos un hallazgo adicional")
            self.assertEqual(_ids(d["nuevos"]), ids2 - ids1)
            self.assertEqual(_ids(d["conocidos"]), ids1)
            self.assertEqual(d["resueltos"], [])
            # el triaje del conocido se conserva
            self.assertEqual({r["id"]: r["triage"] for r in d["conocidos"]}[f1[0].id], "false-positive")
            # el diff no altera el result_hash registrado
            self.assertEqual(Ledger(cfg2.phase["state"]).get(run2.run_id)["hash"], hash2)


if __name__ == "__main__":
    unittest.main()
