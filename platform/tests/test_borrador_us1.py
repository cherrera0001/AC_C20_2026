"""S09 — US1: abrir el borrador (sin las frases, código 2; con ellas, todas las secciones).
Insumos: FIXTURE SINTÉTICO — no es el ejercicio (principio III)."""
import json
import re
import tempfile
import unittest
from pathlib import Path

import borrador_fixtures as fx
from c4a import borrador, cita, frases

ESTADOS = re.compile(r"\b(cumple|parcial|no-cumple|no-evaluado|no-aplica)\b", re.IGNORECASE)
SCHEMA = Path(__file__).resolve().parents[2] / "specs/009-borrador-informe/contracts/borrador_s09.schema.json"


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def seccion(self, c, nombre):
        return next(s for s in c["secciones"] if s["nombre"] == nombre)


class TestAbrir(Base):
    def test_esc1_sc001_todas_las_secciones_r_riesgos_v_vacios(self):
        fx.construir(self.raiz)
        c = borrador.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual([s["nombre"] for s in c["secciones"]], list(borrador.SECCIONES))
        self.assertEqual(c["cliente"], "Comercial Andes Sur SpA")
        desarrollo = self.seccion(c, "desarrollo")["contenido"]
        citas = cita.entregar(self.raiz)["citas"]
        self.assertEqual(len(citas), fx.N_RIESGOS)
        for x in citas:
            self.assertIn(x["id"], desarrollo)
            self.assertIn(x["riesgo"]["id"], desarrollo)
        self.assertIn(f"Vacíos declarados: {fx.N_VACIOS}.", self.seccion(c, "vacios")["contenido"])
        self.assertEqual(c["conteos"]["riesgos"], fx.N_RIESGOS)
        self.assertEqual(c["conteos"]["vacios"], fx.N_VACIOS)

    def test_sc002_cada_seccion_cita_la_huella_de_su_origen(self):
        fx.construir(self.raiz)
        c = borrador.abrir(self.raiz, fecha=fx.FECHA)
        for s in c["secciones"]:
            self.assertTrue(s["origenes"], s["nombre"])
            for o in s["origenes"]:
                self.assertRegex(o["sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(sorted(c["cadena"]), [f"S0{i}" for i in range(1, 9)])
        for s, x in c["cadena"].items():
            self.assertRegex(x["sha256"], r"^[0-9a-f]{64}$", s)
            self.assertTrue(x["estado"], s)

    def test_esc2_fr001_sin_frases_codigo_2_y_nada_escrito(self):
        fx.construir(self.raiz, frases_json=False)
        antes = fx.huellas(self.raiz / "04_informe")
        with self.assertRaises(borrador.BorradorError) as cm:
            borrador.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 2)
        self.assertEqual(fx.huellas(self.raiz / "04_informe"), antes)

    def test_esc3_fr002_declara_estado_de_firma_de_s08(self):
        fx.construir(self.raiz, frases_firmadas=True)
        c = borrador.abrir(self.raiz, fecha=fx.FECHA)
        self.assertTrue(c["origen"]["firmado"])
        self.assertIn("firmado", c["cadena"]["S08"]["estado"])
        md = (self.raiz / borrador.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertIn("S08 firmada", md)

    def test_esc4_sc008_fr011_previos_de_04_informe_intactos(self):
        fx.construir(self.raiz)
        antes = {n: h for n, h in fx.huellas(self.raiz / "04_informe").items() if n in fx.PREVIOS_04}
        borrador.abrir(self.raiz, fecha=fx.FECHA)
        s = self.seccion(borrador.cargar(self.raiz), "resumen")
        borrador.corregir(self.raiz, "resumen", s["contenido"] + " Nota del auditor.", "aclarar", "Auditor", fx.FECHA)
        despues = {n: h for n, h in fx.huellas(self.raiz / "04_informe").items() if n in fx.PREVIOS_04}
        self.assertEqual(antes, despues)
        nuevos = set(fx.huellas(self.raiz / "04_informe")) - set(fx.PREVIOS_04)
        self.assertTrue({"borrador_s09.json", "borrador-informe-cierre.md"} <= nuevos)

    def test_sc007_fr010_determinismo_byte_a_byte(self):
        fx.construir(self.raiz)
        borrador.abrir(self.raiz, fecha=fx.FECHA)
        uno = (self.raiz / borrador.ARCHIVO_JSON).read_bytes()
        md1 = (self.raiz / borrador.ARCHIVO_MD).read_bytes()
        borrador.abrir(self.raiz, fecha="2030-01-01T00:00:00Z")
        self.assertEqual((self.raiz / borrador.ARCHIVO_JSON).read_bytes(), uno)
        self.assertEqual((self.raiz / borrador.ARCHIVO_MD).read_bytes(), md1)

    def test_fr012_informe_legible_sin_extractos_ni_estados(self):
        fx.construir(self.raiz)
        c = borrador.abrir(self.raiz, fecha=fx.FECHA)
        md = (self.raiz / borrador.ARCHIVO_MD).read_text(encoding="utf-8")
        for s in c["secciones"]:
            self.assertIn(s["contenido"].splitlines()[0], md)
            self.assertIn(s["titulo"], md)
        for e in c["enlaces"]:
            self.assertIn(e["id"], md)
        self.assertNotIn(fx.ROTULO, md)  # el texto de las evidencias no se copia
        self.assertIsNone(ESTADOS.search(md))
        self.assertNotRegex(md, r"\b\d{1,3}(?:\.\d{1,3}){3}\b")

    def test_fr003_anexo_enlaza_entregas_fichas_y_evidencias(self):
        fx.construir(self.raiz)
        c = borrador.abrir(self.raiz, fecha=fx.FECHA)
        tipos = {e["tipo"] for e in c["enlaces"]}
        self.assertEqual(tipos, set(borrador.TIPOS_ENLACE))
        archivos = {e["ficha"] for e in c["enlaces"] if e["tipo"] == "entrega"}
        self.assertEqual(archivos, {a for _, a in borrador.CADENA})
        evid = [e for e in c["enlaces"] if e["tipo"] == "evidencia"]
        self.assertEqual(len(evid), fx.N_RIESGOS)
        for e in c["enlaces"]:
            self.assertRegex(e["huella_ficha"] or "", r"^[0-9a-f]{64}$", e["ficha"])
        self.assertEqual({e["seccion"] for e in c["enlaces"]}, set(borrador.SECCIONES))

    def test_edge_entrega_intermedia_cambiada_codigo_4_sin_escribir(self):
        fx.construir(self.raiz)
        fx.alterar(self.raiz / cita.ARCHIVO_JSON, 40)
        with self.assertRaises(borrador.BorradorError) as cm:
            borrador.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 4)
        self.assertIn("S04", str(cm.exception))
        self.assertFalse((self.raiz / borrador.ARCHIVO_JSON).exists())

    def test_contrato_json_canonico_contra_esquema(self):
        fx.construir(self.raiz)
        borrador.abrir(self.raiz, fecha=fx.FECHA)
        esquema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        c = json.loads((self.raiz / borrador.ARCHIVO_JSON).read_text(encoding="utf-8"))
        self.assertEqual(sorted(c), sorted(esquema["required"]))
        self.assertEqual(c["producto"], esquema["properties"]["producto"]["const"])
        sec = esquema["properties"]["secciones"]["items"]
        for s in c["secciones"]:
            self.assertEqual(sorted(s), sorted(sec["required"]))
            self.assertIn(s["estado_aprobacion"], sec["properties"]["estado_aprobacion"]["enum"])
            self.assertRegex(s["id"], sec["properties"]["id"]["pattern"])
        enl = esquema["properties"]["enlaces"]["items"]
        for e in c["enlaces"]:
            self.assertEqual(sorted(e), sorted(enl["required"]))
            self.assertIn(e["tipo"], enl["properties"]["tipo"]["enum"])
            self.assertRegex(e["id"], enl["properties"]["id"]["pattern"])
        self.assertEqual(sorted(c["conteos"]), sorted(esquema["properties"]["conteos"]["required"]))
        self.assertEqual(sorted(c["origen"]), sorted(esquema["properties"]["origen"]["required"]))

    def test_aviso_si_las_frases_cambian_sin_firma(self):
        fx.construir(self.raiz)
        borrador.abrir(self.raiz, fecha=fx.FECHA)
        fx.cambiar_frases(self.raiz)
        c = borrador.abrir(self.raiz)
        self.assertTrue(any("S08" in a for a in c["avisos"]))
        self.assertEqual(c["origen"]["sha256"],
                         borrador.sha256_file(self.raiz / frases.ARCHIVO_JSON))


if __name__ == "__main__":
    unittest.main()
