"""S08 — códigos de salida de `frases` (contracts/cli-frases.md). FIXTURE SINTÉTICO — no es el
ejercicio (principio III)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import frases_fixtures as fx
from c4a import alcance
from c4a import cli
from c4a import encargo
from c4a import frases


class TestCliFrases(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def main(self, *argv):
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida), contextlib.redirect_stderr(io.StringIO()):
            codigo = cli.main(["frases", *argv, "--raiz", str(self.raiz)])
        self.salida = salida.getvalue()
        return codigo

    def test_codigos_0_1_2_3_4(self):
        fx.construir(self.raiz, encargo_json=False)
        self.assertEqual(self.main("abrir"), 2)
        self.assertEqual(self.main("verificar"), 2)
        fx.construir(self.raiz)
        self.assertEqual(self.main("abrir", "--fecha", fx.FECHA), 0)
        g = json.loads((self.raiz / frases.ARCHIVO_JSON).read_text(encoding="utf-8"))["frases"]["gerencia"]["texto"]
        self.assertEqual(self.main("corregir", "--frase", "gerencia", "--valor", g.replace("3 riesgos", "1 riesgos"),
                                   "--motivo", "m", "--autor", "A"), 1)
        self.assertEqual(self.main("firmar", "--firmante", "A", "--motivo", "m"), 1)  # desde borrador
        self.assertEqual(self.main("corregir", "--frase", "gerencia", "--valor", g + " Versión del auditor.",
                                   "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("revisar", "--motivo", "m", "--autor", "A"), 0)
        self.assertEqual(self.main("firmar", "--firmante", "A", "--motivo", "m"), 0)
        self.assertEqual(self.main("verificar"), 0)
        self.assertEqual(self.main("entregar", "--json"), 0)
        self.assertTrue(json.loads(self.salida)["firmado"])
        # encargo cambiado con frases firmadas: abrir 4
        p = encargo.cargar(self.raiz)["pasos"][0]["id"]
        encargo.corregir(self.raiz, p, "descripcion", "otra redacción", "m", "A", fx.FECHA)
        self.assertEqual(self.main("abrir"), 4)
        self.assertEqual(self.main("verificar"), 4)
        # inconsistencia o byte alterado: 3
        c = json.loads((self.raiz / frases.ARCHIVO_JSON).read_text(encoding="utf-8"))
        c["frases"]["tecnica"]["texto"] = c["frases"]["tecnica"]["texto"].replace("3 riesgos", "7 riesgos")
        (self.raiz / frases.ARCHIVO_JSON).write_bytes(alcance.serializar(c))
        self.assertEqual(self.main("verificar"), 3)
        self.assertEqual(self.main("entregar"), 3)


if __name__ == "__main__":
    unittest.main()
