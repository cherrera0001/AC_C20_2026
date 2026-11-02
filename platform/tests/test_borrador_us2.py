"""S09 — US2: la herramienta propone el borrador y el auditor corrige, agrega, revisa y firma.
Insumos: FIXTURE SINTÉTICO — no es el ejercicio (principio III)."""
import json
import tempfile
import unittest
from pathlib import Path

import borrador_fixtures as fx
from c4a import borrador
from c4a.util import sha256_file


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz)
        borrador.abrir(self.raiz, fecha=fx.FECHA)

    def tearDown(self):
        self._tmp.cleanup()

    def seccion(self, nombre):
        return next(s for s in borrador.cargar(self.raiz)["secciones"] if s["nombre"] == nombre)

    def bytes_json(self):
        return (self.raiz / borrador.ARCHIVO_JSON).read_bytes()

    def rechazo(self, *args, codigo=1):
        antes = self.bytes_json()
        with self.assertRaises(borrador.BorradorError) as cm:
            borrador.corregir(self.raiz, *args)
        self.assertEqual(cm.exception.codigo, codigo)
        self.assertEqual(self.bytes_json(), antes)
        return str(cm.exception)


class TestCorregir(Base):
    def test_esc1_correccion_con_motivo_queda_en_historial(self):
        anterior = self.seccion("resumen")["contenido"]
        s = borrador.corregir(self.raiz, "resumen", anterior + " Precisión del auditor.", "aclarar",
                              "Auditor", fx.FECHA)
        self.assertEqual(s["estado_aprobacion"], "revisado")
        corr = s["correcciones"][-1]
        self.assertEqual((corr["autor"], corr["fecha"], corr["anterior"], corr["motivo"]),
                         ("Auditor", fx.FECHA, anterior, "aclarar"))
        self.assertTrue(corr["nuevo"].endswith("Precisión del auditor."))
        c = borrador.cargar(self.raiz)
        self.assertEqual(c["estado_aprobacion"], "revisado")
        self.assertEqual(c["historial"][-1]["tipo"], "correccion")

    def test_esc2_sin_motivo_o_con_estado_de_cumplimiento_se_rechaza(self):
        texto = self.seccion("resumen")["contenido"]
        self.rechazo("resumen", texto + " ok", "", "Auditor", fx.FECHA)
        self.rechazo("resumen", texto + " El activo cumple.", "m", "Auditor", fx.FECHA)
        self.rechazo("resumen", texto, "m", "", fx.FECHA)

    def test_fr016_puertos_comandos_credenciales_rechazados_y_red_remitida(self):
        texto = self.seccion("resumen")["contenido"]
        self.rechazo("resumen", texto + " Abierto el puerto 8080.", "m", "Auditor", fx.FECHA)
        self.rechazo("resumen", texto + "\n$ sudo algo", "m", "Auditor", fx.FECHA)
        self.rechazo("resumen", texto + " password: x", "m", "Auditor", fx.FECHA)
        s = borrador.corregir(self.raiz, "resumen", texto + " Equipo 192.0.2.10 revisado.", "m", "Auditor", fx.FECHA)
        self.assertNotIn("192.0.2.10", s["contenido"])
        self.assertIn("[detalle de red en scope/autorizacion.md]", s["contenido"])

    def test_esc3_sc010_contradiccion_con_el_origen_rechazada_con_huella(self):
        texto = self.seccion("resumen")["contenido"]
        msg = self.rechazo("resumen", texto.replace(f"{fx.N_RIESGOS} riesgos", "1 riesgos"), "m", "Auditor", fx.FECHA)
        self.assertIn("contradice", msg)
        huella = self.seccion("resumen")["origenes"][0]["sha256"]
        self.assertIn(huella, msg)
        anexo = self.seccion("anexo")["contenido"]
        self.rechazo("anexo", "\n".join(anexo.splitlines()[:2]), "recortar", "Auditor", fx.FECHA)
        desarrollo = self.seccion("desarrollo")["contenido"]
        sin_cita = "\n".join(l for l in desarrollo.splitlines() if "`C-" not in l)
        self.assertIn("omite", self.rechazo("desarrollo", sin_cita, "m", "Auditor", fx.FECHA))
        encabezado = self.seccion("encabezado")["contenido"].replace("Comercial Andes Sur SpA", "Otra SpA")
        self.rechazo("encabezado", encabezado, "m", "Auditor", fx.FECHA)

    def test_fr007_reordenar_desarrollo_sin_omitir_nada_se_acepta(self):
        bloques = self.seccion("desarrollo")["contenido"].split("\n\n")
        s = borrador.corregir(self.raiz, "desarrollo", "\n\n".join(reversed(bloques)), "reordenar",
                              "Auditor", fx.FECHA)
        self.assertTrue(s["contenido"].startswith(bloques[-1]))

    def test_esc5_acciones_con_responsable_o_plazo_rechazadas(self):
        texto = self.seccion("acciones")["contenido"]
        msg = self.rechazo("acciones", texto + "\n- Responsable: equipo de TI", "m", "Auditor", fx.FECHA)
        self.assertIn("FR-006", msg)
        self.rechazo("acciones", texto + "\n- Corregir antes del 2026-12-01", "m", "Auditor", fx.FECHA)
        self.rechazo("acciones", texto + "\n- Plazo de dos semanas", "m", "Auditor", fx.FECHA)

    def test_seccion_inexistente_o_vacia_rechazada(self):
        self.rechazo("conclusion", "x", "m", "Auditor", fx.FECHA)
        self.rechazo("resumen", "   ", "m", "Auditor", fx.FECHA)


