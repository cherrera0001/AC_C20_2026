"""S07 — US1: abrir el encargo sin lista. FIXTURE SINTÉTICO — no es el ejercicio (principio III)."""
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path

import encargo_fixtures as fx
from c4a import alcance
from c4a import encargo

ESTADOS = re.compile(r"\b(cumple|parcial|no-cumple|no-evaluado|no-aplica)\b", re.IGNORECASE)
IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
PUERTO = re.compile(r"(?i)\bpuertos?\s*:?\s*\d{1,5}\b")
# En Markdown «# » es un título, no un intérprete: se busca «$ », opciones largas y sudo.
COMANDO = re.compile(r"(?m)^\s*\$\s|(?:^|\s)--[a-z]|\bsudo\b")
CREDENCIAL = re.compile(r"(?i)\b(password|passwd|contraseña|clave|token|secret)\s*[=:]")
ESQUEMA = Path(__file__).resolve().parents[2] / "specs/007-encargo/contracts/encargo_s07.schema.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def leer(self):
        return json.loads((self.raiz / encargo.ARCHIVO_JSON).read_text(encoding="utf-8"))


class TestAbrir(Base):
    def test_esc1_sc001_cubre_sprints_y_dominios(self):
        fx.construir(self.raiz)
        c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual({p["sprint"] for p in c["pasos"]}, {"S01", "S02", "S03", "S04", "S05", "S06"})
        dominios = {f["id"] for f in alcance.cargar(self.raiz)["filas"]
                    if f["tipo"] == "dominio" and f["decision"] != "excluido"}
        cubiertos = {p["dominio"]["fila"] for p in c["pasos"] if p["sprint"] == "S02"}
        self.assertTrue(dominios <= cubiertos)
        for p in c["pasos"]:
            self.assertEqual(p["huella_origen"], c["cadena"][p["sprint"]]["sha256"], p["id"])
            self.assertTrue(p["entrada"] and p["salida_esperada"] and p["descripcion"])
        self.assertFalse((self.raiz / "01_plan/encargo_s07.firma.json").exists())

    def test_esc2_fr001_sin_lista_codigo_2_y_nada_escrito(self):
        fx.construir(self.raiz, completo=False)
        with self.assertRaises(encargo.EncargoError) as cm:
            encargo.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 2)
        self.assertEqual(fx.archivos_generados(self.raiz), [])

    def test_borde_falta_entrega_intermedia(self):
        fx.construir(self.raiz)
        (self.raiz / "03_hallazgos/enunciados_s03.json").unlink()
        with self.assertRaises(encargo.EncargoError) as cm:
            encargo.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 2)
        self.assertIn("enunciados_s03.json", str(cm.exception))
        self.assertEqual(fx.archivos_generados(self.raiz), [])

    def test_fr002_cadena_con_huellas_y_firma(self):
        fx.construir(self.raiz)
        c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(sorted(c["cadena"]), ["S01", "S02", "S03", "S04", "S05", "S06"])
        for s, x in c["cadena"].items():
            self.assertEqual(x["sha256"], sha(self.raiz / x["archivo"]), s)
            self.assertIsInstance(x["firmado"], bool)
            self.assertEqual(x["firmado"], x["estado"] == "firmado")
        no_firmadas = [s for s, x in c["cadena"].items() if not x["firmado"]]
        for s in no_firmadas:
            self.assertTrue(any(f"La entrega {s} no está firmada" in a for a in c["avisos"]))

    def test_fr003_dominio_y_tipo_de_evidencia(self):
        fx.construir(self.raiz)
        c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        s02 = [p for p in c["pasos"] if p["sprint"] == "S02"]
        for p in s02:
            self.assertIn(p["tipo_evidencia"], (encargo.EVIDENCIA_DOCUMENTAL, encargo.EVIDENCIA_TECNICA))
            self.assertIn(p["dominio"]["valor"], p["descripcion"])
            self.assertIn(p["tipo_evidencia"], p["descripcion"])
        documental = [p for p in s02 if "Organizacionales" in p["dominio"]["valor"]]
        self.assertEqual(documental[0]["tipo_evidencia"], encargo.EVIDENCIA_DOCUMENTAL)
        for p in c["pasos"]:
            if p["sprint"] != "S02":
                self.assertIsNone(p["dominio"])

    def test_sc005_dos_aperturas_bytes_identicos(self):
        fx.construir(self.raiz)
        encargo.abrir(self.raiz, fecha=fx.FECHA)
        antes = {p.name: p.read_bytes() for p in fx.archivos_generados(self.raiz)}
        encargo.abrir(self.raiz)  # sin fecha: la integridad toma la del último evento
        despues = {p.name: p.read_bytes() for p in fx.archivos_generados(self.raiz)}
        self.assertEqual(antes, despues)

    def test_sc008_fr010_solo_archivos_nuevos_en_01_plan(self):
        fx.construir(self.raiz)
        plan = self.raiz / "01_plan"
        plan.mkdir(parents=True, exist_ok=True)
        (plan / "README.md").write_bytes(b"plan previo\n")
        (plan / "plan.md").write_bytes(b"otro producto previo\n")
        antes = {p.name: sha(p) for p in plan.iterdir()}
        todo_antes = {p for p in self.raiz.rglob("*") if p.is_file()}
        encargo.abrir(self.raiz, fecha=fx.FECHA)
        for nombre, h in antes.items():
            self.assertEqual(sha(plan / nombre), h, nombre)
        nuevos = {p for p in self.raiz.rglob("*") if p.is_file()} - todo_antes
        for p in nuevos:
            self.assertEqual(p.parent, plan, p)
            self.assertTrue(p.name.startswith("encargo"), p)

    def test_fr014_no_toca_ni_transporta_la_autorizacion(self):
        fx.construir(self.raiz)
        scope = {p: sha(p) for p in (self.raiz / "scope").rglob("*") if p.is_file()}
        c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        for p, h in scope.items():
            self.assertEqual(sha(p), h, p)
        self.assertEqual(c["nota"], encargo.NOTA_COMPUERTA)
        self.assertIn(encargo.NOTA_COMPUERTA, (self.raiz / encargo.ARCHIVO_MD).read_text(encoding="utf-8"))
        self.assertEqual(encargo.entregar(self.raiz)["nota"], encargo.NOTA_COMPUERTA)
        texto = (self.raiz / encargo.ARCHIVO_JSON).read_text(encoding="utf-8")
        self.assertNotIn("autorizacion_sha256", texto)
        self.assertNotIn("compuerta_fecha", texto)

    def test_fr011_ficha_por_paso_con_el_mismo_contenido(self):
        fx.construir(self.raiz)
        c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        for p in c["pasos"]:
            ficha = (self.raiz / f"01_plan/encargo-{p['id']}.md").read_text(encoding="utf-8")
            self.assertIn(p["descripcion"], ficha)
            self.assertIn(p["huella_origen"], ficha)
            self.assertIn(p["repetibilidad"], ficha)
            for k in p["condiciones"]:
                self.assertIn(k["texto"], ficha)


