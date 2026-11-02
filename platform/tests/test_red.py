"""Issues #35 y #36: compuerta de red verificable, lista blanca, parada y evidencia.

Autorizaciones SINTÉTICAS rotuladas (tests/red_fixtures.py) y un ejecutor SIMULADO
inyectado. Ninguna prueba abre un socket ni lanza un proceso: se vigila con parches
que fallan si alguien lo intenta.
"""
import hashlib
import io
import re
import socket
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from c4a import cli, custodia, red
from c4a.evidence import verificar_sumas
import red_fixtures as fx

DENTRO = datetime(2030, 1, 10, 15, 0, tzinfo=timezone.utc)   # 12:00 en UTC-03:00: dentro de la ventana
PASO = {"objetivo": fx.HOST, "tecnica": "enumeracion", "descripcion": "paso sintético"}


def _prohibido(*_a, **_k):
    raise AssertionError("la prueba intentó usar red o procesos reales")


class _SinRedNiProcesos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)
        self._parches = [mock.patch.object(socket, "socket", _prohibido),
                         mock.patch.object(socket, "create_connection", _prohibido),
                         mock.patch.object(subprocess, "Popen", _prohibido),
                         mock.patch.object(subprocess, "run", _prohibido)]
        for p in self._parches:
            p.start()

    def tearDown(self):
        for p in self._parches:
            p.stop()
        self.tmp.cleanup()


