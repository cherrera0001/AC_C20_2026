"""S10 — US4: el registro del recorrido del tercero, la verificación y el origen cambiado.
La herramienta no simula el recorrido: las pruebas registran lo que un tercero declararía.
Insumos: FIXTURE SINTÉTICO — no es el ejercicio (principio III)."""
import tempfile
import unittest
from pathlib import Path

import borrador_fixtures as bfx
import cierre_fixtures as fx
from c4a import borrador, cierre


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        fx.construir(self.raiz)
        cierre.abrir(self.raiz, fecha=fx.FECHA)

    def tearDown(self):
        self._tmp.cleanup()


class TestRegistro(Base):
    def test_registrar_exige_el_informe_firmado(self):
        with self.assertRaises(cierre.CierreError) as cm:
            cierre.registrar(self.raiz, "Revisor Ajeno", "obs", 1, 1, fecha=fx.FECHA)
        self.assertIn("firmado", str(cm.exception))
        self.assertFalse((self.raiz / cierre.ARCHIVO_RECORRIDO).exists())

    def test_esc3_sc010_registro_completo_sin_anular_la_firma(self):
        fx.firmar_cierre(self.raiz)
        firma_antes = (self.raiz / cierre.ARCHIVO_FIRMA).read_bytes()
        n = cierre.cargar(self.raiz)["conteos"]["entradas"]
        reg = cierre.registrar(self.raiz, "Revisora Ajena", "recorrí una muestra por sección", 10, 9,
                               [], True, fx.FECHA)
        self.assertEqual((reg["tercero"], reg["fecha"], reg["recorridos"], reg["verificados"], reg["pendientes"]),
                         ("Revisora Ajena", fx.FECHA, 10, 9, 1))
        self.assertTrue(reg["entendido"])
        self.assertEqual(reg["conteos_herramienta"]["entradas"], n)
        self.assertEqual((self.raiz / cierre.ARCHIVO_FIRMA).read_bytes(), firma_antes)
        self.assertEqual(cierre.estado_efectivo(self.raiz), "firmado")
        md = (self.raiz / cierre.ARCHIVO_MD).read_text(encoding="utf-8")
        self.assertIn("Revisora Ajena", md)
        self.assertIn("entendió sin haber estado en la sala: sí", md)

    def test_sc010_discrepancia_del_tercero_anotada(self):
        fx.firmar_cierre(self.raiz)
        sano = cierre.cargar(self.raiz)["tabla"][0]["id"]
        reg = cierre.registrar(self.raiz, "Revisor", "no pude abrir esa ficha", 5, 4, [sano], False, fx.FECHA)
        self.assertEqual(reg["discrepancias"], [sano])
        self.assertIn("discrepancias con la herramienta", (self.raiz / cierre.ARCHIVO_MD).read_text(encoding="utf-8"))

    def test_conteos_imposibles_o_entradas_inexistentes_rechazados(self):
        fx.firmar_cierre(self.raiz)
        n = cierre.cargar(self.raiz)["conteos"]["entradas"]
        for args in ((n + 1, 1, []), (3, 4, []), (2, 2, [cierre.cargar(self.raiz)["tabla"][0]["id"]]),
                     (2, 1, ["T-0000000000"])):
            with self.assertRaises(cierre.CierreError):
                cierre.registrar(self.raiz, "Revisor", "obs", *args, fecha=fx.FECHA)

    def test_varios_terceros_se_acumulan_y_correo_se_enmascara(self):
        fx.firmar_cierre(self.raiz)
        cierre.registrar(self.raiz, "Uno", "obs", 1, 1, fecha=fx.FECHA)
        r = cierre.registrar(self.raiz, "Dos dos@ejemplo.cl", "obs", 1, 1, fecha=fx.FECHA)
        self.assertNotIn("dos@", r["tercero"])
        self.assertEqual(len(cierre.cargar_recorrido(self.raiz)["registros"]), 2)

    def test_recorrido_sobre_otra_version_se_informa(self):
        fx.firmar_cierre(self.raiz)
        cierre.registrar(self.raiz, "Uno", "obs", 1, 1, fecha=fx.FECHA)
        cierre.revisar(self.raiz, "Auditor", "cambio posterior", fx.FECHA)
        self.assertEqual(cierre.verificar(self.raiz)["recorridos_sobre_otra_version"], 1)


