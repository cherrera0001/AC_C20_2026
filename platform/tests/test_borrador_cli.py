"""S09 — Contrato del subcomando `borrador`: códigos 0, 1, 2, 3 y 4 (contracts/cli-borrador.md).
Insumos: FIXTURE SINTÉTICO — no es el ejercicio (principio III)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import borrador_fixtures as fx
from c4a import borrador, cli


class TestCliBorrador(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                codigo = cli.main(["borrador", *argv, "--raiz", str(self.raiz)])
            except SystemExit as e:  # argparse: falta un argumento
                codigo = e.code
        self.salida, self.error = out.getvalue(), err.getvalue()
        return codigo

    def test_codigo_2_sin_frases_ni_producto(self):
        fx.construir(self.raiz, frases_json=False)
        self.assertEqual(self.main("abrir"), 2)
        self.assertFalse((self.raiz / borrador.ARCHIVO_JSON).exists())
        self.assertEqual(self.main("verificar"), 2)
        self.assertEqual(self.main("entregar"), 2)

    def test_codigo_2_falta_un_argumento(self):
        fx.construir(self.raiz)
        self.assertEqual(self.main("abrir"), 0)
        self.assertEqual(self.main("corregir", "--seccion", "resumen", "--valor", "x", "--autor", "A"), 2)

    def test_codigos_0_y_1_flujo_completo(self):
        fx.construir(self.raiz)
        self.assertEqual(self.main("abrir", "--fecha", fx.FECHA), 0)
        self.assertIn("6 secciones", self.salida)
        self.assertEqual(self.main("firmar", "--firmante", "A", "--motivo", "m"), 1)
        texto = next(s for s in borrador.cargar(self.raiz)["secciones"] if s["nombre"] == "resumen")["contenido"]
        self.assertEqual(self.main("corregir", "--seccion", "resumen", "--valor", texto + " cumple",
                                   "--motivo", "m", "--autor", "A"), 1)
        self.assertEqual(self.main("corregir", "--seccion", "resumen", "--valor", texto + " Nota.",
                                   "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("agregar", "--titulo", "Contexto", "--valor", "Aporte.",
                                   "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("revisar", "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("firmar", "--firmante", "A", "--motivo", "m"), 0)
        self.assertIn("compuerta", self.salida)
        self.assertEqual(self.main("verificar"), 0)
        self.assertEqual(self.main("entregar", "--json"), 0)
        d = json.loads(self.salida)
        self.assertTrue(d["firmado"])
        self.assertEqual(self.main("entregar"), 0)
        self.assertIn("para S10", self.salida)

    def test_codigo_3_huella_o_enlace(self):
        fx.construir(self.raiz, firmado=True)
        ev = next(e for e in borrador.cargar(self.raiz)["enlaces"] if e["tipo"] == "evidencia")
        fx.alterar(self.raiz / ev["ficha"], 0)
        self.assertEqual(self.main("verificar"), 3)
        self.assertIn(ev["ficha"], self.salida)

    def test_codigo_4_origen_cambiado(self):
        fx.construir(self.raiz, firmado=True)
        fx.cambiar_frases(self.raiz)
        self.assertEqual(self.main("abrir"), 4)
        self.assertEqual(self.main("revisar", "--motivo", "m", "--autor", "A"), 4)
        self.assertEqual(self.main("verificar"), 4)
        self.assertEqual(self.main("abrir", "--autor", "A", "--motivo", "rehacer tras el cambio"), 0)


if __name__ == "__main__":
    unittest.main()
