"""Principio III e issue #22: SHA256SUMS.txt verifica los bytes persistidos en evidence/<run_id>/.

La verificación «externa» se hace aquí con hashlib y el formato de `sha256sum`, sin
usar el código de verificación de c4a, como lo haría un tercero. Datos sintéticos.
"""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from c4a import config as config_mod
from c4a import orchestrator
from c4a.evidence import EvidenceStore, enmascarar, verificar_sumas, sellar_carpeta

# Valores SINTÉTICOS rotulados: no son datos de nadie.
CORREO = "persona.sintetica@ejemplo.cl"
RUT = "12.345.678-5"
FONO = "+56 9 1234 5678"
SECRETO = "password=Sint3ticoSecreto99"


def verificar_externo(carpeta: Path):
    """Verificador independiente: lee SHA256SUMS.txt y recalcula con hashlib."""
    malos, vistos = [], []
    for linea in (carpeta / "SHA256SUMS.txt").read_bytes().decode("utf-8").splitlines():
        h, ruta = linea.split("  ", 1)
        datos = (carpeta / ruta).read_bytes()
        vistos.append(ruta)
        if hashlib.sha256(datos).hexdigest() != h:
            malos.append(ruta)
    return vistos, malos


class TestSumasVerificanLoGuardado(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.objetivo = self.base / "objetivo"
        self.objetivo.mkdir()
        (self.objetivo / "app.cfg").write_text("modo=prueba\n", encoding="utf-8")
        self.store = EvidenceStore("RUN-SINTETICO", self.base / "evidence", self.objetivo)

    def tearDown(self):
        self.tmp.cleanup()

    def _llenar(self):
        salida = f"linea 1\n{SECRETO}\ncontacto {CORREO} rut {RUT} fono {FONO}\nfin\r\nCRLF\n"
        cmd = self.store.from_command(command="herramienta-sintetica --listar", output=salida,
                                      etype="log", responsible_role="rol", result="r",
                                      description="d", relevance="x")
        ref = self.store.from_file(self.objetivo / "app.cfg", etype="config", responsible_role="rol",
                                   result="r", description="d", relevance="x",
                                   excerpt_masked=f"autor {CORREO}")
        self.store.write_manifest()
        return salida, cmd, ref

    def test_sumas_verifican_externamente_los_bytes_guardados(self):
        _s, cmd, _r = self._llenar()
        carpeta = self.store.run_dir
        vistos, malos = verificar_externo(carpeta)
        self.assertEqual(malos, [])
        self.assertIn(cmd.artefacto, vistos)
        self.assertIn("MANIFEST.json", vistos)
        # el hash publicado es el de los bytes guardados, no el de la salida original
        self.assertEqual(cmd.sha256_guardado,
                         hashlib.sha256((carpeta / cmd.artefacto).read_bytes()).hexdigest())
        self.assertNotEqual(cmd.sha256_guardado, cmd.sha256)

    def test_hash_original_y_guardado_se_distinguen_y_declaran(self):
        salida, cmd, ref = self._llenar()
        self.assertEqual(cmd.sha256, hashlib.sha256(salida.encode("utf-8")).hexdigest())
        self.assertTrue(cmd.copiado)
        man = json.loads((self.store.run_dir / "MANIFEST.json").read_text(encoding="utf-8"))
        self.assertIn("sha256_guardado", man["nota"])
        por_id = {i["id"]: i for i in man["items"]}
        self.assertFalse(por_id[ref.id]["copiado"])           # referencia sin copia, declarada
        self.assertEqual(por_id[ref.id]["sha256_guardado"], "")
        self.assertEqual(man["referencias_sin_copia"], 1)
        # la referencia sin copia no figura en SHA256SUMS: no hay bytes que verificar
        texto = (self.store.run_dir / "SHA256SUMS.txt").read_text(encoding="utf-8")
        self.assertNotIn("app.cfg", texto)

    def test_alteracion_se_detecta(self):
        _s, cmd, _r = self._llenar()
        p = self.store.run_dir / cmd.artefacto
        p.write_bytes(p.read_bytes() + b"x")
        _v, malos = verificar_externo(self.store.run_dir)
        self.assertEqual(malos, [cmd.artefacto])
        r = verificar_sumas(self.store.run_dir)
        self.assertEqual(r["estado"], "alterada")
        self.assertEqual(r["alterados"], [cmd.artefacto])

    def test_faltante_y_no_listado_se_detectan(self):
        _s, cmd, _r = self._llenar()
        (self.store.run_dir / cmd.artefacto).unlink()
        (self.store.run_dir / "intruso.txt").write_bytes(b"no acreditado")
        r = verificar_sumas(self.store.run_dir)
        self.assertEqual(r["estado"], "alterada")
        self.assertEqual(r["faltantes"], [cmd.artefacto])
        self.assertEqual(r["no_listados"], ["intruso.txt"])

    def test_datos_personales_y_secretos_enmascarados_en_lo_guardado(self):
        _s, cmd, ref = self._llenar()
        guardado = (self.store.run_dir / cmd.artefacto).read_text(encoding="utf-8")
        manifiesto = (self.store.run_dir / "MANIFEST.json").read_text(encoding="utf-8")
        for valor in (CORREO, RUT, FONO, "Sint3ticoSecreto99"):
            self.assertNotIn(valor, guardado)
            self.assertNotIn(valor, manifiesto)
        self.assertIn("[correo enmascarado]", guardado)
        self.assertIn("[RUT enmascarado]", guardado)
        self.assertIn("[teléfono enmascarado]", guardado)
        self.assertGreaterEqual(cmd.enmascarados, 4)
        self.assertEqual(ref.enmascarados, 1)

    def test_enmascarar_no_toca_texto_inocuo(self):
        t, n = enmascarar("version 1.2.3 build 20261102 sha 3f2a9c")
        self.assertEqual(n, 0)
        self.assertEqual(t, "version 1.2.3 build 20261102 sha 3f2a9c")

    def test_sellar_carpeta_aparte(self):
        carpeta = self.base / "evidence" / "registro_s02"
        carpeta.mkdir(parents=True)
        (carpeta / "E-1.txt").write_bytes(b"copia sintetica\r\n")
        sellar_carpeta(carpeta)
        _v, malos = verificar_externo(carpeta)
        self.assertEqual(malos, [])
        self.assertEqual(verificar_sumas(carpeta)["estado"], "integra")


class TestCorridaCompletaVerificable(unittest.TestCase):
    def test_run_audit_deja_sumas_verificables_y_custodia(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            obj = base / "obj"
            obj.mkdir()
            (obj / "config.py").write_text('API_KEY = "Zx9Qw7Er5Ty3Ui1Op8As6Df4"\n', encoding="utf-8")
            cfgp = base / "audit.json"
            cfgp.write_text(json.dumps({"target": str(obj), "output_root": str(base / "out"),
                                        "normativas": ["ISO-27001"]}), encoding="utf-8")
            cfg = config_mod.load(cfgp)
            run, _f, _x = orchestrator.run_audit(cfg, person="auditor-sintetico")
            carpeta = cfg.phase["evidence_raw"] / run.run_id
            _v, malos = verificar_externo(carpeta)
            self.assertEqual(malos, [])
            self.assertEqual(verificar_sumas(carpeta)["estado"], "integra")
            from c4a import custodia
            v = custodia.verificar(cfg.phase["evidence_raw"], comprobar_objetos=True)
            self.assertEqual(v["estado"], "integra")
            ultima = custodia.leer(cfg.phase["evidence_raw"])[-1]
            self.assertEqual(ultima["objeto"], f"{run.run_id}/SHA256SUMS.txt")
            self.assertEqual(ultima["quien"], "auditor-sintetico")


if __name__ == "__main__":
    unittest.main()
