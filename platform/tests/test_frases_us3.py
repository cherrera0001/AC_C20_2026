"""S08 — US3: un dato no consta y ambas frases lo dicen igual. FIXTURE SINTÉTICO — no es el
ejercicio (principio III)."""
import re
import tempfile
import unittest
from pathlib import Path

import encargo_fixtures as efx
import frases_fixtures as fx
from c4a import frases

ESTADOS = re.compile(r"\b(cumple|parcial|no-cumple|no-evaluado|no-aplica)\b", re.IGNORECASE)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz, compuerta=True)
        self.c = frases.abrir(self.raiz, fecha=fx.FECHA)
        self.g = self.c["frases"]["gerencia"]["texto"]
        self.t = self.c["frases"]["tecnica"]["texto"]

    def tearDown(self):
        self._tmp.cleanup()


class TestVacios(Base):
    def test_esc1_compuerta_cerrada_en_ambos_registros(self):
        self.assertIn("1 pendiente de autorización", self.g)
        self.assertIn("1 por compuerta cerrada", self.t)
        self.assertIn(efx.VACIO_COMPUERTA["dominio"]["valor"], self.t)  # quien corrige nombra el dominio
        self.assertIn("autorización esté firmada y vigente", self.t)    # y la condición
        self.assertNotIn(efx.VACIO_COMPUERTA["dominio"]["valor"], self.g)

    def test_esc2_solicitud_documental_en_ambos_registros(self):
        self.assertIn("1 pendiente de documentación", self.g)
        self.assertIn("1 por requiere solicitud documental", self.t)

    def test_esc3_sin_estados_ni_vacio_favorable(self):
        inf = self.raiz / "04_informe"
        for ruta in list(inf.glob("frases_s08*")) + list(inf.glob("frase-*.md")):
            texto = ruta.read_text(encoding="utf-8")
            self.assertIsNone(ESTADOS.search(texto), ruta.name)
            self.assertIsNone(frases._RE_FAVORABLE.search(texto), ruta.name)
        self.assertIn("no un resultado favorable", self.g)

    def test_esc4_sc008_resumen_de_vacios_por_frase(self):
        c = self.c["conteos"]
        self.assertEqual(c["vacios"], fx.N_VACIOS + 1)
        self.assertEqual(c["dominios"], fx.N_VACIOS + 1)
        for nombre in frases.FRASES:
            leidos = frases.contar(self.c["frases"][nombre]["texto"], nombre)
            self.assertEqual(leidos["vacios"], [c["vacios"]], nombre)
            self.assertEqual({m: n[0] for m, n in leidos["causas"].items()}, c["causas"], nombre)
        md = (self.raiz / frases.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"^## Vacíos declarados por frase$", md, re.MULTILINE)), 1)
        self.assertIn(f"| gerencia | {c['vacios']} |", md)
        self.assertIn(f"| tecnica | {c['vacios']} |", md)
        self.assertIn(f"| registrado en el encargo | {c['vacios']} |", md)

    def test_omitir_una_causa_en_gerencia_se_rechaza(self):
        mala = self.g.replace(", 1 pendiente de autorización", "").replace("1 pendiente de autorización, ", "")
        self.assertNotEqual(mala, self.g)
        with self.assertRaises(frases.FrasesError) as cm:
            frases.corregir(self.raiz, "gerencia", mala, "simplificar", "Auditor", fx.FECHA)
        self.assertIn("compuerta cerrada", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
