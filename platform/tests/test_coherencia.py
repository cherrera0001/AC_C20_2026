"""Pruebas de la coherencia entre entregables y la revisión por un segundo par (#33).

FIXTURE SINTÉTICO — no es el ejercicio: los entregables se escriben a mano en una
carpeta temporal con la forma que produce `report.py`.
"""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from c4a import cli, coherencia

F1, F2 = "F-aaaaaaaaaa", "F-bbbbbbbbbb"
E1, E2 = "E-1111111111", "E-2222222222"
H1, H2 = "ab12cd34ef56ab78", "0011223344556677"


def _escribir(raiz: Path, *, sev_resumen=("ALTO", 1, "BAJO", 1), abiertos=2,
              plan_ids=(F1, F2), total_ev=2, hash_ficha_f2=H2) -> None:
    h, i = raiz / "03_hallazgos", raiz / "04_informe"
    h.mkdir(parents=True, exist_ok=True)
    i.mkdir(parents=True, exist_ok=True)
    (h / "matriz_cumplimiento.csv").write_text(
        "id,hallazgo,control_iso,ley_articulo,brecha,severidad,prioridad,accion\n"
        f"{F1},uno,A.8.24,VALIDAR,no-evaluado,ALTO,8.0,a\n"
        f"{F2},dos,A.8.9,VALIDAR,no-evaluado,BAJO,3.0,b\n", encoding="utf-8")
    (h / f"{F1}.md").write_text(f"# {F1}\n\n## Evidencia\n- `{E1}` — x · sha256 `{H1}…` · d\n\n## Reproducción\n", encoding="utf-8")
    (h / f"{F2}.md").write_text(f"# {F2}\n\n## Evidencia\n- `{E2}` — y · sha256 `{hash_ficha_f2}…` · d\n", encoding="utf-8")
    (i / "informe_tecnico.md").write_text(f"# Informe\n\n### {F1} — uno\n\n### {F2} — dos\n", encoding="utf-8")
    filas = "".join(f"| 5.0 | {x} | h | c | a | r | p |\n" for x in plan_ids)
    (i / "plan_remediacion.md").write_text("# Plan\n\n| Prioridad | ID | H | C | A | R | P |\n|---|---|---|---|---|---|---|\n" + filas, encoding="utf-8")
    tabla = "".join(f"| {sev_resumen[k]} | {sev_resumen[k + 1]} |\n" for k in range(0, len(sev_resumen), 2))
    (i / "resumen_ejecutivo.md").write_text(
        f"# Resumen\n\nSe analizaron 9 archivos y hay {abiertos}\nhallazgos ABIERTOS.\n\n"
        f"| Severidad | N.º |\n|---|---|\n{tabla}", encoding="utf-8")
    (i / "registro_evidencia.md").write_text(
        f"# Registro de evidencia\n\nTotal: {total_ev} pieza(s).\n\n| ID | Tipo | Ubicación | sha256 | Confianza | Estado |\n|---|---|---|---|---|---|\n"
        f"| {E1} | code | a | `{H1}…` | direct | collected |\n| {E2} | code | b | `{H2}…` | direct | collected |\n",
        encoding="utf-8")


def _res(raiz):
    return {c["id"]: c["resultado"] for c in coherencia.comprobar(raiz)["comprobaciones"]}


class TestComprobar(unittest.TestCase):
    def test_entregables_coherentes(self):
        with tempfile.TemporaryDirectory() as td:
            _escribir(Path(td))
            r = coherencia.comprobar(Path(td))
            self.assertTrue(r["coherente"], r)
            self.assertEqual(r["resumen"]["coincide"], 7)

    def test_id_ausente_del_plan_discrepa(self):
        with tempfile.TemporaryDirectory() as td:
            _escribir(Path(td), plan_ids=(F1,))
            self.assertEqual(_res(Path(td))["C3"], "discrepa")

    def test_totales_por_severidad_discrepan(self):
        with tempfile.TemporaryDirectory() as td:
            _escribir(Path(td), sev_resumen=("ALTO", 2), abiertos=2)
            r = _res(Path(td))
            self.assertEqual(r["C4"], "coincide")
            self.assertEqual(r["C5"], "discrepa")

    def test_total_declarado_y_suma_discrepan(self):
        with tempfile.TemporaryDirectory() as td:
            _escribir(Path(td), abiertos=3)
            self.assertEqual(_res(Path(td))["C4"], "discrepa")

    def test_registro_evidencia_y_huella_de_ficha(self):
        with tempfile.TemporaryDirectory() as td:
            _escribir(Path(td), total_ev=5, hash_ficha_f2="ffffffffffffffff")
            r = _res(Path(td))
            self.assertEqual(r["C6"], "discrepa")
            self.assertEqual(r["C7"], "discrepa")

    def test_ficha_huerfana_de_otra_corrida(self):
        with tempfile.TemporaryDirectory() as td:
            _escribir(Path(td))
            (Path(td) / "03_hallazgos" / "F-cccccccccc.md").write_text("# vieja\n", encoding="utf-8")
            self.assertEqual(_res(Path(td))["C1"], "discrepa")

    def test_archivo_faltante_no_consta_no_se_rellena(self):
        with tempfile.TemporaryDirectory() as td:
            _escribir(Path(td))
            (Path(td) / "04_informe" / "plan_remediacion.md").unlink()
            r = coherencia.comprobar(Path(td))
            self.assertEqual({c["id"]: c["resultado"] for c in r["comprobaciones"]}["C3"], "no consta")
            self.assertFalse(r["coherente"])

    def test_no_escribe_y_vista_sin_dictamen(self):
        with tempfile.TemporaryDirectory() as td:
            _escribir(Path(td))
            antes = sorted(p.name for p in Path(td).rglob("*"))
            coherencia.comprobar(Path(td))
            self.assertEqual(antes, sorted(p.name for p in Path(td).rglob("*")))
            texto = coherencia.escribir_vista(Path(td)).read_text(encoding="utf-8")
            for prohibido in ("cumple", "no-cumple", "parcial"):
                self.assertNotIn(prohibido, texto)


