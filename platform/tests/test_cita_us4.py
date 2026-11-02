"""S04 US4 — Verificar la consistencia con el enunciado y entregar a S05. Insumos SINTÉTICOS."""
import json
import tempfile
import unittest
from pathlib import Path

import cita_s04_fixtures as fx
from c4a import cita


class Base(unittest.TestCase):
    firmado_enunciado = False

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz, firmado=self.firmado_enunciado)
        cita.abrir(self.raiz, fecha=fx.FECHA)

    def tearDown(self):
        self._tmp.cleanup()

    def leer(self):
        return json.loads((self.raiz / cita.ARCHIVO_JSON).read_text(encoding="utf-8"))

    def firmar(self):
        cita.revisar(self.raiz, "Auditor", "revisión", fx.FECHA)
        cita.firmar(self.raiz, "Auditor", "firma sintética", fx.FECHA)

    def foto(self):
        h = self.raiz / "03_hallazgos"
        return {p.name: p.read_bytes() for p in list(h.glob("citas_s04.*")) + list(h.glob("cita-*.md"))}


class TestVerificar(Base):
    def test_integro_sin_firma_codigo_0(self):
        v = cita.verificar(self.raiz)
        self.assertEqual((v["codigo"], v["estado"], v["integro"], v["entrega_ok"]), (0, "sin firma", True, True))

    def test_sc004_alterar_un_byte_del_json_se_detecta(self):
        self.firmar()
        self.assertEqual(cita.verificar(self.raiz)["codigo"], 0)
        fx.alterar(self.raiz / cita.ARCHIVO_JSON, 40)
        v = cita.verificar(self.raiz)
        self.assertFalse(v["huella_ok"])
        self.assertFalse(v["integro"])
        self.assertEqual(v["codigo"], 3)
        self.assertNotEqual(cita.estado_efectivo(self.raiz), "firmado")

    def test_esc1_sc005_evidencia_alterada_fuera_de_la_entrega(self):
        self.firmar()
        x = self.leer()["citas"][0]
        fx.alterar(self.raiz / x["evidencias"][0]["copia"])
        v = cita.verificar(self.raiz)
        self.assertIn(x["id"], v["evidencias_alteradas"])
        self.assertIn(x["evidencias"][0]["id"], v["evidencias_alteradas_ids"])
        self.assertEqual(v["codigo"], 3)
        self.assertEqual(v["estado"], "firmado")
        self.assertTrue(v["estado_informado"].startswith("firmado con evidencia alterada"))
        d = cita.entregar(self.raiz)
        self.assertNotIn(x["id"], [y["id"] for y in d["citas"]])
        self.assertIn(cita.MARCA_ALTERADA, cita.vista(self.raiz))

    def test_esc3_riesgo_no_vigente_y_la_cita_se_conserva(self):
        x = self.leer()["citas"][0]
        fx.sacar_riesgo(self.raiz, x["riesgo"]["id"])
        v = cita.verificar(self.raiz)
        self.assertIn(x["id"], v["riesgos_no_vigentes"])
        self.assertEqual(v["codigo"], 4)
        self.assertNotIn(x["id"], [y["id"] for y in cita.entregar(self.raiz)["citas"]])
        c = cita.abrir(self.raiz, fecha=fx.FECHA)  # sin firma: se reabre y la cita no se borra
        self.assertEqual(len(c["citas"]), fx.R_FIXTURE)
        y = next(z for z in c["citas"] if z["id"] == x["id"])
        self.assertIn(cita.MARCA_RIESGO_NO_VIGENTE, y["marcas"])
        self.assertNotIn(x["id"], [z["id"] for z in cita.entregar(self.raiz)["citas"]])
        with self.assertRaises(cita.CitaError) as cm:
            cita.corregir(self.raiz, x["id"], "fundamento", "f", "m", "Auditor", fx.FECHA)
        self.assertEqual(cm.exception.codigo, 1)
        self.assertEqual(cita.abrir(self.raiz, fecha=fx.FECHA)["citas"], c["citas"])  # estable

    def test_riesgo_no_vigente_con_firma(self):
        self.firmar()
        x = self.leer()["citas"][0]
        fx.sacar_riesgo(self.raiz, x["riesgo"]["id"])
        v = cita.verificar(self.raiz)
        self.assertEqual(v["estado"], "firmado")
        self.assertIn(cita.MARCA_RIESGO_NO_VIGENTE, v["estado_informado"])


