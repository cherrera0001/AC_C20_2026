"""M3 (#9, #10, #11): catálogos normativos completos y perfil normativo por encargo.

Verifica la forma de los catálogos (no su texto): ISO/IEC 27001:2022 Anexo A con 93
controles en 4 temas, NIST CSF 2.0 con 6 funciones / 22 categorías / 106 subcategorías,
y los artículos de las leyes 21.663 y 21.719 con su referencia oficial de BCN. La
revisión humana de cada catálogo queda pendiente: la herramienta no la firma.
"""
import json
import re
import tempfile
import unittest
from pathlib import Path

from c4a import config as config_mod

KN = Path(config_mod.__file__).resolve().parent / "knowledge"


def _j(nombre):
    return json.loads((KN / nombre).read_text(encoding="utf-8"))


def _datos(d):
    return {k: v for k, v in d.items() if not k.startswith("_")}


class TestIsoAnexoA(unittest.TestCase):
    def setUp(self):
        self.cat = _j("iso27001_2022_anexo_a.json")
        self.ctrl = _datos(self.cat)

    def test_93_controles_en_cuatro_temas(self):
        self.assertEqual(len(self.ctrl), 93)
        por_tema = {}
        for cid, meta in self.ctrl.items():
            self.assertRegex(cid, r"^A\.[5-8]\.\d{1,2}$")
            por_tema[meta["tema"]] = por_tema.get(meta["tema"], 0) + 1
            self.assertTrue(meta["titulo"])
            self.assertTrue(meta["titulo_es"])
        self.assertEqual(por_tema, {"Organizacional": 37, "Personas": 8, "Físico": 14, "Tecnológico": 34})

    def test_rangos_numericos_completos(self):
        for tema, maximo in (("5", 37), ("6", 8), ("7", 14), ("8", 34)):
            for n in range(1, maximo + 1):
                self.assertIn(f"A.{tema}.{n}", self.ctrl)

    def test_fuente_version_condicion_y_revision_pendiente(self):
        self.assertIn("27001:2022", self.cat["_fuente"])
        self.assertIn("2022", self.cat["_version"])
        self.assertIn("derechos", self.cat["_condicion_uso"])
        self.assertEqual(self.cat["_revision_humana"]["estado"], "pendiente")
        self.assertIsNone(self.cat["_revision_humana"]["revisor"])

    def test_seleccion_y_mapa_cwe_existen_en_el_catalogo(self):
        for cid in _datos(_j("controls_iso27001.json")):
            self.assertIn(cid, self.ctrl)
        for cwe, e in _datos(_j("cwe_map.json")).items():
            for cid in e.get("controles", []):
                self.assertIn(cid, self.ctrl, f"{cwe} apunta a {cid}")


class TestNistCsf(unittest.TestCase):
    def setUp(self):
        self.cat = _j("nist_csf_2_0.json")

    def test_estructura_6_22_106(self):
        f = self.cat["funciones"]
        self.assertEqual(list(f), ["GV", "ID", "PR", "DE", "RS", "RC"])
        self.assertEqual([v["nombre_es"] for v in f.values()],
                         ["Gobernar", "Identificar", "Proteger", "Detectar", "Responder", "Recuperar"])
        cats = [c for v in f.values() for c in v["categorias"]]
        self.assertEqual(len(cats), 22)
        subs = [s for v in f.values() for c in v["categorias"].values() for s in c["subcategorias"]]
        self.assertEqual(len(subs), 106)
        self.assertEqual(len(set(subs)), 106)

    def test_identificadores_oficiales(self):
        for fid, v in self.cat["funciones"].items():
            for cid, c in v["categorias"].items():
                self.assertRegex(cid, rf"^{fid}\.[A-Z]{{2}}$")
                for s in c["subcategorias"]:
                    self.assertRegex(s, rf"^{re.escape(cid)}-\d{{2}}$")
        gv_oc = self.cat["funciones"]["GV"]["categorias"]["GV.OC"]["subcategorias"]
        self.assertIn("GV.OC-01", gv_oc)
        # ID.AM-06 fue retirado en CSF 2.0: no debe aparecer.
        self.assertNotIn("ID.AM-06", self.cat["funciones"]["ID"]["categorias"]["ID.AM"]["subcategorias"])

    def test_fuente_y_version(self):
        self.assertEqual(self.cat["_version"], "2.0")
        self.assertIn("CSWP", self.cat["_fuente"])
        self.assertEqual(self.cat["_revision_humana"]["estado"], "pendiente")


