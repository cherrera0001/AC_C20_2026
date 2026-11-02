"""S07 — códigos de salida de `encargo` (contracts/cli-encargo.md). FIXTURE SINTÉTICO — no es el
ejercicio (principio III)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import encargo_fixtures as fx
from c4a import cli
from c4a import encargo
from c4a import lista


class TestCliEncargo(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def main(self, *argv):
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida), contextlib.redirect_stderr(io.StringIO()):
            codigo = cli.main(["encargo", *argv, "--raiz", str(self.raiz)])
        self.salida = salida.getvalue()
        return codigo

    def test_codigos_0_1_2_3_4(self):
        fx.construir(self.raiz, completo=False)
        self.assertEqual(self.main("abrir"), 2)
        self.assertEqual(self.main("verificar"), 2)
        fx.construir(self.raiz)
        self.assertEqual(self.main("abrir", "--fecha", fx.FECHA), 0)
        c = json.loads((self.raiz / encargo.ARCHIVO_JSON).read_text(encoding="utf-8"))
        p = c["pasos"][0]["id"]
        self.assertEqual(self.main("corregir", "--paso", p, "--campo", "descripcion", "--valor", "texto nuevo",
                                   "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("corregir", "--paso", p, "--campo", "descripcion", "--valor", "el activo cumple",
                                   "--motivo", "m", "--autor", "A"), 1)
        self.assertEqual(self.main("condicionar", "--paso", p, "--condicion", "con el responsable",
                                   "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("anadir", "--descripcion", "Paso a mano", "--entrada", "e", "--salida", "s",
                                   "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("excluir", "--paso", p, "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("incluir", "--paso", p, "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("revisar", "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("verificar"), 0)
        self.assertEqual(self.main("entregar", "--json"), 0)
        self.assertIn("condiciones", json.loads(self.salida))
        # origen cambiado: verificar 4, abrir 4 sin decisión, 0 con decisión
        ruta = self.raiz / lista.ARCHIVO_JSON
        ruta.write_bytes(ruta.read_bytes() + b"\n")
        self.assertEqual(self.main("verificar"), 4)
        self.assertEqual(self.main("abrir"), 4)
        self.assertEqual(self.main("abrir", "--autor", "A", "--motivo", "se acepta el cambio"), 0)
        # integridad rota: 3
        j = self.raiz / encargo.ARCHIVO_JSON
        datos = bytearray(j.read_bytes())
        datos[10] ^= 0x01
        j.write_bytes(bytes(datos))
        self.assertEqual(self.main("verificar"), 3)


if __name__ == "__main__":
    unittest.main()
