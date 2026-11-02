"""S05 — US1: abrir el perfil sin cita. Insumos SINTÉTICOS (principio III): FIXTURE SINTÉTICO —
no es el ejercicio. Cubre FR-001 a FR-004, FR-010 a FR-012, FR-016, SC-001 a SC-003, SC-007, SC-010."""
import json
import re
import tempfile
import unittest
from pathlib import Path

import perfil_fixtures as fx
from c4a import alcance
from c4a import cita
from c4a import perfil
from c4a.util import sha256_file

ESTADOS = re.compile(r"\b(cumple|parcial|no-cumple|no-evaluado|no-aplica)\b", re.IGNORECASE)
IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
COMANDO = re.compile(r"(?m)^\s*\$\s|\bsudo\b")  # «# » al inicio es un encabezado markdown
PUERTO = re.compile(r"(?i)\bpuertos?\s*:?\s*\d{1,5}\b")
CREDENCIAL = re.compile(r"(?i)\b(password|passwd|contraseña|clave|token|secret)\s*[=:]")


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def leer(self):
        return json.loads((self.raiz / perfil.ARCHIVO_JSON).read_text(encoding="utf-8"))

    def generados(self):
        c = self.leer()
        return [perfil.ARCHIVO_JSON, perfil.ARCHIVO_MD] + [perfil.ruta_ficha(s["funcion"]) for s in c["secciones"]]


