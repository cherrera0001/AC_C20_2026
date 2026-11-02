"""S06 — US3: un control que requiere solicitud documental queda pendiente. Insumos SINTÉTICOS
(principio III): FIXTURE SINTÉTICO — no es el ejercicio. Cubre FR-006, SC-003, SC-008 (automática),
SC-011."""
import json
import re
import tempfile
import unittest
from pathlib import Path

import lista_fixtures as fx
from c4a import lista

ESTADOS = re.compile(r"\b(cumple|parcial|no-cumple|no-evaluado|no-aplica)\b", re.IGNORECASE)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz, incidente_tecnico=True)
        self.c = lista.abrir(self.raiz, fecha=fx.FECHA)

    def tearDown(self):
        self._tmp.cleanup()

    def fila(self, ident, contenido=None):
        return next(f for f in (contenido or self.c)["filas"] if f["identificador"] == ident)


class TestDocumental(Base):
    def test_esc1_documental_pendiente_con_nota_y_hecho(self):
        f = self.fila("17")
        self.assertEqual(f["estado_confirmacion"], lista.CONF_DOCUMENTAL)
        self.assertEqual(f["nota_documental"], lista.NOTA_DOCUMENTAL)
        self.assertTrue(f["anclajes"])
        t = (self.raiz / lista.ruta_ficha(f["id"])).read_text(encoding="utf-8")
        self.assertIn(lista.NOTA_DOCUMENTAL, t)
        self.assertIn(f["anclajes"][0]["id"], t)

    def test_sc011_todo_documental_seleccionado_queda_pendiente(self):
        catalogo = lista._catalogo()
        for f in self.c["filas"]:
            if catalogo[f["identificador"]].get("documental"):
                self.assertEqual(f["estado_confirmacion"], lista.CONF_DOCUMENTAL, f["identificador"])
            else:
                self.assertEqual(f["estado_confirmacion"], lista.CONF_CONFIRMADO, f["identificador"])

    def test_esc2_evidencia_documental_actualiza_con_historial(self):
        fid = self.fila("17")["id"]
        fx.aportar_documental(self.raiz)
        c = lista.abrir(self.raiz, fecha=fx.FECHA)
        f = self.fila("17", c)
        self.assertEqual((f["id"], f["estado_confirmacion"], f["nota_documental"]), (fid, lista.CONF_CONFIRMADO, None))
        ev = [e for e in c["historial"] if e["tipo"] == "actualizacion"]
        self.assertEqual(len(ev), 1)
        self.assertEqual((ev[0]["fila"], ev[0]["anterior"], ev[0]["nuevo"]),
                         (fid, lista.CONF_DOCUMENTAL, lista.CONF_CONFIRMADO))
        self.assertEqual(c["estado_aprobacion"], "borrador")  # la herramienta informa; no revisa
        lista.abrir(self.raiz, fecha=fx.FECHA)  # sin cambio no se repite la anotación
        c2 = json.loads((self.raiz / lista.ARCHIVO_JSON).read_text(encoding="utf-8"))
        self.assertEqual(len([e for e in c2["historial"] if e["tipo"] == "actualizacion"]), 1)

    def test_esc3_sin_estados_ni_pendiente_como_cubierto(self):
        for nombre in [lista.ARCHIVO_JSON, lista.ARCHIVO_MD] + [lista.ruta_ficha(f["id"]) for f in self.c["filas"]]:
            t = (self.raiz / nombre).read_text(encoding="utf-8")
            self.assertIsNone(ESTADOS.search(t), nombre)
            self.assertNotIn("cubierto", t.lower(), nombre)

    def test_esc4_sc008_pendientes_en_una_sola_seccion_con_conteo(self):
        sel = [f for f in self.c["filas"] if f["estado_aplicabilidad"] != "descartado"]
        pend = [f for f in sel if f["estado_confirmacion"] != lista.CONF_CONFIRMADO]
        vista = (self.raiz / lista.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertEqual(vista.count("## Pendientes ("), 1)
        self.assertIn(f"## Pendientes ({len(pend)})", vista)
        self.assertIn(f"{len(sel)} seleccionados · {len(pend)} «pendiente»", vista)
        bloque = vista.split("## Pendientes")[1].split("\n## ")[0]
        for f in pend:
            self.assertIn(f["id"], bloque)


if __name__ == "__main__":
    unittest.main()
