"""S04 US2 — La herramienta propone la correspondencia y el auditor corrige. Insumos SINTÉTICOS."""
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import cita_s04_fixtures as fx
from c4a import cita
from c4a.util import sha256_file

ESTADOS = re.compile(r"(?i)\b(cumple|parcial|no-cumple|no-evaluado|no-aplica)\b")


def catalogos_vacios():
    return [{"marco": m, "fuente": "catálogo sintético vacío", "controles": [], "aviso": None}
            for m in cita.MARCOS_CONSTITUCION]


def control_del_catalogo(marco):
    cat = next(c for c in cita._catalogos() if c["marco"] == marco)
    return cat["controles"][0][0]


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz)
        cita.abrir(self.raiz, fecha=fx.FECHA)

    def tearDown(self):
        self._tmp.cleanup()

    def leer(self):
        return json.loads((self.raiz / cita.ARCHIVO_JSON).read_text(encoding="utf-8"))

    def bytes_json(self):
        return (self.raiz / cita.ARCHIVO_JSON).read_bytes()

    def primera(self):
        return self.leer()["citas"][0]


class TestPropuesta(Base):
    def test_sc002_sc011_riesgo_huella_fundamento_y_evidencia(self):
        c = self.leer()
        self.assertRegex(c["entrega"]["entrega_sha256"], r"^[0-9a-f]{64}$")
        for x in c["citas"]:
            self.assertRegex(x["riesgo"]["id"], r"^R-[0-9a-f]{10}$")
            self.assertTrue(x["riesgo"]["condicion"])
            self.assertTrue(x["fundamento"].strip())
            self.assertTrue(x["evidencias"])
            for ev in x["evidencias"]:
                self.assertTrue(ev["tipo"] and (ev["copia"] or ev["ubicacion_original"]))
                self.assertRegex(ev["sha256_guardado"] or ev["sha256_original"], r"^[0-9a-f]{64}$")

    def test_fr005_identificador_solo_si_consta_en_el_catalogo(self):
        catalogos = {c["marco"]: {k[0] for k in c["controles"]} for c in cita._catalogos()}
        for x in self.leer()["citas"]:
            if x["identificador"]["estado"] == cita.CONFIRMADO:
                self.assertIn(x["control"], catalogos[x["marco"]])
                self.assertTrue(x["identificador"]["fuente"])
            else:
                self.assertEqual(x["identificador"]["estado"], cita.PENDIENTE)

    def test_fr005_eleccion_por_terminos_y_desempate_por_orden(self):
        cats = [{"marco": cita.MARCO_ISO, "fuente": "iso sintético", "aviso": None,
                 "controles": [("A.1", "uno", frozenset({"cifrado"})), ("A.2", "dos", frozenset({"cifrado", "datos"}))]},
                {"marco": cita.MARCO_CIS, "fuente": "cis sintético", "aviso": None,
                 "controles": [("9", "nueve", frozenset({"cifrado", "datos"}))]}]
        riesgo = {"id": "R-0000000001", "condicion": "c", "dominio": {"valor": "Cifrado de datos"},
                  "criterio": "", "impacto": "", "evidencias": []}
        x = cita._proponer(riesgo, cats)
        self.assertEqual((x["marco"], x["control"]), (cita.MARCO_ISO, "A.2"))  # empate ISO/CIS → orden
        self.assertIn("cifrado, datos", x["fundamento"])
        self.assertEqual(x["identificador"], {"estado": cita.CONFIRMADO, "fuente": "iso sintético"})

    def test_fr005_sin_candidato_pendiente_sin_inventar(self):
        riesgo = {"id": "R-0000000002", "condicion": "c", "dominio": {"valor": "zzz"},
                  "criterio": "", "impacto": "", "evidencias": []}
        x = cita._proponer(riesgo, cita._catalogos())
        self.assertIsNone(x["control"])
        self.assertIsNone(x["marco"])
        self.assertEqual(x["identificador"], {"estado": cita.PENDIENTE, "fuente": None})
        self.assertIn("ningún control del catálogo coincide con los términos del riesgo", x["fundamento"].lower())

    def test_fr006_propuesta_sin_estados_de_cumplimiento(self):
        self.assertIsNone(ESTADOS.search((self.raiz / cita.ARCHIVO_JSON).read_text(encoding="utf-8")))
        self.assertIsNone(ESTADOS.search((self.raiz / cita.ARCHIVO_MD).read_text(encoding="utf-8")))


