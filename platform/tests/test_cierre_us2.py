"""S10 — US2: la herramienta propone la tabla de recorrido y el auditor corrige, concluye y firma.
Insumos: FIXTURE SINTÉTICO — no es el ejercicio (principio III)."""
import tempfile
import unittest
from pathlib import Path

import cierre_fixtures as fx
from c4a import borrador, cierre
from c4a.util import sha256_file


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz)
        cierre.abrir(self.raiz, fecha=fx.FECHA)

    def tearDown(self):
        self._tmp.cleanup()

    def bytes_json(self):
        return (self.raiz / cierre.ARCHIVO_JSON).read_bytes()

    def rechazo(self, funcion, *args, codigo=1, **kw):
        antes = self.bytes_json()
        with self.assertRaises(cierre.CierreError) as cm:
            funcion(self.raiz, *args, **kw)
        self.assertEqual(cm.exception.codigo, codigo)
        self.assertEqual(self.bytes_json(), antes)
        return str(cm.exception)

    def entrada_cita(self):
        return next(e for e in cierre.cargar(self.raiz)["tabla"] if e["afirmacion"].startswith("La cita"))


class TestCorregir(Base):
    def test_esc1_correccion_de_entrada_en_historial(self):
        e = self.entrada_cita()
        nuevo = e["afirmacion"] + " (lectura del auditor)"
        r = cierre.corregir(self.raiz, e["id"], nuevo, "precisar", "Auditor", fx.FECHA)
        self.assertEqual(r["afirmacion"], nuevo)
        corr = r["correcciones"][-1]
        self.assertEqual((corr["autor"], corr["fecha"], corr["campo"], corr["anterior"], corr["motivo"]),
                         ("Auditor", fx.FECHA, "afirmacion", e["afirmacion"], "precisar"))
        self.assertEqual(cierre.cargar(self.raiz)["estado_aprobacion"], "revisado")

    def test_fr007_agrupacion_de_la_tabla(self):
        e = self.entrada_cita()
        r = cierre.corregir(self.raiz, e["id"], "anexo", "agrupar en el anexo", "Auditor", fx.FECHA, campo="seccion")
        self.assertEqual(r["seccion"], "anexo")
        self.rechazo(cierre.corregir, e["id"], "inexistente", "m", "Auditor", fx.FECHA, campo="seccion")
        self.rechazo(cierre.corregir, e["id"], "x", "m", "Auditor", fx.FECHA, campo="ficha")

    def test_fr007_redaccion_de_una_seccion(self):
        s = next(x for x in cierre.cargar(self.raiz)["secciones"] if x["nombre"] == "resumen")
        r = cierre.corregir(self.raiz, None, s["contenido"] + " Redacción final.", "m", "Auditor", fx.FECHA,
                            seccion="resumen")
        self.assertTrue(r["contenido"].endswith("Redacción final."))
        self.rechazo(cierre.corregir, None, "Texto sin conteos ni nada.", "m", "Auditor", fx.FECHA,
                     seccion="anexo")

    def test_esc2_sin_motivo_o_con_estado_de_cumplimiento_rechazado(self):
        e = self.entrada_cita()
        self.rechazo(cierre.corregir, e["id"], e["afirmacion"] + " x", "", "Auditor", fx.FECHA)
        self.rechazo(cierre.corregir, e["id"], e["afirmacion"] + " cumple", "m", "Auditor", fx.FECHA)
        self.rechazo(cierre.corregir, "T-0000000000", "x", "m", "Auditor", fx.FECHA)

    def test_esc3_contradiccion_con_el_borrador_rechazada_con_huella(self):
        e = self.entrada_cita()
        msg = self.rechazo(cierre.corregir, e["id"], "Afirmación que ya no cita nada", "m", "Auditor", fx.FECHA)
        self.assertIn("contradice el borrador firmado", msg)
        self.assertIn(e["huella_esperada"], msg)
        s = next(x for x in cierre.cargar(self.raiz)["secciones"] if x["nombre"] == "resumen")
        msg = self.rechazo(cierre.corregir, None, s["contenido"].replace("3 riesgos", "7 riesgos"), "m",
                           "Auditor", fx.FECHA, seccion="resumen")
        self.assertIn(cierre.cargar(self.raiz)["origen"]["sha256"], msg)

    def test_fr016_datos_personales_enmascarados(self):
        e = self.entrada_cita()
        r = cierre.corregir(self.raiz, e["id"], e["afirmacion"] + " consultado a ana.perez@ejemplo.cl, +56 9 1234 5678",
                            "m", "Auditor", fx.FECHA)
        self.assertNotIn("ana.perez@", r["afirmacion"])
        self.assertIn("a***@ejemplo.cl", r["afirmacion"])
        self.assertNotIn("1234 5678", r["afirmacion"])


