"""S10 — US3: un enlace que no verifica se conserva como pendiente hasta que el auditor
lo corrige o lo declara. Insumos: FIXTURE SINTÉTICO — no es el ejercicio (principio III)."""
import re
import tempfile
import unittest
from pathlib import Path

import cierre_fixtures as fx
from c4a import cierre

ESTADOS = re.compile(r"\b(cumple|parcial|no-cumple|no-evaluado|no-aplica)\b", re.IGNORECASE)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz)
        cierre.abrir(self.raiz, fecha=fx.FECHA)

    def tearDown(self):
        self._tmp.cleanup()

    def fila(self, id_):
        return next(e for e in cierre.cargar(self.raiz)["tabla"] if e["id"] == id_)


class TestPendientes(Base):
    def test_esc1_huella_que_no_corresponde_marcada_con_referencia_exacta(self):
        e = fx.entrada(self.raiz, "evidencia")
        fx.alterar(self.raiz / e["ficha"], 0)
        cierre.abrir(self.raiz)
        f = self.fila(e["id"])
        self.assertEqual(f["estado"], cierre.ENLACE_NO_VERIFICA)
        self.assertIn(e["ficha"], f["causa"])
        self.assertIn(e["huella_esperada"], f["causa"])

    def test_esc2_ficha_ilegible_marcada(self):
        e = fx.entrada(self.raiz, "ficha")
        ruta = self.raiz / e["ficha"]
        ruta.write_bytes(b"\xff\xfe\x00 bytes que no son texto")
        estado = cierre.recalcular(self.raiz, dict(e, huella_esperada=cierre.sha256_file(ruta)))
        self.assertEqual(estado["estado"], cierre.ENLACE_ILEGIBLE)
        self.assertIn("no se puede leer", estado["causa"])

    def test_referencia_sin_copia_queda_pendiente(self):
        e = dict(fx.entrada(self.raiz, "evidencia"), ficha="aportes/no-esta.txt", sin_copia=True)
        estado = cierre.recalcular(self.raiz, e)
        self.assertEqual(estado["estado"], cierre.ENLACE_PENDIENTE)
        self.assertIn("referencia sin copia", estado["causa"])

    def test_declarar_con_motivo(self):
        e = fx.entrada(self.raiz, "evidencia")
        fx.alterar(self.raiz / e["ficha"], 0)
        cierre.abrir(self.raiz)
        with self.assertRaises(cierre.CierreError):
            cierre.resolver(self.raiz, e["id"], "", "Auditor", fx.FECHA)
        r = cierre.resolver(self.raiz, e["id"], "el original se revisó en sala", "Auditor", fx.FECHA)
        self.assertEqual(r["estado"], cierre.ENLACE_DECLARADO)
        self.assertEqual(r["motivo"], "el original se revisó en sala")
        self.assertIn(e["ficha"], r["causa"])  # la causa original no se borra

    def test_corregir_exige_que_vuelva_a_verificar(self):
        e = fx.entrada(self.raiz, "evidencia")
        ruta = self.raiz / e["ficha"]
        original = ruta.read_bytes()
        fx.alterar(ruta, 0)
        cierre.abrir(self.raiz)
        with self.assertRaises(cierre.CierreError):
            cierre.resolver(self.raiz, e["id"], "restaurada", "Auditor", fx.FECHA, modo="corregir")
        ruta.write_bytes(original)
        r = cierre.resolver(self.raiz, e["id"], "copia restaurada desde la custodia", "Auditor", fx.FECHA, modo="corregir")
        self.assertEqual(r["estado"], cierre.ENLACE_VERIFICA)
        self.assertTrue(r["corregido"])

    def test_nada_que_resolver_en_un_enlace_sano(self):
        e = fx.entrada(self.raiz, "ficha")
        for modo in cierre.MODOS_RESOLUCION:
            with self.assertRaises(cierre.CierreError):
                cierre.resolver(self.raiz, e["id"], "m", "Auditor", fx.FECHA, modo=modo)

    def test_esc3_sc003_ningun_estado_de_cumplimiento_ni_pendiente_como_verificado(self):
        e = fx.entrada(self.raiz, "evidencia")
        fx.alterar(self.raiz / e["ficha"], 0)
        cierre.abrir(self.raiz)
        cierre.resolver(self.raiz, e["id"], "declarado", "Auditor", fx.FECHA)
        c = cierre.cargar(self.raiz)
        self.assertNotEqual(self.fila(e["id"])["estado"], cierre.ENLACE_VERIFICA)
        for ruta in (self.raiz / cierre.ARCHIVO_JSON, self.raiz / cierre.ARCHIVO_MD):
            t = ruta.read_text(encoding="utf-8")
            self.assertIsNone(ESTADOS.search(t), ruta)
            self.assertNotRegex(t, r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
            self.assertNotRegex(t, r"(?i)\bpuertos?\s*:?\s*\d{1,5}\b")
            self.assertNotRegex(t, r"(?i)\b(password|passwd|contraseña|token|secret)\s*[=:]")
            self.assertNotRegex(t, r"[A-Za-z0-9._%+-]{2,}@[A-Za-z0-9.-]+\.[a-z]{2,}")
        self.assertEqual(c["conteos"]["declarados"], 1)

    def test_esc4_resumen_unico_con_conteos_por_estado(self):
        tabla = cierre.cargar(self.raiz)["tabla"]
        evid = [e for e in tabla if e["tipo"] == "evidencia"][:2]
        originales = {e["id"]: (self.raiz / e["ficha"]).read_bytes() for e in evid}
        for e in evid:
            fx.alterar(self.raiz / e["ficha"], 0)
        cierre.abrir(self.raiz)
        cierre.resolver(self.raiz, evid[0]["id"], "declarado", "Auditor", fx.FECHA)
        (self.raiz / evid[1]["ficha"]).write_bytes(originales[evid[1]["id"]])
        cierre.resolver(self.raiz, evid[1]["id"], "restaurada", "Auditor", fx.FECHA, modo="corregir")
        c = cierre.cargar(self.raiz)["conteos"]
        self.assertEqual((c["declarados"], c["corregidos"]), (1, 1))
        self.assertEqual(c["verifican"], c["entradas"] - 1)
        md = (self.raiz / cierre.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertEqual(md.count("Resumen del recorrido preparado:"), 1)
        self.assertIn(f"{c['verifican']} verifican · 1 corregidas · 1 declaradas", md)


if __name__ == "__main__":
    unittest.main()