class TestVerificar(Base):
    def test_sc004_un_byte_del_json_detectado(self):
        fx.firmar_cierre(self.raiz)
        self.assertEqual(cierre.verificar(self.raiz)["codigo"], 0)
        fx.alterar(self.raiz / cierre.ARCHIVO_JSON, 60)
        v = cierre.verificar(self.raiz)
        self.assertEqual((v["codigo"], v["huella_ok"]), (3, False))

    def test_sc004_esc2_un_byte_de_una_evidencia_citada_detectado(self):
        fx.firmar_cierre(self.raiz)
        e = fx.entrada(self.raiz, "evidencia")
        fx.alterar(self.raiz / e["ficha"], 0)
        v = cierre.verificar(self.raiz)
        self.assertEqual(v["codigo"], 3)
        self.assertEqual(v["enlaces_rotos"][0]["ficha"], e["ficha"])
        self.assertIn("enlaces sin resolver", v["estado_informado"])

    def test_sc011_firmado_y_borrador_cambiado_codigo_4_sin_escribir(self):
        fx.firmar_cierre(self.raiz)
        bfx.cambiar_frases(self.raiz)
        borrador.abrir(self.raiz, autor="Auditor", motivo="frases corregidas")
        antes = (self.raiz / cierre.ARCHIVO_JSON).read_bytes()
        with self.assertRaises(cierre.CierreError) as cm:
            cierre.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 4)
        for accion in (lambda: cierre.revisar(self.raiz, "A", "m", fx.FECHA),
                       lambda: cierre.concluir(self.raiz, "x", "m", "A", fx.FECHA),
                       lambda: cierre.firmar(self.raiz, "A", "m", fx.FECHA),
                       lambda: cierre.registrar(self.raiz, "T", "o", 1, 1, fecha=fx.FECHA)):
            with self.assertRaises(cierre.CierreError) as cm:
                accion()
            self.assertEqual(cm.exception.codigo, 4)
        self.assertEqual((self.raiz / cierre.ARCHIVO_JSON).read_bytes(), antes)
        self.assertEqual(cierre.verificar(self.raiz)["codigo"], 4)

    def test_firmado_y_enlace_roto_abrir_no_reescribe_solo(self):
        fx.firmar_cierre(self.raiz)
        e = fx.entrada(self.raiz, "evidencia")
        fx.alterar(self.raiz / e["ficha"], 0)
        with self.assertRaises(cierre.CierreError) as cm:
            cierre.abrir(self.raiz)
        self.assertEqual(cm.exception.codigo, 4)
        c = cierre.abrir(self.raiz, autor="Auditor", motivo="se rehace para resolver el enlace")
        self.assertEqual(next(x for x in c["tabla"] if x["id"] == e["id"])["estado"], cierre.ENLACE_NO_VERIFICA)
        self.assertFalse((self.raiz / cierre.ARCHIVO_FIRMA).exists())

    def test_fr015_borrador_sin_cambiar_permite_resolver_tras_alterar_evidencia(self):
        e = fx.entrada(self.raiz, "evidencia")
        fx.alterar(self.raiz / e["ficha"], 0)
        cierre.abrir(self.raiz)
        cierre.resolver(self.raiz, e["id"], "declarado por el auditor", "Auditor", fx.FECHA)
        fx.firmar_cierre(self.raiz)
        self.assertEqual(cierre.verificar(self.raiz)["codigo"], 0)


if __name__ == "__main__":
    unittest.main()
