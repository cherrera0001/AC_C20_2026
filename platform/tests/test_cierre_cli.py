"""S10 — Contrato del subcomando `cierre`: códigos 0, 1, 2, 3, 4 y 5 (contracts/cli-cierre.md).
Insumos: FIXTURE SINTÉTICO — no es el ejercicio (principio III)."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import borrador_fixtures as bfx
import cierre_fixtures as fx
from c4a import borrador, cierre, cli


class TestCliCierre(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                codigo = cli.main(["cierre", *argv, "--raiz", str(self.raiz)])
            except SystemExit as e:
                codigo = e.code
        self.salida, self.error = out.getvalue(), err.getvalue()
        return codigo

    def test_codigo_2_y_5(self):
        fx.construir(self.raiz, borrador_json=False)
        self.assertEqual(self.main("abrir"), 2)
        self.assertEqual(self.main("verificar"), 2)
        borrador.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(self.main("abrir"), 5)
        self.assertFalse((self.raiz / cierre.ARCHIVO_JSON).exists())

    def test_codigo_2_falta_un_argumento(self):
        fx.construir(self.raiz)
        self.assertEqual(self.main("abrir"), 0)
        self.assertEqual(self.main("registrar", "--tercero", "T", "--observaciones", "o"), 2)

    def test_flujo_completo_0_y_reglas_1(self):
        fx.construir(self.raiz)
        self.assertEqual(self.main("abrir", "--fecha", fx.FECHA), 0)
        self.assertIn("decisión del dueño", self.salida)
        e = fx.entrada(self.raiz, "evidencia")
        self.assertEqual(self.main("firmar", "--firmante", "A", "--motivo", "m"), 1)
        self.assertEqual(self.main("corregir", "--entrada", e["id"], "--valor", "sin anclas",
                                   "--motivo", "m", "--autor", "A"), 1)
        self.assertEqual(self.main("corregir", "--entrada", e["id"], "--valor", e["afirmacion"] + " (x)",
                                   "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("corregir", "--entrada", e["id"], "--campo", "seccion", "--valor", "anexo",
                                   "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("concluir", "--texto", "Lectura del auditor.", "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("resolver", "--entrada", e["id"], "--motivo", "m", "--autor", "A"), 1)
        self.assertEqual(self.main("registrar", "--tercero", "T", "--recorridos", "1", "--verificados", "1",
                                   "--observaciones", "o"), 1)
        self.assertEqual(self.main("revisar", "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("firmar", "--firmante", "A", "--motivo", "m"), 0)
        self.assertIn("decisión del dueño", self.salida)
        self.assertEqual(self.main("verificar"), 0)
        self.assertEqual(self.main("registrar", "--tercero", "Revisor", "--recorridos", "3", "--verificados", "2",
                                   "--no-verifica", e["id"], "--entendido", "si", "--observaciones", "muestra"), 0)
        self.assertIn("1 discrepancias", self.salida)
        self.assertEqual(self.main("verificar"), 0)

    def test_codigo_3_enlace_sin_resolver_y_declaracion(self):
        fx.construir(self.raiz)
        self.assertEqual(self.main("abrir"), 0)
        e = fx.entrada(self.raiz, "evidencia")
        fx.alterar(self.raiz / e["ficha"], 0)
        self.assertEqual(self.main("verificar"), 3)
        self.assertIn(e["ficha"], self.salida)
        self.assertEqual(self.main("abrir"), 0)
        self.assertEqual(self.main("resolver", "--entrada", e["id"], "--motivo", "declarado", "--autor", "A"), 0)
        self.assertEqual(self.main("verificar"), 0)

    def test_codigo_4_origen_cambiado(self):
        fx.construir(self.raiz)
        self.assertEqual(self.main("abrir"), 0)
        fx.firmar_cierre(self.raiz)
        bfx.cambiar_frases(self.raiz)
        borrador.abrir(self.raiz, autor="A", motivo="frases corregidas")
        self.assertEqual(self.main("abrir"), 4)
        self.assertEqual(self.main("revisar", "--motivo", "m", "--autor", "A"), 4)
        self.assertEqual(self.main("verificar"), 4)
        # el borrador rehecho no está firmado: rehacer el cierre exige firmarlo antes (5)
        self.assertEqual(self.main("abrir", "--autor", "A", "--motivo", "rehacer"), 5)


if __name__ == "__main__":
    unittest.main()
