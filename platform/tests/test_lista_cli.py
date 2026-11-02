"""S06 — Contrato del subcomando `lista`: códigos de salida 0, 1, 2, 3 y 4 (contracts/cli-lista.md).
Insumos SINTÉTICOS (principio III): FIXTURE SINTÉTICO — no es el ejercicio."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import lista_fixtures as fx
from c4a import cli
from c4a import lista


class TestCliLista(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                codigo = cli.main(["lista", *argv, "--raiz", str(self.raiz)])
            except SystemExit as e:  # argparse: falta un argumento
                codigo = e.code
        self.salida = out.getvalue()
        return codigo

    def primera(self):
        return json.loads((self.raiz / lista.ARCHIVO_JSON).read_text(encoding="utf-8"))["filas"][0]["id"]

    def test_codigo_2_sin_perfil_o_sin_producto(self):
        fx.construir(self.raiz, perfil_json=False)
        self.assertEqual(self.main("abrir"), 2)
        self.assertFalse((self.raiz / lista.ARCHIVO_JSON).exists())
        self.assertEqual(self.main("verificar"), 2)
        self.assertEqual(self.main("entregar"), 2)

    def test_codigo_2_falta_un_argumento(self):
        fx.construir(self.raiz)
        self.assertEqual(self.main("abrir"), 0)
        self.assertEqual(self.main("anadir", "--control", "C", "--identificador", "X.1", "--justificacion", "j",
                                   "--motivo", "m", "--autor", "A"), 2)  # sin --fuente

    def test_flujo_completo_codigos_0_y_1(self):
        fx.construir(self.raiz)
        self.assertEqual(self.main("abrir", "--fecha", fx.FECHA), 0)
        fila = self.primera()
        self.assertEqual(self.main("corregir", "--fila", fila, "--campo", "justificacion", "--valor", "j",
                                   "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("corregir", "--fila", fila, "--campo", "justificacion", "--valor",
                                   "el control cumple", "--motivo", "m", "--autor", "A"), 1)
        self.assertEqual(self.main("descartar", "--fila", fila, "--motivo", "no aplica a este activo", "--autor", "A"), 0)
        self.assertEqual(self.main("recuperar", "--fila", fila, "--motivo", "se reevaluó", "--autor", "A"), 0)
        self.assertEqual(self.main("recuperar", "--fila", fila, "--motivo", "otra vez", "--autor", "A"), 1)
        self.assertEqual(self.main("anadir", "--control", "C", "--identificador", "X.1", "--justificacion", "j",
                                   "--fuente", "f", "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("revisar", "--autor", "A", "--motivo", "m"), 0)
        self.assertEqual(self.main("firmar", "--firmante", "A", "--motivo", "j"), 0)
        self.assertEqual(self.main("verificar"), 0)
        self.assertEqual(self.main("entregar", "--json"), 0)
        d = json.loads(self.salida)
        self.assertTrue(d["firmado"])
        self.assertEqual(d["contados"]["seleccionados"], len(d["controles"]))

    def test_codigo_3_huella(self):
        fx.construir(self.raiz)
        self.main("abrir")
        self.main("revisar", "--autor", "A", "--motivo", "m")
        self.main("firmar", "--firmante", "A", "--motivo", "j")
        fx.alterar(self.raiz / lista.ARCHIVO_JSON, posicion=40)
        self.assertEqual(self.main("verificar"), 3)

    def test_codigo_4_perfil_cambiado(self):
        fx.construir(self.raiz)
        self.main("abrir")
        self.main("revisar", "--autor", "A", "--motivo", "m")
        self.main("firmar", "--firmante", "A", "--motivo", "j")
        fx.cambiar_perfil(self.raiz)
        self.assertEqual(self.main("verificar"), 4)
        self.assertEqual(self.main("abrir"), 4)
        self.assertEqual(self.main("revisar", "--autor", "A", "--motivo", "m"), 4)


if __name__ == "__main__":
    unittest.main()