class TestAbrir(Base):
    def test_esc1_sc001_seis_secciones_citas_y_vacios(self):
        fx.construir(self.raiz)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual([s["funcion"] for s in c["secciones"]], list(perfil.FUNCIONES))
        vigentes = {x["id"] for x in cita.entregar(self.raiz)["citas"]}
        self.assertEqual(len(vigentes), fx.N_RIESGOS)
        en_secciones = {x["cita"] for s in c["secciones"] for x in s["riesgos"]}
        sin = {x["id"] for x in c["sin_asignar"]}
        self.assertEqual(en_secciones | sin, vigentes)
        vacios = [v["id"] for s in c["secciones"] for v in s["vacios"]] + [v["id"] for v in c["vacios_comunes"]]
        self.assertEqual(len(vacios), fx.N_VACIOS)
        for s in c["secciones"]:  # FR-004: campos de cada sección
            for campo in ("funcion", "sintesis", "riesgos", "vacios", "falta", "evidencias",
                          "estado_aprobacion", "marcas", "correcciones", "no_consta"):
                self.assertIn(campo, s)
            for x in s["riesgos"]:
                self.assertIn("marco", x)
                self.assertIn(x["identificador"]["estado"], (cita.CONFIRMADO, cita.PENDIENTE))
                self.assertTrue(x["asignacion"]["fundamento"])
                self.assertTrue((x["hecho"] or {}).get("id", "").startswith("H-"))
            for v in s["vacios"]:
                self.assertTrue(v["motivo"])

    def test_esc2_fr001_sin_cita_codigo_2_sin_escribir(self):
        fx.construir(self.raiz, cita_json=False)
        antes = sorted(p.name for p in (self.raiz / "03_hallazgos").iterdir())
        with self.assertRaises(perfil.PerfilError) as cm:
            perfil.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 2)
        self.assertEqual(sorted(p.name for p in (self.raiz / "03_hallazgos").iterdir()), antes)

    def test_esc3_fr002_sc002_cita_firmada_y_huella(self):
        fx.construir(self.raiz, cita_firmada=True)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        self.assertTrue(c["origen"]["firmado"])
        self.assertEqual(c["origen"]["sha256"], sha256_file(self.raiz / cita.ARCHIVO_JSON))
        self.assertEqual(c["origen"]["entrega_sha256"],
                         perfil.sha256_bytes(alcance.serializar(cita.entregar(self.raiz))))
        for nombre in self.generados()[1:]:
            t = (self.raiz / nombre).read_text(encoding="utf-8")
            self.assertIn(c["origen"]["sha256"], t, nombre)
            self.assertIn("cita firmada", t, nombre)
        self.assertNotIn("El perfil se basa en una cita no firmada.", c["avisos"])

    def test_esc3_cita_no_firmada_se_declara(self):
        fx.construir(self.raiz)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        self.assertFalse(c["origen"]["firmado"])
        self.assertIn("El perfil se basa en una cita no firmada.", c["avisos"])
        self.assertIn("cita no firmada", (self.raiz / perfil.ARCHIVO_MD).read_text(encoding="utf-8"))

    def test_esc4_cita_descartada_o_alterada_no_se_asigna(self):
        fx.construir(self.raiz)
        descartada = fx.cita_por_condicion(self.raiz, fx.AFIRMACION_RED)
        cita.descartar(self.raiz, descartada, "descarte sintético", fx.A, fx.FECHA)
        alterada = fx.cita_por_condicion(self.raiz, fx.AFIRMACION_CIFRADO)
        copia = next(c for c in cita.cargar(self.raiz)["citas"] if c["id"] == alterada)["evidencias"][0]["copia"]
        fx.alterar(self.raiz / copia)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        asignadas = {x["cita"] for s in c["secciones"] for x in s["riesgos"]} | {x["id"] for x in c["sin_asignar"]}
        self.assertNotIn(descartada, asignadas)
        self.assertNotIn(alterada, asignadas)
        marcas = {x["cita"]: x["marcas"] for x in c["citas_excluidas"]}
        self.assertIn(cita.MARCA_DESCARTADO, marcas[descartada])
        self.assertIn(cita.MARCA_ALTERADA, marcas[alterada])
        self.assertTrue(any(descartada in a for a in c["avisos"]))

    def test_fr005_propuesta_por_dominio_y_resultado(self):
        fx.construir(self.raiz)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        por = {s["funcion"]: {x["cita"] for x in s["riesgos"]} for s in c["secciones"]}
        self.assertIn(fx.cita_por_condicion(self.raiz, fx.AFIRMACION_RED), por["Identificar"])
        self.assertIn(fx.cita_por_condicion(self.raiz, fx.AFIRMACION_CIFRADO), por["Proteger"])
        x = next(x for s in c["secciones"] for x in s["riesgos"])
        self.assertIn("Resultado técnico del hecho de origen", x["asignacion"]["fundamento"])
        self.assertEqual(x["asignacion"]["por"], perfil.POR_HERRAMIENTA)

    def test_fr005_nist_informa_mas_de_una_funcion(self):
        fx.construir(self.raiz, nist=True)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        cid = fx.cita_por_condicion(self.raiz, fx.AFIRMACION_VULN)
        funciones = [s["funcion"] for s in c["secciones"] if cid in {x["cita"] for x in s["riesgos"]}]
        self.assertEqual(funciones, ["Detectar", "Responder"])

    def test_sc007_fr010_determinismo(self):
        fx.construir(self.raiz)
        perfil.abrir(self.raiz, fecha=fx.FECHA)
        a = {n: (self.raiz / n).read_bytes() for n in self.generados()}
        perfil.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(a, {n: (self.raiz / n).read_bytes() for n in self.generados()})
        with tempfile.TemporaryDirectory() as otra:
            fx.construir(Path(otra))
            perfil.abrir(otra, fecha=fx.FECHA)
            self.assertEqual(a[perfil.ARCHIVO_JSON], (Path(otra) / perfil.ARCHIVO_JSON).read_bytes())

    def test_sc010_fr011_solo_archivos_nuevos(self):
        fx.construir(self.raiz)
        carpeta = self.raiz / "03_hallazgos"
        (carpeta / "README.md").write_text("previo sintético\n", encoding="utf-8")
        (carpeta / "matriz_cumplimiento.csv").write_text("a,b\n", encoding="utf-8")
        antes = {p.name: sha256_file(p) for p in carpeta.iterdir() if p.is_file()}
        perfil.abrir(self.raiz, fecha=fx.FECHA)
        perfil.corregir(self.raiz, "Proteger", "sintesis", "Lectura", "completar", fx.A, fx.FECHA)
        despues = {p.name: sha256_file(p) for p in carpeta.iterdir() if p.is_file()}
        for nombre, huella in antes.items():
            self.assertEqual(despues[nombre], huella, nombre)
        nuevos = set(despues) - set(antes)
        self.assertTrue(nuevos)
        self.assertTrue(all(n.startswith("perfil") for n in nuevos), nuevos)
        self.assertEqual([p for p in self.raiz.iterdir() if p.name.startswith("perfil")], [])

    def test_fr012_fichas_con_el_contenido_del_json(self):
        fx.construir(self.raiz)
        c = perfil.abrir(self.raiz, fecha=fx.FECHA)
        for s in c["secciones"]:
            t = (self.raiz / perfil.ruta_ficha(s["funcion"])).read_text(encoding="utf-8")
            self.assertIn(f"función {s['funcion']}", t)
            for x in s["riesgos"]:
                self.assertIn(x["cita"], t)
            for v in s["vacios"]:
                self.assertIn(v["id"], t)
            for e in s["evidencias"]:
                self.assertIn(e["sha256_guardado"], t)
            for f in s["falta"]:
                self.assertIn(f, t)