class TestEntregar(Base):
    def test_esc4_sc009_fr013_exactamente_las_vigentes(self):
        citas = self.leer()["citas"]
        descartada, alterada = citas[0], citas[1]
        cita.descartar(self.raiz, descartada["id"], "descarte sintético", "Auditor", fx.FECHA)
        fx.alterar(self.raiz / alterada["evidencias"][0]["copia"])
        d = cita.entregar(self.raiz)
        vigentes = [c["id"] for c in citas if c["id"] not in (descartada["id"], alterada["id"])]
        self.assertEqual([c["id"] for c in d["citas"]], vigentes)
        for c in d["citas"]:
            self.assertEqual(tuple(sorted(c)), tuple(sorted(cita.CAMPOS_ENTREGA)))
            self.assertIn(c["identificador"]["estado"], cita.ESTADOS_IDENTIFICADOR)
            for ev in c["evidencias"]:
                self.assertRegex(ev["sha256_guardado"] or ev["sha256_original"], r"^[0-9a-f]{64}$")
        self.assertEqual(len(d["vacios"]), fx.V_FIXTURE)
        self.assertFalse(d["firmado"])
        self.assertEqual(d["pendientes"], sum(1 for c in d["citas"]
                                              if c["identificador"]["estado"] == cita.PENDIENTE))
        self.assertEqual(d["entrega"], self.leer()["entrega"])

    def test_fr013_indica_si_esta_firmado(self):
        self.firmar()
        d = cita.entregar(self.raiz)
        self.assertTrue(d["firmado"])
        self.assertEqual(len(d["citas"]), fx.R_FIXTURE)
        self.assertEqual(d["estado"], "firmado")

    def test_entregar_no_escribe(self):
        antes = self.foto()
        cita.entregar(self.raiz)
        cita.verificar(self.raiz)
        self.assertEqual(antes, self.foto())


class TestEntregaCambiada(Base):
    def test_esc2_sc013_firmado_y_entrega_cambiada_codigo_4_sin_escribir(self):
        self.firmar()
        fx.cambiar_entrega(self.raiz)
        antes = self.foto()
        with self.assertRaises(cita.CitaError) as cm:
            cita.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(cm.exception.codigo, 4)
        x = self.leer()["citas"][0]["id"]
        acciones = [
            lambda: cita.corregir(self.raiz, x, "fundamento", "f", "m", "Auditor", fx.FECHA),
            lambda: cita.agregar(self.raiz, x, cita.MARCO_CIS, "3", "f", "m", "Auditor", fx.FECHA),
            lambda: cita.descartar(self.raiz, x, "m", "Auditor", fx.FECHA),
            lambda: cita.revisar(self.raiz, "Auditor", "m", fx.FECHA),
            lambda: cita.firmar(self.raiz, "Auditor", "m", fx.FECHA),
        ]
        for accion in acciones:
            with self.assertRaises(cita.CitaError) as cm:
                accion()
            self.assertEqual(cm.exception.codigo, 4)
        self.assertEqual(antes, self.foto())
        self.assertEqual(cita.verificar(self.raiz)["codigo"], 4)

    def test_fr015_sin_firma_las_acciones_exigen_reabrir(self):
        fx.cambiar_entrega(self.raiz)
        x = self.leer()["citas"][0]["id"]
        antes = self.foto()
        with self.assertRaises(cita.CitaError) as cm:
            cita.corregir(self.raiz, x, "fundamento", "f", "m", "Auditor", fx.FECHA)
        self.assertEqual(cm.exception.codigo, 4)
        self.assertEqual(antes, self.foto())
        c = cita.abrir(self.raiz, fecha=fx.FECHA)  # FR-014: sin firma, abrir lo señala y actualiza
        self.assertIn("Cambió el enunciado de origen (S03) desde la versión anterior de la cita.", c["avisos"])
        self.assertEqual(len(c["citas"]), fx.R_FIXTURE + 1)
        cita.corregir(self.raiz, x, "fundamento", "f", "m", "Auditor", fx.FECHA)


class TestEnunciadoFirmado(Base):
    firmado_enunciado = True

    def test_sc013_con_enunciado_firmado(self):
        self.firmar()
        fx.cambiar_entrega(self.raiz)
        with self.assertRaises(cita.CitaError) as cm:
            cita.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(cm.exception.codigo, 4)


if __name__ == "__main__":
    unittest.main()
