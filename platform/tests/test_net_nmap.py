"""Detector net-nmap sobre una salida nmap SINTÉTICA (no es el ejercicio)."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from c4a.detectors.base import DetectorContext, FileBlob
from c4a.detectors.net_nmap import NetNmapDetector

SALIDA = """# comando: nmap -sV -sC -p- 10.0.0.9
Nmap scan report for 10.0.0.9
PORT     STATE SERVICE VERSION
21/tcp   open  ftp     ProFTPD 1.3.5
3306/tcp open  mysql   MySQL (unauthorized)
"""


class _Ev:
    def from_file(self, *a, **k):
        class E:
            id = "E-0000000000"
        return E()


class TestNetNmap(unittest.TestCase):
    def _run(self, texto):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "n.txt"
            p.write_text(texto, encoding="utf-8")
            ctx = DetectorContext(cfg=None, scope=None, evidence=_Ev(),
                                  files=[FileBlob(path=p, rel="n.txt", text=texto)])
            return NetNmapDetector().run(ctx)

    def test_detecta_servicios_observados(self):
        comp = {f.component for f in self._run(SALIDA)}
        self.assertEqual(comp, {"10.0.0.9:21/tcp", "10.0.0.9:3306/tcp"})

    def test_sin_salida_nmap_no_inventa(self):
        self.assertEqual(self._run("hola ProFTPD 1.3.5"), [])

    def test_no_afirma_cve(self):
        self.assertTrue(all(not f.cve for f in self._run(SALIDA)))


if __name__ == "__main__":
    unittest.main()