class TestEsquema(Base):
    """El JSON canónico respeta contracts/perfil_s05.schema.json (comprobación sin dependencias)."""

    def test_forma_del_contrato(self):
        ruta = Path(__file__).resolve().parents[2] / "specs/005-perfil-nist/contracts/perfil_s05.schema.json"
        if not ruta.exists():
            self.skipTest("esquema del contrato no disponible")
        esquema = json.loads(ruta.read_text(encoding="utf-8"))
        fx.construir(self.raiz, nist=True)
        perfil.abrir(self.raiz, fecha=fx.FECHA)
        cid = fx.cita_por_condicion(self.raiz, fx.AFIRMACION_RED)
        perfil.reasignar(self.raiz, cid, None, "sin función clara", fx.A, fx.FECHA)
        c = self.leer()
        self.assertEqual(set(c), set(esquema["required"]))
        self.assertEqual(set(c), set(esquema["properties"]))
        props = esquema["properties"]["secciones"]["items"]
        self.assertEqual(len(c["secciones"]), esquema["properties"]["secciones"]["minItems"])
        for s in c["secciones"]:
            self.assertEqual(set(s), set(props["required"]))
            self.assertIn(s["funcion"], props["properties"]["funcion"]["enum"])
            self.assertIn(s["estado_aprobacion"], props["properties"]["estado_aprobacion"]["enum"])
            self.assertIn(s["sintesis_por"], props["properties"]["sintesis_por"]["enum"])
            self.assertRegex(s["id"], props["properties"]["id"]["pattern"])
            rprops = props["properties"]["riesgos"]["items"]
            for x in s["riesgos"]:
                self.assertEqual(set(x), set(rprops["required"]))
                self.assertRegex(x["cita"], rprops["properties"]["cita"]["pattern"])
        origen = esquema["properties"]["origen"]
        self.assertEqual(set(c["origen"]), set(origen["required"]))
        self.assertEqual(c["origen"]["archivo"], origen["properties"]["archivo"]["const"])
        tipos = esquema["properties"]["historial"]["items"]["properties"]["tipo"]["enum"]
        for e in c["historial"]:
            self.assertIn(e["tipo"], tipos)


class TestBusquedaLimpia(Base):
    """SC-003 / FR-006 / FR-016: insumos con dirección de red, comando, puerto, credencial y estado."""

    def test_sc003_fr016_archivos_generados_limpios(self):
        fx.construir(self.raiz)
        perfil.abrir(self.raiz, fecha=fx.FECHA)
        s = perfil.corregir(self.raiz, "Proteger", "sintesis", "Lectura desde 192.0.2.10 y 198.51.100.7",
                            "ajuste con dirección de documentación 203.0.113.5", fx.A, fx.FECHA)
        self.assertNotRegex(s["sintesis"], IP)
        self.assertIn(alcance.REMISION_RED, s["sintesis"])
        for texto in ("$ ls -la /tmp", "ejecutar sudo ls", "password=valor-sintetico", "puerto 8080 abierto",
                      "la función cumple", "queda parcial", "no-aplica"):
            antes = (self.raiz / perfil.ARCHIVO_JSON).read_bytes()
            with self.assertRaises(perfil.PerfilError) as cm:
                perfil.corregir(self.raiz, "Proteger", "sintesis", texto, "motivo", fx.A, fx.FECHA)
            self.assertEqual(cm.exception.codigo, 1)
            self.assertEqual((self.raiz / perfil.ARCHIVO_JSON).read_bytes(), antes)
        for nombre in self.generados():
            t = (self.raiz / nombre).read_text(encoding="utf-8")
            for patron in (ESTADOS, IP, COMANDO, PUERTO, CREDENCIAL):
                self.assertIsNone(patron.search(t), f"{nombre}: {patron.pattern}")
            self.assertNotIn("sin hallazgos", t.lower())


if __name__ == "__main__":
    unittest.main()
