"""S07 — US4: verificar el encargo y entregarlo a S08. FIXTURE SINTÉTICO — no es el ejercicio
(principio III)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import encargo_fixtures as fx
from c4a import encargo
from c4a import lista
from c4a import registro


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz)
        self.c = encargo.abrir(self.raiz, fecha=fx.FECHA)

    def tearDown(self):
        self._tmp.cleanup()

    def cambiar_s06(self):
        ruta = self.raiz / lista.ARCHIVO_JSON
        ruta.write_bytes(ruta.read_bytes() + b"\n")  # mismo contenido, otra huella

    def bytes_json(self):
        return (self.raiz / encargo.ARCHIVO_JSON).read_bytes()


class TestVerificar(Base):
    def test_integro(self):
        v = encargo.verificar(self.raiz)
        self.assertEqual((v["estado"], v["codigo"], v["integro"]), ("integro", 0, True))
        self.assertEqual(v["autor"], encargo.RESPONSABLE_HERRAMIENTA)

    def test_sc003_byte_alterado_en_una_ficha_o_la_vista(self):
        for rel in (f"01_plan/encargo-{self.c['pasos'][-1]['id']}.md", encargo.ARCHIVO_MD):
            ruta = self.raiz / rel
            original = ruta.read_bytes()
            datos = bytearray(original)
            datos[5] ^= 0x01
            ruta.write_bytes(bytes(datos))
            v = encargo.verificar(self.raiz)
            self.assertEqual(v["codigo"], 3, rel)
            self.assertIn(rel, v["archivos_alterados"])
            ruta.write_bytes(original)
        self.assertEqual(encargo.verificar(self.raiz)["codigo"], 0)

    def test_sin_registro_de_integridad(self):
        (self.raiz / encargo.ARCHIVO_INTEGRIDAD).unlink()
        v = encargo.verificar(self.raiz)
        self.assertEqual((v["estado"], v["codigo"]), ("sin integridad", 3))

    def test_esc1_origen_alterado_por_paso(self):
        self.cambiar_s06()
        v = encargo.verificar(self.raiz)
        paso_s06 = next(p["id"] for p in self.c["pasos"] if p["sprint"] == "S06")
        self.assertEqual(v["sprints_alterados"], ["S06"])
        self.assertEqual(v["pasos_alterados"], [paso_s06])
        self.assertEqual(v["codigo"], 4)
        d = encargo.entregar(self.raiz)
        p = next(x for x in d["pasos"] if x["id"] == paso_s06)
        self.assertIn(encargo.MARCA_ALTERADO, p["marcas"])
        self.assertEqual(d["contados"]["origen_alterado"], 1)
        self.assertEqual(d["contados"]["repetibles"], self.c["contados"]["repetibles"] - 1)
        self.assertFalse(d["integro"])

    def test_evidencia_alterada_del_registro_marca_el_dominio(self):
        hecho = next(e for e in registro.cargar(self.raiz)["entradas"] if e["clase"] == registro.HECHO)
        original = registro.verificar

        def verificar_con_alteracion(raiz):
            r = original(raiz)
            r = dict(r)
            r["entradas_alteradas"] = [hecho["id"]]
            return r

        with mock.patch.object(registro, "verificar", verificar_con_alteracion):
            v = encargo.verificar(self.raiz)
        paso = next(p["id"] for p in self.c["pasos"] if p["sprint"] == "S02"
                    and p["dominio"]["fila"] == hecho["dominio"]["fila"])
        self.assertIn(paso, v["pasos_alterados"])
        self.assertEqual(v["codigo"], 4)


class TestOrigenCambiado(Base):
    def test_esc2_sc009_abrir_no_escribe_hasta_la_decision(self):
        antes = self.bytes_json()
        self.cambiar_s06()
        with self.assertRaises(encargo.EncargoError) as cm:
            encargo.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 4)
        self.assertIn("S06", str(cm.exception))
        self.assertEqual(self.bytes_json(), antes)
        c = encargo.abrir(self.raiz, fecha=fx.FECHA, autor="Auditor", motivo="la lista cambió y se acepta")
        ev = c["historial"][-1]
        self.assertEqual(ev["tipo"], "actualizacion_origen")
        self.assertEqual(sorted(ev["nuevo"]), ["S06"])
        self.assertEqual(c["estado_aprobacion"], "revisado")
        self.assertEqual(encargo.verificar(self.raiz)["codigo"], 0)

    def test_fr015_acciones_rechazadas_con_origen_cambiado(self):
        self.cambiar_s06()
        antes = self.bytes_json()
        p = self.c["pasos"][0]["id"]
        for fn, args in ((encargo.corregir, (p, "descripcion", "x", "m", "A")),
                         (encargo.excluir, (p, "m", "A")),
                         (encargo.condicionar, (p, "c", "m", "A")),
                         (encargo.anadir, ("d", "e", "s", "m", "A")),
                         (encargo.revisar, ("A", "m"))):
            with self.assertRaises(encargo.EncargoError) as cm:
                fn(self.raiz, *args)
            self.assertEqual(cm.exception.codigo, 4, fn.__name__)
        self.assertEqual(self.bytes_json(), antes)

    def test_paso_retirado_se_conserva_y_la_condicion_queda_en_el_historial(self):
        # reabrir con el vacío sintético y luego sin él: el paso del dominio deja de constar
        (self.raiz / encargo.ARCHIVO_JSON).unlink()
        with fx.con_vacios(fx.VACIO_COMPUERTA):
            c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        fila = fx.VACIO_COMPUERTA["dominio"]["fila"]
        paso = next(p for p in c["pasos"] if p["sprint"] == "S02" and p["dominio"]["fila"] == fila)
        with self.assertRaises(encargo.EncargoError) as cm:
            encargo.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 4)
        c = encargo.abrir(self.raiz, fecha=fx.FECHA, autor="Auditor", motivo="el vacío se resolvió")
        x = next(p for p in c["pasos"] if p["id"] == paso["id"])
        self.assertEqual(x["repetibilidad"], encargo.NO_REPETIBLE)
        self.assertIn(encargo.MARCA_RETIRADO, x["marcas"])
        ev = c["historial"][-1]
        self.assertEqual([r["id"] for r in ev["retirados"]], [paso["id"]])
        self.assertIn(paso["condiciones"][0]["id"], [k["id"] for k in ev["condiciones_resueltas"]])
        with self.assertRaises(encargo.EncargoError):
            encargo.incluir(self.raiz, paso["id"], "volver", "Auditor")
        d = encargo.entregar(self.raiz)
        self.assertIn(paso["id"], [e["paso"] for e in d["exclusiones"]])


class TestEntregar(Base):
    def test_esc3_esc4_fr012_fr015_entrega_completa(self):
        p = self.c["pasos"][0]["id"]
        encargo.excluir(self.raiz, p, "hoy no se repite", "Auditor", fx.FECHA)
        d = encargo.entregar(self.raiz)
        for k in ("producto", "integro", "estado", "cadena", "pasos", "resumen", "contados", "nota",
                  "condiciones", "exclusiones", "pasos_alterados", "codigo_verificacion"):
            self.assertIn(k, d)
        excluido = next(x for x in d["pasos"] if x["id"] == p)
        self.assertEqual(excluido["repetibilidad"], encargo.NO_REPETIBLE)
        self.assertEqual(d["exclusiones"], [{"paso": p, "motivo": "hoy no se repite", "autor": "Auditor",
                                             "fecha": fx.FECHA}])
        self.assertEqual(len(d["condiciones"]), d["contados"]["condiciones"])
        self.assertEqual(d["contados"]["no_repetibles"], 1)
        self.assertEqual(d["contados"]["repetibles"] + d["contados"]["condicionados"] + 1,
                         d["contados"]["pasos"])
        for s, x in d["cadena"].items():
            self.assertIn("firmado", x)
        self.assertTrue(d["integro"])
        json.dumps(d)  # legible por una herramienta ajena: JSON puro


if __name__ == "__main__":
    unittest.main()