class TestCompuerta(_SinRedNiProcesos):
    def test_autorizacion_sintetica_completa_abre(self):
        fx.preparar(self.raiz)
        r = red.evaluar(self.raiz, objetivo=fx.HOST, tecnica="enumeracion", ahora=DENTRO, ip_origen=fx.ORIGEN)
        self.assertEqual(r["resultado"], red.ABIERTA, r["motivos"])
        self.assertEqual(r["ventana"], "vigente")

    def test_no_firmada_rechaza(self):
        fx.preparar(self.raiz, estado="NO FIRMADA — COMPUERTA CERRADA")
        r = red.evaluar(self.raiz, ahora=DENTRO)
        self.assertEqual(r["resultado"], red.CERRADA)
        self.assertTrue(any("NO FIRMADA" in m for m in r["motivos"]))

    def test_autorizacion_real_del_repo_esta_cerrada(self):
        r = red.evaluar(fx.RAIZ_REPO, objetivo=None, tecnica="enumeracion")
        self.assertEqual(r["resultado"], red.CERRADA)
        self.assertEqual(r["estado_declarado"], "NO FIRMADA")

    def test_cada_campo_faltante_rechaza_con_motivo(self):
        campos = ["representante", "facultad", "auditor", "ip_origen", "rango", "hosts", "exclusiones",
                  "inicio", "fin", "zona", "contacto", "via", "firmante", "fecha_firma", "firma"]
        for c in campos:
            with self.subTest(campo=c):
                fx.preparar(self.raiz, **{c: "_(completar)_"})
                r = red.evaluar(self.raiz, ahora=DENTRO)
                self.assertEqual(r["resultado"], red.CERRADA)
                self.assertTrue(any("campos faltantes" in m for m in r["motivos"]), r["motivos"])

    def test_falta_el_archivo(self):
        r = red.evaluar(self.raiz, ahora=DENTRO)
        self.assertEqual(r["resultado"], red.CERRADA)
        self.assertTrue(any("falta scope/autorizacion.md" in m for m in r["motivos"]))

    def test_ventana_vencida_y_futura(self):
        fx.preparar(self.raiz)
        r = red.evaluar(self.raiz, ahora=DENTRO + timedelta(days=1))
        self.assertIn("ventana vencida", r["motivos"])
        r = red.evaluar(self.raiz, ahora=DENTRO - timedelta(days=1))
        self.assertIn("ventana aún no comienza", r["motivos"])

    def test_zona_horaria_cuenta(self):
        # 20:30 UTC = 17:30 en UTC-03:00 (dentro); en UTC+00:00 serían 20:30 (fuera)
        t = datetime(2030, 1, 10, 20, 30, tzinfo=timezone.utc)
        fx.preparar(self.raiz)
        self.assertEqual(red.evaluar(self.raiz, ahora=t)["ventana"], "vigente")
        fx.preparar(self.raiz, zona="UTC+00:00")
        self.assertEqual(red.evaluar(self.raiz, ahora=t)["ventana"], "vencida")

    def test_zona_nombrada_no_se_adivina(self):
        fx.preparar(self.raiz, zona="Zona/Inexistente")
        r = red.evaluar(self.raiz, ahora=DENTRO)
        self.assertEqual(r["resultado"], red.CERRADA)
        self.assertTrue(any("no resoluble" in m for m in r["motivos"]))

    def test_firma_futura_y_ventana_invertida(self):
        fx.preparar(self.raiz, fecha_firma="2031-01-01")
        self.assertIn("firma con fecha futura", red.evaluar(self.raiz, ahora=DENTRO)["motivos"])
        fx.preparar(self.raiz, inicio="2030-01-10 18:00", fin="2030-01-10 09:00")
        self.assertTrue(any("ventana inválida" in m for m in red.evaluar(self.raiz, ahora=DENTRO)["motivos"]))

    def test_objetivo_fuera_de_rango_excluido_o_nombre(self):
        fx.preparar(self.raiz)
        r = red.evaluar(self.raiz, objetivo=fx.FUERA, ahora=DENTRO)
        self.assertIn("objetivo fuera del rango autorizado", r["motivos"])
        r = red.evaluar(self.raiz, objetivo=fx.HOST_EXCLUIDO, ahora=DENTRO)
        self.assertIn("objetivo dentro de una exclusión", r["motivos"])
        self.assertIn("objetivo fuera de los host(s) autorizados", r["motivos"])
        r = red.evaluar(self.raiz, objetivo="activo.sintetico.invalid", ahora=DENTRO)
        self.assertTrue(any("no se resuelven nombres" in m for m in r["motivos"]))

    def test_ip_de_origen_distinta_rechaza(self):
        fx.preparar(self.raiz)
        r = red.evaluar(self.raiz, ahora=DENTRO, ip_origen=fx.FUERA)
        self.assertIn("la IP de origen de la estación no coincide con la autorizada", r["motivos"])

    def test_lista_blanca_y_prohibidas_desde_el_alcance(self):
        fx.preparar(self.raiz)
        r = red.evaluar(self.raiz, ahora=DENTRO)
        self.assertEqual(set(r["tecnicas_permitidas"]), set(red.TECNICAS_PERMITIBLES))
        for t in ("denegacion-servicio", "pivoting", "persistencia", "alteracion-datos",
                  "exfiltracion", "ingenieria-social"):
            with self.subTest(tecnica=t):
                r = red.evaluar(self.raiz, objetivo=fx.HOST, tecnica=t, ahora=DENTRO)
                self.assertEqual(r["resultado"], red.CERRADA)
                self.assertTrue(any("técnica prohibida" in m for m in r["motivos"]))
        r = red.evaluar(self.raiz, objetivo=fx.HOST, tecnica="tecnica-inventada", ahora=DENTRO)
        self.assertTrue(any("fuera de la lista blanca" in m for m in r["motivos"]))

    def test_lista_blanca_se_achica_si_el_alcance_la_achica(self):
        fx.preparar(self.raiz, alcance_real=False)
        (self.raiz / "scope" / "alcance.md").write_text(
            "# Alcance sintético\n\n## 5. Fuera de alcance\n\n- DoS\n\n## 6. Reglas de enganche\n\n"
            "3. **Técnicas permitidas:** reconocimiento pasivo.\n", encoding="utf-8")
        r = red.evaluar(self.raiz, objetivo=fx.HOST, tecnica="enumeracion", ahora=DENTRO)
        self.assertEqual(r["tecnicas_permitidas"], ["reconocimiento-pasivo"])
        self.assertEqual(r["resultado"], red.CERRADA)
        # el piso de prohibidas se mantiene aunque el texto no las nombre
        self.assertIn("persistencia", r["tecnicas_prohibidas"])

    def test_sin_plan_la_red_no_admite_excepcion(self):
        fx.preparar(self.raiz, plan=False)
        r = red.evaluar(self.raiz, ahora=DENTRO)
        self.assertTrue(any("01_plan/plan.md" in m for m in r["motivos"]))

    def test_no_modifica_los_documentos_de_scope(self):
        fx.preparar(self.raiz)
        antes = {p.name: p.read_bytes() for p in (self.raiz / "scope").iterdir()}
        red.evaluar(self.raiz, objetivo=fx.HOST, tecnica="enumeracion", ahora=DENTRO)
        self.assertEqual(antes, {p.name: p.read_bytes() for p in (self.raiz / "scope").iterdir()})


