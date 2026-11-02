"""S08 — US4: verificar que las dos frases dicen lo mismo y entregar a S09. FIXTURE SINTÉTICO —
no es el ejercicio (principio III)."""
import json
import tempfile
import unittest
from pathlib import Path

import frases_fixtures as fx
from c4a import alcance
from c4a import encargo
from c4a import frases
from c4a import lista


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz)
        self.c = frases.abrir(self.raiz, fecha=fx.FECHA)

    def tearDown(self):
        self._tmp.cleanup()

    def json_bytes(self):
        return (self.raiz / frases.ARCHIVO_JSON).read_bytes()

    def firmar(self):
        frases.revisar(self.raiz, "Auditor", "revisión", fx.FECHA)
        frases.firmar(self.raiz, "Auditor", "firma sintética", fx.FECHA)

    def cambiar_encargo(self):
        p = encargo.cargar(self.raiz)["pasos"][0]["id"]
        encargo.corregir(self.raiz, p, "descripcion", "redacción nueva del paso", "ajuste", "Auditor", fx.FECHA)


class TestVerificar(Base):
    def test_integro_y_firmado(self):
        self.firmar()
        v = frases.verificar(self.raiz)
        self.assertEqual((v["estado"], v["codigo"], v["integro"]), ("firmado", 0, True))

    def test_sc004_byte_alterado_detectado(self):
        self.firmar()
        ruta = self.raiz / frases.ARCHIVO_JSON
        datos = bytearray(ruta.read_bytes())
        datos[-3] ^= 0x01
        ruta.write_bytes(bytes(datos))
        v = frases.verificar(self.raiz)
        self.assertFalse(v["huella_ok"])
        self.assertEqual(v["codigo"], 3)
        self.assertNotEqual(frases.estado_efectivo(self.raiz), "firmado")

    def test_esc1_sc005_inconsistencia_por_dimension_y_no_se_entrega(self):
        c = json.loads(self.json_bytes())
        c["frases"]["gerencia"]["texto"] = c["frases"]["gerencia"]["texto"].replace(
            f"{fx.N_RIESGOS} riesgos", "2 riesgos").replace(f"{fx.N_VACIOS} vacíos", "4 vacíos")
        c["frases"]["tecnica"]["texto"] = c["frases"]["tecnica"]["texto"].replace("1 por requiere", "3 por requiere")
        (self.raiz / frases.ARCHIVO_JSON).write_bytes(alcance.serializar(c))
        v = frases.verificar(self.raiz)
        texto = " | ".join(v["inconsistencias"])
        for dim in ("gerencia: riesgos", "gerencia: vacios", "tecnica: causas"):
            self.assertIn(dim, texto)
        self.assertEqual(v["codigo"], 3)
        with self.assertRaises(frases.FrasesError) as cm:
            frases.entregar(self.raiz)
        self.assertEqual(cm.exception.codigo, 3)

    def test_esc3_paso_con_origen_alterado_marca_las_frases(self):
        ruta = self.raiz / lista.ARCHIVO_JSON
        ruta.write_bytes(ruta.read_bytes() + b"\n")
        v = frases.verificar(self.raiz)
        self.assertTrue(v["pasos_origen_alterado"])
        self.assertEqual(v["marcas"], {"gerencia": [frases.MARCA_ALTERADO], "tecnica": [frases.MARCA_ALTERADO]})
        self.assertFalse(v["integro"])
        self.assertEqual(v["codigo"], 4)
        self.assertIn(frases.MARCA_ALTERADO, v["estado_informado"])


class TestOrigenCambiado(Base):
    def test_esc2_sc012_firmado_y_encargo_cambiado_codigo_4(self):
        self.firmar()
        antes = self.json_bytes()
        self.cambiar_encargo()
        with self.assertRaises(frases.FrasesError) as cm:
            frases.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 4)
        self.assertEqual(self.json_bytes(), antes)
        g = self.c["frases"]["gerencia"]["texto"]
        for fn, args in ((frases.corregir, ("gerencia", g + " más", "m", "A")),
                         (frases.revisar, ("A", "m")),
                         (frases.firmar, ("A", "m"))):
            with self.assertRaises(frases.FrasesError) as cm:
                fn(self.raiz, *args)
            self.assertEqual(cm.exception.codigo, 4, fn.__name__)
        self.assertEqual(self.json_bytes(), antes)

    def test_fr014_sin_firma_abrir_senala_y_actualiza(self):
        self.cambiar_encargo()
        c = frases.abrir(self.raiz, fecha=fx.FECHA)
        self.assertTrue(any("Cambió el encargo de origen" in a for a in c["avisos"]))


class TestEntregar(Base):
    def test_esc4_fr013_sc009_entrega_completa(self):
        self.firmar()
        d = frases.entregar(self.raiz)
        for k in ("producto", "firmado", "estado", "origen", "gerencia", "tecnica", "conteos",
                  "inconsistencias", "integro", "marcas", "pasos_origen_alterado"):
            self.assertIn(k, d)
        self.assertTrue(d["firmado"])
        self.assertEqual(d["inconsistencias"], [])
        self.assertEqual(d["conteos"]["riesgos"], fx.N_RIESGOS)
        self.assertEqual(d["origen"]["sha256"], self.c["origen"]["sha256"])


if __name__ == "__main__":
    unittest.main()