class TestCorregir(Base):
    def test_esc1_fr007_corregir_control_queda_en_historial(self):
        x = self.primera()
        ident = control_del_catalogo(cita.MARCO_CIS)
        n = cita.corregir(self.raiz, x["id"], "marco", cita.MARCO_CIS, "otro marco", "Auditor", fx.FECHA)
        n = cita.corregir(self.raiz, x["id"], "control", ident, "consta en el catálogo", "Auditor", fx.FECHA)
        self.assertEqual(n["id"], x["id"])
        self.assertEqual((n["marco"], n["control"]), (cita.MARCO_CIS, ident))
        self.assertEqual(n["identificador"]["estado"], cita.CONFIRMADO)
        self.assertEqual(n["estado_aprobacion"], "revisado")
        corr = n["correcciones"][-1]
        self.assertEqual(corr, {"autor": "Auditor", "fecha": fx.FECHA, "campo": "control",
                                "anterior": x["control"], "nuevo": ident, "motivo": "consta en el catálogo"})
        self.assertEqual(self.leer()["estado_aprobacion"], "revisado")
        self.assertEqual(self.leer()["historial"][-1]["tipo"], "correccion")
        n2 = cita.corregir(self.raiz, x["id"], "control", "X.99.99", "aporte sin base", "Auditor", fx.FECHA)
        self.assertEqual(n2["identificador"]["estado"], cita.PENDIENTE)
        n3 = cita.corregir(self.raiz, x["id"], "control", cita.PENDIENTE, "sin control", "Auditor", fx.FECHA)
        self.assertIsNone(n3["control"])

    def test_fr007_corregir_fundamento(self):
        x = self.primera()
        n = cita.corregir(self.raiz, x["id"], "fundamento", "Fundamento del auditor", "precisión", "Auditor", fx.FECHA)
        self.assertEqual(n["fundamento"], "Fundamento del auditor")

    def test_esc2_rechazos_no_modifican(self):
        x = self.primera()
        antes = self.bytes_json()
        casos = [
            ("control", "A.8.8", "", "Auditor"),                    # sin motivo
            ("control", "A.8.8", "motivo", ""),                     # sin autor
            ("control", "A.8.8", "el control cumple", "Auditor"),   # estado de cumplimiento
            ("fundamento", "queda no-cumple", "m", "Auditor"),
            ("riesgo", "x", "m", "Auditor"),                        # campo no corregible
            ("marco", "ISO 27001", "m", "Auditor"),                 # marco fuera del contrato
        ]
        for campo, valor, motivo, autor in casos:
            with self.assertRaises(cita.CitaError) as cm:
                cita.corregir(self.raiz, x["id"], campo, valor, motivo, autor, fx.FECHA)
            self.assertEqual(cm.exception.codigo, 1, (campo, valor, motivo))
            self.assertEqual(antes, self.bytes_json())
        with self.assertRaises(cita.CitaError) as cm:
            cita.corregir(self.raiz, "C-0000000000", "fundamento", "x", "m", "Auditor")
        self.assertEqual(cm.exception.codigo, 1)
        self.assertEqual(antes, self.bytes_json())

    def test_agregar_correspondencia_adicional_con_fundamento(self):
        x = self.primera()
        n = cita.agregar(self.raiz, x["id"], cita.MARCO_NIST, "PROTECT", "función de protección",
                         "relacionar con NIST", "Auditor", fx.FECHA)
        ad = n["correspondencias_adicionales"]
        self.assertEqual(len(ad), 1)
        self.assertEqual((ad[0]["marco"], ad[0]["control"], ad[0]["fundamento"], ad[0]["motivo"]),
                         (cita.MARCO_NIST, "PROTECT", "función de protección", "relacionar con NIST"))
        self.assertEqual(ad[0]["identificador"]["estado"], cita.CONFIRMADO)
        self.assertEqual(n["estado_aprobacion"], "revisado")

    def test_agregar_marco_fuera_de_la_constitucion_es_aporte(self):
        x = self.primera()
        n = cita.agregar(self.raiz, x["id"], "NIST SP 800-53 Rev.5", "AC-6", "mínimo privilegio",
                         "aporte", "Auditor", fx.FECHA, fuente="catálogo público del NIST")
        ad = n["correspondencias_adicionales"][0]
        self.assertEqual(ad["marco"], cita.MARCO_APORTE)
        self.assertEqual(ad["marco_declarado"], "NIST SP 800-53 Rev.5")
        self.assertEqual(ad["identificador"], {"estado": cita.PENDIENTE, "fuente": "catálogo público del NIST"})
        with self.assertRaises(cita.CitaError):
            cita.agregar(self.raiz, x["id"], cita.MARCO_ISO, "A.8.8", "", "m", "Auditor")

    def test_esc5_descartar_y_restablecer(self):
        x = self.primera()
        n = cita.descartar(self.raiz, x["id"], "no corresponde", "Auditor", fx.FECHA)
        self.assertIn(cita.MARCA_DESCARTADO, n["marcas"])
        self.assertEqual(len(self.leer()["citas"]), fx.R_FIXTURE)  # no se borra
        with self.assertRaises(cita.CitaError):
            cita.descartar(self.raiz, x["id"], "otra vez", "Auditor", fx.FECHA)
        n = cita.restablecer(self.raiz, x["id"], "sí corresponde", "Auditor", fx.FECHA)
        self.assertNotIn(cita.MARCA_DESCARTADO, n["marcas"])
        tipos = [e["tipo"] for e in self.leer()["historial"]]
        self.assertEqual(tipos[-2:], ["descarte", "restablecimiento"])
        with self.assertRaises(cita.CitaError):
            cita.restablecer(self.raiz, x["id"], "nada que restablecer", "Auditor", fx.FECHA)
        with self.assertRaises(cita.CitaError):
            cita.restablecer(self.raiz, x["id"], "", "Auditor", fx.FECHA)


