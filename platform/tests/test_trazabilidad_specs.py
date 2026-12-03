"""S12 — guardia de trazabilidad de S01–S10: la cobertura medida el 2026-12-03 no puede empeorar.

Línea base (docs/SSLAB_INTEGRACION.md): 0 sin cobertura, 0 discrepancias, 9 criterios de
revisión humana sin prueba nombrada. Si se mejora, baje el tope; si empeora, la prueba falla.
"""
import unittest
from pathlib import Path

from c4a import verifspec as vs

RAIZ = Path(__file__).resolve().parent.parent.parent
TOPE_SIN_PRUEBA = 9


class TestTrazabilidadSpecs(unittest.TestCase):
    def test_s01_a_s10_no_empeoran(self):
        sin_prueba = 0
        for n in range(1, 11):
            r = vs.verificar(RAIZ, f"{n:03d}")
            self.assertEqual(r["conteo"]["sin-cobertura"], 0, r["spec"])
            self.assertEqual(r["discrepancias"], [], r["spec"])
            sin_prueba += r["conteo"]["declarado-sin-prueba"]
        self.assertLessEqual(sin_prueba, TOPE_SIN_PRUEBA)


if __name__ == "__main__":
    unittest.main()
