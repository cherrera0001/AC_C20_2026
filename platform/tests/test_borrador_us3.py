"""S09 — US3: una sección sin material se conserva con su «no consta» y su motivo.
Insumos: FIXTURE SINTÉTICO — no es el ejercicio (principio III)."""
import re
import tempfile
import unittest
from pathlib import Path

import borrador_fixtures as fx
from c4a import borrador, perfil

ESTADOS = re.compile(r"\b(cumple|parcial|no-cumple|no-evaluado|no-aplica)\b", re.IGNORECASE)
FAVORABLE = re.compile(r"sin hallazgos|cumplimiento total|todo en orden", re.IGNORECASE)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def generados(self):
        return [self.raiz / borrador.ARCHIVO_JSON, self.raiz / borrador.ARCHIVO_MD]


class TestNoConsta(Base):
    def test_esc1_funcion_del_perfil_no_consta_con_motivo(self):
        fx.construir(self.raiz)
        c = borrador.abrir(self.raiz, fecha=fx.FECHA)
        des = next(s for s in c["secciones"] if s["nombre"] == "desarrollo")
        sin_material = [s["funcion"] for s in perfil.entregar(self.raiz)["secciones"]
                        if not s["riesgos"] and not s.get("vacios")]
        self.assertTrue(sin_material)
        for f in sin_material:
            self.assertIn(f"- {f}: «no consta»", des["contenido"])
            parte = next(x for x in des["no_consta"] if x["parte"] == f"perfil · {f}")
            self.assertTrue(parte["motivo"])

    def test_edge_cero_riesgos_desarrollo_no_consta_sin_favorable(self):
        fx.construir_sin_riesgos(self.raiz)
        c = borrador.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(c["conteos"]["riesgos"], 0)
        des = next(s for s in c["secciones"] if s["nombre"] == "desarrollo")
        self.assertIn("«No consta»: la entrega no trae riesgos citados", des["contenido"])
        self.assertIn("riesgos citados", [x["parte"] for x in des["no_consta"]])
        for ruta in self.generados():
            self.assertIsNone(FAVORABLE.search(ruta.read_text(encoding="utf-8")), ruta)

    def test_esc2_vacios_con_su_causa(self):
        fx.construir_sin_riesgos(self.raiz)
        c = borrador.abrir(self.raiz, fecha=fx.FECHA)
        vac = next(s for s in c["secciones"] if s["nombre"] == "vacios")["contenido"]
        self.assertIn(f"Vacíos declarados: {c['conteos']['vacios']}.", vac)
        self.assertIn("Causas:", vac)
        self.assertIn("motivo:", vac)
        self.assertIn("no se presentan como resultado favorable", vac)

    def test_esc3_sc003_busqueda_limpia_en_archivos_generados(self):
        fx.construir(self.raiz)
        borrador.abrir(self.raiz, fecha=fx.FECHA)
        texto = (self.raiz / borrador.ARCHIVO_JSON).read_text(encoding="utf-8")
        resumen = next(s for s in borrador.cargar(self.raiz)["secciones"] if s["nombre"] == "resumen")
        borrador.corregir(self.raiz, "resumen", resumen["contenido"] + " Visto en 198.51.100.7.", "m",
                          "Auditor", fx.FECHA)
        for ruta in self.generados():
            t = ruta.read_text(encoding="utf-8")
            self.assertIsNone(ESTADOS.search(t), ruta)
            self.assertNotRegex(t, r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
            self.assertNotRegex(t, r"(?i)\bpuertos?\s*:?\s*\d{1,5}\b")
            self.assertNotRegex(t, r"(?m)^\s*\$\s|\bsudo\b")
            self.assertNotRegex(t, r"(?i)\b(password|passwd|contraseña|token|secret)\s*[=:]")
        self.assertTrue(texto)

    def test_esc4_sc005_resumen_unico_de_partes_no_consta_con_conteo(self):
        fx.construir_sin_riesgos(self.raiz)
        c = borrador.abrir(self.raiz, fecha=fx.FECHA)
        partes = [x for s in c["secciones"] for x in s["no_consta"]]
        self.assertEqual(c["conteos"]["partes_no_consta"], len(partes))
        self.assertTrue(all(x["motivo"] for x in partes))
        vac = next(s for s in c["secciones"] if s["nombre"] == "vacios")["contenido"]
        self.assertIn(f"Partes «no consta» del borrador ({len(partes)})", vac)
        self.assertIn(f"Secciones con material: {c['conteos']['secciones_con_material']} de "
                      f"{c['conteos']['secciones']}", vac)
        otras = [s for s in c["secciones"] if s["nombre"] != "vacios"]
        self.assertFalse(any("Partes «no consta» del borrador" in s["contenido"] for s in otras))


if __name__ == "__main__":
    unittest.main()
