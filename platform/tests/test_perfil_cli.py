"""S05 — Contrato del subcomando `perfil`: códigos de salida 0, 1, 2, 3 y 4 (contracts/cli-perfil.md).
Insumos SINTÉTICOS (principio III): FIXTURE SINTÉTICO — no es el ejercicio."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import perfil_fixtures as fx
from c4a import cli
from c4a import perfil


class TestCliPerfil(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                codigo = cli.main(["perfil", *argv, "--raiz", str(self.raiz)])
            except SystemExit as e:  # argparse: falta un argumento
                codigo = e.code
        self.salida = out.getvalue()
        return codigo

    def test_codigo_2_sin_cita_o_sin_producto(self):
        fx.construir(self.raiz, cita_json=False)
        self.assertEqual(self.main("abrir"), 2)
        self.assertFalse((self.raiz / perfil.ARCHIVO_JSON).exists())
        self.assertEqual(self.main("verificar"), 2)
        self.assertEqual(self.main("entregar"), 2)

    def test_codigo_2_falta_un_argumento(self):
        fx.construir(self.raiz)
        self.assertEqual(self.main("abrir"), 0)
        self.assertEqual(self.main("corregir", "--funcion", "Proteger", "--campo", "sintesis", "--valor", "x"), 2)

    def test_flujo_completo_codigos_0_y_1(self):
        fx.construir(self.raiz)
        self.assertEqual(self.main("abrir", "--fecha", fx.FECHA), 0)
        cid = fx.cita_por_condicion(self.raiz, fx.AFIRMACION_RED)
        self.assertEqual(self.main("asignar", "--cita", cid, "--funcion", "Detectar", "--motivo", "m",
                                   "--autor", "A"), 0)
        self.assertEqual(self.main("asignar", "--cita", cid, "--funcion", "Identificar", "--adicional",
                                   "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("asignar", "--cita", cid, "--motivo", "sin función", "--autor", "A"), 0)
        self.assertEqual(self.main("corregir", "--funcion", "Proteger", "--campo", "sintesis", "--valor",
                                   "queda parcial", "--motivo", "m", "--autor", "A"), 1)
        self.assertEqual(self.main("firmar", "--firmante", "A", "--motivo", "j"), 1)  # síntesis incompletas
        for f in perfil.FUNCIONES:
            self.assertEqual(self.main("corregir", "--funcion", f, "--campo", "sintesis", "--valor", f"Lectura {f}",
                                       "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("revisar", "--autor", "A", "--motivo", "m"), 0)
        self.assertEqual(self.main("firmar", "--firmante", "A", "--motivo", "j"), 0)
        self.assertEqual(self.main("verificar"), 0)
        self.assertEqual(self.main("entregar", "--json"), 0)
        d = json.loads(self.salida)
        self.assertTrue(d["firmado"])
        self.assertEqual(len(d["secciones"]), 6)

    def test_codigo_3_huella(self):
        fx.construir(self.raiz)
        self.main("abrir")
        fx.completar_y_firmar(self.raiz)
        fx.alterar(self.raiz / perfil.ARCHIVO_JSON, posicion=40)
        self.assertEqual(self.main("verificar"), 3)

    def test_codigo_4_cita_cambiada(self):
        fx.construir(self.raiz)
        self.main("abrir")
        fx.completar_y_firmar(self.raiz)
        fx.cambiar_cita(self.raiz)
        self.assertEqual(self.main("verificar"), 4)
        self.assertEqual(self.main("abrir"), 4)
        self.assertEqual(self.main("revisar", "--autor", "A", "--motivo", "m"), 4)


if __name__ == "__main__":
    unittest.main()