class TestLeyes(unittest.TestCase):
    def setUp(self):
        self.cat = _j("leyes_cl.json")
        self.iso = _datos(_j("iso27001_2022_anexo_a.json"))

    def test_referencia_oficial_por_articulo(self):
        for ley, id_norma in (("LEY-21663", 1202434), ("LEY-21719", 1209272)):
            meta = self.cat[ley]
            self.assertEqual(meta["id_norma"], id_norma)
            self.assertIn(f"idNorma={id_norma}", meta["url"])
            self.assertTrue(meta["articulos"])
            for num, a in meta["articulos"].items():
                self.assertIn("bcn.cl/leychile", a["url"], num)
                self.assertIn("idParte=", a["url"])
                self.assertRegex(a["fecha_verificacion"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertIn(a["verificacion"], ("verificado-bcn", "VALIDAR"))
                self.assertTrue(a["epigrafe"])

    def test_articulos_clave(self):
        a663 = self.cat["LEY-21663"]["articulos"]
        self.assertEqual(len([k for k in a663]), 55)
        self.assertEqual(a663["9"]["epigrafe"], "Deber de reportar")
        a719 = self.cat["LEY-21719"]["articulos"]
        self.assertEqual(a719["14 quinquies"]["epigrafe"], "Deber de adoptar medidas de seguridad")
        self.assertIn("19.628", a719["14 quinquies"]["norma"])

    def test_ley_21719_rotulada_brecha(self):
        meta = self.cat["LEY-21719"]
        self.assertEqual(meta["vigencia_desde"], "2026-12-01")
        self.assertIn("brecha", meta["rotulo"])
        self.assertIn("postergación", meta["nota_vigencia"])

    def test_correspondencias_respaldadas(self):
        for ley in ("LEY-21663", "LEY-21719"):
            for cid, c in self.cat[ley]["correspondencias"].items():
                self.assertIn(cid, self.iso)
                self.assertTrue(c["porque"])
                self.assertEqual(c["revision_humana"], "pendiente")
                for art in c["articulos"]:
                    self.assertIn(art, self.cat[ley]["articulos"])


class TestPerfilNormativo(unittest.TestCase):
    def _cfg(self, extra):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        raiz = Path(td.name)
        (raiz / "t").mkdir()
        raw = {"target": str(raiz / "t"), "output_root": str(raiz / "o")}
        raw.update(extra)
        p = raiz / "audit.json"
        p.write_text(json.dumps(raw), encoding="utf-8")
        return config_mod.load(p)

    def test_perfiles_usan_normativas_del_catalogo(self):
        normas = _j("normativas.json")
        for nombre, perfil in _datos(_j("perfiles_normativos.json")).items():
            for n in perfil["normativas"]:
                self.assertIn(n, normas, nombre)

    def test_el_perfil_fija_las_normativas(self):
        cfg = self._cfg({"perfil_normativo": "iso-nist"})
        self.assertEqual(cfg.normativas, ["ISO-27001", "NIST-CSF"])
        self.assertEqual(cfg.perfil_normativo, "iso-nist")
        self.assertEqual(len(_datos(cfg.iso_catalog)), 93)
        self.assertIn("LEY-21719", cfg.leyes)

    def test_perfil_desconocido_o_contradictorio_se_rechaza(self):
        with self.assertRaises(ValueError):
            self._cfg({"perfil_normativo": "no-existe"})
        with self.assertRaises(ValueError):
            self._cfg({"perfil_normativo": "solo-iso", "normativas": ["ISO-27001", "LEY-21663"]})
        # Coincidentes: se acepta.
        cfg = self._cfg({"perfil_normativo": "solo-iso", "normativas": ["ISO-27001"]})
        self.assertEqual(cfg.normativas, ["ISO-27001"])

    def test_aplicabilidad_legal_solo_de_leyes_con_catalogo(self):
        with self.assertRaises(ValueError):
            self._cfg({"aplicabilidad_legal": {"GDPR": "x"}})


if __name__ == "__main__":
    unittest.main()