class TestSesionSimulada(_SinRedNiProcesos):
    def _ejecutor(self, respuestas):
        llamadas = []

        def simulado(paso):
            llamadas.append(paso)
            return respuestas[len(llamadas) - 1] if len(llamadas) <= len(respuestas) else {"salida": "ok"}
        return simulado, llamadas

    def test_con_autorizacion_no_firmada_no_ejecuta_nada(self):
        fx.preparar(self.raiz, estado="NO FIRMADA")
        sim, llamadas = self._ejecutor([])
        with self.assertRaises(red.CompuertaCerrada):
            red.ejecutar(self.raiz, [PASO], quien="rol", ejecutor=sim, reloj=lambda: DENTRO)
        self.assertEqual(llamadas, [])
        self.assertFalse((self.raiz / "evidence").exists())

    def test_un_paso_invalido_rechaza_la_sesion_entera(self):
        fx.preparar(self.raiz)
        sim, llamadas = self._ejecutor([])
        malo = dict(PASO, objetivo=fx.FUERA)
        with self.assertRaises(red.CompuertaCerrada):
            red.ejecutar(self.raiz, [PASO, malo], quien="rol", ejecutor=sim, reloj=lambda: DENTRO)
        self.assertEqual(llamadas, [])

    def test_ejecutor_por_defecto_se_niega(self):
        fx.preparar(self.raiz)
        with self.assertRaises(red.EjecucionDeshabilitada):
            red.ejecutar(self.raiz, [PASO], quien="rol", reloj=lambda: DENTRO)

    def test_evidencia_con_hash_de_bytes_guardados_y_custodia(self):
        fx.preparar(self.raiz)
        sim, llamadas = self._ejecutor([{"salida": "resultado sintético contacto persona@ejemplo.cl"},
                                        {"salida": "otro resultado sintético"}])
        r = red.ejecutar(self.raiz, [PASO, dict(PASO, tecnica="reconocimiento-pasivo")], quien="rol",
                         ejecutor=sim, reloj=lambda: DENTRO, run_id="RED-SINTETICO")
        self.assertEqual(r["estado"], "completada")
        self.assertEqual(len(llamadas), 2)
        carpeta = self.raiz / "evidence" / "RED-SINTETICO"
        self.assertEqual(verificar_sumas(carpeta)["estado"], "integra")
        for p in r["pasos"]:
            datos = (carpeta / f"{p['evidencia']}.txt").read_bytes()
            self.assertEqual(hashlib.sha256(datos).hexdigest(), p["sha256_guardado"])
            self.assertNotIn(b"persona@ejemplo.cl", datos)
        self.assertEqual(custodia.verificar(self.raiz / "evidence", comprobar_objetos=True)["estado"], "integra")

    def test_criterio_de_impacto_para_y_bloquea_lo_siguiente(self):
        fx.preparar(self.raiz)
        sim, llamadas = self._ejecutor([{"salida": "a"}, {"salida": "b", "impacto": True}, {"salida": "c"}])
        r = red.ejecutar(self.raiz, [PASO, PASO, PASO], quien="rol", ejecutor=sim, reloj=lambda: DENTRO)
        self.assertEqual(r["estado"], "detenida")
        self.assertEqual(len(llamadas), 2)
        self.assertIsNotNone(red.parada_activa(self.raiz))
        # con la parada activa, una nueva sesión se rechaza antes de ejecutar
        sim2, ll2 = self._ejecutor([])
        with self.assertRaises(red.CompuertaCerrada):
            red.ejecutar(self.raiz, [PASO], quien="rol", ejecutor=sim2, reloj=lambda: DENTRO)
        self.assertEqual(ll2, [])
        acciones = [e["accion"] for e in custodia.leer(self.raiz / "evidence")]
        self.assertIn("parar", acciones)
        # reanudar es humano, con motivo, y queda registrado
        red.reanudar(self.raiz, motivo="escalado y resuelto (sintético)", quien="auditor")
        self.assertIsNone(red.parada_activa(self.raiz))
        self.assertEqual(custodia.leer(self.raiz / "evidence")[-1]["accion"], "reanudar")

    def test_sin_respuesta_consecutiva_para(self):
        fx.preparar(self.raiz)
        sim, llamadas = self._ejecutor([{"salida": "", "sin_respuesta": True}] * 5)
        r = red.ejecutar(self.raiz, [PASO] * 5, quien="rol", ejecutor=sim, reloj=lambda: DENTRO)
        self.assertEqual(r["estado"], "detenida")
        self.assertEqual(len(llamadas), red.MAX_SIN_RESPUESTA)

    def test_parada_manual_entre_pasos(self):
        fx.preparar(self.raiz)

        def sim(paso):
            red.parar(self.raiz, motivo="parada manual sintética", quien="contacto")
            return {"salida": "x"}
        r = red.ejecutar(self.raiz, [PASO, PASO], quien="rol", ejecutor=sim, reloj=lambda: DENTRO)
        self.assertEqual(r["estado"], "detenida")
        self.assertIn("parada activa", r["detencion"])
        self.assertEqual(len(r["pasos"]), 1)

    def test_ventana_que_vence_durante_la_sesion(self):
        fx.preparar(self.raiz)
        instantes = iter([DENTRO, DENTRO, DENTRO + timedelta(days=1)])
        sim, llamadas = self._ejecutor([])
        r = red.ejecutar(self.raiz, [PASO], quien="rol", ejecutor=sim, reloj=lambda: next(instantes))
        self.assertEqual(r["estado"], "detenida")
        self.assertIn("ventana vencida", r["detencion"])
        self.assertEqual(llamadas, [])


