"""S05 — US2: la herramienta propone la función y el auditor corrige. Insumos SINTÉTICOS (principio
III): FIXTURE SINTÉTICO — no es el ejercicio. Cubre FR-005, FR-007, FR-008, FR-016, SC-006."""
import json
import tempfile
import unittest
from pathlib import Path

import perfil_fixtures as fx
from c4a import perfil


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz)
        perfil.abrir(self.raiz, fecha=fx.FECHA)
        self.red = fx.cita_por_condicion(self.raiz, fx.AFIRMACION_RED)

    def tearDown(self):
        self._tmp.cleanup()

    def leer(self):
        return json.loads((self.raiz / perfil.ARCHIVO_JSON).read_text(encoding="utf-8"))

    def seccion(self, funcion):
        return next(s for s in self.leer()["secciones"] if s["funcion"] == funcion)

    def bytes_json(self):
        return (self.raiz / perfil.ARCHIVO_JSON).read_bytes()


class TestReasignar(Base):
    def test_esc1_mover_con_historial_completo(self):
        perfil.reasignar(self.raiz, self.red, "Detectar", "encaja mejor en detección", fx.A, fx.FECHA)
        c = self.leer()
        ev = c["historial"][-1]
        self.assertEqual(ev["tipo"], "reasignacion")
        self.assertEqual((ev["autor"], ev["fecha"], ev["anterior"], ev["nuevo"], ev["motivo"]),
                         (fx.A, fx.FECHA, "Identificar", "Detectar", "encaja mejor en detección"))
        self.assertIn(self.red, [x["cita"] for x in self.seccion("Detectar")["riesgos"]])
        self.assertNotIn(self.red, [x["cita"] for x in self.seccion("Identificar")["riesgos"]])
        for f in ("Detectar", "Identificar"):
            s = self.seccion(f)
            self.assertEqual(s["estado_aprobacion"], "revisado")
            corr = s["correcciones"][-1]
            self.assertEqual((corr["campo"], corr["cita"], corr["anterior"], corr["nuevo"]),
                             ("asignacion", self.red, "Identificar", "Detectar"))
        x = next(x for x in self.seccion("Detectar")["riesgos"] if x["cita"] == self.red)
        self.assertEqual(x["asignacion"], {"por": perfil.POR_AUDITOR, "fundamento": "encaja mejor en detección"})
        self.assertEqual(self.seccion("Proteger")["estado_aprobacion"], "borrador")

    def test_fr005_funcion_adicional(self):
        perfil.agregar_funcion(self.raiz, self.red, "Detectar", "también informa detección", fx.A, fx.FECHA)
        for f in ("Identificar", "Detectar"):
            self.assertIn(self.red, [x["cita"] for x in self.seccion(f)["riesgos"]])
        self.assertEqual(self.leer()["historial"][-1]["nuevo"], "Identificar, Detectar")
        with self.assertRaises(perfil.PerfilError):
            perfil.agregar_funcion(self.raiz, self.red, "Detectar", "otra vez", fx.A, fx.FECHA)

    def test_esc5_no_asignado_declarado(self):
        perfil.reasignar(self.raiz, self.red, None, "no informa ninguna función", fx.A, fx.FECHA)
        c = self.leer()
        x = next(x for x in c["sin_asignar"] if x["id"] == self.red)
        self.assertEqual(x["asignacion"]["por"], perfil.POR_AUDITOR)
        self.assertEqual(c["historial"][-1]["nuevo"], perfil.NO_ASIGNADO)
        self.assertIn(self.red, (self.raiz / perfil.ARCHIVO_MD).read_text(encoding="utf-8"))

    def test_reasignar_rechaza_funcion_y_cita_invalidas(self):
        antes = self.bytes_json()
        with self.assertRaises(perfil.PerfilError):
            perfil.reasignar(self.raiz, self.red, "Inventar", "motivo", fx.A, fx.FECHA)
        with self.assertRaises(perfil.PerfilError):
            perfil.reasignar(self.raiz, "C-0000000000", "Detectar", "motivo", fx.A, fx.FECHA)
        self.assertEqual(self.bytes_json(), antes)


