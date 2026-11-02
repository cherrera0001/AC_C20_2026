"""S08 — US2: la herramienta propone las dos frases y el auditor corrige y firma. FIXTURE
SINTÉTICO — no es el ejercicio (principio III)."""
import json
import tempfile
import unittest
from pathlib import Path

import frases_fixtures as fx
from c4a import alcance
from c4a import frases


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz)
        self.c = frases.abrir(self.raiz, fecha=fx.FECHA)
        self.g = self.c["frases"]["gerencia"]["texto"]

    def tearDown(self):
        self._tmp.cleanup()

    def json_bytes(self):
        return (self.raiz / frases.ARCHIVO_JSON).read_bytes()

    def rechaza(self, fn, *args, codigo=1, contiene=None):
        antes = self.json_bytes()
        with self.assertRaises(frases.FrasesError) as cm:
            fn(self.raiz, *args)
        self.assertEqual(cm.exception.codigo, codigo, str(cm.exception))
        self.assertEqual(self.json_bytes(), antes)
        if contiene:
            self.assertIn(contiene, str(cm.exception))


class TestCorregir(Base):
    def test_esc1_correccion_con_historial(self):
        nueva = self.g.replace("riesgos enunciados", "riesgos enunciados y priorizados")
        c = frases.corregir(self.raiz, "gerencia", nueva, "precisar para la sala", "Auditor", fx.FECHA)
        f = c["frases"]["gerencia"]
        self.assertEqual(f["texto"], nueva)
        self.assertEqual(f["estado_aprobacion"], "revisado")
        x = f["correcciones"][-1]
        self.assertEqual((x["autor"], x["fecha"], x["anterior"], x["nuevo"], x["motivo"]),
                         ("Auditor", fx.FECHA, self.g, nueva, "precisar para la sala"))
        self.assertEqual(c["frases"]["tecnica"]["estado_aprobacion"], "borrador")
        self.assertEqual(c["estado_aprobacion"], "revisado")

    def test_esc2_sin_motivo_estado_o_favorable_se_rechaza(self):
        self.rechaza(frases.corregir, "gerencia", self.g + " más", "", "Auditor")
        self.rechaza(frases.corregir, "gerencia", self.g + " más", "m", "")
        self.rechaza(frases.corregir, "gerencia", "El control cumple en su totalidad", "m", "Auditor")
        self.rechaza(frases.corregir, "gerencia", self.g + " Sin hallazgos.", "m", "Auditor", contiene="FR-006")
        self.rechaza(frases.corregir, "gerencia", self.g + " Todo en orden.", "m", "Auditor")
        self.rechaza(frases.corregir, "otra", self.g, "m", "Auditor")
        for malo in (" Ver puerto 8080.", "\n$ ejecutar", " password: x"):
            self.rechaza(frases.corregir, "tecnica", self.c["frases"]["tecnica"]["texto"] + malo, "m", "Auditor")

    def test_fr016_red_remitida(self):
        nueva = self.g + " Detalle de red en 192.0.2.10."
        c = frases.corregir(self.raiz, "gerencia", nueva, "red documental 198.51.100.1", "Auditor", fx.FECHA)
        self.assertNotIn("192.0.2.10", c["frases"]["gerencia"]["texto"])
        self.assertIn(alcance.REMISION_RED, c["frases"]["gerencia"]["texto"])
        self.assertNotIn("198.51.100.1", json.dumps(c, ensure_ascii=False))

    def test_esc3_conteo_que_rompe_la_consistencia_con_dimension(self):
        mala = self.g.replace(f"{fx.N_RIESGOS} riesgos", "2 riesgos")
        self.rechaza(frases.corregir, "gerencia", mala, "cambiar un número", "Auditor", contiene="riesgos")
        mala = self.g.replace(f"{fx.N_VACIOS} vacíos", "5 vacíos")
        self.rechaza(frases.corregir, "gerencia", mala, "m", "Auditor", contiene="vacios")
        mala = self.g.replace("pendiente de documentación", "pendiente de autorización")
        self.rechaza(frases.corregir, "gerencia", mala, "m", "Auditor", contiene="causas")
        self.rechaza(frases.corregir, "gerencia", self.g + " Ver el control A.5.1.", "m", "Auditor",
                     contiene="identificadores")


class TestFirmar(Base):
    def test_esc4_firma_y_anulacion(self):
        self.rechaza(frases.firmar, "Auditor", "firma", contiene="revisadas")  # desde borrador
        frases.revisar(self.raiz, "Auditor", "revisión", fx.FECHA)
        self.rechaza(frases.firmar, "", "firma")
        self.rechaza(frases.firmar, "Auditor", "")
        f = frases.firmar(self.raiz, "Auditor", "firma sintética", fx.FECHA)
        self.assertEqual(f["conteos_al_firmar"]["riesgos"], fx.N_RIESGOS)
        self.assertEqual(f["nota"], frases.NOTA_FIRMA)
        self.assertEqual(frases.estado_efectivo(self.raiz), "firmado")
        frases.corregir(self.raiz, "gerencia", self.g + " Versión final.", "ajuste", "Auditor", fx.FECHA)
        self.assertFalse((self.raiz / frases.ARCHIVO_FIRMA).exists())
        self.assertEqual(json.loads(self.json_bytes())["historial"][-1]["tipo"], "firma_anulada")
        self.assertNotEqual(frases.estado_efectivo(self.raiz), "firmado")

    def test_esc5_frase_vacia_no_se_firma(self):
        frases.revisar(self.raiz, "Auditor", "revisión", fx.FECHA)
        c = json.loads(self.json_bytes())
        c["frases"]["tecnica"]["texto"] = ""
        (self.raiz / frases.ARCHIVO_JSON).write_bytes(alcance.serializar(c))
        with self.assertRaises(frases.FrasesError) as cm:
            frases.firmar(self.raiz, "Auditor", "firma", fx.FECHA)
        self.assertIn("tecnica: frase vacía", str(cm.exception))
        self.assertFalse((self.raiz / frases.ARCHIVO_FIRMA).exists())

    def test_sc006_ningun_camino_firma_solo(self):
        frases.revisar(self.raiz, "Auditor", "revisión", fx.FECHA)
        frases.abrir(self.raiz)
        self.assertNotEqual(frases.estado_efectivo(self.raiz), "firmado")
        for e in json.loads(self.json_bytes())["historial"]:
            self.assertTrue(e["autor"] and e["fecha"] and e["motivo"])


if __name__ == "__main__":
    unittest.main()