class TestCliCompuerta(_SinRedNiProcesos):
    def _cli(self, *args):
        so, se = io.StringIO(), io.StringIO()
        with redirect_stdout(so), redirect_stderr(se):
            code = cli.main(list(args))
        return code, so.getvalue()

    def test_cerrada_informa_motivos(self):
        fx.preparar(self.raiz, estado="NO FIRMADA")
        code, out = self._cli("red", "compuerta", "--raiz", str(self.raiz), "--ahora", DENTRO.isoformat())
        self.assertEqual(code, 3)
        self.assertIn("CERRADA", out)
        self.assertIn("motivo:", out)

    def test_abierta_con_sintetica(self):
        fx.preparar(self.raiz)
        code, out = self._cli("red", "compuerta", "--raiz", str(self.raiz), "--ahora", DENTRO.isoformat(),
                              "--objetivo", fx.HOST, "--tecnica", "enumeracion")
        self.assertEqual(code, 0, out)
        self.assertIn("ABIERTA", out)


class TestModuloSinRed(unittest.TestCase):
    def test_red_py_no_importa_red_ni_procesos(self):
        texto = (Path(red.__file__)).read_text(encoding="utf-8")
        for mod in ("socket", "subprocess", "urllib", "http", "ssl", "asyncio", "os.system"):
            self.assertNotRegex(texto, rf"^\s*(import {re.escape(mod)}|from {re.escape(mod)})", msg=mod)

    def test_no_hay_subcomando_de_ejecucion(self):
        with self.assertRaises(SystemExit):
            with redirect_stderr(io.StringIO()):
                cli.main(["red", "ejecutar"])


if __name__ == "__main__":
    unittest.main()
