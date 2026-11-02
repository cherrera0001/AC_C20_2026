"""Issue #23: registro de custodia append-only verificable y cifrado delegado (simulado)."""
import json
import tempfile
import unittest
from pathlib import Path

from c4a import custodia
from c4a.util import sha256_file

H = "a" * 64


class TestRegistroCustodia(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / "evidence"

    def tearDown(self):
        self.tmp.cleanup()

    def _tres(self):
        custodia.registrar(self.dir, quien="rol-a", accion="recolectar", objeto="RUN-1/SHA256SUMS.txt", sha256=H)
        custodia.registrar(self.dir, quien="rol-b", accion="verificar", objeto="RUN-1/SHA256SUMS.txt", sha256=H)
        custodia.registrar(self.dir, quien="rol-a", accion="entregar", objeto="RUN-1/SHA256SUMS.txt", sha256=H,
                           detalle="a tercero revisor")

    def test_quien_cuando_que_hash_accion_y_cadena(self):
        self._tres()
        es = custodia.leer(self.dir)
        self.assertEqual([e["n"] for e in es], [1, 2, 3])
        for e in es:
            for campo in ("quien", "fecha", "objeto", "sha256", "accion", "previa", "huella"):
                self.assertTrue(e[campo], campo)
        self.assertEqual(es[0]["previa"], custodia.CERO)
        self.assertEqual(es[1]["previa"], es[0]["huella"])
        v = custodia.verificar(self.dir)
        self.assertEqual(v["estado"], "integra")
        self.assertEqual(v["ultima_huella"], es[-1]["huella"])

    def test_append_only_no_reescribe(self):
        self._tres()
        antes = custodia.ruta_registro(self.dir).read_bytes()
        custodia.registrar(self.dir, quien="rol-c", accion="transferir", objeto="RUN-1/SHA256SUMS.txt", sha256=H)
        despues = custodia.ruta_registro(self.dir).read_bytes()
        self.assertTrue(despues.startswith(antes))

    def test_alteracion_borrado_y_reorden_se_detectan(self):
        self._tres()
        p = custodia.ruta_registro(self.dir)
        lineas = p.read_bytes().decode("utf-8").splitlines()
        # alterar quién en la entrada 2
        e = json.loads(lineas[1]); e["quien"] = "otro"
        p.write_bytes(("\n".join([lineas[0], json.dumps(e, ensure_ascii=False, sort_keys=True), lineas[2]]) + "\n").encode())
        self.assertEqual(custodia.verificar(self.dir)["estado"], "alterada")
        # borrar la entrada intermedia
        p.write_bytes(("\n".join([lineas[0], lineas[2]]) + "\n").encode())
        self.assertEqual(custodia.verificar(self.dir)["estado"], "alterada")
        # reordenar
        p.write_bytes(("\n".join([lineas[1], lineas[0], lineas[2]]) + "\n").encode())
        self.assertEqual(custodia.verificar(self.dir)["estado"], "alterada")

    def test_objeto_cambiado_se_detecta(self):
        obj = self.dir / "RUN-1" / "x.txt"
        obj.parent.mkdir(parents=True)
        obj.write_bytes(b"uno")
        custodia.registrar(self.dir, quien="rol", accion="recolectar", objeto="RUN-1/x.txt", sha256=sha256_file(obj))
        self.assertEqual(custodia.verificar(self.dir, comprobar_objetos=True)["estado"], "integra")
        obj.write_bytes(b"dos")
        self.assertEqual(custodia.verificar(self.dir, comprobar_objetos=True)["estado"], "alterada")

    def test_rechazos_sin_inventar(self):
        with self.assertRaises(custodia.CustodiaError):
            custodia.registrar(self.dir, quien="", accion="recolectar", objeto="o", sha256=H)
        with self.assertRaises(custodia.CustodiaError):
            custodia.registrar(self.dir, quien="r", accion="borrar", objeto="o", sha256=H)
        with self.assertRaises(custodia.CustodiaError):
            custodia.registrar(self.dir, quien="r", accion="recolectar", objeto="o", sha256="")
        with self.assertRaises(custodia.CustodiaError):
            custodia.registrar(self.dir, quien="r", accion="recolectar", objeto="o", sha256="xyz")
        # parar no se refiere a bytes: va sin hash
        custodia.registrar(self.dir, quien="r", accion="parar", objeto=".c4a/red/STOP", detalle="m")


class TestCifradoDelegado(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / "evidence"
        self.dir.mkdir()
        self.claro = self.dir / "RUN-1" / "crudo.txt"
        self.claro.parent.mkdir()
        self.claro.write_bytes(b"crudo sintetico")

    def tearDown(self):
        self.tmp.cleanup()

    def test_sin_herramienta_se_rechaza_sin_cifrado_propio(self):
        with self.assertRaises(custodia.CustodiaError) as cm:
            custodia.cifrar(self.dir, self.claro, herramienta="age", destinatarios=["age1sintetico"],
                            quien="rol", disponible=lambda _n: None,
                            ejecutor=lambda _c: self.fail("no debe ejecutar"))
        self.assertIn("no está instalada", str(cm.exception))
        self.assertEqual(custodia.leer(self.dir), [])

    def test_sin_destinatario_se_rechaza(self):
        with self.assertRaises(custodia.CustodiaError):
            custodia.cifrar(self.dir, self.claro, herramienta="age", destinatarios=[], quien="rol",
                            disponible=lambda n: n)

    def test_con_ejecutor_simulado_registra_ambos_hashes(self):
        llamadas = []

        class R:
            returncode = 0

        def simulado(cmd):
            llamadas.append(list(cmd))
            salida = Path(cmd[cmd.index("--output") + 1])
            salida.write_bytes(b"CIFRADO-SIMULADO")
            return R()

        r = custodia.cifrar(self.dir, self.claro, herramienta="age", destinatarios=["age1sintetico"],
                            quien="rol", ejecutor=simulado, disponible=lambda n: n)
        self.assertEqual(llamadas[0][0], "age")
        self.assertEqual(r["sha256_claro"], sha256_file(self.claro))
        self.assertTrue(self.claro.exists())  # el claro no se borra
        e = custodia.leer(self.dir)[-1]
        self.assertEqual(e["accion"], "cifrar")
        self.assertEqual(e["objeto"], "RUN-1/crudo.txt.age")
        self.assertIn(r["sha256_claro"], e["detalle"])
        self.assertEqual(custodia.verificar(self.dir, comprobar_objetos=True)["estado"], "integra")

    def test_fallo_de_herramienta_no_registra(self):
        class R:
            returncode = 2
        with self.assertRaises(custodia.CustodiaError):
            custodia.cifrar(self.dir, self.claro, herramienta="gpg", destinatarios=["CLAVE-SINTETICA"],
                            quien="rol", ejecutor=lambda c: R(), disponible=lambda n: n)
        self.assertEqual(custodia.leer(self.dir), [])


if __name__ == "__main__":
    unittest.main()