class TestCorregir(Base):
    def test_fr007_corregir_sintesis_registra_y_revisa(self):
        s = perfil.corregir(self.raiz, "Gobernar", "sintesis", "Lectura del auditor", "completar", fx.A, fx.FECHA)
        self.assertEqual(s["sintesis"], "Lectura del auditor")
        self.assertEqual(s["sintesis_por"], perfil.POR_AUDITOR)
        self.assertEqual(s["estado_aprobacion"], "revisado")
        corr = s["correcciones"][-1]
        self.assertEqual((corr["autor"], corr["fecha"], corr["campo"], corr["nuevo"], corr["motivo"]),
                         (fx.A, fx.FECHA, "sintesis", "Lectura del auditor", "completar"))
        self.assertNotIn("síntesis del auditor", s["falta"])

    def test_esc2_sin_motivo_o_con_estado_se_rechaza(self):
        antes = self.bytes_json()
        casos = [dict(motivo=""), dict(motivo="   "), dict(valor="la función cumple"),
                 dict(motivo="queda no-cumple"), dict(autor="")]
        for caso in casos:
            kw = dict(valor="Lectura", motivo="m", autor=fx.A)
            kw.update(caso)
            with self.assertRaises(perfil.PerfilError) as cm:
                perfil.corregir(self.raiz, "Gobernar", "sintesis", kw["valor"], kw["motivo"], kw["autor"], fx.FECHA)
            self.assertEqual(cm.exception.codigo, 1, caso)
        with self.assertRaises(perfil.PerfilError):
            perfil.reasignar(self.raiz, self.red, "Detectar", "", fx.A, fx.FECHA)
        with self.assertRaises(perfil.PerfilError):
            perfil.corregir(self.raiz, "Gobernar", "riesgos", "x", "m", fx.A, fx.FECHA)
        with self.assertRaises(perfil.PerfilError):
            perfil.corregir(self.raiz, "Inventar", "sintesis", "x", "m", fx.A, fx.FECHA)
        self.assertEqual(self.bytes_json(), antes)


class TestFirmar(Base):
    def completar(self, salvo=()):
        for f in perfil.FUNCIONES:
            if f not in salvo:
                perfil.corregir(self.raiz, f, "sintesis", f"Lectura de {f}", "completar", fx.A, fx.FECHA)

    def test_esc3_firma_con_huella_y_anulacion(self):
        self.completar()
        perfil.revisar(self.raiz, fx.A, "revisión", fx.FECHA)
        firma = perfil.firmar(self.raiz, "Auditora Firmante", "justificación sintética", fx.FECHA)
        self.assertEqual(firma["sha256"], perfil.sha256_file(self.raiz / perfil.ARCHIVO_JSON))
        self.assertEqual((firma["firmante"], firma["secciones_al_firmar"]), ("Auditora Firmante", 6))
        self.assertIn("no abre la compuerta", firma["nota"])
        self.assertEqual(perfil.estado_efectivo(self.raiz), "firmado")
        perfil.corregir(self.raiz, "Gobernar", "sintesis", "Otra lectura", "ajuste", fx.A, fx.FECHA)
        self.assertFalse((self.raiz / perfil.ARCHIVO_FIRMA).exists())
        self.assertIn("firma_anulada", [e["tipo"] for e in self.leer()["historial"]])
        self.assertEqual(perfil.estado_efectivo(self.raiz), "revisado")

    def test_esc4_sintesis_faltante_o_borrador_de_herramienta(self):
        self.completar(salvo=("Identificar", "Recuperar"))
        perfil.revisar(self.raiz, fx.A, "revisión", fx.FECHA)
        # Identificar tiene el borrador de la herramienta (no vacío): tampoco cuenta como completada
        self.assertTrue(self.seccion("Identificar")["sintesis"])
        with self.assertRaises(perfil.PerfilError) as cm:
            perfil.firmar(self.raiz, fx.A, "firma", fx.FECHA)
        self.assertIn("Identificar", str(cm.exception))
        self.assertIn("Recuperar", str(cm.exception))
        self.assertFalse((self.raiz / perfil.ARCHIVO_FIRMA).exists())

    def test_fr008_sc006_reglas_de_firma(self):
        with self.assertRaises(perfil.PerfilError):  # desde «borrador»
            perfil.firmar(self.raiz, fx.A, "firma", fx.FECHA)
        self.completar()
        for firmante, motivo in (("", "j"), (fx.A, ""), (fx.A, "queda parcial")):
            with self.assertRaises(perfil.PerfilError):
                perfil.firmar(self.raiz, firmante, motivo, fx.FECHA)
        self.assertFalse((self.raiz / perfil.ARCHIVO_FIRMA).exists())
        perfil.abrir(self.raiz, fecha=fx.FECHA)
        self.assertNotEqual(perfil.estado_efectivo(self.raiz), "firmado")
        for e in self.leer()["historial"]:
            self.assertTrue(e["autor"] and e["fecha"] and e["motivo"], e)


if __name__ == "__main__":
    unittest.main()
