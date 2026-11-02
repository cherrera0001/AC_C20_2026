"""S04 US1 — Abrir la cita a partir de la entrega de S03. Insumos SINTÉTICOS (principio III)."""
import json
import re
import tempfile
import unittest
from pathlib import Path

import cita_s04_fixtures as fx
from c4a import alcance
from c4a import cita
from c4a import enunciado
from c4a.util import sha256_bytes, sha256_file

ESTADOS = re.compile(r"(?i)\b(cumple|parcial|no-cumple|no-evaluado|no-aplica)\b")
IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
PUERTO = re.compile(r"(?i)\bpuertos?\s*:?\s*\d{1,5}\b")
COMANDO = re.compile(r"(?m)^\s*\$\s|\bsudo\b|(?:^|\s)--[a-z]")
CREDENCIAL = re.compile(r"(?i)\b(password|passwd|contraseña|clave|token|secret)\s*[=:]")


def generados(raiz: Path):
    """Archivos que produce la cita en 03_hallazgos/."""
    h = raiz / "03_hallazgos"
    return sorted(list(h.glob("citas_s04.*")) + list(h.glob("cita-*.md")))


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def leer(self):
        return json.loads((self.raiz / cita.ARCHIVO_JSON).read_text(encoding="utf-8"))


class TestAbrir(Base):
    def test_esc1_sc001_r_citas_y_v_vacios(self):
        fx.construir(self.raiz, variantes=True)
        c = cita.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(len(c["citas"]), fx.R_FIXTURE)
        self.assertEqual(len(c["vacios"]), fx.V_FIXTURE)
        riesgos = {r["id"] for r in enunciado.entregar(self.raiz)["enunciados"]}
        self.assertEqual({x["riesgo"]["id"] for x in c["citas"]}, riesgos)
        for x in c["citas"]:
            self.assertRegex(x["id"], r"^C-[0-9a-f]{10}$")
            self.assertEqual(x["id"], cita.id_cita(x["riesgo"]["id"]))
            self.assertIn(x["identificador"]["estado"], cita.ESTADOS_IDENTIFICADOR)
            self.assertTrue(x["fundamento"].strip())
            self.assertIn(x["marco"], cita.MARCOS + (None,))
            self.assertEqual(x["estado_aprobacion"], "borrador")
        for v in c["vacios"]:
            self.assertEqual(set(v), {"id", "activo", "dominio", "motivo", "resultado", "marcas"})

    def test_contenido_canonico_exacto(self):
        fx.construir(self.raiz)
        cita.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(sorted(self.leer()), sorted(cita.CLAVES_CANONICAS))
        self.assertEqual(self.leer()["producto"], "S04 — La cita")
        self.assertEqual((self.raiz / cita.ARCHIVO_JSON).read_bytes(), alcance.serializar(self.leer()))

    def test_esc2_fr001_sin_entrega_codigo_2_sin_escribir(self):
        fx.construir(self.raiz, enunciado_json=False)
        antes = sorted(p for p in self.raiz.rglob("*") if p.is_file())
        with self.assertRaises(cita.CitaError) as cm:
            cita.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(cm.exception.codigo, 2)
        self.assertEqual(antes, sorted(p for p in self.raiz.rglob("*") if p.is_file()))
        self.assertEqual(generados(self.raiz), [])

    def test_fr002_cita_la_huella_de_la_entrega(self):
        fx.construir(self.raiz)
        c = cita.abrir(self.raiz, fecha=fx.FECHA)
        e = c["entrega"]
        self.assertEqual(e["archivo"], enunciado.ARCHIVO_JSON)
        self.assertEqual(e["sha256"], sha256_file(self.raiz / enunciado.ARCHIVO_JSON))
        self.assertEqual(e["entrega_sha256"],
                         sha256_bytes(alcance.serializar(enunciado.entregar(self.raiz))))
        self.assertFalse(e["firmado"])
        md = (self.raiz / cita.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertIn(e["entrega_sha256"], md)
        self.assertIn("enunciado no firmado", md)
        self.assertIn("La cita se basa en un enunciado no firmado.", c["avisos"])

    def test_esc3_enunciado_firmado(self):
        fx.construir(self.raiz, firmado=True)
        c = cita.abrir(self.raiz, fecha=fx.FECHA)
        self.assertTrue(c["entrega"]["firmado"])
        self.assertIn("enunciado firmado", (self.raiz / cita.ARCHIVO_MD).read_text(encoding="utf-8"))
        self.assertNotIn("La cita se basa en un enunciado no firmado.", c["avisos"])

    def test_esc4_fr003_marcados_en_s03_no_generan_cita_y_se_informan(self):
        fx.construir(self.raiz, variantes=True)
        descartado = fx.riesgo_por_afirmacion(self.raiz, fx.AFIRMACION_DESCARTADA)["id"]
        alterado = fx.riesgo_por_afirmacion(self.raiz, fx.AFIRMACION_ALTERADA)["id"]
        c = cita.abrir(self.raiz, fecha=fx.FECHA)
        riesgos = {x["riesgo"]["id"] for x in c["citas"]}
        self.assertNotIn(descartado, riesgos)
        self.assertNotIn(alterado, riesgos)
        avisos = "\n".join(c["avisos"])
        self.assertRegex(avisos, rf"{descartado} no genera cita vigente \(S03: [^)]*descartado")
        self.assertRegex(avisos, rf"{alterado} no genera cita vigente \(S03: [^)]*evidencia alterada")

    def test_t013_riesgo_duplicado_se_toma_el_primero(self):
        riesgo = {"id": "R-0123456789", "condicion": "condición sintética", "dominio": {"valor": "x"},
                  "criterio": "", "impacto": "", "evidencias": []}
        entrega = {"enunciados": [riesgo, dict(riesgo, condicion="otra")], "vacios": []}
        citas, _, avisos = cita._derivar(entrega, [], cita._catalogos())
        self.assertEqual(len(citas), 1)
        self.assertEqual(citas[0]["riesgo"]["condicion"], "condición sintética")
        self.assertTrue(any("repite el riesgo R-0123456789" in a for a in avisos))

    def test_cero_riesgos_lista_vacios_sin_decir_sin_hallazgos(self):
        fx.construir(self.raiz)
        for r in enunciado.entregar(self.raiz)["enunciados"]:
            enunciado.descartar(self.raiz, r["id"], "sin riesgos (sintético)", "Auditor", fx.FECHA)
        c = cita.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(c["citas"], [])
        self.assertEqual(len(c["vacios"]), fx.V_FIXTURE)
        md = (self.raiz / cita.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertIn("Ninguna cita", md)
        self.assertNotIn("sin hallazgos", md.lower())

    def test_sc007_dos_aperturas_bytes_identicos(self):
        fx.construir(self.raiz)
        cita.abrir(self.raiz, fecha=fx.FECHA)
        a = {p.name: p.read_bytes() for p in generados(self.raiz)}
        cita.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(a, {p.name: p.read_bytes() for p in generados(self.raiz)})

    def test_sc007_misma_entrada_en_otra_raiz_bytes_identicos(self):
        fx.construir(self.raiz)
        cita.abrir(self.raiz, fecha=fx.FECHA)
        with tempfile.TemporaryDirectory() as otro:
            otra = Path(otro)
            fx.construir(otra)
            cita.abrir(otra, fecha=fx.FECHA)
            self.assertEqual((self.raiz / cita.ARCHIVO_JSON).read_bytes(),
                             (otra / cita.ARCHIVO_JSON).read_bytes())

    def test_sc010_solo_archivos_nuevos_en_03_hallazgos(self):
        fx.construir(self.raiz)
        h = self.raiz / "03_hallazgos"
        (h / "README.md").write_text(f"{fx.ROTULO}\nREADME previo\n", encoding="utf-8")
        (h / "matriz_cumplimiento.csv").write_text("columna\nvalor\n", encoding="utf-8")
        antes = {p.name: sha256_file(p) for p in h.iterdir() if p.is_file()}
        fuera = {p: sha256_file(p) for p in self.raiz.rglob("*") if p.is_file() and h not in p.parents}
        cita.abrir(self.raiz, fecha=fx.FECHA)
        despues = {p.name: sha256_file(p) for p in h.iterdir() if p.is_file()}
        for nombre, huella in antes.items():
            self.assertEqual(despues[nombre], huella, nombre)
        nuevos = set(despues) - set(antes)
        self.assertTrue(nuevos)
        for n in nuevos:
            self.assertTrue(n.startswith("citas_s04.") or re.match(r"^cita-C-[0-9a-f]{10}\.md$", n), n)
        self.assertEqual(fuera, {p: sha256_file(p) for p in fuera})

    def test_fr012_una_ficha_por_cita_sin_evidencia_cruda(self):
        fx.construir(self.raiz)
        c = cita.abrir(self.raiz, fecha=fx.FECHA)
        for x in c["citas"]:
            ficha = (self.raiz / f"{cita.PREFIJO_FICHA}{x['id']}.md").read_text(encoding="utf-8")
            self.assertIn(x["riesgo"]["id"], ficha)
            self.assertIn(x["fundamento"], ficha)
            self.assertIn(x["evidencias"][0]["sha256_guardado"], ficha)
            self.assertIn("sugerencia explicada", ficha)
            self.assertNotIn(fx.ROTULO, ficha)  # el contenido de la evidencia no se copia


class TestEsquema(Base):
    """El JSON canónico respeta contracts/citas_s04.schema.json (comprobación sin dependencias)."""

    def test_forma_del_contrato(self):
        esquema_ruta = Path(__file__).resolve().parents[2] / "specs/004-cita-marco/contracts/citas_s04.schema.json"
        if not esquema_ruta.exists():
            self.skipTest("esquema del contrato no disponible")
        esquema = json.loads(esquema_ruta.read_text(encoding="utf-8"))
        fx.construir(self.raiz)
        c = cita.abrir(self.raiz, fecha=fx.FECHA)
        x0 = c["citas"][0]["id"]
        cita.agregar(self.raiz, x0, "Otro marco", "Z-1", "f", "m", "Auditor", fx.FECHA, fuente="fuente")
        c = self.leer()
        self.assertEqual(set(c), set(esquema["required"]))
        self.assertEqual(set(c), set(esquema["properties"]))
        props = esquema["properties"]["citas"]["items"]
        for x in c["citas"]:
            self.assertTrue(set(props["required"]) <= set(x) <= set(props["properties"]), x["id"])
            self.assertIn(x["marco"], props["properties"]["marco"]["enum"])
            self.assertIn(x["identificador"]["estado"], props["properties"]["identificador"]["properties"]["estado"]["enum"])
            self.assertRegex(x["riesgo"]["id"], props["properties"]["riesgo"]["properties"]["id"]["pattern"])
            for m in x["marcas"]:
                self.assertIn(m, props["properties"]["marcas"]["items"]["enum"])
        entrega = esquema["properties"]["entrega"]
        self.assertEqual(set(c["entrega"]), set(entrega["required"]))
        self.assertEqual(c["entrega"]["archivo"], entrega["properties"]["archivo"]["const"])


class TestBusquedaLimpia(Base):
    """T033 / SC-003 / FR-016: insumos con dirección de red, comando, puerto y credencial."""

    def test_sc003_fr016_archivos_generados_limpios(self):
        fx.construir(self.raiz)
        c = cita.abrir(self.raiz, fecha=fx.FECHA)
        x = c["citas"][0]["id"]
        n = cita.corregir(self.raiz, x, "fundamento", "Relación observada desde 192.0.2.10 y 198.51.100.7",
                          "ajuste con dirección de documentación 203.0.113.5", "Auditor", fx.FECHA)
        self.assertNotRegex(n["fundamento"], IP)
        self.assertIn(alcance.REMISION_RED, n["fundamento"])
        rechazos = ["$ ls -la /tmp", "ejecutar sudo ls", "password=valor-sintetico", "puerto 8080 abierto",
                    "el control cumple", "queda parcial"]
        for texto in rechazos:
            bytes_antes = (self.raiz / cita.ARCHIVO_JSON).read_bytes()
            with self.assertRaises(cita.CitaError) as cm:
                cita.corregir(self.raiz, x, "fundamento", texto, "motivo", "Auditor", fx.FECHA)
            self.assertEqual(cm.exception.codigo, 1, texto)
            with self.assertRaises(cita.CitaError):
                cita.corregir(self.raiz, x, "fundamento", "valor", texto, "Auditor", fx.FECHA)
            self.assertEqual(bytes_antes, (self.raiz / cita.ARCHIVO_JSON).read_bytes())
        cita.revisar(self.raiz, "Auditor", "revisión sintética", fx.FECHA)
        cita.firmar(self.raiz, "Auditor", "firma sintética", fx.FECHA)
        archivos = generados(self.raiz)
        self.assertIn(self.raiz / cita.ARCHIVO_FIRMA, archivos)
        for p in archivos:
            t = p.read_text(encoding="utf-8")
            for nombre, patron in (("estado", ESTADOS), ("ip", IP), ("puerto", PUERTO),
                                   ("comando", COMANDO), ("credencial", CREDENCIAL)):
                self.assertIsNone(patron.search(t), f"{p.name}: {nombre}")


if __name__ == "__main__":
    unittest.main()
