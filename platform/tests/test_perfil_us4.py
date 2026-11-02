"""S05 — US4: verificar la consistencia con la cita y entregar a S06. Insumos SINTÉTICOS (principio
III): FIXTURE SINTÉTICO — no es el ejercicio. Cubre FR-009, FR-013 a FR-015, SC-004, SC-005, SC-009,
SC-013."""
import json
import tempfile
import unittest
from pathlib import Path

import perfil_fixtures as fx
from c4a import cita
from c4a import perfil


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def firmado(self, **kw):
        fx.construir(self.raiz, **kw)
        perfil.abrir(self.raiz, fecha=fx.FECHA)
        fx.completar_y_firmar(self.raiz)
        self.assertEqual(perfil.estado_efectivo(self.raiz), "firmado")

    def copia(self, cid):
        return next(c for c in cita.cargar(self.raiz)["citas"] if c["id"] == cid)["evidencias"][0]["copia"]


class TestVerificar(Base):
    def test_integro_codigo_0(self):
        self.firmado()
        v = perfil.verificar(self.raiz)
        self.assertEqual((v["codigo"], v["integro"], v["estado_informado"]), (0, True, "firmado"))

    def test_sc004_un_byte_del_json(self):
        self.firmado()
        fx.alterar(self.raiz / perfil.ARCHIVO_JSON, posicion=40)
        v = perfil.verificar(self.raiz)
        self.assertEqual(v["codigo"], 3)
        self.assertFalse(v["integro"])
        self.assertNotEqual(v["estado"], "firmado")

    def test_esc1_sc005_evidencia_alterada(self):
        self.firmado()
        cid = fx.cita_por_condicion(self.raiz, fx.AFIRMACION_CIFRADO)
        fx.alterar(self.raiz / self.copia(cid))
        v = perfil.verificar(self.raiz)
        self.assertEqual(v["codigo"], 3)
        self.assertIn(cid, v["riesgos_alterados"])
        self.assertIn("Proteger", v["secciones_alteradas"])
        self.assertIn(perfil.MARCA_ALTERADA, v["marcas_por_seccion"]["Proteger"])
        self.assertTrue(v["estado_informado"].startswith("firmado con evidencia alterada"))
        d = perfil.entregar(self.raiz)
        self.assertNotIn(cid, [x["cita"] for s in d["secciones"] for x in s["riesgos"]])
        proteger = next(s for s in d["secciones"] if s["funcion"] == "Proteger")
        self.assertIn(perfil.MARCA_ALTERADA, proteger["marcas"])

    def test_esc3_riesgo_no_vigente(self):
        fx.construir(self.raiz)
        perfil.abrir(self.raiz, fecha=fx.FECHA)
        cid = fx.cambiar_cita(self.raiz, fx.cita_por_condicion(self.raiz, fx.AFIRMACION_RED))
        v = perfil.verificar(self.raiz)
        self.assertEqual(v["codigo"], 4)
        self.assertIn(cid, v["riesgos_no_vigentes"])
        self.assertIn("Identificar", v["secciones_no_vigentes"])
        self.assertFalse(v["entrega_ok"])
        self.assertNotIn(cid, [x["cita"] for s in perfil.entregar(self.raiz)["secciones"] for x in s["riesgos"]])


class TestOrigenCambiado(Base):
    def test_esc2_sc013_firmado_y_cita_cambiada_codigo_4_sin_escribir(self):
        self.firmado()
        fx.cambiar_cita(self.raiz)
        antes = {p.name: p.read_bytes() for p in (self.raiz / "03_hallazgos").glob("perfil*")}
        with self.assertRaises(perfil.PerfilError) as cm:
            perfil.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(cm.exception.codigo, 4)
        acciones = [
            lambda: perfil.corregir(self.raiz, "Gobernar", "sintesis", "x", "m", fx.A, fx.FECHA),
            lambda: perfil.reasignar(self.raiz, "C-0000000000", None, "m", fx.A, fx.FECHA),
            lambda: perfil.revisar(self.raiz, fx.A, "m", fx.FECHA),
            lambda: perfil.firmar(self.raiz, fx.A, "m", fx.FECHA),
        ]
        for accion in acciones:
            with self.assertRaises(perfil.PerfilError) as cm:
                accion()
            self.assertEqual(cm.exception.codigo, 4)
        self.assertEqual({p.name: p.read_bytes() for p in (self.raiz / "03_hallazgos").glob("perfil*")}, antes)

    def test_fr014_sin_firma_abrir_avisa_y_actualiza(self):
        fx.construir(self.raiz)
        perfil.abrir(self.raiz, fecha=fx.FECHA)
        fx.cambiar_cita(self.raiz)
        with self.assertRaises(perfil.PerfilError) as cm:  # FR-015
            perfil.corregir(self.raiz, "Gobernar", "sintesis", "x", "m", fx.A, fx.FECHA)
        self.assertEqual(cm.exception.codigo, 4)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        self.assertIn("Cambió la cita de origen (S04) desde la versión anterior del perfil.", c["avisos"])
        self.assertEqual(perfil.verificar(self.raiz)["codigo"], 0)


class TestEntregar(Base):
    def test_esc4_sc009_seis_secciones_vigentes(self):
        self.firmado(cita_firmada=True)
        d = perfil.entregar(self.raiz)
        self.assertTrue(d["firmado"])
        self.assertEqual([s["funcion"] for s in d["secciones"]], list(perfil.FUNCIONES))
        vigentes = {x["id"] for x in cita.entregar(self.raiz)["citas"]}
        entregadas = {x["cita"] for s in d["secciones"] for x in s["riesgos"]} | {x["id"] for x in d["sin_asignar"]}
        self.assertEqual(entregadas, vigentes)
        for s in d["secciones"]:
            for x in s["riesgos"]:
                self.assertIn("marco", x)
                self.assertIn("estado", x["identificador"])
                self.assertTrue(set(x["evidencias"]) <= {e["id"] for e in s["evidencias"]})
            for e in s["evidencias"]:
                self.assertRegex(e["sha256_guardado"], r"^[0-9a-f]{64}$")
            for v in s["vacios"]:
                self.assertTrue(v["motivo"])
        self.assertEqual(d["contados"]["vacios"], fx.N_VACIOS)
        self.assertEqual(d["contados"]["con_material"] + d["contados"]["no_consta"], 6)

    def test_entrega_sin_perfil_codigo_2(self):
        fx.construir(self.raiz)
        with self.assertRaises(perfil.PerfilError) as cm:
            perfil.entregar(self.raiz)
        self.assertEqual(cm.exception.codigo, 2)


if __name__ == "__main__":
    unittest.main()
