"""S06 — US2: la herramienta propone la aplicabilidad y el auditor corrige. Insumos SINTÉTICOS
(principio III): FIXTURE SINTÉTICO — no es el ejercicio. Cubre FR-005, FR-007, FR-008, FR-016, SC-006."""
import json
import tempfile
import unittest
from pathlib import Path

import lista_fixtures as fx
from c4a import lista


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz)
        lista.abrir(self.raiz, fecha=fx.FECHA)
        self.fila = self.leer()["filas"][0]["id"]

    def tearDown(self):
        self._tmp.cleanup()

    def leer(self):
        return json.loads((self.raiz / lista.ARCHIVO_JSON).read_text(encoding="utf-8"))

    def fila_de(self, fid):
        return next(f for f in self.leer()["filas"] if f["id"] == fid)

    def bytes_json(self):
        return (self.raiz / lista.ARCHIVO_JSON).read_bytes()


class TestDescartarRecuperar(Base):
    def test_esc1_descarte_con_historial_sin_borrar(self):
        n = len(self.leer()["filas"])
        f = lista.descartar(self.raiz, self.fila, "no aplica a este activo", fx.A, fx.FECHA)
        self.assertEqual(f["estado_aplicabilidad"], "descartado")
        self.assertEqual(f["estado_aprobacion"], "revisado")
        c = self.leer()
        self.assertEqual(len(c["filas"]), n)
        ev = c["historial"][-1]
        self.assertEqual((ev["tipo"], ev["autor"], ev["fecha"], ev["anterior"], ev["nuevo"], ev["motivo"]),
                         ("descarte", fx.A, fx.FECHA, "propuesto", "descartado", "no aplica a este activo"))
        self.assertEqual(f["correcciones"][-1]["campo"], "aplicabilidad")

    def test_esc5_recuperar_conserva_la_historia(self):
        lista.descartar(self.raiz, self.fila, "no aplica a este activo", fx.A, fx.FECHA)
        f = lista.recuperar(self.raiz, self.fila, "se reevaluó", fx.A, fx.FECHA)
        self.assertEqual(f["estado_aplicabilidad"], "seleccionado")
        self.assertEqual([c["nuevo"] for c in f["correcciones"]], ["descartado", "seleccionado"])
        with self.assertRaises(lista.ListaError):
            lista.recuperar(self.raiz, self.fila, "otra vez", fx.A, fx.FECHA)

    def test_borde_descartado_sigue_descartado_al_reabrir(self):
        lista.descartar(self.raiz, self.fila, "no aplica a este activo", fx.A, fx.FECHA)
        lista.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(self.fila_de(self.fila)["estado_aplicabilidad"], "descartado")


class TestCorregirAnadir(Base):
    def test_fr007_corregir_justificacion(self):
        anterior = self.fila_de(self.fila)["justificacion"]
        f = lista.corregir(self.raiz, self.fila, "justificacion", "Lectura del auditor", "precisar", fx.A, fx.FECHA)
        self.assertEqual(f["justificacion"], "Lectura del auditor")
        corr = f["correcciones"][-1]
        self.assertEqual((corr["anterior"], corr["nuevo"], corr["autor"], corr["motivo"]),
                         (anterior, "Lectura del auditor", fx.A, "precisar"))
        self.assertEqual(f["estado_aprobacion"], "revisado")

    def test_esc2_sin_motivo_o_con_estado_se_rechaza(self):
        antes = self.bytes_json()
        for valor, motivo in (("x", ""), ("el control cumple", "m"), ("x", "queda no-cumple")):
            with self.assertRaises(lista.ListaError) as cm:
                lista.corregir(self.raiz, self.fila, "justificacion", valor, motivo, fx.A, fx.FECHA)
            self.assertEqual(cm.exception.codigo, 1)
        with self.assertRaises(lista.ListaError):
            lista.corregir(self.raiz, self.fila, "identificador", "99", "m", fx.A, fx.FECHA)
        with self.assertRaises(lista.ListaError):
            lista.descartar(self.raiz, self.fila, "", fx.A, fx.FECHA)
        with self.assertRaises(lista.ListaError):
            lista.corregir(self.raiz, "L-0000000000", "justificacion", "x", "m", fx.A, fx.FECHA)
        self.assertEqual(self.bytes_json(), antes)

    def test_alta_manual_fuera_del_catalogo_pendiente_confirmar(self):
        f = lista.anadir(self.raiz, "Control de ejemplo", "X.1", "justificación", "fuente declarada del auditor",
                         "alta", fx.A, fx.FECHA)
        self.assertEqual((f["estado_confirmacion"], f["fuente"], f["por"], f["anclajes"]),
                         (lista.CONF_PENDIENTE, "fuente declarada del auditor", lista.POR_AUDITOR, []))
        self.assertEqual(f["estado_aplicabilidad"], "seleccionado")
        self.assertIn("añadido a mano", (self.raiz / lista.ruta_ficha(f["id"])).read_text(encoding="utf-8"))
        with self.assertRaises(lista.ListaError):
            lista.anadir(self.raiz, "Control de ejemplo", "X.1", "otra", "fuente", "m", fx.A, fx.FECHA)

    def test_alta_manual_de_catalogo_documental(self):
        f = lista.anadir(self.raiz, "Control 15: Gestión de proveedores de servicios", "15",
                         "el activo depende de un proveedor", "CIS Controls v8.1", "alta", fx.A, fx.FECHA)
        self.assertEqual(f["estado_confirmacion"], lista.CONF_DOCUMENTAL)
        with self.assertRaises(lista.ListaError):  # ya existe una fila propuesta con ese identificador
            lista.anadir(self.raiz, "Otro", "1", "j", "f", "m", fx.A, fx.FECHA)

    def test_alta_manual_exige_justificacion_y_fuente(self):
        antes = self.bytes_json()
        for just, fuente in (("", "f"), ("j", ""), ("j", "   ")):
            with self.assertRaises(lista.ListaError):
                lista.anadir(self.raiz, "Control", "X.2", just, fuente, "m", fx.A, fx.FECHA)
        self.assertEqual(self.bytes_json(), antes)


