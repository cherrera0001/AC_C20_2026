"""S10 — US1: abrir el cierre (sin borrador → 2; sin firmar → 5; firmado → informe y tabla).
Insumos: FIXTURE SINTÉTICO — no es el ejercicio (principio III)."""
import json
import re
import tempfile
import unittest
from pathlib import Path

import borrador_fixtures as bfx
import cierre_fixtures as fx
from c4a import borrador, cierre

ESTADOS = re.compile(r"\b(cumple|parcial|no-cumple|no-evaluado|no-aplica)\b", re.IGNORECASE)
SCHEMA = Path(__file__).resolve().parents[2] / "specs/010-cierre/contracts/cierre_s10.schema.json"


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()


class TestAbrir(Base):
    def test_esc1_sc001_secciones_y_una_entrada_por_afirmacion(self):
        fx.construir(self.raiz)
        c = cierre.abrir(self.raiz, fecha=fx.FECHA)
        b = borrador.cargar(self.raiz)
        self.assertEqual([s["nombre"] for s in c["secciones"]], [s["nombre"] for s in b["secciones"]])
        self.assertEqual([s["contenido"] for s in c["secciones"]], [s["contenido"] for s in b["secciones"]])
        self.assertEqual(len(c["tabla"]), len(b["enlaces"]))
        self.assertEqual({e["enlace"] for e in c["tabla"]}, {e["id"] for e in b["enlaces"]})
        for e in c["tabla"]:
            self.assertTrue(e["afirmacion"] and e["seccion"] and e["ficha"])
            self.assertRegex(e["huella_esperada"], r"^[0-9a-f]{64}$")
            self.assertEqual(e["estado"], cierre.ENLACE_VERIFICA)
        self.assertEqual(c["conteos"]["verifican"], c["conteos"]["entradas"])
        self.assertIsNotNone(c["registro_tercero"])
        self.assertEqual(c["registro_tercero"]["campos"], list(cierre.CAMPOS_REGISTRO))

    def test_fr002_cadena_s01_s09_y_huella_del_origen(self):
        fx.construir(self.raiz)
        c = cierre.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(sorted(c["cadena"]), [f"S0{i}" for i in range(1, 10)])
        self.assertEqual(c["origen"]["sha256"], borrador.verificar(self.raiz)["sha256_actual"])
        self.assertTrue(c["origen"]["firmado"])
        self.assertRegex(c["origen"]["firma_sha256"], r"^[0-9a-f]{64}$")

    def test_esc2_sc009_sin_borrador_codigo_2_sin_escribir(self):
        fx.construir(self.raiz, borrador_json=False)
        antes = fx.huellas(self.raiz / "04_informe")
        with self.assertRaises(cierre.CierreError) as cm:
            cierre.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 2)
        self.assertEqual(fx.huellas(self.raiz / "04_informe"), antes)

    def test_esc3_sc009_borrador_sin_firmar_codigo_5_sin_escribir(self):
        fx.construir(self.raiz, firmado=False)
        antes = fx.huellas(self.raiz / "04_informe")
        with self.assertRaises(cierre.CierreError) as cm:
            cierre.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 5)
        self.assertEqual(fx.huellas(self.raiz / "04_informe"), antes)

    def test_esc4_no_consta_del_borrador_conservado(self):
        bfx.construir_sin_riesgos(self.raiz)
        borrador.abrir(self.raiz, fecha=fx.FECHA)
        borrador.revisar(self.raiz, "A", "r", fx.FECHA)
        borrador.firmar(self.raiz, "A", "f", fx.FECHA)
        c = cierre.abrir(self.raiz, fecha=fx.FECHA)
        des = next(s for s in c["secciones"] if s["nombre"] == "desarrollo")
        self.assertTrue(des["no_consta"])
        md = (self.raiz / cierre.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertIn("«No consta»: la entrega no trae riesgos citados", md)
        self.assertIn("Partes «no consta» del borrador", md)

    def test_sc007_fr010_determinismo(self):
        fx.construir(self.raiz)
        cierre.abrir(self.raiz, fecha=fx.FECHA)
        uno = (self.raiz / cierre.ARCHIVO_JSON).read_bytes()
        md = (self.raiz / cierre.ARCHIVO_MD).read_bytes()
        cierre.abrir(self.raiz, fecha="2030-01-01T00:00:00Z")
        self.assertEqual((self.raiz / cierre.ARCHIVO_JSON).read_bytes(), uno)
        self.assertEqual((self.raiz / cierre.ARCHIVO_MD).read_bytes(), md)

    def test_sc008_fr011_solo_archivos_nuevos_en_04_informe(self):
        fx.construir(self.raiz)
        antes = fx.huellas(self.raiz / "04_informe")
        cierre.abrir(self.raiz, fecha=fx.FECHA)
        e = cierre.cargar(self.raiz)["tabla"][0]
        cierre.corregir(self.raiz, e["id"], e["afirmacion"] + " (precisión)", "m", "Auditor", fx.FECHA)
        despues = fx.huellas(self.raiz / "04_informe")
        for n, h in antes.items():
            self.assertEqual(despues[n], h, n)
        self.assertEqual(set(despues) - set(antes), {"cierre_s10.json", "informe-cierre.md"})

    def test_fr012_informe_legible_con_tabla_como_anexo(self):
        fx.construir(self.raiz)
        c = cierre.abrir(self.raiz, fecha=fx.FECHA)
        md = (self.raiz / cierre.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertIn("## Anexo — Tabla de recorrido", md)
        for e in c["tabla"]:
            self.assertIn(e["id"], md)
            self.assertIn(e["huella_esperada"], md)
        self.assertIn("decisión del dueño", md)
        self.assertIn("En blanco", md)
        self.assertNotIn(fx.ROTULO, md)
        self.assertIsNone(ESTADOS.search(md))

    def test_contrato_json_canonico_contra_esquema(self):
        fx.construir(self.raiz)
        cierre.abrir(self.raiz, fecha=fx.FECHA)
        esquema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        c = json.loads((self.raiz / cierre.ARCHIVO_JSON).read_text(encoding="utf-8"))
        self.assertEqual(sorted(c), sorted(esquema["required"]))
        fila = esquema["properties"]["tabla"]["items"]
        for e in c["tabla"]:
            self.assertEqual(sorted(e), sorted(fila["required"]))
            self.assertIn(e["estado"], fila["properties"]["estado"]["enum"])
            self.assertRegex(e["id"], fila["properties"]["id"]["pattern"])
        self.assertEqual(sorted(c["conteos"]), sorted(esquema["properties"]["conteos"]["required"]))
        self.assertEqual(sorted(c["origen"]), sorted(esquema["properties"]["origen"]["required"]))


if __name__ == "__main__":
    unittest.main()