class TestBusquedaLimpia(Base):
    """US1 escenario 4, SC-002, FR-005, FR-006: archivos generados sin formas prohibidas."""

    def test_sc002_cero_formas_prohibidas(self):
        fx.construir(self.raiz)
        c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        p = c["pasos"][0]["id"]
        encargo.corregir(self.raiz, p, "descripcion", "Fijar el alcance; detalle de red 192.0.2.10",
                         "precisar con la red documental 198.51.100.7", "Auditor", fx.FECHA)
        archivos = fx.archivos_generados(self.raiz)
        self.assertGreater(len(archivos), 4)
        for ruta in archivos:
            t = ruta.read_text(encoding="utf-8")
            for nombre, patron in (("estado", ESTADOS), ("ip", IP), ("puerto", PUERTO),
                                   ("comando", COMANDO), ("credencial", CREDENCIAL)):
                self.assertIsNone(patron.search(t), f"{nombre} en {ruta.name}")
        self.assertIn(alcance.REMISION_RED, self.leer()["pasos"][0]["descripcion"])


def _validar(valor, esquema, raiz_esquema, ruta="$"):
    """Validador mínimo de JSON Schema (type, const, enum, pattern, required,
    additionalProperties, properties, items, $ref) sin dependencias externas."""
    if "$ref" in esquema:
        nombre = esquema["$ref"].split("/")[-1]
        return _validar(valor, raiz_esquema["$defs"][nombre], raiz_esquema, ruta)
    errores = []
    tipos = esquema.get("type")
    if tipos is not None:
        tipos = tipos if isinstance(tipos, list) else [tipos]
        mapa = {"object": dict, "array": list, "string": str, "integer": int, "boolean": bool,
                "null": type(None)}
        if not any(isinstance(valor, mapa[t]) and not (t == "integer" and isinstance(valor, bool))
                   for t in tipos):
            return [f"{ruta}: tipo {type(valor).__name__} no es {tipos}"]
    if "const" in esquema and valor != esquema["const"]:
        errores.append(f"{ruta}: {valor!r} != {esquema['const']!r}")
    if "enum" in esquema and valor not in esquema["enum"]:
        errores.append(f"{ruta}: {valor!r} fuera de {esquema['enum']}")
    if "pattern" in esquema and isinstance(valor, str) and not re.search(esquema["pattern"], valor):
        errores.append(f"{ruta}: {valor!r} no cumple el patrón")
    if isinstance(valor, dict):
        for k in esquema.get("required", []):
            if k not in valor:
                errores.append(f"{ruta}: falta {k}")
        props = esquema.get("properties", {})
        if esquema.get("additionalProperties") is False:
            for k in valor:
                if k not in props:
                    errores.append(f"{ruta}: clave no prevista {k}")
        for k, sub in props.items():
            if k in valor:
                errores += _validar(valor[k], sub, raiz_esquema, f"{ruta}.{k}")
    if isinstance(valor, list) and "items" in esquema:
        for i, x in enumerate(valor):
            errores += _validar(x, esquema["items"], raiz_esquema, f"{ruta}[{i}]")
    return errores


class TestContrato(Base):
    def test_json_canonico_respeta_el_esquema(self):
        if not ESQUEMA.exists():
            self.skipTest("esquema del contrato no disponible")
        esquema = json.loads(ESQUEMA.read_text(encoding="utf-8"))
        fx.construir(self.raiz)
        c = encargo.abrir(self.raiz, fecha=fx.FECHA)
        p = c["pasos"][0]["id"]
        encargo.condicionar(self.raiz, p, "verificar con el responsable del activo", "precisar",
                            "Auditor", fx.FECHA)
        encargo.anadir(self.raiz, "Revisar la bitácora del laboratorio", "bitácora documental",
                       "nota del auditor", "aporte", "Auditor", fx.FECHA)
        encargo.excluir(self.raiz, p, "hoy no se repite", "Auditor", fx.FECHA)
        self.assertEqual(_validar(self.leer(), esquema, esquema), [])


if __name__ == "__main__":
    unittest.main()