class TestFirmar(Base):
    def test_esc3_fr008_firmar_desde_revisado_y_anulacion(self):
        with self.assertRaises(cita.CitaError) as cm:
            cita.firmar(self.raiz, "Auditor", "sin revisar", fx.FECHA)
        self.assertEqual(cm.exception.codigo, 1)
        cita.revisar(self.raiz, "Auditor", "revisión", fx.FECHA)
        for firmante, motivo in (("", "m"), ("Auditor", "")):
            with self.assertRaises(cita.CitaError):
                cita.firmar(self.raiz, firmante, motivo, fx.FECHA)
        f = cita.firmar(self.raiz, "Auditor", "firma sintética", fx.FECHA)
        guardada = json.loads((self.raiz / cita.ARCHIVO_FIRMA).read_text(encoding="utf-8"))
        self.assertEqual(f, guardada)
        self.assertEqual(f["sha256"], sha256_file(self.raiz / cita.ARCHIVO_JSON))
        self.assertEqual(f["archivo"], cita.ARCHIVO_JSON)
        self.assertEqual(f["citas_al_firmar"], fx.R_FIXTURE)
        self.assertIn("pendientes_al_firmar", f)
        self.assertIn("no abre la compuerta", f["nota"])
        self.assertEqual(cita.estado_efectivo(self.raiz), "firmado")
        x = self.primera()
        cita.corregir(self.raiz, x["id"], "fundamento", "otro fundamento", "ajuste", "Auditor", fx.FECHA)
        self.assertFalse((self.raiz / cita.ARCHIVO_FIRMA).exists())
        self.assertEqual(self.leer()["historial"][-1]["tipo"], "firma_anulada")
        self.assertEqual(cita.estado_efectivo(self.raiz), "revisado")

    def test_esc4_firma_rechazada_si_falta_el_marco(self):
        with tempfile.TemporaryDirectory() as otro:
            raiz = Path(otro)
            fx.construir(raiz)
            with mock.patch.object(cita, "_catalogos", catalogos_vacios):
                c = cita.abrir(raiz, fecha=fx.FECHA)
                cita.revisar(raiz, "Auditor", "revisión", fx.FECHA)
                with self.assertRaises(cita.CitaError) as cm:
                    cita.firmar(raiz, "Auditor", "firma", fx.FECHA)
                self.assertEqual(cm.exception.codigo, 1)
                for x in c["citas"]:
                    self.assertIn(x["id"], str(cm.exception))
                self.assertFalse((raiz / cita.ARCHIVO_FIRMA).exists())
                for x in c["citas"]:
                    cita.corregir(raiz, x["id"], "marco", cita.MARCO_APORTE, "marco del auditor", "Auditor", fx.FECHA)
                with self.assertRaises(cita.CitaError):  # aporte sin fuente declarada
                    cita.firmar(raiz, "Auditor", "firma", fx.FECHA)
                for x in c["citas"]:
                    cita.corregir(raiz, x["id"], "fuente", "norma declarada por el auditor", "fuente", "Auditor",
                                  fx.FECHA)
                f = cita.firmar(raiz, "Auditor", "firma con pendientes declarados", fx.FECHA)
                self.assertEqual(f["pendientes_al_firmar"], fx.R_FIXTURE)

    def test_firmar_ignora_citas_descartadas_sin_marco(self):
        with tempfile.TemporaryDirectory() as otro:
            raiz = Path(otro)
            fx.construir(raiz)
            with mock.patch.object(cita, "_catalogos", catalogos_vacios):
                c = cita.abrir(raiz, fecha=fx.FECHA)
                for x in c["citas"]:
                    cita.descartar(raiz, x["id"], "fuera", "Auditor", fx.FECHA)
                f = cita.firmar(raiz, "Auditor", "firma", fx.FECHA)
                self.assertEqual(f["citas_al_firmar"], fx.R_FIXTURE)

    def test_sc006_ningun_camino_llega_a_firmado_sin_firmar(self):
        x = self.primera()
        cita.corregir(self.raiz, x["id"], "fundamento", "f", "m", "Auditor", fx.FECHA)
        cita.agregar(self.raiz, x["id"], cita.MARCO_CIS, "3", "f", "m", "Auditor", fx.FECHA)
        cita.descartar(self.raiz, x["id"], "m", "Auditor", fx.FECHA)
        cita.restablecer(self.raiz, x["id"], "m", "Auditor", fx.FECHA)
        cita.revisar(self.raiz, "Auditor", "m", fx.FECHA)
        cita.abrir(self.raiz, fecha=fx.FECHA)
        self.assertNotEqual(cita.estado_efectivo(self.raiz), "firmado")
        self.assertFalse((self.raiz / cita.ARCHIVO_FIRMA).exists())
        for e in self.leer()["historial"][1:]:
            self.assertTrue(e["autor"] and e["fecha"] and e["motivo"])

    def test_sc007_mismas_correcciones_mismos_bytes(self):
        def recorrido(raiz):
            fx.construir(raiz)
            c = cita.abrir(raiz, fecha=fx.FECHA)
            x = c["citas"][0]["id"]
            cita.corregir(raiz, x, "fundamento", "fundamento", "m", "Auditor", fx.FECHA)
            cita.descartar(raiz, c["citas"][1]["id"], "m", "Auditor", fx.FECHA)
            cita.revisar(raiz, "Auditor", "m", fx.FECHA)
            return (raiz / cita.ARCHIVO_JSON).read_bytes(), (raiz / cita.ARCHIVO_MD).read_bytes()
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            self.assertEqual(recorrido(Path(a)), recorrido(Path(b)))


if __name__ == "__main__":
    unittest.main()