class TestRevisionPar(unittest.TestCase):
    def test_revisor_igual_al_autor_se_rechaza(self):
        with tempfile.TemporaryDirectory() as td:
            _escribir(Path(td))
            with self.assertRaises(coherencia.CoherenciaError):
                coherencia.revisar(Path(td), " Ana  Pérez", "ana pérez", "aprobado", "ok")
            self.assertFalse((Path(td) / coherencia.ARCHIVO_REVISION).exists())

    def test_campos_obligatorios_y_resultado(self):
        with tempfile.TemporaryDirectory() as td:
            _escribir(Path(td))
            for args in (("", "B", "aprobado", "m"), ("A", "B", "aprobado", " "), ("A", "B", "cumple", "m")):
                with self.assertRaises(coherencia.CoherenciaError):
                    coherencia.revisar(Path(td), *args)

    def test_revision_vigente_y_luego_vencida(self):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            _escribir(raiz)
            self.assertEqual(coherencia.estado(raiz)["vigencia"], "sin revisión")
            e = coherencia.revisar(raiz, "Revisora", "Autor", "con-observaciones", "totales revisados",
                                   fecha="2026-11-02T00:00:00Z")
            self.assertEqual(e["coherencia"]["coincide"], 7)
            self.assertEqual(coherencia.estado(raiz)["vigencia"], "vigente")
            (raiz / "04_informe" / "informe_tecnico.md").write_text("# cambiado\n", encoding="utf-8")
            st = coherencia.estado(raiz)
            self.assertEqual(st["vigencia"], "vencida")
            self.assertEqual(st["cambiados"], ["04_informe/informe_tecnico.md"])

    def test_registro_append_only(self):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            _escribir(raiz)
            coherencia.revisar(raiz, "R1", "A", "rechazado", "falta x", fecha="2026-11-01T00:00:00Z")
            coherencia.revisar(raiz, "R2", "A", "aprobado", "corregido", fecha="2026-11-02T00:00:00Z")
            datos = json.loads((raiz / coherencia.ARCHIVO_REVISION).read_text(encoding="utf-8"))
            self.assertEqual([r["revisor"] for r in datos["revisiones"]], ["R1", "R2"])


class TestCli(unittest.TestCase):
    def _main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(list(argv))
        return code, out.getvalue() + err.getvalue()

    def test_codigos_de_salida(self):
        with tempfile.TemporaryDirectory() as td:
            _escribir(Path(td))
            self.assertEqual(self._main("coherencia", "comprobar", "--raiz", td)[0], 0)
            self.assertEqual(self._main("coherencia", "estado", "--raiz", td)[0], 3)
            self.assertEqual(self._main("coherencia", "revisar", "--raiz", td, "--revisor", "X",
                                        "--autor", "X", "--resultado", "aprobado", "--motivo", "m")[0], 1)
            self.assertEqual(self._main("coherencia", "revisar", "--raiz", td, "--revisor", "Y",
                                        "--autor", "X", "--resultado", "aprobado", "--motivo", "m")[0], 0)
            self.assertEqual(self._main("coherencia", "estado", "--raiz", td)[0], 0)
            _escribir(Path(td), plan_ids=(F1,))
            self.assertEqual(self._main("coherencia", "comprobar", "--raiz", td)[0], 3)


if __name__ == "__main__":
    unittest.main()
