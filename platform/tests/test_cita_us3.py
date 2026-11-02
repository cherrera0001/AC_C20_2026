"""S04 US3 — Un identificador no consta y la fila se conserva. Insumos SINTÉTICOS (principio III)."""
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import cita_s04_fixtures as fx
from c4a import cita

ESTADOS = re.compile(r"(?i)\b(cumple|parcial|no-cumple|no-evaluado|no-aplica)\b")


def catalogos_vacios():
    return [{"marco": m, "fuente": "catálogo sintético vacío", "controles": [], "aviso": None}
            for m in cita.MARCOS_CONSTITUCION]


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz)

    def tearDown(self):
        self._tmp.cleanup()

    def leer(self):
        return json.loads((self.raiz / cita.ARCHIVO_JSON).read_text(encoding="utf-8"))

    def generados(self):
        h = self.raiz / "03_hallazgos"
        return sorted(list(h.glob("citas_s04.*")) + list(h.glob("cita-*.md")))


class TestPendiente(Base):
    def test_esc1_sin_base_queda_pendiente_y_vigente(self):
        with mock.patch.object(cita, "_catalogos", catalogos_vacios):
            c = cita.abrir(self.raiz, fecha=fx.FECHA)
            d = cita.entregar(self.raiz)
        self.assertEqual(len(c["citas"]), fx.R_FIXTURE)
        for x in c["citas"]:
            self.assertIsNone(x["control"])
            self.assertEqual(x["identificador"]["estado"], cita.PENDIENTE)
            self.assertTrue(x["fundamento"].strip())
            self.assertEqual(x["marcas"], [])
        self.assertEqual(len(d["citas"]), fx.R_FIXTURE)
        self.assertEqual(d["pendientes"], fx.R_FIXTURE)

    def test_esc2_t023_fuente_declarada_no_confirma_sin_base(self):
        with mock.patch.object(cita, "_catalogos", catalogos_vacios):
            c = cita.abrir(self.raiz, fecha=fx.FECHA)
            x = c["citas"][0]["id"]
            n = cita.corregir(self.raiz, x, "marco", cita.MARCO_ISO, "marco elegido", "Auditor", fx.FECHA)
            n = cita.corregir(self.raiz, x, "control", "A.5.99", "identificador del auditor", "Auditor", fx.FECHA)
            n = cita.corregir(self.raiz, x, "fuente", "guía del curso, sección sintética", "fuente aportada",
                              "Auditor", fx.FECHA)
        self.assertEqual(n["identificador"], {"estado": cita.PENDIENTE,
                                              "fuente": "guía del curso, sección sintética"})
        corr = n["correcciones"][-1]
        self.assertEqual((corr["campo"], corr["autor"], corr["fecha"], corr["anterior"]),
                         ("fuente", "Auditor", fx.FECHA, None))
        with self.assertRaises(cita.CitaError):
            cita.corregir(self.raiz, x, "fuente", "otra", "", "Auditor", fx.FECHA)
        # con el catálogo real, un control que consta pasa a «confirmado» y conserva la fuente del auditor
        ident = next(c for c in cita._catalogos() if c["marco"] == cita.MARCO_ISO)["controles"][0][0]
        n = cita.corregir(self.raiz, x, "control", ident, "consta en el catálogo", "Auditor", fx.FECHA)
        self.assertEqual(n["identificador"]["estado"], cita.CONFIRMADO)
        self.assertEqual(n["identificador"]["fuente"], "guía del curso, sección sintética")

    def test_esc3_sc003_archivos_sin_estados_de_cumplimiento(self):
        with mock.patch.object(cita, "_catalogos", catalogos_vacios):
            cita.abrir(self.raiz, fecha=fx.FECHA)
        cita.abrir(self.raiz, fecha=fx.FECHA)
        archivos = self.generados()
        self.assertGreater(len(archivos), 2)
        for p in archivos:
            t = p.read_text(encoding="utf-8")
            self.assertIsNone(ESTADOS.search(t), p.name)
            self.assertNotIn("sin hallazgos", t.lower())
            self.assertNotIn("es prueba de incumplimiento", t.lower())

    def test_esc4_sc008_pendientes_en_una_sola_seccion_con_conteo(self):
        with mock.patch.object(cita, "_catalogos", catalogos_vacios):
            c = cita.abrir(self.raiz, fecha=fx.FECHA)
            md = (self.raiz / cita.ARCHIVO_MD).read_text(encoding="utf-8")
        pendientes = [x for x in c["citas"] if x["identificador"]["estado"] == cita.PENDIENTE]
        secciones = re.findall(r"^## Identificadores pendientes de confirmar \((\d+)\)$", md, re.M)
        self.assertEqual(secciones, [str(len(pendientes))])
        self.assertIn(f"{len(c['citas'])} citas · {len(pendientes)} citas pendientes de confirmar", md)
        bloque = md.split("## Identificadores pendientes de confirmar")[1].split("\n## ")[0]
        for x in pendientes:
            self.assertIn(x["id"], bloque)

    def test_sc008_sin_pendientes_la_seccion_existe_con_cero(self):
        c = cita.abrir(self.raiz, fecha=fx.FECHA)
        md = (self.raiz / cita.ARCHIVO_MD).read_text(encoding="utf-8")
        n = sum(1 for x in c["citas"] if x["identificador"]["estado"] == cita.PENDIENTE)
        self.assertRegex(md, rf"(?m)^## Identificadores pendientes de confirmar \({n}\)$")

    def test_identificador_que_deja_de_constar_pasa_a_pendiente(self):
        c = cita.abrir(self.raiz, fecha=fx.FECHA)
        confirmadas = [x for x in c["citas"] if x["identificador"]["estado"] == cita.CONFIRMADO]
        self.assertTrue(confirmadas)
        x = confirmadas[0]
        with mock.patch.object(cita, "_catalogos", catalogos_vacios):
            v = cita.verificar(self.raiz)
            self.assertIn(x["id"], v["identificadores_sin_base"])
            c2 = cita.abrir(self.raiz, fecha=fx.FECHA)
        y = next(z for z in c2["citas"] if z["id"] == x["id"])
        self.assertEqual(y["identificador"]["estado"], cita.PENDIENTE)
        self.assertEqual(len(c2["citas"]), len(c["citas"]))  # la fila se conserva
        self.assertTrue(any(x["id"] in a and "dejó de constar" in a for a in c2["avisos"]))
        ev = next(e for e in c2["historial"] if e.get("cita") == x["id"])
        self.assertEqual((ev["tipo"], ev["cita"], ev["nuevo"]), ("propuesta", x["id"], cita.PENDIENTE))
        self.assertIn(x["control"], ev["anterior"])
        self.assertEqual(c2["estado_aprobacion"], "borrador")  # no es una revisión del auditor
        with mock.patch.object(cita, "_catalogos", catalogos_vacios):
            c3 = cita.abrir(self.raiz, fecha=fx.FECHA)  # no se anota dos veces
        self.assertEqual(c3["historial"], c2["historial"])


if __name__ == "__main__":
    unittest.main()
