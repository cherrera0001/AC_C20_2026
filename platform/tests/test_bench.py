"""S11 — pruebas del arnés de evaluación (casos SINTÉTICOS rotulados)."""
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from c4a import bench
from c4a.cli import main

CASOS = Path(__file__).resolve().parent.parent / "benchmarks" / "sinteticos"


class TestBench(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = bench.ejecutar(CASOS)

    def test_metricas_coherentes_con_la_verdad_conocida(self):
        g = self.res["global"]
        self.assertEqual(g["tp"], 12)
        self.assertEqual((g["fp"], g["fn"]), (0, 0))
        self.assertAlmostEqual(g["recall"], 1.0, places=4)
        self.assertEqual(g["precision"], 1.0)
        self.assertEqual(self.res["aprobacion"], "borrador")
        self.assertEqual(self.res["rotulo"], bench.ROTULO)

    def test_flujo_de_variable_en_php_shell_sin_falsos_positivos(self):
        c = next(c for c in self.res["casos"] if c["caso"] == "flujo-variable")
        self.assertEqual((c["tp"], c["fp"], c["fn"]), (1, 0, 0))
        inj = next(c for c in self.res["casos"] if c["caso"] == "inyeccion-php-py")
        self.assertEqual(inj["falsos_negativos"], [])  # cmd.php: antes FN (línea base de S11)

    def test_reproducible(self):
        self.assertEqual(bench.ejecutar(CASOS)["huella_resultado"], self.res["huella_resultado"])

    def test_integridad_detecta_alteracion(self):
        with tempfile.TemporaryDirectory() as td:
            ruta = bench.guardar(self.res, Path(td))
            self.assertTrue(bench.verificar(ruta))
            ruta.write_text(ruta.read_text(encoding="utf-8").replace('"fp": 0', '"fp": 9', 1), encoding="utf-8")
            self.assertFalse(bench.verificar(ruta))
            with self.assertRaises(bench.BenchError):
                bench.cargar(ruta)

    def test_comparar_detecta_regresion_y_mejora(self):
        peor = json.loads(json.dumps(self.res))
        peor["casos"][0]["fp"] = 1
        peor["casos"][0]["falsos_positivos"] = [["secrets-files", "x.py"]]
        peor["global"] = bench._metricas(peor["casos"])
        d = bench.comparar(self.res, peor)
        self.assertEqual(d["fp_nuevos"][0][1:], ("secrets-files", "x.py"))
        self.assertLess(d["delta"]["precision"], 0)
        self.assertEqual(bench.comparar(peor, self.res)["fp_resueltos"], d["fp_nuevos"])

    def test_caso_sin_rotulo_se_rechaza(self):
        with tempfile.TemporaryDirectory() as td:
            dst = Path(td) / "c"
            shutil.copytree(CASOS / "secretos", dst)
            caso = json.loads((dst / "caso.json").read_text(encoding="utf-8"))
            caso["rotulo"] = "real"
            (dst / "caso.json").write_text(json.dumps(caso), encoding="utf-8")
            with self.assertRaises(bench.BenchError):
                bench.cargar_caso(dst)

    def test_no_escribe_en_los_casos(self):
        antes = sorted(p.relative_to(CASOS).as_posix() for p in CASOS.rglob("*"))
        bench.evaluar_caso(bench.cargar_caso(CASOS / "secretos"))
        self.assertEqual(antes, sorted(p.relative_to(CASOS).as_posix() for p in CASOS.rglob("*")))

    def test_cli_ejecutar_comparar_verificar(self):
        with tempfile.TemporaryDirectory() as td:
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(main(["bench", "ejecutar", "--salida", td]), 0)
                ruta = next(Path(td).glob("BENCH-*.json"))
                self.assertEqual(main(["bench", "verificar", str(ruta)]), 0)
                self.assertEqual(main(["bench", "comparar", str(ruta), str(ruta)]), 0)
            self.assertIn("no es un dictamen", buf.getvalue())
            self.assertIn('"reproducible": true', buf.getvalue())


if __name__ == "__main__":
    unittest.main()
