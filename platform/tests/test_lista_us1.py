"""S06 — US1: abrir la lista sin perfil. Insumos SINTÉTICOS (principio III): FIXTURE SINTÉTICO —
no es el ejercicio. Cubre FR-001 a FR-005, FR-010 a FR-012, FR-016, SC-001 a SC-003, SC-007, SC-010."""
import json
import re
import tempfile
import unittest
from pathlib import Path

import lista_fixtures as fx
from c4a import alcance
from c4a import lista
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
        return json.loads((self.raiz / lista.ARCHIVO_JSON).read_text(encoding="utf-8"))

    def generados(self):
        return [lista.ARCHIVO_JSON, lista.ARCHIVO_MD] + [lista.ruta_ficha(f["id"]) for f in self.leer()["filas"]]


class TestAbrir(Base):
    def test_esc1_sc001_cada_propuesta_cita_un_hecho_ancla(self):
        fx.construir(self.raiz)
        c = lista.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(sorted(f["identificador"] for f in c["filas"]), sorted(fx.CONTROLES_PROPUESTOS))
        hechos = {(x.get("hecho") or {}).get("id") for s in perfil.entregar(self.raiz)["secciones"] for x in s["riesgos"]}
        for f in c["filas"]:
            self.assertGreaterEqual(len(f["anclajes"]), 1, f["id"])
            for a in f["anclajes"]:
                self.assertEqual(a["tipo"], "hecho")
                self.assertIn(a["id"], hechos)
                self.assertIn(a["funcion"], perfil.FUNCIONES)
            self.assertTrue(f["justificacion"])
            self.assertEqual((f["marco"], f["version"]), (lista.MARCO, lista.VERSION))  # FR-005
            self.assertIn(f["identificador"], lista._catalogo())
            self.assertIn(f["estado_confirmacion"], lista.ESTADOS_CONFIRMACION)
            self.assertEqual(f["estado_aplicabilidad"], "propuesto")
            self.assertTrue(f["fuente"])

    def test_borde_mismo_control_desde_dos_funciones_una_fila(self):
        fx.construir(self.raiz)
        c = lista.abrir(self.raiz, fecha=fx.FECHA)
        ids = [f["identificador"] for f in c["filas"]]
        self.assertEqual(len(ids), len(set(ids)))
        uno = next(f for f in c["filas"] if f["identificador"] == "1")
        self.assertEqual(sorted({a["funcion"] for a in uno["anclajes"]}), ["Identificar", "Proteger"])

    def test_esc2_fr001_sin_perfil_codigo_2_sin_escribir(self):
        fx.construir(self.raiz, perfil_json=False)
        antes = sorted(p.name for p in (self.raiz / "03_hallazgos").iterdir())
        with self.assertRaises(lista.ListaError) as cm:
            lista.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 2)
        self.assertEqual(sorted(p.name for p in (self.raiz / "03_hallazgos").iterdir()), antes)

    def test_esc3_fr002_sc002_perfil_firmado_y_huella(self):
        fx.construir(self.raiz, perfil_firmado=True)
        c = lista.abrir(self.raiz, fecha=fx.FECHA)
        self.assertTrue(c["origen"]["firmado"])
        self.assertEqual(c["origen"]["sha256"], sha256_file(self.raiz / perfil.ARCHIVO_JSON))
        self.assertEqual(c["origen"]["entrega_sha256"],
                         lista.sha256_bytes(alcance.serializar(perfil.entregar(self.raiz))))
        for nombre in self.generados()[1:]:
            t = (self.raiz / nombre).read_text(encoding="utf-8")
            self.assertIn(c["origen"]["sha256"], t, nombre)
            self.assertIn("perfil firmado", t, nombre)

    def test_esc4_funcion_no_consta_no_ancla_y_se_declara(self):
        fx.construir(self.raiz)
        c = lista.abrir(self.raiz, fecha=fx.FECHA)
        for f in c["filas"]:
            self.assertNotIn("Gobernar", {a["funcion"] for a in f["anclajes"]})
        self.assertEqual(sorted(x["identificador"] for x in c["candidatos_alcance"]), sorted(fx.CANDIDATOS_ALCANCE))
        self.assertIn("Gobernar", {v["funcion"] for v in c["vacios"]})
        vista = (self.raiz / lista.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertIn(f"## Vacíos del perfil ({len(c['vacios'])})", vista)
        self.assertIn(f"## Candidatos desde el alcance ({len(c['candidatos_alcance'])})", vista)

    def test_borde_cero_hechos_no_propone_y_lo_declara(self):
        fx.construir(self.raiz)
        from c4a import cita
        for x in cita.entregar(self.raiz)["citas"]:
            cita.descartar(self.raiz, x["id"], "descarte sintético", fx.A, fx.FECHA)
        perfil.abrir(self.raiz, fecha=fx.FECHA)
        c = lista.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(c["filas"], [])
        self.assertTrue(c["candidatos_alcance"])
        self.assertTrue(any("Sin hechos ancla" in a for a in c["avisos"]))

    def test_sc007_fr010_determinismo(self):
        fx.construir(self.raiz)
        lista.abrir(self.raiz, fecha=fx.FECHA)
        a = {n: (self.raiz / n).read_bytes() for n in self.generados()}
        lista.abrir(self.raiz, fecha=fx.FECHA)
        self.assertEqual(a, {n: (self.raiz / n).read_bytes() for n in self.generados()})
        with tempfile.TemporaryDirectory() as otra:
            fx.construir(Path(otra))
            lista.abrir(otra, fecha=fx.FECHA)
            self.assertEqual(a[lista.ARCHIVO_JSON], (Path(otra) / lista.ARCHIVO_JSON).read_bytes())

    def test_sc010_fr011_solo_archivos_nuevos(self):
        fx.construir(self.raiz)
        carpeta = self.raiz / "03_hallazgos"
        (carpeta / "README.md").write_text("previo sintético\n", encoding="utf-8")
        (carpeta / "matriz_cumplimiento.csv").write_text("a,b\n", encoding="utf-8")
        antes = {p.name: sha256_file(p) for p in carpeta.iterdir() if p.is_file()}
        lista.abrir(self.raiz, fecha=fx.FECHA)
        fila = self.leer()["filas"][0]["id"]
        lista.corregir(self.raiz, fila, "justificacion", "Justificación del auditor", "ajuste", fx.A, fx.FECHA)
        despues = {p.name: sha256_file(p) for p in carpeta.iterdir() if p.is_file()}
        for nombre, huella in antes.items():
            self.assertEqual(despues[nombre], huella, nombre)
        nuevos = set(despues) - set(antes)
        self.assertTrue(nuevos and all(n.startswith("lista") for n in nuevos), nuevos)

    def test_fr012_fichas_con_el_contenido_del_json(self):
        fx.construir(self.raiz)
        c = lista.abrir(self.raiz, fecha=fx.FECHA)
        for f in c["filas"]:
            t = (self.raiz / lista.ruta_ficha(f["id"])).read_text(encoding="utf-8")
            for valor in (f["control"], f["identificador"], f["version"], f["estado_confirmacion"]):
                self.assertIn(valor, t)
            for a in f["anclajes"]:
                self.assertIn(a["id"], t)
            for e in f["evidencias"]:
                self.assertIn(e["sha256_guardado"], t)


class TestEsquema(Base):
    """El JSON canónico respeta contracts/lista_s06.schema.json (comprobación sin dependencias)."""

    def test_forma_del_contrato(self):
        ruta = Path(__file__).resolve().parents[2] / "specs/006-lista-cis/contracts/lista_s06.schema.json"
        if not ruta.exists():
            self.skipTest("esquema del contrato no disponible")
        esquema = json.loads(ruta.read_text(encoding="utf-8"))
        fx.construir(self.raiz, incidente_tecnico=True)
        lista.abrir(self.raiz, fecha=fx.FECHA)
        lista.anadir(self.raiz, "Control de ejemplo", "X.1", "justificación", "fuente declarada", "alta", fx.A, fx.FECHA)
        c = self.leer()
        self.assertEqual(set(c), set(esquema["required"]))
        self.assertEqual(set(c), set(esquema["properties"]))
        props = esquema["properties"]["filas"]["items"]
        for f in c["filas"]:
            self.assertEqual(set(f), set(props["required"]), f["id"])
            self.assertRegex(f["id"], props["properties"]["id"]["pattern"])
            for campo in ("estado_aplicabilidad", "estado_confirmacion", "estado_aprobacion", "por"):
                self.assertIn(f[campo], props["properties"][campo]["enum"], campo)
            for m in f["marcas"]:
                self.assertIn(m, props["properties"]["marcas"]["items"]["enum"])
        self.assertEqual(set(c["origen"]), set(esquema["properties"]["origen"]["required"]))
        self.assertEqual(set(c["catalogo"]), set(esquema["properties"]["catalogo"]["required"]))
        tipos = esquema["properties"]["historial"]["items"]["properties"]["tipo"]["enum"]
        for e in c["historial"]:
            self.assertIn(e["tipo"], tipos)


class TestBusquedaLimpia(Base):
    """SC-003 / FR-006 / FR-016: insumos con dirección de red, comando, puerto, credencial y estado."""

    def test_sc003_fr016_archivos_generados_limpios(self):
        fx.construir(self.raiz)
        lista.abrir(self.raiz, fecha=fx.FECHA)
        fila = self.leer()["filas"][0]["id"]
        f = lista.corregir(self.raiz, fila, "justificacion", "Aplica por lo visto en 192.0.2.10",
                           "ajuste con 203.0.113.5", fx.A, fx.FECHA)
        self.assertNotRegex(f["justificacion"], IP)
        self.assertIn(alcance.REMISION_RED, f["justificacion"])
        for texto in ("$ ls -la /tmp", "ejecutar sudo ls", "token=valor-sintetico", "puerto 8080 abierto",
                      "el control cumple", "queda parcial", "no-aplica"):
            antes = (self.raiz / lista.ARCHIVO_JSON).read_bytes()
            with self.assertRaises(lista.ListaError) as cm:
                lista.corregir(self.raiz, fila, "justificacion", texto, "motivo", fx.A, fx.FECHA)
            self.assertEqual(cm.exception.codigo, 1)
            self.assertEqual((self.raiz / lista.ARCHIVO_JSON).read_bytes(), antes)
        for nombre in self.generados():
            t = (self.raiz / nombre).read_text(encoding="utf-8")
            for patron in (ESTADOS, IP, COMANDO, PUERTO, CREDENCIAL):
                self.assertIsNone(patron.search(t), f"{nombre}: {patron.pattern}")


if __name__ == "__main__":
    unittest.main()
