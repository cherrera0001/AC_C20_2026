"""S05 — US3: una función sin material no es un cumplimiento. Insumos SINTÉTICOS (principio III):
FIXTURE SINTÉTICO — no es el ejercicio. Cubre FR-006, SC-003, SC-008 (parte automática), SC-011."""
import json
import re
import tempfile
import unittest
from pathlib import Path

import perfil_fixtures as fx
from c4a import cita
from c4a import perfil
from c4a import registro

ESTADOS = re.compile(r"\b(cumple|parcial|no-cumple|no-evaluado|no-aplica)\b", re.IGNORECASE)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def archivos(self, c):
        return [perfil.ARCHIVO_JSON, perfil.ARCHIVO_MD] + [perfil.ruta_ficha(s["funcion"]) for s in c["secciones"]]


class TestNoConsta(Base):
    def test_esc1_compuerta_cerrada_heredada(self):
        fx.construir(self.raiz, compuerta_cerrada=True)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        proteger = next(s for s in c["secciones"] if s["funcion"] == "Proteger")
        self.assertEqual(proteger["riesgos"], [])
        self.assertIn(registro.MOTIVO_COMPUERTA, proteger["no_consta"])
        self.assertIn(registro.MOTIVO_COMPUERTA, [v["motivo"] for v in proteger["vacios"]])
        self.assertTrue(any(f.startswith("no consta:") for f in proteger["falta"]))

    def test_esc2_funcion_documental_lleva_la_nota(self):
        fx.construir(self.raiz)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        gobernar = next(s for s in c["secciones"] if s["funcion"] == "Gobernar")
        self.assertIn(registro.MOTIVO_DOCUMENTAL, gobernar["no_consta"])
        for s in c["secciones"]:
            if s["no_consta"] and s["funcion"] in perfil.FUNCIONES_DOCUMENTALES:
                self.assertIn(perfil.NOTA_DOCUMENTAL, s["no_consta"])

    def test_sc011_toda_funcion_sin_material_lleva_no_consta(self):
        fx.construir(self.raiz, compuerta_cerrada=True)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        for s in c["secciones"]:
            if s["riesgos"]:
                self.assertIsNone(s["no_consta"])
            else:
                self.assertTrue(s["no_consta"], s["funcion"])

    def test_esc3_sin_estados_ni_sin_hallazgos(self):
        fx.construir(self.raiz, compuerta_cerrada=True)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        for nombre in self.archivos(c):
            t = (self.raiz / nombre).read_text(encoding="utf-8")
            self.assertIsNone(ESTADOS.search(t), nombre)
            self.assertNotIn("sin hallazgos", t.lower(), nombre)

    def test_esc4_sc008_resumen_en_una_sola_seccion_con_conteo(self):
        fx.construir(self.raiz, compuerta_cerrada=True)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        n = sum(1 for s in c["secciones"] if s["no_consta"])
        vista = (self.raiz / perfil.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertEqual(vista.count("## Funciones «no consta»"), 1)
        self.assertIn(f"## Funciones «no consta» ({n})", vista)
        self.assertIn(f"{6 - n} con material · {n} «no consta»", vista)
        bloque = vista.split("## Funciones «no consta»")[1].split("\n## ")[0]
        self.assertEqual(sum(1 for linea in bloque.splitlines() if linea.startswith("| ") and "Función" not in linea
                             and "---" not in linea), n)

    def test_borde_cero_citas_seis_no_consta(self):
        fx.construir(self.raiz)
        for x in cita.entregar(self.raiz)["citas"]:
            cita.descartar(self.raiz, x["id"], "descarte sintético", fx.A, fx.FECHA)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        self.assertTrue(all(s["no_consta"] for s in c["secciones"]))
        self.assertEqual(len(c["citas_excluidas"]), fx.N_RIESGOS)
        vista = (self.raiz / perfil.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertIn("## Funciones «no consta» (6)", vista)
        self.assertNotIn("sin hallazgos", vista.lower())

    def test_falta_referencia_sin_copia(self):
        ev = {"id": "E-0000000000", "tipo": "documental", "ubicacion_original": "aportes/x.txt", "copia": None,
              "sha256_original": "0" * 64, "sha256_guardado": None}
        falta = perfil._falta("Proteger", perfil.POR_AUDITOR, [], [], [ev], None)
        self.assertIn("verificar el original de la evidencia E-0000000000 (referencia sin copia)", falta)

    def test_identificador_pendiente_en_lo_que_falta(self):
        fx.construir(self.raiz)
        cid = fx.cita_por_condicion(self.raiz, fx.AFIRMACION_RED)
        cita.corregir(self.raiz, cid, "control", cita.PENDIENTE, "sin base sintética", fx.A, fx.FECHA)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        s = next(s for s in c["secciones"] if cid in [x["cita"] for x in s["riesgos"]])
        self.assertIn(f"confirmar el identificador de la cita {cid}", s["falta"])


if __name__ == "__main__":
    unittest.main()
