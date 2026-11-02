"""S07 — US3: un dato no consta y la condición se conserva. FIXTURE SINTÉTICO — no es el
ejercicio (principio III)."""
import re
import tempfile
import unittest
from pathlib import Path

import encargo_fixtures as fx
from c4a import encargo
from c4a import enunciado
from c4a import registro

ESTADOS = re.compile(r"\b(cumple|parcial|no-cumple|no-evaluado|no-aplica)\b", re.IGNORECASE)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz)

    def tearDown(self):
        self._tmp.cleanup()

    def paso_de(self, c, fila):
        return next(p for p in c["pasos"] if p["sprint"] == "S02" and p["dominio"]["fila"] == fila)


class TestCondiciones(Base):
    def test_esc1_compuerta_cerrada_heredada(self):
        with fx.con_vacios(fx.VACIO_COMPUERTA):
            c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        p = self.paso_de(c, fx.VACIO_COMPUERTA["dominio"]["fila"])
        self.assertEqual(p["repetibilidad"], encargo.CONDICIONADA)
        k = p["condiciones"][0]
        self.assertEqual((k["origen"], k["vacio"], k["motivo"]),
                         ("S03", fx.VACIO_COMPUERTA["id"], registro.MOTIVO_COMPUERTA))
        self.assertIn("autorización esté firmada y vigente", k["texto"])
        self.assertIn("motivo heredado: compuerta cerrada", k["texto"])
        self.assertIn("confirmar antes el dominio en el alcance", k["texto"])

    def test_esc2_solicitud_documental(self):
        c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        p = next(x for x in c["pasos"] if x["sprint"] == "S02" and "Organizacionales" in x["dominio"]["valor"])
        self.assertEqual(p["tipo_evidencia"], encargo.EVIDENCIA_DOCUMENTAL)
        k = p["condiciones"][0]
        self.assertEqual(k["motivo"], registro.MOTIVO_DOCUMENTAL)
        self.assertIn("evidencia documental", k["texto"])
        self.assertIn("no se acredita con una prueba técnica", k["texto"])

    def test_activo_como_un_todo_conserva_su_vacio(self):
        c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        p = self.paso_de(c, None)
        self.assertEqual(p["dominio"]["valor"], registro.DOMINIO_ACTIVO)
        self.assertEqual(p["condiciones"][0]["motivo"], registro.MOTIVO_SIN_EVIDENCIA)

    def test_esc3_sin_estados_y_condicion_no_es_hecho(self):
        with fx.con_vacios(fx.VACIO_COMPUERTA):
            c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        for ruta in fx.archivos_generados(self.raiz):
            self.assertIsNone(ESTADOS.search(ruta.read_text(encoding="utf-8")), ruta.name)
        for p in c["pasos"]:
            if p["condiciones"]:
                self.assertNotEqual(p["repetibilidad"], encargo.REPETIBLE, p["id"])
        self.assertIn(encargo.NOTA_CONDICION, (self.raiz / encargo.ARCHIVO_MD).read_text(encoding="utf-8"))

    def test_sc007_condiciones_heredadas_igual_a_vacios_de_s03(self):
        vacios = enunciado.entregar(self.raiz)["vacios"]
        c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        heredadas = [k for p in c["pasos"] for k in p["condiciones"] if k["origen"] == "S03"]
        self.assertEqual(len(heredadas), len(vacios))
        self.assertEqual({k["vacio"] for k in heredadas}, {v["id"] for v in vacios})
        self.assertEqual(c["contados"]["condiciones_heredadas"], len(vacios))
        self.assertEqual(c["resumen"]["vacios"], len(vacios))
        for v in vacios:
            k = next(k for k in heredadas if k["vacio"] == v["id"])
            self.assertEqual(k["motivo"], v["motivo"])

    def test_esc4_sc010_resumen_en_una_sola_seccion(self):
        with fx.con_vacios(fx.VACIO_COMPUERTA):
            c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        k = c["contados"]
        self.assertEqual(k["repetibles"] + k["condicionados"] + k["no_repetibles"], k["pasos"])
        self.assertEqual(k["condicionados"], sum(1 for p in c["pasos"] if p["condiciones"]))
        self.assertEqual(k["condiciones"], sum(len(p["condiciones"]) for p in c["pasos"]))
        md = (self.raiz / encargo.ARCHIVO_MD).read_text(encoding="utf-8")
        secciones = re.findall(r"^## Condiciones de la repetición \((\d+)\)$", md, re.MULTILINE)
        self.assertEqual(secciones, [str(k["condiciones"])])
        self.assertIn(f"{k['repetibles']} repetibles de inmediato · {k['condicionados']} condicionados", md)
        self.assertEqual(len(re.findall(r"^## Resumen$", md, re.MULTILINE)), 1)


if __name__ == "__main__":
    unittest.main()
