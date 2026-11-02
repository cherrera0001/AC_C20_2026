"""S07 — US2: la herramienta propone el encargo y el auditor corrige. FIXTURE SINTÉTICO — no es
el ejercicio (principio III)."""
import json
import tempfile
import unittest
from pathlib import Path

import encargo_fixtures as fx
from c4a import alcance
from c4a import encargo


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz)
        self.c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        self.p = next(x for x in self.c["pasos"] if x["sprint"] == "S01")

    def tearDown(self):
        self._tmp.cleanup()

    def leer(self):
        return json.loads((self.raiz / encargo.ARCHIVO_JSON).read_text(encoding="utf-8"))

    def bytes_json(self):
        return (self.raiz / encargo.ARCHIVO_JSON).read_bytes()

    def rechaza(self, fn, *args, codigo=1):
        antes = self.bytes_json()
        with self.assertRaises(encargo.EncargoError) as cm:
            fn(self.raiz, *args)
        self.assertEqual(cm.exception.codigo, codigo, str(cm.exception))
        self.assertEqual(self.bytes_json(), antes)
        return cm.exception


class TestCorregir(Base):
    def test_esc1_correccion_con_historial(self):
        p = encargo.corregir(self.raiz, self.p["id"], "descripcion", "Fijar el alcance del ejercicio sintético",
                             "precisar la redacción", "Auditor", fx.FECHA)
        self.assertEqual(p["id"], self.p["id"])
        self.assertEqual(p["estado_aprobacion"], "revisado")
        x = p["correcciones"][-1]
        self.assertEqual((x["autor"], x["fecha"], x["campo"], x["anterior"], x["nuevo"], x["motivo"]),
                         ("Auditor", fx.FECHA, "descripcion", self.p["descripcion"],
                          "Fijar el alcance del ejercicio sintético", "precisar la redacción"))
        c = self.leer()
        self.assertEqual(c["estado_aprobacion"], "revisado")
        self.assertEqual(c["historial"][-1]["tipo"], "correccion")

    def test_corregir_entrada_y_salida(self):
        p = encargo.corregir(self.raiz, self.p["id"], "salida_esperada", "alcance revisado por el auditor",
                             "precisar", "Auditor", fx.FECHA)
        self.assertEqual(p["salida_esperada"], "alcance revisado por el auditor")

    def test_esc2_sin_motivo_o_con_estado_se_rechaza(self):
        self.rechaza(encargo.corregir, self.p["id"], "descripcion", "texto", "", "Auditor")
        self.rechaza(encargo.corregir, self.p["id"], "descripcion", "texto", "m", "")
        self.rechaza(encargo.corregir, self.p["id"], "descripcion", "el activo cumple", "m", "Auditor")
        self.rechaza(encargo.corregir, self.p["id"], "huella_origen", "x", "m", "Auditor")
        self.rechaza(encargo.corregir, "E-0000000000", "descripcion", "x", "m", "Auditor")

    def test_esc4_red_se_remite_y_formas_prohibidas_se_rechazan(self):
        p = encargo.corregir(self.raiz, self.p["id"], "descripcion", "Fijar el alcance en 192.0.2.10",
                             "red documental", "Auditor", fx.FECHA)
        self.assertNotIn("192.0.2.10", p["descripcion"])
        self.assertIn(alcance.REMISION_RED, p["descripcion"])
        for malo in ("revisar el puerto 8080", "$ ejecutar algo", "usar --forzar", "password: x"):
            self.rechaza(encargo.corregir, self.p["id"], "descripcion", malo, "m", "Auditor")


class TestExcluirIncluir(Base):
    def test_esc3_no_repetible_con_motivo_y_reversible(self):
        p = encargo.excluir(self.raiz, self.p["id"], "hoy no se repite", "Auditor", fx.FECHA)
        self.assertEqual(p["repetibilidad"], encargo.NO_REPETIBLE)
        self.assertEqual(self.leer()["contados"]["no_repetibles"], 1)
        self.rechaza(encargo.excluir, self.p["id"], "otra vez", "Auditor")
        p = encargo.incluir(self.raiz, self.p["id"], "ya se puede", "Auditor", fx.FECHA)
        self.assertEqual(p["repetibilidad"], encargo.REPETIBLE)
        self.rechaza(encargo.incluir, self.p["id"], "otra vez", "Auditor")
        tipos = [e["tipo"] for e in self.leer()["historial"]]
        self.assertEqual(tipos[-2:], ["exclusion", "inclusion"])

    def test_incluir_devuelve_condicionada_si_hay_condiciones(self):
        cond = next(x for x in self.c["pasos"] if x["condiciones"])
        encargo.excluir(self.raiz, cond["id"], "hoy no", "Auditor", fx.FECHA)
        p = encargo.incluir(self.raiz, cond["id"], "ya sí", "Auditor", fx.FECHA)
        self.assertEqual(p["repetibilidad"], encargo.CONDICIONADA)