class TestAgregar(Base):
    def test_fr007_aporte_del_auditor_con_motivo(self):
        s = borrador.agregar(self.raiz, "Contexto del encargo", "El trabajo se hizo sobre lo declarado en el alcance.",
                             "contexto para el cliente", "Auditor", fx.FECHA)
        self.assertTrue(s["aporte"])
        self.assertEqual(s["nombre"], "aporte-contexto-del-encargo")
        nombres = [x["nombre"] for x in borrador.cargar(self.raiz)["secciones"]]
        self.assertEqual(nombres[-1], "anexo")
        self.assertIn("aporte-contexto-del-encargo", nombres)
        s2 = borrador.corregir(self.raiz, "aporte-contexto-del-encargo", "Texto corregido del aporte.",
                               "precisar", "Auditor", fx.FECHA)
        self.assertEqual(s2["contenido"], "Texto corregido del aporte.")

    def test_aporte_que_inventa_conteos_o_fechas_se_rechaza(self):
        antes = self.bytes_json()
        with self.assertRaises(borrador.BorradorError):
            borrador.agregar(self.raiz, "Extra", "Se hallaron 99 riesgos adicionales.", "m", "Auditor", fx.FECHA)
        with self.assertRaises(borrador.BorradorError):
            borrador.agregar(self.raiz, "Extra", "Responsable: Juan. Plazo de un mes.", "m", "Auditor", fx.FECHA)
        with self.assertRaises(borrador.BorradorError):
            borrador.agregar(self.raiz, "Extra", "El sistema no-cumple.", "m", "Auditor", fx.FECHA)
        self.assertEqual(self.bytes_json(), antes)


class TestFirmar(Base):
    def test_fr008_firmar_desde_borrador_o_sin_firmante_o_sin_justificacion_rechazado(self):
        with self.assertRaises(borrador.BorradorError):
            borrador.firmar(self.raiz, "Auditor", "firma", fx.FECHA)
        borrador.revisar(self.raiz, "Auditor", "revisión", fx.FECHA)
        for firmante, motivo in (("", "firma"), ("Auditor", "")):
            with self.assertRaises(borrador.BorradorError):
                borrador.firmar(self.raiz, firmante, motivo, fx.FECHA)
        self.assertFalse((self.raiz / borrador.ARCHIVO_FIRMA).exists())

    def test_esc4_firma_con_huella_de_los_bytes_y_anulacion_posterior(self):
        borrador.revisar(self.raiz, "Auditor", "revisión", fx.FECHA)
        f = borrador.firmar(self.raiz, "Auditor Principal", "firma sintética", fx.FECHA)
        self.assertEqual(f["sha256"], sha256_file(self.raiz / borrador.ARCHIVO_JSON))
        self.assertEqual(f["secciones_al_firmar"], 6)
        self.assertIn("compuerta", f["nota"])
        self.assertEqual(borrador.estado_efectivo(self.raiz), "firmado")
        borrador.revisar(self.raiz, "Auditor", "otra revisión", fx.FECHA)
        self.assertFalse((self.raiz / borrador.ARCHIVO_FIRMA).exists())
        self.assertEqual(borrador.cargar(self.raiz)["historial"][-1]["tipo"], "firma_anulada")
        self.assertEqual(borrador.estado_efectivo(self.raiz), "revisado")

    def test_sc006_ningun_camino_firma_solo(self):
        texto = self.seccion("resumen")["contenido"]
        borrador.corregir(self.raiz, "resumen", texto + " Nota.", "m", "Auditor", fx.FECHA)
        borrador.agregar(self.raiz, "Nota", "Aporte breve.", "m", "Auditor", fx.FECHA)
        borrador.revisar(self.raiz, "Auditor", "revisión", fx.FECHA)
        borrador.abrir(self.raiz)
        self.assertNotEqual(borrador.estado_efectivo(self.raiz), "firmado")
        c = borrador.cargar(self.raiz)
        for ev in c["historial"]:
            self.assertTrue(ev["autor"] and ev["fecha"] and ev["motivo"], ev)

    def test_fr008_firmar_rechazado_con_enlace_roto(self):
        borrador.revisar(self.raiz, "Auditor", "revisión", fx.FECHA)
        ev = next(e for e in borrador.cargar(self.raiz)["enlaces"] if e["tipo"] == "evidencia")
        fx.alterar(self.raiz / ev["ficha"], 0)
        with self.assertRaises(borrador.BorradorError) as cm:
            borrador.firmar(self.raiz, "Auditor", "firma", fx.FECHA)
        self.assertIn(ev["ficha"], str(cm.exception))

    def test_sc007_mismas_correcciones_mismos_bytes(self):
        otra = tempfile.TemporaryDirectory()
        self.addCleanup(otra.cleanup)
        raices = [self.raiz, Path(otra.name)]
        fx.construir(raices[1])
        borrador.abrir(raices[1], fecha=fx.FECHA)
        for r in raices:
            texto = next(s for s in borrador.cargar(r)["secciones"] if s["nombre"] == "resumen")["contenido"]
            borrador.corregir(r, "resumen", texto + " Nota.", "m", "Auditor", fx.FECHA)
        a, b = (json.loads((r / borrador.ARCHIVO_JSON).read_text(encoding="utf-8")) for r in raices)
        self.assertEqual(a["secciones"], b["secciones"])
        self.assertEqual(a["historial"], b["historial"])


if __name__ == "__main__":
    unittest.main()
