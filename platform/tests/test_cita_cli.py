"""S04 — Contrato del subcomando `cita`: códigos de salida 0, 1, 2, 3 y 4 (contracts/cli-cita.md).
Insumos SINTÉTICOS (principio III)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import cita_s04_fixtures as fx
from c4a import cita
from c4a import cli


class TestCliCita(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            codigo = cli.main(["cita", *argv, "--raiz", str(self.raiz)])
        self.salida = out.getvalue()
        return codigo

    def primera(self):
        return json.loads((self.raiz / cita.ARCHIVO_JSON).read_text(encoding="utf-8"))["citas"][0]["id"]

    def test_codigo_2_sin_entrega_de_s03(self):
        fx.construir(self.raiz, enunciado_json=False)
        self.assertEqual(self.main("abrir"), 2)
        self.assertFalse((self.raiz / cita.ARCHIVO_JSON).exists())
        self.assertEqual(self.main("verificar"), 2)
        self.assertEqual(self.main("entregar"), 2)

    def test_codigo_2_falta_un_argumento(self):
        fx.construir(self.raiz)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
            cli.main(["cita", "corregir", "--raiz", str(self.raiz), "--cita", "C-0000000000"])
        self.assertEqual(cm.exception.code, 2)

    def test_flujo_codigos_0_1_y_3(self):
        fx.construir(self.raiz)
        self.assertEqual(self.main("abrir", "--fecha", fx.FECHA), 0)
        self.assertIn("citas", self.salida)
        x = self.primera()
        self.assertEqual(self.main("firmar", "--firmante", "A", "--motivo", "sin revisar"), 1)
        self.assertEqual(self.main("corregir", "--cita", "C-0000000000", "--campo", "fundamento",
                                   "--valor", "f", "--motivo", "m", "--autor", "A"), 1)
        self.assertEqual(self.main("corregir", "--cita", x, "--campo", "fundamento", "--valor", "f",
                                   "--motivo", "el control cumple", "--autor", "A"), 1)
        self.assertEqual(self.main("corregir", "--cita", x, "--campo", "marco", "--valor", cita.MARCO_CIS,
                                   "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("corregir", "--cita", x, "--campo", "control", "--valor", "3",
                                   "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("corregir", "--cita", x, "--campo", "fuente", "--valor", "guía",
                                   "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("agregar", "--cita", x, "--marco", "Otro marco", "--control", "Z-1",
                                   "--fundamento", "f", "--fuente", "fuente declarada", "--motivo", "m",
                                   "--autor", "A"), 0)
        self.assertEqual(self.main("descartar", "--cita", x, "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("descartar", "--cita", x, "--motivo", "m", "--autor", "A"), 1)
        self.assertEqual(self.main("restablecer", "--cita", x, "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("revisar", "--autor", "A", "--motivo", "m"), 0)
        self.assertEqual(self.main("firmar", "--firmante", "A", "--motivo", "firma sintética"), 0)
        self.assertEqual(self.main("verificar"), 0)
        self.assertIn("firmado", self.salida)
        self.assertEqual(self.main("entregar"), 0)
        self.assertEqual(self.main("entregar", "--json"), 0)
        d = json.loads(self.salida)
        self.assertTrue(d["firmado"])
        self.assertEqual(len(d["citas"]), fx.R_FIXTURE)
        fx.alterar(self.raiz / cita.ARCHIVO_JSON, 40)
        self.assertEqual(self.main("verificar"), 3)

    def test_codigo_4_entrega_cambiada(self):
        fx.construir(self.raiz)
        self.assertEqual(self.main("abrir", "--fecha", fx.FECHA), 0)
        self.assertEqual(self.main("revisar", "--autor", "A", "--motivo", "m"), 0)
        self.assertEqual(self.main("firmar", "--firmante", "A", "--motivo", "firma"), 0)
        fx.cambiar_entrega(self.raiz)
        antes = (self.raiz / cita.ARCHIVO_JSON).read_bytes()
        self.assertEqual(self.main("abrir"), 4)
        self.assertEqual(self.main("corregir", "--cita", self.primera(), "--campo", "fundamento",
                                   "--valor", "f", "--motivo", "m", "--autor", "A"), 4)
        self.assertEqual(self.main("verificar"), 4)
        self.assertEqual(antes, (self.raiz / cita.ARCHIVO_JSON).read_bytes())


if __name__ == "__main__":
    unittest.main()
