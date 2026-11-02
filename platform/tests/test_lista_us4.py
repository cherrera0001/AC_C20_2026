"""S06 — US4: verificar la consistencia con el perfil y entregar a S07. Insumos SINTÉTICOS (principio
III): FIXTURE SINTÉTICO — no es el ejercicio. Cubre FR-007 (conservación), FR-009, FR-013 a FR-015,
SC-004, SC-005, SC-009, SC-013."""
import json
import tempfile
import unittest
from pathlib import Path

import lista_fixtures as fx
import perfil_fixtures as pfx
from c4a import lista


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def firmada(self, **kw):
        fx.construir(self.raiz, **kw)
        lista.abrir(self.raiz, fecha=fx.FECHA)
        lista.revisar(self.raiz, fx.A, "revisión", fx.FECHA)
        lista.firmar(self.raiz, fx.A, "firma sintética", fx.FECHA)
        self.assertEqual(lista.estado_efectivo(self.raiz), "firmado")

    def leer(self):
        return json.loads((self.raiz / lista.ARCHIVO_JSON).read_text(encoding="utf-8"))


class TestVerificar(Base):
    def test_integro_codigo_0(self):
        self.firmada()
        v = lista.verificar(self.raiz)
        self.assertEqual((v["codigo"], v["integro"], v["estado_informado"]), (0, True, "firmado"))

    def test_sc004_un_byte_del_json(self):
        self.firmada()
        fx.alterar(self.raiz / lista.ARCHIVO_JSON, posicion=40)
        v = lista.verificar(self.raiz)
        self.assertEqual(v["codigo"], 3)
        self.assertNotEqual(v["estado"], "firmado")

    def test_esc1_sc005_evidencia_ancla_alterada(self):
        self.firmada()
        f = next(f for f in self.leer()["filas"] if f["identificador"] == "3")
        fx.alterar(self.raiz / f["evidencias"][0]["copia"])
        v = lista.verificar(self.raiz)
        self.assertEqual(v["codigo"], 3)
        self.assertIn(f["id"], v["filas_alteradas"])
        self.assertIn(lista.MARCA_ALTERADA, v["marcas_por_fila"][f["id"]])
        self.assertTrue(v["estado_informado"].startswith("firmado con evidencia alterada"))
        d = lista.entregar(self.raiz)
        self.assertNotIn(f["id"], [x["id"] for x in d["controles"]])
        self.assertGreaterEqual(d["contados"]["fuera_de_la_entrega"], 1)

    def test_esc3_ancla_no_vigente_y_conservacion(self):
        fx.construir(self.raiz)
        lista.abrir(self.raiz, fecha=fx.FECHA)
        # el control 12 solo se ancla en el hecho de superficie de red; el auditor lo corrige
        f12 = next(f for f in self.leer()["filas"] if f["identificador"] == "12")
        lista.corregir(self.raiz, f12["id"], "justificacion", "Lectura del auditor", "precisar", fx.A, fx.FECHA)
        f13 = next(f for f in self.leer()["filas"] if f["identificador"] == "13")
        fx.sacar_hecho(self.raiz, pfx.AFIRMACION_RED)
        v = lista.verificar(self.raiz)
        self.assertEqual(v["codigo"], 4)
        self.assertIn(f12["id"], v["anclas_no_vigentes"])
        self.assertFalse(v["entrega_ok"])
        c = lista.abrir(self.raiz, fecha=fx.FECHA)
        ids = {f["id"]: f for f in c["filas"]}
        self.assertIn(f12["id"], ids)  # FR-007: decidida por el auditor, no se borra
        self.assertIn(lista.MARCA_ANCLA_NO_VIGENTE, ids[f12["id"]]["marcas"])
        self.assertEqual(ids[f12["id"]]["justificacion"], "Lectura del auditor")
        self.assertNotIn(f13["id"], ids)  # propuesta sin decisión: se recalcula
        self.assertFalse((self.raiz / lista.ruta_ficha(f13["id"])).exists())
        self.assertNotIn(f12["id"], [x["id"] for x in lista.entregar(self.raiz)["controles"]])


class TestOrigenCambiado(Base):
    def test_esc2_sc013_firmada_y_perfil_cambiado_codigo_4_sin_escribir(self):
        self.firmada()
        fx.cambiar_perfil(self.raiz)
        antes = {p.name: p.read_bytes() for p in (self.raiz / "03_hallazgos").glob("lista*")}
        with self.assertRaises(lista.ListaError) as cm:
            lista.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(cm.exception.codigo, 4)
        fila = self.leer()["filas"][0]["id"]
        for accion in (lambda: lista.corregir(self.raiz, fila, "justificacion", "x", "m", fx.A, fx.FECHA),
                       lambda: lista.descartar(self.raiz, fila, "m", fx.A, fx.FECHA),
                       lambda: lista.anadir(self.raiz, "C", "X.9", "j", "f", "m", fx.A, fx.FECHA),
                       lambda: lista.revisar(self.raiz, fx.A, "m", fx.FECHA),
                       lambda: lista.firmar(self.raiz, fx.A, "m", fx.FECHA)):
            with self.assertRaises(lista.ListaError) as cm:
                accion()
            self.assertEqual(cm.exception.codigo, 4)
        self.assertEqual({p.name: p.read_bytes() for p in (self.raiz / "03_hallazgos").glob("lista*")}, antes)

    def test_fr014_sin_firma_abrir_avisa(self):
        fx.construir(self.raiz)
        lista.abrir(self.raiz, fecha=fx.FECHA)
        fx.cambiar_perfil(self.raiz)
        c = lista.abrir(self.raiz, fecha=fx.FECHA)
        self.assertIn("Cambió el perfil de origen (S05) desde la versión anterior de la lista.", c["avisos"])
        self.assertEqual(lista.verificar(self.raiz)["codigo"], 0)


class TestEntregar(Base):
    def test_esc4_sc009_solo_seleccionados(self):
        fx.construir(self.raiz, incidente_tecnico=True)
        lista.abrir(self.raiz, fecha=fx.FECHA)
        filas = self.leer()["filas"]
        descartada = filas[0]["id"]
        lista.descartar(self.raiz, descartada, "no aplica a este activo", fx.A, fx.FECHA)
        alta = lista.anadir(self.raiz, "Control de ejemplo", "X.1", "j", "fuente", "m", fx.A, fx.FECHA)["id"]
        d = lista.entregar(self.raiz)
        ids = [x["id"] for x in d["controles"]]
        self.assertNotIn(descartada, ids)
        self.assertIn(alta, ids)
        self.assertEqual(len(ids), len(filas))  # −1 descartada +1 alta
        estados = {x["estado_confirmacion"] for x in d["controles"]}
        self.assertEqual(estados, {lista.CONF_CONFIRMADO, lista.CONF_PENDIENTE, lista.CONF_DOCUMENTAL})
        for x in d["controles"]:
            self.assertTrue(x["justificacion"])
            for e in x["evidencias"]:
                self.assertRegex(e["sha256_guardado"], r"^[0-9a-f]{64}$")
        self.assertEqual(d["contados"]["seleccionados"], len(ids))
        self.assertEqual(d["contados"]["pendientes"],
                         d["contados"]["pendiente_documental"] + d["contados"]["pendiente_confirmar"])
        self.assertFalse(d["firmado"])


if __name__ == "__main__":
    unittest.main()