class TestConcluir(Base):
    def test_fr006_conclusion_del_auditor_identificada(self):
        k = cierre.concluir(self.raiz, "El trabajo verificable sostiene lo dicho en el resumen.",
                            "conclusión del auditor", "Auditor", fx.FECHA)
        self.assertEqual(k["autor"], "Auditor")
        self.assertEqual(k["nota"], cierre.NOTA_CONCLUSION)
        md = (self.raiz / cierre.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertIn("## Conclusiones del auditor", md)
        self.assertIn(cierre.NOTA_CONCLUSION, md)

    def test_fr006_conclusion_con_dictamen_o_conteo_inventado_rechazada(self):
        self.rechazo(cierre.concluir, "El activo no-cumple.", "m", "Auditor", fx.FECHA)
        self.rechazo(cierre.concluir, "Se hallaron 40 riesgos.", "m", "Auditor", fx.FECHA)

    def test_sin_conclusiones_el_informe_lo_dice(self):
        md = (self.raiz / cierre.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertIn("La herramienta no las genera.", md)


class TestFirmar(Base):
    def test_fr008_firmar_desde_borrador_o_sin_firmante_rechazado(self):
        self.rechazo(cierre.firmar, "Auditor", "f", fx.FECHA)
        cierre.revisar(self.raiz, "Auditor", "r", fx.FECHA)
        self.rechazo(cierre.firmar, "", "f", fx.FECHA)
        self.rechazo(cierre.firmar, "Auditor", "", fx.FECHA)
        self.assertFalse((self.raiz / cierre.ARCHIVO_FIRMA).exists())

    def test_esc4_firma_con_huella_y_anulacion_posterior(self):
        cierre.revisar(self.raiz, "Auditor", "r", fx.FECHA)
        f = cierre.firmar(self.raiz, "Auditor Principal", "cierre sintético", fx.FECHA)
        self.assertEqual(f["sha256"], sha256_file(self.raiz / cierre.ARCHIVO_JSON))
        self.assertIn("decisión del dueño", f["nota"])
        self.assertEqual(cierre.estado_efectivo(self.raiz), "firmado")
        cierre.revisar(self.raiz, "Auditor", "otra", fx.FECHA)
        self.assertFalse((self.raiz / cierre.ARCHIVO_FIRMA).exists())
        self.assertEqual(cierre.cargar(self.raiz)["historial"][-1]["tipo"], "firma_anulada")

    def test_esc5_sc005_firmar_con_enlace_sin_resolver_rechazado(self):
        e = fx.entrada(self.raiz, "evidencia")
        fx.alterar(self.raiz / e["ficha"], 0)
        cierre.revisar(self.raiz, "Auditor", "r", fx.FECHA)
        msg = self.rechazo(cierre.firmar, "Auditor", "f", fx.FECHA)
        self.assertIn(e["id"], msg)

    def test_sc006_ningun_camino_firma_solo_y_todo_cambio_con_autor_fecha_motivo(self):
        e = self.entrada_cita()
        cierre.corregir(self.raiz, e["id"], e["afirmacion"] + " (x)", "m", "Auditor", fx.FECHA)
        cierre.concluir(self.raiz, "Texto del auditor.", "m", "Auditor", fx.FECHA)
        cierre.revisar(self.raiz, "Auditor", "r", fx.FECHA)
        cierre.abrir(self.raiz)
        self.assertNotEqual(cierre.estado_efectivo(self.raiz), "firmado")
        for ev in cierre.cargar(self.raiz)["historial"]:
            self.assertTrue(ev["autor"] and ev["fecha"] and ev["motivo"], ev)

    def test_firmar_no_publica_nada_fuera_de_04_informe(self):
        cierre.revisar(self.raiz, "Auditor", "r", fx.FECHA)
        antes = sorted(p.relative_to(self.raiz).as_posix() for p in self.raiz.rglob("*") if p.is_file())
        cierre.firmar(self.raiz, "Auditor", "f", fx.FECHA)
        despues = sorted(p.relative_to(self.raiz).as_posix() for p in self.raiz.rglob("*") if p.is_file())
        self.assertEqual(set(despues) - set(antes), {cierre.ARCHIVO_FIRMA})
        self.assertTrue(borrador.verificar(self.raiz)["integro"])


if __name__ == "__main__":
    unittest.main()
