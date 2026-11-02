"""S09 — US4: verificar el borrador y entregarlo a S10.
Insumos: FIXTURE SINTÉTICO — no es el ejercicio (principio III)."""
import tempfile
import unittest
from pathlib import Path

import borrador_fixtures as fx
from c4a import borrador, lista


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz, firmado=True)

    def tearDown(self):
        self._tmp.cleanup()


class TestVerificar(Base):
    def test_integro_firmado(self):
        v = borrador.verificar(self.raiz)
        self.assertEqual((v["estado"], v["codigo"], v["integro"]), ("firmado", 0, True))

    def test_sc004_un_byte_del_json_detectado(self):
        fx.alterar(self.raiz / borrador.ARCHIVO_JSON, 50)
        v = borrador.verificar(self.raiz)
        self.assertEqual(v["codigo"], 3)
        self.assertFalse(v["huella_ok"])

    def test_sc004_sc011_un_byte_de_una_evidencia_detectado_con_referencia_exacta(self):
        ev = next(e for e in borrador.cargar(self.raiz)["enlaces"] if e["tipo"] == "evidencia")
        fx.alterar(self.raiz / ev["ficha"], 0)
        v = borrador.verificar(self.raiz)
        self.assertEqual(v["codigo"], 3)
        roto = v["enlaces_rotos"][0]
        self.assertEqual((roto["id"], roto["ficha"], roto["huella_esperada"]), (ev["id"], ev["ficha"], ev["huella_ficha"]))
        self.assertIn(ev["ficha"], v["anexo_rotos"])
        self.assertIn("enlaces rotos", v["estado_informado"])

    def test_esc1_fr009_seccion_con_origen_alterado(self):
        fx.alterar(self.raiz / lista.ARCHIVO_JSON, 40)
        v = borrador.verificar(self.raiz)
        self.assertIn("desarrollo", v["secciones_alteradas"])
        self.assertIn("anexo", v["secciones_alteradas"])
        self.assertIn("S06", v["cadena_alteradas"])
        self.assertEqual(v["codigo"], 4)
        self.assertIn("origen alterado", v["estado_informado"])
        self.assertTrue(any("origen alterado" in e["causa"] for e in v["enlaces_rotos"]))

    def test_esc3_ficha_borrada_informada(self):
        e = next(x for x in borrador.cargar(self.raiz)["enlaces"] if x["tipo"] == "ficha")
        (self.raiz / e["ficha"]).unlink()
        v = borrador.verificar(self.raiz)
        self.assertIn(f"no existe {e['ficha']}", [x["causa"] for x in v["enlaces_rotos"]])

    def test_edge_referencia_sin_copia_se_declara_y_no_se_cuenta_rota(self):
        e = {"ficha": "aportes/original-ausente.txt", "huella_ficha": "0" * 64, "origen": "",
             "huella_origen": None, "sin_copia": True}
        self.assertIsNone(borrador.comprobar_enlace(self.raiz, e))
        (self.raiz / e["ficha"]).write_text("otro contenido", encoding="utf-8")
        self.assertIn("no corresponde", borrador.comprobar_enlace(self.raiz, e))
        self.assertIn("remite al original", borrador.NOTA_SIN_COPIA)


class TestOrigenCambiado(Base):
    def test_esc2_sc012_firmado_y_frases_cambiadas_abrir_codigo_4_sin_escribir(self):
        fx.cambiar_frases(self.raiz)
        antes = fx.huellas(self.raiz / "04_informe")
        for n in ("borrador_s09.json", "borrador_s09.firma.json", "borrador-informe-cierre.md"):
            self.assertIn(n, antes)
        with self.assertRaises(borrador.BorradorError) as cm:
            borrador.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 4)
        despues = fx.huellas(self.raiz / "04_informe")
        for n in ("borrador_s09.json", "borrador_s09.firma.json"):
            self.assertEqual(antes[n], despues[n])

    def test_fr015_sc012_acciones_del_auditor_con_frases_cambiadas_codigo_4(self):
        fx.cambiar_frases(self.raiz)
        antes = (self.raiz / borrador.ARCHIVO_JSON).read_bytes()
        for accion in (lambda: borrador.revisar(self.raiz, "A", "m", fx.FECHA),
                       lambda: borrador.corregir(self.raiz, "resumen", "x", "m", "A", fx.FECHA),
                       lambda: borrador.agregar(self.raiz, "t", "x", "m", "A", fx.FECHA),
                       lambda: borrador.firmar(self.raiz, "A", "m", fx.FECHA)):
            with self.assertRaises(borrador.BorradorError) as cm:
                accion()
            self.assertEqual(cm.exception.codigo, 4)
        self.assertEqual((self.raiz / borrador.ARCHIVO_JSON).read_bytes(), antes)

    def test_rehacer_firmado_es_decision_explicita_del_auditor(self):
        fx.cambiar_frases(self.raiz)
        c = borrador.abrir(self.raiz, fecha=fx.FECHA, autor="Auditor", motivo="las frases se corrigieron")
        self.assertFalse((self.raiz / borrador.ARCHIVO_FIRMA).exists())
        anul = [ev for ev in c["historial"] if ev["tipo"] == "firma_anulada"]
        self.assertEqual(anul[-1]["motivo"], "las frases se corrigieron")
        self.assertEqual(borrador.verificar(self.raiz)["codigo"], 0)


class TestEntregar(Base):
    def test_esc4_sc009_fr013_entrega_completa_a_s10(self):
        d = borrador.entregar(self.raiz)
        c = borrador.cargar(self.raiz)
        self.assertTrue(d["firmado"])
        self.assertEqual(d["secciones"], c["secciones"])
        self.assertEqual(d["enlaces"], c["enlaces"])
        self.assertEqual(sorted(d["cadena"]), [f"S0{i}" for i in range(1, 9)])
        self.assertEqual(d["conteos"]["riesgos"], fx.N_RIESGOS)
        self.assertEqual(d["inconsistencias"], [])
        self.assertEqual(d["huella"], borrador.verificar(self.raiz)["sha256_actual"])

    def test_entrega_con_inconsistencias_abiertas(self):
        ev = next(e for e in borrador.cargar(self.raiz)["enlaces"] if e["tipo"] == "evidencia")
        fx.alterar(self.raiz / ev["ficha"], 0)
        d = borrador.entregar(self.raiz)
        self.assertTrue(d["firmado"])
        self.assertTrue(any(ev["ficha"] in x for x in d["inconsistencias"]))


if __name__ == "__main__":
    unittest.main()