class TestFirmar(Base):
    def test_esc3_firma_con_huella_y_anulacion(self):
        lista.revisar(self.raiz, fx.A, "revisión", fx.FECHA)
        firma = lista.firmar(self.raiz, "Auditora Firmante", "justificación sintética", fx.FECHA)
        self.assertEqual(firma["sha256"], lista.sha256_file(self.raiz / lista.ARCHIVO_JSON))
        self.assertEqual(firma["seleccionados_al_firmar"], len(self.leer()["filas"]))
        self.assertIn("no abre la compuerta", firma["nota"])
        self.assertEqual(lista.estado_efectivo(self.raiz), "firmado")
        lista.descartar(self.raiz, self.fila, "no aplica a este activo", fx.A, fx.FECHA)
        self.assertFalse((self.raiz / lista.ARCHIVO_FIRMA).exists())
        self.assertIn("firma_anulada", [e["tipo"] for e in self.leer()["historial"]])

    def test_esc4_justificacion_vacia_se_rechaza(self):
        # una justificación vacía no entra por `corregir` (FR-016); se simula sobre el historial guardado
        lista.revisar(self.raiz, fx.A, "revisión", fx.FECHA)
        c = self.leer()
        c["historial"].append({"tipo": "correccion", "autor": fx.A, "fecha": fx.FECHA, "fila": self.fila,
                               "campo": "justificacion", "anterior": "x", "nuevo": " ", "motivo": "m"})
        nuevo = lista._construir(self.raiz, c["historial"], [], c["filas"])
        lista._escribir(self.raiz, nuevo)
        with self.assertRaises(lista.ListaError) as cm:
            lista.firmar(self.raiz, fx.A, "firma", fx.FECHA)
        self.assertIn(self.fila, str(cm.exception))
        self.assertFalse((self.raiz / lista.ARCHIVO_FIRMA).exists())

    def test_fr008_sc006_reglas_de_firma(self):
        with self.assertRaises(lista.ListaError):  # desde «borrador»
            lista.firmar(self.raiz, fx.A, "firma", fx.FECHA)
        lista.revisar(self.raiz, fx.A, "revisión", fx.FECHA)
        for firmante, motivo in (("", "j"), (fx.A, ""), (fx.A, "queda parcial")):
            with self.assertRaises(lista.ListaError):
                lista.firmar(self.raiz, firmante, motivo, fx.FECHA)
        lista.abrir(self.raiz, fecha=fx.FECHA)
        self.assertNotEqual(lista.estado_efectivo(self.raiz), "firmado")
        for e in self.leer()["historial"]:
            self.assertTrue(e["autor"] and e["fecha"] and e["motivo"], e)


if __name__ == "__main__":
    unittest.main()