class TestAltaYCondicion(Base):
    def test_alta_a_mano_con_autoria_y_filtro(self):
        p = encargo.anadir(self.raiz, "Revisar la bitácora del laboratorio", "bitácora documental",
                           "nota del auditor", "aporte propio", "Auditor", fx.FECHA)
        self.assertEqual(p["sprint"], "MAN")
        self.assertEqual(p["correcciones"][0]["campo"], "alta")
        self.assertEqual(p["correcciones"][0]["motivo"], "aporte propio")
        self.rechaza(encargo.anadir, "Revisar la bitácora del laboratorio", "x", "y", "m", "Auditor")
        self.rechaza(encargo.anadir, "Probar el puerto 22", "x", "y", "m", "Auditor")
        self.rechaza(encargo.anadir, "Otro paso", "x", "y", "", "Auditor")

    def test_condicionar_deja_el_paso_condicionado(self):
        p = encargo.condicionar(self.raiz, self.p["id"], "verificar con el responsable del activo",
                                "faltaba la condición", "Auditor", fx.FECHA)
        self.assertEqual(p["repetibilidad"], encargo.CONDICIONADA)
        self.assertEqual(p["condiciones"][-1]["origen"], "auditor")
        self.assertIn("verificar con el responsable del activo", p["condicion"])
        self.rechaza(encargo.condicionar, self.p["id"], "verificar con el responsable del activo", "m", "Auditor")
        self.rechaza(encargo.condicionar, self.p["id"], "cuando cumple", "m", "Auditor")


class TestAutoriaSinFirma(Base):
    def test_fr007_sc004_toda_aportacion_con_autor_fecha_y_motivo(self):
        encargo.corregir(self.raiz, self.p["id"], "descripcion", "nueva redacción", "m1", "Auditor", fx.FECHA)
        encargo.anadir(self.raiz, "Paso a mano sintético", "e", "s", "m2", "Auditor", fx.FECHA)
        encargo.condicionar(self.raiz, self.p["id"], "condición sintética", "m3", "Auditor", fx.FECHA)
        encargo.excluir(self.raiz, self.p["id"], "m4", "Auditor", fx.FECHA)
        encargo.revisar(self.raiz, "Auditor", "m5", fx.FECHA)
        c = self.leer()
        for e in c["historial"]:
            self.assertTrue(e["autor"] and e["fecha"] and e["motivo"], e)
        for p in c["pasos"]:
            for x in p["correcciones"]:
                self.assertTrue(x["autor"] and x["fecha"] and x["motivo"], x)
        self.assertEqual(len(c["pasos"]), len(self.c["pasos"]) + 1)  # ningún paso se borra

    def test_fr007_sin_firma_integridad_con_autor_del_ultimo_evento(self):
        encargo.revisar(self.raiz, "Auditora Sintética", "revisión", "2026-10-27T10:00:00Z")
        integridad = json.loads((self.raiz / encargo.ARCHIVO_INTEGRIDAD).read_text(encoding="utf-8"))
        self.assertEqual(integridad["autor"], "Auditora Sintética")
        self.assertEqual(integridad["fecha"], "2026-10-27T10:00:00Z")
        self.assertEqual(integridad["nota"], encargo.NOTA_ENCARGO)
        self.assertFalse(list((self.raiz / "01_plan").glob("*firma*")))
        self.assertNotIn("firmado", encargo.APROBACION)
        self.assertEqual(encargo.estado_efectivo(self.raiz), "revisado")
        self.assertFalse(hasattr(encargo, "firmar"))

    def test_esc5_byte_alterado_detectado(self):
        ruta = self.raiz / encargo.ARCHIVO_JSON
        datos = bytearray(ruta.read_bytes())
        datos[10] ^= 0x01
        ruta.write_bytes(bytes(datos))
        v = encargo.verificar(self.raiz)
        self.assertFalse(v["integro"])
        self.assertEqual(v["codigo"], 3)

    def test_mismas_correcciones_mismos_bytes(self):
        encargo.corregir(self.raiz, self.p["id"], "descripcion", "redacción final", "m", "Auditor", fx.FECHA)
        antes = {p.name: p.read_bytes() for p in fx.archivos_generados(self.raiz)}
        encargo.abrir(self.raiz)
        self.assertEqual(antes, {p.name: p.read_bytes() for p in fx.archivos_generados(self.raiz)})


if __name__ == "__main__":
    unittest.main()
