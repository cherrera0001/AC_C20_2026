"""S08 — US1: abrir las frases sin encargo. FIXTURE SINTÉTICO — no es el ejercicio (principio III)."""
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path

import frases_fixtures as fx
from c4a import encargo
from c4a import frases

ESTADOS = re.compile(r"\b(cumple|parcial|no-cumple|no-evaluado|no-aplica)\b", re.IGNORECASE)
IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
PUERTO = re.compile(r"(?i)\bpuertos?\s*:?\s*\d{1,5}\b")
COMANDO = re.compile(r"(?m)^\s*\$\s|(?:^|\s)--[a-z]|\bsudo\b")  # «# » en Markdown es un título
CREDENCIAL = re.compile(r"(?i)\b(password|passwd|contraseña|clave|token|secret)\s*[=:]")
ESQUEMA = Path(__file__).resolve().parents[2] / "specs/008-dos-frases/contracts/frases_s08.schema.json"


def archivos(raiz: Path):
    inf = Path(raiz) / "04_informe"
    return sorted(list(inf.glob("frases_s08*")) + list(inf.glob("frase-*.md")))


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def leer(self):
        return json.loads((self.raiz / frases.ARCHIVO_JSON).read_text(encoding="utf-8"))


class TestAbrir(Base):
    def test_esc1_sc001_mismos_conteos_y_sin_estados(self):
        fx.construir(self.raiz)
        c = frases.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(sorted(c["frases"]), ["gerencia", "tecnica"])
        g, t = c["frases"]["gerencia"]["texto"], c["frases"]["tecnica"]["texto"]
        for texto, nombre in ((g, "gerencia"), (t, "tecnica")):
            leidos = frases.contar(texto, nombre)
            self.assertEqual(leidos["riesgos"], [fx.N_RIESGOS])
            self.assertEqual(leidos["vacios"], [fx.N_VACIOS])
            self.assertIsNone(ESTADOS.search(texto))
        self.assertEqual(frases.verificar(self.raiz)["inconsistencias"], [])
        self.assertIn(f"{fx.N_RIESGOS} riesgos", g)

    def test_esc2_fr001_sin_encargo_codigo_2_y_nada_escrito(self):
        fx.construir(self.raiz, encargo_json=False)
        with self.assertRaises(frases.FrasesError) as cm:
            frases.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 2)
        self.assertEqual(archivos(self.raiz), [])

    def test_esc3_fr002_sc002_huella_y_estado_de_firma(self):
        fx.construir(self.raiz)
        c = frases.abrir(self.raiz, fecha=fx.FECHA)
        o = c["origen"]
        self.assertEqual(o["sha256"], hashlib.sha256((self.raiz / encargo.ARCHIVO_JSON).read_bytes()).hexdigest())
        self.assertFalse(o["firmado"])  # el encargo no se firma
        self.assertEqual(sorted(o["cadena"]), ["S01", "S02", "S03", "S04", "S05", "S06"])
        for x in o["cadena"].values():
            self.assertIsInstance(x["firmado"], bool)
        self.assertIn(o["sha256"], c["frases"]["tecnica"]["texto"])
        md = (self.raiz / frases.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertIn("## Estado de firma de las entregas del encargo", md)

    def test_esc4_fr005_vacios_con_la_misma_causa(self):
        fx.construir(self.raiz)
        c = frases.abrir(self.raiz, fecha=fx.FECHA)
        esperado = c["conteos"]["causas"]
        self.assertEqual(sum(esperado.values()), fx.N_VACIOS)
        for nombre in frases.FRASES:
            leidos = frases.contar(c["frases"][nombre]["texto"], nombre)
            self.assertEqual({m: n[0] for m, n in leidos["causas"].items()}, esperado, nombre)

    def test_fr004_sc003_gerencia_sin_identificadores_ni_rutas(self):
        fx.construir(self.raiz)
        c = frases.abrir(self.raiz, fecha=fx.FECHA)
        g = c["frases"]["gerencia"]["texto"]
        self.assertIsNone(frases._RE_ID_CONTROL.search(g))
        self.assertNotRegex(g, r"[0-9a-f]{16,}|\.json|\.md\b")
        t = c["frases"]["tecnica"]["texto"]
        self.assertIn("03_hallazgos/enunciado-*.md", t)
        self.assertIn(encargo.ARCHIVO_JSON, t)

    def test_sc003_busqueda_limpia_en_todos_los_archivos(self):
        fx.construir(self.raiz)
        frases.abrir(self.raiz, fecha=fx.FECHA)
        for ruta in archivos(self.raiz):
            t = ruta.read_text(encoding="utf-8")
            for nombre, patron in (("estado", ESTADOS), ("ip", IP), ("puerto", PUERTO),
                                   ("comando", COMANDO), ("credencial", CREDENCIAL)):
                self.assertIsNone(patron.search(t), f"{nombre} en {ruta.name}")

    def test_fr012_fichas_con_el_mismo_contenido(self):
        fx.construir(self.raiz)
        c = frases.abrir(self.raiz, fecha=fx.FECHA)
        for nombre, rel in (("gerencia", frases.FICHA_GERENCIA), ("tecnica", frases.FICHA_TECNICA)):
            ficha = (self.raiz / rel).read_text(encoding="utf-8")
            self.assertIn(c["frases"][nombre]["texto"], ficha)
            self.assertIn(c["origen"]["sha256"], ficha)

    def test_sc007_fr010_determinismo(self):
        fx.construir(self.raiz)
        frases.abrir(self.raiz, fecha=fx.FECHA)
        antes = {p.name: p.read_bytes() for p in archivos(self.raiz)}
        frases.abrir(self.raiz)
        self.assertEqual(antes, {p.name: p.read_bytes() for p in archivos(self.raiz)})

    def test_sc010_fr011_no_toca_previos_de_04_informe(self):
        fx.construir(self.raiz)
        inf = self.raiz / "04_informe"
        inf.mkdir(parents=True, exist_ok=True)
        previos = {}
        for nombre in ("informe_tecnico.md", "resumen_ejecutivo.md", "plan_remediacion.md"):
            (inf / nombre).write_bytes(f"producto previo {nombre}\n".encode())
            previos[nombre] = (inf / nombre).read_bytes()
        frases.abrir(self.raiz, fecha=fx.FECHA)
        for nombre, datos in previos.items():
            self.assertEqual((inf / nombre).read_bytes(), datos)
        nuevos = {p.name for p in inf.iterdir()} - set(previos)
        self.assertEqual(nuevos, {"frases_s08.json", "frases_s08.md", "frase-gerencia.md", "frase-tecnica.md"})


class TestCeroRiesgosYVacios(unittest.TestCase):
    """Caso borde: cero riesgos y cero vacíos; nunca «sin hallazgos» ni «todo en orden»."""

    def entrega(self, riesgos, vacios):
        return {"resumen": {"activo": "MaquinaSintetica", "riesgos": riesgos, "vacios": vacios,
                            "vacios_por_causa": ({"compuerta cerrada": vacios} if vacios else {}),
                            "controles_seleccionados": 0, "controles_pendientes": 0, "citas": 0,
                            "funciones_con_material": 0},
                "condiciones": [{"origen": "S03", "paso": "E-0000000001", "dominio": {"fila": "A-1", "valor": "D"},
                                 "motivo": "compuerta cerrada", "texto": "verificar con autorización"}] * (1 if vacios else 0)}

    def test_cero_riesgos(self):
        for vacios in (0, 1):
            p = frases._proponer(self.entrega(0, vacios), "0" * 64)
            contenido = {"frases": {n: {"texto": p[n]} for n in frases.FRASES}, "conteos": p["conteos"]}
            self.assertEqual(frases._inconsistencias(contenido), [], vacios)
            for n in frases.FRASES:
                self.assertIn(frases._CERO_RIESGOS, p[n])
                self.assertIsNone(frases._RE_FAVORABLE.search(p[n]))

    def test_causa_fuera_del_vocabulario(self):
        e = self.entrega(1, 2)
        e["resumen"]["vacios_por_causa"] = {"compuerta cerrada": 1, "otra causa sintética": 1}
        p = frases._proponer(e, "0" * 64)
        contenido = {"frases": {n: {"texto": p[n]} for n in frases.FRASES}, "conteos": p["conteos"]}
        self.assertIn("1 pendiente por otra causa sintética", p["gerencia"])
        self.assertEqual([x for x in frases._inconsistencias(contenido) if "causas" in x], [])


class TestContrato(Base):
    def test_json_canonico_respeta_el_esquema(self):
        if not ESQUEMA.exists():
            self.skipTest("esquema del contrato no disponible")
        from test_encargo_us1 import _validar
        esquema = json.loads(ESQUEMA.read_text(encoding="utf-8"))
        fx.construir(self.raiz)
        c = frases.abrir(self.raiz, fecha=fx.FECHA)
        frases.corregir(self.raiz, "gerencia", c["frases"]["gerencia"]["texto"] + " Versión del auditor.",
                        "precisar", "Auditor", fx.FECHA)
        self.assertEqual(_validar(self.leer(), esquema, esquema), [])


if __name__ == "__main__":
    unittest.main()
