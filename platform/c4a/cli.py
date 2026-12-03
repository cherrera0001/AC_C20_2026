"""Interfaz de línea de comandos del orquestador C4A.

Subcomandos:
  init       valida la config y prepara las carpetas de fase
  run        ejecuta un ciclo completo de auditoría y escribe los entregables
  reproduce  re-ejecuta y compara con una corrida previa (por id y hash)
  catalog    lista detectores y normativas disponibles
  runs       lista las ejecuciones registradas en el ledger
  baseline   M2: fija o muestra la línea base (una corrida registrada)
  diff       M2: nuevos / conocidos / resueltos entre línea base y corrida
  tendencia  M2: conteos observables por corrida registrada (sin dictamen)
  alcance    S01: propone, corrige, firma y consulta el alcance (scope/)
  registro   S02: abre, alimenta, corrige, firma y entrega el registro (02_evidencia/)
  enunciado  S03: propone riesgos desde el registro, corrige, firma y entrega (03_hallazgos/)
  cita       S04: ubica cada riesgo en un marco con nombre y versión (03_hallazgos/)
  perfil     S05: lee el activo con las seis funciones del NIST CSF 2.0 (03_hallazgos/)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from . import config as config_mod
from . import orchestrator
from . import reproduction
from . import triage as triage_mod
from . import baseline as baseline_mod
from . import alcance as alcance_mod
from . import registro as registro_mod
from . import enunciado as enunciado_mod
from . import cita as cita_mod
from . import perfil as perfil_mod
from . import lista as lista_mod
from . import encargo as encargo_mod
from . import frases as frases_mod
from . import borrador as borrador_mod
from . import cierre as cierre_mod
from .detectors import catalog as det_catalog
from .ledger import Ledger
from . import cli_red
from . import cli_coherencia
from . import cli_bench
from . import cli_verifspec
from . import fases as fases_mod

_DEFAULT_CONFIG = "config/audit.example.json"


def _load(args) -> "config_mod.Config":
    path = Path(args.config)
    if not path.exists():
        print(f"✗ no existe la config: {path}", file=sys.stderr)
        raise SystemExit(2)
    return config_mod.load(path)


def _cmd_init(args) -> int:
    cfg = _load(args)
    for name, d in cfg.phase.items():
        d.mkdir(parents=True, exist_ok=True)
    print(f"✓ init · objetivo: {cfg.target}")
    print(f"  salida: {cfg.output_root}")
    print(f"  normativas: {', '.join(cfg.normativas)}")
    print(f"  detectores: {', '.join(cfg.detectors)}")
    print(f"  solo lectura: {cfg.read_only}")
    return 0


def _cmd_run(args) -> int:
    cfg = _load(args)
    try:
        # Compuerta de fases (#21): sin 01_plan/plan.md la Fase 2 no avanza, salvo --sin-plan.
        run, findings, _ = orchestrator.run_audit(cfg, person=args.person or cfg.person,
                                                  exigir_plan=True, sin_plan=args.sin_plan)
    except fases_mod.FaseBloqueada as e:
        print(f"✗ {e}", file=sys.stderr)
        return fases_mod.FaseBloqueada.codigo
    s = run.result_summary
    print(f"✓ auditoría {run.run_id} · {run.status} · {run.duration_s}s")
    print(f"  archivos analizados: {s['files_scanned']}")
    print(f"  hallazgos: {s['findings']}  {json.dumps(s['by_severity'], ensure_ascii=False)}")
    tri = s.get("triage", {})
    if tri.get("false-positive") or tri.get("accepted-risk") or tri.get("confirmed"):
        print(f"  triaje: {json.dumps(tri, ensure_ascii=False)}")
    sca = s.get("sca", {})
    if sca.get("status") not in (None, "skipped"):
        print(f"  sca: {sca.get('engine')} {sca.get('status')} · {sca.get('cve_findings',0)} hallazgo(s) CVE")
    print(f"  evidencia: {s['evidence_items']} pieza(s) · controles: {s['controls_evaluated']}")
    print(f"  result_hash: {run.hash}")
    if run.errors:
        print(f"  ⚠ errores: {run.errors}")
    print(f"  informe: {cfg.phase['informe'] / 'README.md'}")
    print(f"  sarif: {cfg.phase['informe'] / 'hallazgos.sarif.json'}")
    if args.fail_on:
        from . import risk
        g = risk.gate(findings, args.fail_on)
        if g["triggered"]:
            print(f"  ✗ compuerta: {g['count']} hallazgo(s) abiertos en o sobre {g['threshold']}")
            return 2
        print(f"  ✓ compuerta: ningún hallazgo abierto en o sobre {g['threshold']}")
    return 0


def _cmd_reproduce(args) -> int:
    cfg = _load(args)
    try:
        cmp = orchestrator.reproduce(cfg, args.run, exigir_plan=True, sin_plan=args.sin_plan)
    except fases_mod.FaseBloqueada as e:
        print(f"✗ {e}", file=sys.stderr)
        return fases_mod.FaseBloqueada.codigo
    estado = "REPRODUCIDO (hash idéntico)" if cmp["reproduced"] else "DIFERENCIAS detectadas"
    print(f"{'✓' if cmp['reproduced'] else '⚠'} {estado}")
    print(f"  previa {cmp['prior_run']} → nueva {cmp['new_run']}")
    print(f"  hash previo: {cmp['prior_hash'][:16]}…  nuevo: {cmp['new_hash'][:16]}…")
    print(f"  estables: {len(cmp['stable_ids'])} · solo-previa: {len(cmp['only_in_prior'])} · solo-nueva: {len(cmp['only_in_new'])}")
    return 0 if cmp["reproduced"] else 1


def _cmd_verify(args) -> int:
    cfg = _load(args)
    report = reproduction.verify_run(cfg, args.run, only=args.finding or None)
    c = report["counts"]
    print(f"Verificación por hallazgo · corrida {args.run} · {report['verified_at']}")
    print(f"  {json.dumps(c, ensure_ascii=False)}")
    for r in report["results"]:
        if r["status"] not in ("reproduced",):
            print(f"  · {r['id']} [{r['status']}] {r['component']} — {r.get('detail','')}")
    repro = c.get("reproduced", 0)
    total = sum(c.values())
    print(f"  reproducidos {repro}/{total}")
    return 0


def _cmd_triage(args) -> int:
    cfg = _load(args)
    path = triage_mod.append_decision(cfg, args.finding, args.decision, args.reason, args.by)
    print(f"✓ triaje registrado: {args.finding} → {args.decision}")
    print(f"  motivo: {args.reason or '(sin motivo)'} · por: {args.by or 'revisor'}")
    print(f"  archivo: {path}")
    print("  Se aplica en la próxima corrida (c4a run).")
    return 0


def _cmd_catalog(args) -> int:
    print("Detectores:")
    for d in det_catalog():
        print(f"  - {d['id']:16} {d['title']} ({d['finding_type']})")
    cfg_path = Path(args.config)
    if cfg_path.exists():
        cfg = config_mod.load(cfg_path)
        print("\nNormativas en catálogo:")
        for k, v in cfg.norm_catalog.items():
            if k.startswith("_"):
                continue
            print(f"  - {k:12} {v.get('nombre','')}")
        print("\nPerfiles normativos (config «perfil_normativo»):")
        for k, v in cfg.perfiles.items():
            if k.startswith("_"):
                continue
            print(f"  - {k:18} {', '.join(v.get('normativas', []))}")
    return 0


def _cmd_runs(args) -> int:
    cfg = _load(args)
    for r in Ledger(cfg.phase["state"]).all():
        s = r["result_summary"]
        print(f"{r['run_id']} · {r['started_at']} · {s['findings']} hallazgos · hash {r['hash'][:12]}… · {r['status']}")
    return 0


def _cmd_alcance(args) -> int:
    """S01 — El alcance: la herramienta propone; el auditor corrige y firma."""
    from datetime import date
    for flujo in (sys.stdout, sys.stderr):
        # una consola cp1252 no debe hacer fallar la salida después de una acción ya hecha
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(errors="replace")
    raiz = Path(args.raiz)
    ref = date.fromisoformat(args.fecha_referencia) if getattr(args, "fecha_referencia", "") else None
    try:
        if args.accion == "proponer":
            c = alcance_mod.proponer(raiz, ref)
            pend = sum(1 for f in c["filas"] if alcance_mod.es_pendiente(f))
            print(f"✓ alcance propuesto · {len(c['filas'])} filas · {pend} pendientes · estado {alcance_mod.estado_efectivo(raiz)}")
            print(f"  {alcance_mod.ARCHIVO_JSON} · {alcance_mod.ARCHIVO_MD}")
            for a in c["avisos"]:
                print(f"  aviso: {a}")
        elif args.accion == "corregir":
            f = alcance_mod.corregir(raiz, args.fila, args.campo, args.valor, args.motivo, args.autor, args.fecha or None)
            print(f"✓ corrección registrada en {f['id']} ({args.campo}) · alcance «revisado»")
        elif args.accion == "revisar":
            alcance_mod.revisar(raiz, args.autor, args.motivo, args.fecha or None)
            print("✓ alcance «revisado»")
        elif args.accion == "firmar":
            r = alcance_mod.firmar(raiz, args.firmante, args.motivo, args.fecha or None)
            print(f"✓ alcance firmado por {r['firmante']} · sha256 {r['sha256']}")
            print(f"  pendientes al firmar: {r['pendientes_al_firmar']} · {r['nota']}")
        elif args.accion == "verificar":
            v = alcance_mod.verificar(raiz)
            print(f"{v['estado']} · sha256 actual {v['sha256_actual']}")
            if v["estado"].startswith("revisado"):
                return 3
        elif args.accion == "consultar":
            r = alcance_mod.consultar(raiz, args.tipo, args.valor)
            fila = f"{r['fila']['id']} ({r['fila']['fuente']})" if r["fila"] else "ninguna"
            print(f"{r['respuesta']} · fila: {fila} · firmado: {'sí' if r['firmado'] else 'no'}")
            if r["motivo"]:
                print(f"  motivo: {r['motivo']}")
        elif args.accion == "compuerta":
            c = alcance_mod.evaluar_compuerta(raiz, ref)
            print(f"compuerta {c['resultado']} · firma: {c['firma']} · completitud: {c['completitud']} · ventana: {c['ventana']}")
            for m in c["motivos"]:
                print(f"  motivo: {m}")
    except alcance_mod.AlcanceError as e:
        print(f"✗ {e}", file=sys.stderr)
        return e.codigo
    return 0


def _parser_alcance(sub) -> None:
    sp = sub.add_parser("alcance", help="S01 — proponer, corregir, firmar y consultar el alcance")
    acc = sp.add_subparsers(dest="accion", required=True)

    def nuevo(nombre, ayuda):
        a = acc.add_parser(nombre, help=ayuda)
        a.add_argument("--raiz", default="..", help="raíz del repositorio del ejercicio (por defecto ..)")
        return a

    a = nuevo("proponer", "deriva el borrador desde scope/alcance.md y scope/autorizacion.md")
    a.add_argument("--fecha-referencia", dest="fecha_referencia", default="", help="AAAA-MM-DD para la ventana")
    a = nuevo("corregir", "registra una corrección del auditor")
    a.add_argument("--fila", required=True)
    a.add_argument("--campo", required=True, choices=list(alcance_mod.CAMPOS_CORREGIBLES))
    a.add_argument("--valor", required=True)
    a.add_argument("--motivo", required=True)
    a.add_argument("--autor", required=True)
    a.add_argument("--fecha", default="")
    a = nuevo("revisar", "marca el alcance «revisado» sin cambiar filas")
    a.add_argument("--autor", required=True)
    a.add_argument("--motivo", required=True)
    a.add_argument("--fecha", default="")
    a = nuevo("firmar", "firma el alcance revisado (no abre la compuerta)")
    a.add_argument("--firmante", required=True)
    a.add_argument("--motivo", required=True, help="justificación de la firma (principio I)")
    a.add_argument("--fecha", default="")
    nuevo("verificar", "compara la huella firmada con los bytes guardados")
    a = nuevo("consultar", "¿está dentro, fuera o pendiente?")
    a.add_argument("--tipo", required=True, choices=["activo", "dominio", "marco", "obligacion", "exclusion"])
    a.add_argument("--valor", required=True)
    a = nuevo("compuerta", "evalúa la compuerta de autorización (solo lectura)")
    a.add_argument("--fecha-referencia", dest="fecha_referencia", default="", help="AAAA-MM-DD")
    sp.set_defaults(func=_cmd_alcance)


def _consola() -> None:
    for flujo in (sys.stdout, sys.stderr):
        # una consola cp1252 no debe hacer fallar la salida después de una acción ya hecha
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(errors="replace")


def _cmd_registro(args) -> int:
    """S02 — El registro: la herramienta propone; el auditor corrige y firma."""
    from datetime import date
    _consola()
    raiz = Path(args.raiz)
    try:
        if args.accion == "abrir":
            ref = date.fromisoformat(args.fecha_referencia) if args.fecha_referencia else None
            c = registro_mod.abrir(raiz, ref)
            nc = len(registro_mod.no_consta_vigentes(c))
            hechos = sum(1 for e in c["entradas"] if e["clase"] == registro_mod.HECHO)
            print(f"✓ registro abierto · {nc} entradas no constan · {hechos} hechos · "
                  f"{len(c['rechazos'])} rechazos · estado {registro_mod.estado_efectivo(raiz)}")
            print(f"  {registro_mod.ARCHIVO_JSON} · {registro_mod.ARCHIVO_MD}")
            for a in c["avisos"]:
                print(f"  aviso: {a}")
        elif args.accion == "aportar":
            r = registro_mod.aportar(raiz, args.activo, args.dominio, args.afirmacion, args.resultado,
                                     args.evidencia, args.tipo, args.fecha_recoleccion, args.autor,
                                     args.origen or None, args.corrida or None, args.sin_copia, args.fecha or None)
            if r["aceptada"]:
                print(f"✓ evidencia {r['evidencia']} aportada a la entrada {r['entrada']} (borrador)")
            else:
                print(f"✗ evidencia rechazada: {r['motivo']} · {r['regla']}"
                      + (f" · fila {r['fila_alcance']}" if r["fila_alcance"] else ""))
                print("  el rechazo quedó anotado en el registro")
        elif args.accion == "corregir":
            e = registro_mod.corregir(raiz, args.entrada, args.campo, args.valor, args.motivo, args.autor,
                                      args.fecha or None)
            print(f"✓ corrección registrada en {e['id']} ({args.campo}) · entrada «revisado»")
        elif args.accion in ("descartar", "restablecer"):
            f = registro_mod.descartar if args.accion == "descartar" else registro_mod.restablecer
            e = f(raiz, args.entrada, args.motivo, args.autor, args.fecha or None)
            print(f"✓ {e['id']} {'descartada' if args.accion == 'descartar' else 'restablecida'} (no se borra nada)")
        elif args.accion == "revisar":
            registro_mod.revisar(raiz, args.autor, args.motivo, args.fecha or None)
            print("✓ registro «revisado»")
        elif args.accion == "firmar":
            r = registro_mod.firmar(raiz, args.firmante, args.motivo, args.fecha or None)
            print(f"✓ registro firmado por {r['firmante']} · sha256 {r['sha256']}")
            print(f"  no consta al firmar: {r['no_consta_al_firmar']} · {r['nota']}")
        elif args.accion == "verificar":
            v = registro_mod.verificar(raiz)
            print(f"{v['estado_informado']} · sha256 actual {v['sha256_actual']}")
            for e in v["entradas_alteradas"]:
                print(f"  {registro_mod.MARCA_ALTERADA}: {e}")
            if not v["integro"]:
                return 3
        elif args.accion == "entregar":
            d = registro_mod.entregar(raiz)
            if args.json:
                print(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True))
            else:
                print(f"{len(d['entradas'])} entradas vigentes para S03 · estado {d['estado']}")
                for e in d["entradas"]:
                    print(f"  {e['id']} · {e['clase']} · {e['dominio']['valor']} · {e['resultado']}")
    except (registro_mod.RegistroError, alcance_mod.AlcanceError) as e:
        print(f"✗ {e}", file=sys.stderr)
        return e.codigo
    return 0


def _parser_registro(sub) -> None:
    sp = sub.add_parser("registro", help="S02 — abrir, aportar, corregir, firmar y entregar el registro")
    acc = sp.add_subparsers(dest="accion", required=True)

    def nuevo(nombre, ayuda):
        a = acc.add_parser(nombre, help=ayuda)
        a.add_argument("--raiz", default="..", help="raíz del repositorio del ejercicio (por defecto ..)")
        return a

    def autor_motivo(a):
        a.add_argument("--motivo", required=True)
        a.add_argument("--autor", required=True)
        a.add_argument("--fecha", default="")

    a = nuevo("abrir", "deriva el registro del alcance de S01 (o del mínimo de referencia)")
    a.add_argument("--fecha-referencia", dest="fecha_referencia", default="",
                   help="AAAA-MM-DD para reevaluar la compuerta (por defecto se conserva la guardada)")
    a = nuevo("aportar", "aporta una evidencia; si no es admisible, anota el rechazo")
    a.add_argument("--activo", required=True)
    a.add_argument("--dominio", required=True, help="id A-… de la fila del alcance, un texto del dominio o «activo»")
    a.add_argument("--afirmacion", required=True)
    a.add_argument("--resultado", required=True, choices=list(registro_mod.RESULTADOS_EVIDENCIA))
    a.add_argument("--evidencia", required=True, help="ruta del archivo de evidencia")
    a.add_argument("--tipo", required=True, choices=list(registro_mod.TIPOS_EVIDENCIA))
    a.add_argument("--fecha-recoleccion", dest="fecha_recoleccion", required=True, help="AAAA-MM-DD")
    a.add_argument("--autor", required=True)
    a.add_argument("--origen", default="", help="de dónde viene (obligatorio en documental)")
    a.add_argument("--corrida", default="", help="RUN-… si la evidencia sale de una corrida de c4a")
    a.add_argument("--sin-copia", dest="sin_copia", action="store_true", help="declara referencia sin copia")
    a.add_argument("--fecha", default="")
    a = nuevo("corregir", "corrige la afirmación, el resultado o el motivo de una entrada")
    a.add_argument("--entrada", required=True)
    a.add_argument("--campo", required=True, choices=list(registro_mod.CAMPOS_CORREGIBLES))
    a.add_argument("--valor", required=True)
    autor_motivo(a)
    for nombre, ayuda in (("descartar", "marca una entrada descartada; no la borra"),
                          ("restablecer", "revierte un descarte")):
        a = nuevo(nombre, ayuda)
        a.add_argument("--entrada", required=True)
        autor_motivo(a)
    a = nuevo("revisar", "marca el registro «revisado»")
    autor_motivo(a)
    a = nuevo("firmar", "firma el registro revisado (no abre la compuerta)")
    a.add_argument("--firmante", required=True)
    a.add_argument("--motivo", required=True, help="justificación de la firma (principio I)")
    a.add_argument("--fecha", default="")
    nuevo("verificar", "recalcula la huella del registro y de cada evidencia")
    a = nuevo("entregar", "entradas vigentes para S03")
    a.add_argument("--json", action="store_true")
    sp.set_defaults(func=_cmd_registro)


def _cmd_enunciado(args) -> int:
    """S03 — El enunciado: la herramienta propone; el auditor corrige y firma."""
    _consola()
    raiz = Path(args.raiz)
    try:
        if args.accion == "abrir":
            c = enunciado_mod.abrir(raiz, args.fecha or None)
            print(f"✓ enunciado abierto · {len(c['enunciados'])} enunciados · "
                  f"{len(c['vacios'])} vacíos heredados · estado {enunciado_mod.estado_efectivo(raiz)}")
            print(f"  {enunciado_mod.ARCHIVO_JSON} · {enunciado_mod.ARCHIVO_MD}")
            for a in c["avisos"]:
                print(f"  aviso: {a}")
        elif args.accion == "corregir":
            e = enunciado_mod.corregir(raiz, args.enunciado, args.campo, args.valor, args.motivo,
                                       args.autor, args.fecha or None)
            print(f"✓ corrección registrada en {e['id']} ({args.campo}) · enunciado «revisado»")
        elif args.accion in ("descartar", "restablecer"):
            f = enunciado_mod.descartar if args.accion == "descartar" else enunciado_mod.restablecer
            e = f(raiz, args.enunciado, args.motivo, args.autor, args.fecha or None)
            print(f"✓ {e['id']} {'descartado' if args.accion == 'descartar' else 'restablecido'} "
                  "(no se borra nada)")
        elif args.accion == "revisar":
            enunciado_mod.revisar(raiz, args.autor, args.motivo, args.fecha or None)
            print("✓ enunciado «revisado»")
        elif args.accion == "firmar":
            r = enunciado_mod.firmar(raiz, args.firmante, args.motivo, args.fecha or None)
            print(f"✓ enunciado firmado por {r['firmante']} · sha256 {r['sha256']}")
            print(f"  enunciados al firmar: {r['enunciados_al_firmar']} · vacíos: {r['vacios_al_firmar']} · "
                  f"{r['nota']}")
        elif args.accion == "verificar":
            v = enunciado_mod.verificar(raiz)
            print(f"{v['estado_informado']} · sha256 actual {v['sha256_actual']}")
            for e in v["evidencias_alteradas"]:
                print(f"  {enunciado_mod.MARCA_ALTERADA}: {e}")
            for e in v["hechos_no_vigentes"]:
                print(f"  {enunciado_mod.MARCA_HECHO_NO_VIGENTE}: {e}")
            if not v["integro"]:
                return 3
        elif args.accion == "entregar":
            d = enunciado_mod.entregar(raiz)
            if args.json:
                print(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True))
            else:
                print(f"{len(d['enunciados'])} enunciados vigentes para S04 · estado {d['estado']}")
                for e in d["enunciados"]:
                    print(f"  {e['id']} · {e['dominio']['valor']} · {e['hecho']['resultado']}")
    except (enunciado_mod.EnunciadoError, registro_mod.RegistroError) as e:
        print(f"✗ {e}", file=sys.stderr)
        return e.codigo
    return 0


def _parser_enunciado(sub) -> None:
    sp = sub.add_parser("enunciado", help="S03 — abrir, corregir, firmar y entregar el enunciado")
    acc = sp.add_subparsers(dest="accion", required=True)

    def nuevo(nombre, ayuda):
        a = acc.add_parser(nombre, help=ayuda)
        a.add_argument("--raiz", default="..", help="raíz del repositorio del ejercicio (por defecto ..)")
        return a

    def autor_motivo(a):
        a.add_argument("--motivo", required=True)
        a.add_argument("--autor", required=True)
        a.add_argument("--fecha", default="")

    a = nuevo("abrir", "propone un riesgo por hecho vigente de la entrega de S02")
    a.add_argument("--fecha", default="", help="AAAA-MM-DDThh:mm:ssZ (solo para el historial; uso determinista)")
    a = nuevo("corregir", "corrige la condición, la consecuencia, el criterio o el impacto")
    a.add_argument("--enunciado", required=True)
    a.add_argument("--campo", required=True, choices=list(enunciado_mod.CAMPOS_CORREGIBLES))
    a.add_argument("--valor", required=True)
    autor_motivo(a)
    for nombre, ayuda in (("descartar", "marca un enunciado descartado; no lo borra"),
                          ("restablecer", "revierte un descarte")):
        a = nuevo(nombre, ayuda)
        a.add_argument("--enunciado", required=True)
        autor_motivo(a)
    a = nuevo("revisar", "marca el enunciado «revisado»")
    autor_motivo(a)
    a = nuevo("firmar", "firma el enunciado revisado con criterio e impacto completos (no abre la compuerta)")
    a.add_argument("--firmante", required=True)
    a.add_argument("--motivo", required=True, help="justificación de la firma (principio I)")
    a.add_argument("--fecha", default="")
    nuevo("verificar", "recalcula la huella del producto, la entrega de S02 y cada evidencia citada")
    a = nuevo("entregar", "enunciados vigentes para S04")
    a.add_argument("--json", action="store_true")
    sp.set_defaults(func=_cmd_enunciado)


def _cmd_cita(args) -> int:
    """S04 — La cita: la herramienta propone; el auditor corrige y firma (contracts/cli-cita.md)."""
    _consola()
    raiz = Path(args.raiz)
    try:
        if args.accion == "abrir":
            c = cita_mod.abrir(raiz, args.fecha or None)
            pend = sum(1 for x in c["citas"] if x["identificador"]["estado"] == cita_mod.PENDIENTE)
            print(f"✓ cita abierta · {len(c['citas'])} citas · {pend} pendientes de confirmar · "
                  f"{len(c['vacios'])} vacíos heredados · estado {cita_mod.estado_efectivo(raiz)}")
            print(f"  {cita_mod.ARCHIVO_JSON} · {cita_mod.ARCHIVO_MD}")
            for a in c["avisos"]:
                print(f"  aviso: {a}")
        elif args.accion == "corregir":
            x = cita_mod.corregir(raiz, args.cita, args.campo, args.valor, args.motivo,
                                  args.autor, args.fecha or None)
            print(f"✓ corrección registrada en {x['id']} ({args.campo}) · identificador "
                  f"{x['identificador']['estado']} · cita «revisado»")
        elif args.accion == "agregar":
            x = cita_mod.agregar(raiz, args.cita, args.marco, args.control, args.fundamento, args.motivo,
                                 args.autor, args.fecha or None, args.fuente or None)
            print(f"✓ correspondencia agregada a {x['id']} "
                  f"({len(x['correspondencias_adicionales'])} adicionales)")
        elif args.accion in ("descartar", "restablecer"):
            f = cita_mod.descartar if args.accion == "descartar" else cita_mod.restablecer
            x = f(raiz, args.cita, args.motivo, args.autor, args.fecha or None)
            print(f"✓ {x['id']} {'descartada' if args.accion == 'descartar' else 'restablecida'} "
                  "(no se borra nada)")
        elif args.accion == "revisar":
            cita_mod.revisar(raiz, args.autor, args.motivo, args.fecha or None)
            print("✓ cita «revisada»")
        elif args.accion == "firmar":
            r = cita_mod.firmar(raiz, args.firmante, args.motivo, args.fecha or None)
            print(f"✓ cita firmada por {r['firmante']} · sha256 {r['sha256']}")
            print(f"  citas al firmar: {r['citas_al_firmar']} · pendientes: {r['pendientes_al_firmar']} · "
                  f"{r['nota']}")
        elif args.accion == "verificar":
            v = cita_mod.verificar(raiz)
            print(f"{v['estado_informado']} · sha256 actual {v['sha256_actual']}")
            for e in v["evidencias_alteradas"]:
                print(f"  {cita_mod.MARCA_ALTERADA}: {e}")
            for e in v["riesgos_no_vigentes"]:
                print(f"  {cita_mod.MARCA_RIESGO_NO_VIGENTE}: {e}")
            for e in v["identificadores_sin_base"]:
                print(f"  identificador que dejó de constar en el catálogo: {e}")
            if not v["entrega_ok"]:
                print("  el enunciado de origen (S03) cambió desde que se abrió la cita")
            return v["codigo"]
        elif args.accion == "entregar":
            d = cita_mod.entregar(raiz)
            if args.json:
                print(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True))
            else:
                print(f"{len(d['citas'])} citas vigentes para S05 · {d['pendientes']} pendientes de confirmar · "
                      f"{len(d['vacios'])} vacíos heredados · estado {d['estado']}")
                for x in d["citas"]:
                    print(f"  {x['id']} · {x['marco'] or 'sin marco'} · "
                          f"{x['control'] or cita_mod.PENDIENTE} ({x['identificador']['estado']})")
    except (cita_mod.CitaError, enunciado_mod.EnunciadoError, registro_mod.RegistroError) as e:
        print(f"✗ {e}", file=sys.stderr)
        return e.codigo
    return 0


def _parser_cita(sub) -> None:
    sp = sub.add_parser("cita", help="S04 — abrir, corregir, firmar y entregar la cita")
    acc = sp.add_subparsers(dest="accion", required=True)

    def nuevo(nombre, ayuda):
        a = acc.add_parser(nombre, help=ayuda)
        a.add_argument("--raiz", default="..", help="raíz del repositorio del ejercicio (por defecto ..)")
        return a

    def autor_motivo(a):
        a.add_argument("--motivo", required=True)
        a.add_argument("--autor", required=True)
        a.add_argument("--fecha", default="")

    a = nuevo("abrir", "propone una cita por riesgo vigente de la entrega de S03")
    a.add_argument("--fecha", default="", help="AAAA-MM-DDThh:mm:ssZ (solo para el historial; uso determinista)")
    a = nuevo("corregir", "corrige el marco, el control, el fundamento o la fuente del identificador")
    a.add_argument("--cita", required=True)
    a.add_argument("--campo", required=True, choices=list(cita_mod.CAMPOS_CORREGIBLES))
    a.add_argument("--valor", required=True,
                   help=f"marco: {', '.join(cita_mod.MARCOS)}; control: «{cita_mod.PENDIENTE}» lo deja sin control")
    autor_motivo(a)
    a = nuevo("agregar", "agrega una correspondencia adicional del auditor")
    a.add_argument("--cita", required=True)
    a.add_argument("--marco", required=True, help="fuera de la constitución se registra como «aporte del auditor»")
    a.add_argument("--control", required=True)
    a.add_argument("--fundamento", required=True)
    a.add_argument("--fuente", default="", help="fuente declarada del identificador (opcional)")
    autor_motivo(a)
    for nombre, ayuda in (("descartar", "marca una cita descartada; no la borra"),
                          ("restablecer", "revierte un descarte")):
        a = nuevo(nombre, ayuda)
        a.add_argument("--cita", required=True)
        autor_motivo(a)
    a = nuevo("revisar", "marca la cita «revisada»")
    autor_motivo(a)
    a = nuevo("firmar", "firma la cita revisada con marco en cada cita vigente (no abre la compuerta)")
    a.add_argument("--firmante", required=True)
    a.add_argument("--motivo", required=True, help="justificación de la firma (principio I)")
    a.add_argument("--fecha", default="")
    nuevo("verificar", "recalcula la huella del producto, la entrega de S03 y cada evidencia citada")
    a = nuevo("entregar", "citas vigentes para S05")
    a.add_argument("--json", action="store_true")
    sp.set_defaults(func=_cmd_cita)


def _cmd_perfil(args) -> int:
    """S05 — El perfil: la herramienta propone; el auditor corrige y firma (contracts/cli-perfil.md)."""
    _consola()
    raiz = Path(args.raiz)
    try:
        if args.accion == "abrir":
            c = perfil_mod.abrir(raiz, args.fecha or None)
            con_material = sum(1 for s in c["secciones"] if s["riesgos"])
            print(f"✓ perfil abierto · 6 funciones · {con_material} con material · "
                  f"{6 - con_material} «no consta» · {len(c['sin_asignar'])} sin asignar · "
                  f"estado {perfil_mod.estado_efectivo(raiz)}")
            print(f"  {perfil_mod.ARCHIVO_JSON} · {perfil_mod.ARCHIVO_MD}")
            for a in c["avisos"]:
                print(f"  aviso: {a}")
        elif args.accion == "corregir":
            s = perfil_mod.corregir(raiz, args.funcion, args.campo, args.valor, args.motivo,
                                    args.autor, args.fecha or None)
            print(f"✓ síntesis corregida en {s['funcion']} · sección «revisada»")
        elif args.accion == "asignar":
            if args.adicional:
                perfil_mod.agregar_funcion(raiz, args.cita, args.funcion or None, args.motivo,
                                           args.autor, args.fecha or None)
                print(f"✓ {args.cita} informa además la función {args.funcion}")
            else:
                perfil_mod.reasignar(raiz, args.cita, args.funcion or None, args.motivo,
                                     args.autor, args.fecha or None)
                print(f"✓ {args.cita} asignado a {args.funcion or perfil_mod.NO_ASIGNADO}")
        elif args.accion == "revisar":
            perfil_mod.revisar(raiz, args.autor, args.motivo, args.fecha or None)
            print("✓ perfil «revisado»")
        elif args.accion == "firmar":
            r = perfil_mod.firmar(raiz, args.firmante, args.motivo, args.fecha or None)
            print(f"✓ perfil firmado por {r['firmante']} · sha256 {r['sha256']}")
            print(f"  {r['nota']}")
        elif args.accion == "verificar":
            v = perfil_mod.verificar(raiz)
            print(f"{v['estado_informado']} · sha256 actual {v['sha256_actual']}")
            for e in v["evidencias_alteradas"]:
                print(f"  {perfil_mod.MARCA_ALTERADA}: {e}")
            for e in v["riesgos_no_vigentes"]:
                print(f"  {perfil_mod.MARCA_RIESGO_NO_VIGENTE}: {e}")
            if not v["entrega_ok"]:
                print("  la cita de origen (S04) cambió desde que se abrió el perfil")
            return v["codigo"]
        elif args.accion == "entregar":
            d = perfil_mod.entregar(raiz)
            if args.json:
                print(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True))
            else:
                print(f"6 secciones para S06 · {d['contados']['con_material']} con material · "
                      f"{d['contados']['no_consta']} «no consta» · estado {d['estado']}")
                for s in d["secciones"]:
                    print(f"  {s['funcion']}: {len(s['riesgos'])} riesgo(s)"
                          + (f" · no consta: {s['no_consta']}" if s["no_consta"] else ""))
    except (perfil_mod.PerfilError, cita_mod.CitaError) as e:
        print(f"✗ {e}", file=sys.stderr)
        return e.codigo
    return 0


def _parser_perfil(sub) -> None:
    sp = sub.add_parser("perfil", help="S05 — abrir, corregir, firmar y entregar el perfil")
    acc = sp.add_subparsers(dest="accion", required=True)

    def nuevo(nombre, ayuda):
        a = acc.add_parser(nombre, help=ayuda)
        a.add_argument("--raiz", default="..", help="raíz del repositorio del ejercicio (por defecto ..)")
        return a

    def autor_motivo(a):
        a.add_argument("--motivo", required=True)
        a.add_argument("--autor", required=True)
        a.add_argument("--fecha", default="")

    a = nuevo("abrir", "propone la lectura del activo por las seis funciones del NIST CSF 2.0")
    a.add_argument("--fecha", default="", help="AAAA-MM-DDThh:mm:ssZ (solo para el historial; uso determinista)")
    a = nuevo("corregir", "corrige la síntesis de una función")
    a.add_argument("--funcion", required=True, choices=list(perfil_mod.FUNCIONES))
    a.add_argument("--campo", required=True, choices=list(perfil_mod.CAMPOS_CORREGIBLES))
    a.add_argument("--valor", required=True)
    autor_motivo(a)
    a = nuevo("asignar", "mueve un riesgo citado a otra función, le agrega una (--adicional) o lo deja sin asignar")
    a.add_argument("--cita", required=True)
    a.add_argument("--funcion", default="", choices=list(perfil_mod.FUNCIONES),
                   help="sin --funcion el riesgo queda «no asignado», declarado")
    a.add_argument("--adicional", action="store_true", help="agrega la función sin quitar las que ya informa")
    autor_motivo(a)
    a = nuevo("revisar", "marca el perfil «revisado»")
    autor_motivo(a)
    a = nuevo("firmar", "firma el perfil revisado con las seis síntesis del auditor (no abre la compuerta)")
    a.add_argument("--firmante", required=True)
    a.add_argument("--motivo", required=True, help="justificación de la firma (principio I)")
    a.add_argument("--fecha", default="")
    nuevo("verificar", "recalcula la huella del producto, la entrega de S04 y cada evidencia citada")
    a = nuevo("entregar", "seis secciones para S06")
    a.add_argument("--json", action="store_true")
    sp.set_defaults(func=_cmd_perfil)


def _cmd_lista(args) -> int:
    """S06 — La lista: la herramienta propone; el auditor corrige y firma (contracts/cli-lista.md)."""
    _consola()
    raiz = Path(args.raiz)
    try:
        if args.accion == "abrir":
            c = lista_mod.abrir(raiz, args.fecha or None)
            sel = [f for f in c["filas"] if f["estado_aplicabilidad"] != "descartado"]
            pend = sum(1 for f in sel if f["estado_confirmacion"] != lista_mod.CONF_CONFIRMADO)
            print(f"✓ lista abierta · {len(c['filas'])} filas · {len(sel)} seleccionadas · {pend} pendientes · "
                  f"{len(c['candidatos_alcance'])} candidatos desde el alcance · "
                  f"estado {lista_mod.estado_efectivo(raiz)}")
            print(f"  {lista_mod.ARCHIVO_JSON} · {lista_mod.ARCHIVO_MD}")
            for a in c["avisos"]:
                print(f"  aviso: {a}")
        elif args.accion == "corregir":
            f = lista_mod.corregir(raiz, args.fila, args.campo, args.valor, args.motivo,
                                   args.autor, args.fecha or None)
            print(f"✓ justificación corregida en {f['id']} · fila «revisada»")
        elif args.accion == "anadir":
            f = lista_mod.anadir(raiz, args.control, args.identificador, args.justificacion,
                                 args.fuente, args.motivo, args.autor, args.fecha or None)
            print(f"✓ control añadido a mano {f['id']} ({f['estado_confirmacion']})")
        elif args.accion in ("descartar", "recuperar"):
            f = lista_mod.descartar if args.accion == "descartar" else lista_mod.recuperar
            x = f(raiz, args.fila, args.motivo, args.autor, args.fecha or None)
            print(f"✓ {x['id']} {'descartado (no se borra)' if args.accion == 'descartar' else 'recuperado'}")
        elif args.accion == "revisar":
            lista_mod.revisar(raiz, args.autor, args.motivo, args.fecha or None)
            print("✓ lista «revisada»")
        elif args.accion == "firmar":
            r = lista_mod.firmar(raiz, args.firmante, args.motivo, args.fecha or None)
            print(f"✓ lista firmada por {r['firmante']} · sha256 {r['sha256']}")
            print(f"  seleccionados: {r['seleccionados_al_firmar']} · pendientes: {r['pendientes_al_firmar']} · "
                  f"{r['nota']}")
        elif args.accion == "verificar":
            v = lista_mod.verificar(raiz)
            print(f"{v['estado_informado']} · sha256 actual {v['sha256_actual']}")
            for e in v["filas_alteradas"]:
                print(f"  {lista_mod.MARCA_ALTERADA}: {e}")
            for e in v["anclas_no_vigentes"]:
                print(f"  {lista_mod.MARCA_ANCLA_NO_VIGENTE}: {e}")
            if not v["entrega_ok"]:
                print("  el perfil de origen (S05) cambió desde que se abrió la lista")
            return v["codigo"]
        elif args.accion == "entregar":
            d = lista_mod.entregar(raiz)
            if args.json:
                print(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True))
            else:
                print(f"{d['contados']['seleccionados']} controles seleccionados para S07 · "
                      f"{d['contados']['pendientes']} pendientes · estado {d['estado']}")
                for f in d["controles"]:
                    print(f"  {f['id']} · {f['control']} ({f['estado_confirmacion']})")
    except (lista_mod.ListaError, perfil_mod.PerfilError) as e:
        print(f"✗ {e}", file=sys.stderr)
        return e.codigo
    return 0


def _parser_lista(sub) -> None:
    sp = sub.add_parser("lista", help="S06 — abrir, corregir, firmar y entregar la lista")
    acc = sp.add_subparsers(dest="accion", required=True)

    def nuevo(nombre, ayuda):
        a = acc.add_parser(nombre, help=ayuda)
        a.add_argument("--raiz", default="..", help="raíz del repositorio del ejercicio (por defecto ..)")
        return a

    def autor_motivo(a):
        a.add_argument("--motivo", required=True)
        a.add_argument("--autor", required=True)
        a.add_argument("--fecha", default="")

    a = nuevo("abrir", "propone los CIS Controls aplicables partiendo por el inventario")
    a.add_argument("--fecha", default="", help="AAAA-MM-DDThh:mm:ssZ (solo para el historial; uso determinista)")
    a = nuevo("corregir", "corrige la justificación de aplicabilidad de una fila")
    a.add_argument("--fila", required=True)
    a.add_argument("--campo", required=True, choices=list(lista_mod.CAMPOS_CORREGIBLES))
    a.add_argument("--valor", required=True)
    autor_motivo(a)
    a = nuevo("anadir", "añade un control a mano, con justificación y fuente")
    a.add_argument("--control", required=True)
    a.add_argument("--identificador", required=True)
    a.add_argument("--justificacion", required=True)
    a.add_argument("--fuente", required=True)
    autor_motivo(a)
    for nombre, ayuda in (("descartar", "marca un control descartado (no aplica a este activo); no lo borra"),
                          ("recuperar", "recupera un control descartado")):
        a = nuevo(nombre, ayuda)
        a.add_argument("--fila", required=True)
        autor_motivo(a)
    a = nuevo("revisar", "marca la lista «revisada»")
    autor_motivo(a)
    a = nuevo("firmar", "firma la lista revisada con justificaciones completas (no abre la compuerta)")
    a.add_argument("--firmante", required=True)
    a.add_argument("--motivo", required=True, help="justificación de la firma (principio I)")
    a.add_argument("--fecha", default="")
    nuevo("verificar", "recalcula la huella del producto, la entrega de S05 y cada evidencia ancla")
    a = nuevo("entregar", "controles seleccionados para S07")
    a.add_argument("--json", action="store_true")
    sp.set_defaults(func=_cmd_lista)


def _cmd_encargo(args) -> int:
    """S07 — El encargo: trabajo escrito para repetir, sin firmar (contracts/cli-encargo.md)."""
    _consola()
    raiz = Path(args.raiz)
    try:
        if args.accion == "abrir":
            c = encargo_mod.abrir(raiz, args.fecha or None, args.autor or None, args.motivo or None)
            k = c["contados"]
            print(f"✓ encargo abierto · {k['pasos']} pasos · {k['repetibles']} repetibles · "
                  f"{k['condicionados']} condicionados · {k['no_repetibles']} no repetibles · "
                  f"{k['condiciones']} condiciones ({k['condiciones_heredadas']} heredadas de S03)")
            print(f"  {encargo_mod.ARCHIVO_JSON} · {encargo_mod.ARCHIVO_MD} · {encargo_mod.ARCHIVO_INTEGRIDAD}")
            print("  sin firma de aprobación, por diseño (guía S07)")
            for a in c["avisos"]:
                print(f"  aviso: {a}")
        elif args.accion == "corregir":
            p = encargo_mod.corregir(raiz, args.paso, args.campo, args.valor, args.motivo,
                                     args.autor, args.fecha or None)
            print(f"✓ corrección registrada en {p['id']} (autoría, no firma)")
        elif args.accion == "anadir":
            p = encargo_mod.anadir(raiz, args.descripcion, args.entrada, args.salida,
                                   args.motivo, args.autor, args.fecha or None)
            print(f"✓ paso añadido {p['id']}")
        elif args.accion == "condicionar":
            p = encargo_mod.condicionar(raiz, args.paso, args.condicion, args.motivo,
                                        args.autor, args.fecha or None)
            print(f"✓ condición añadida a {p['id']} · ahora «{p['repetibilidad']}»")
        elif args.accion in ("excluir", "incluir"):
            f = encargo_mod.excluir if args.accion == "excluir" else encargo_mod.incluir
            p = f(raiz, args.paso, args.motivo, args.autor, args.fecha or None)
            print(f"✓ {p['id']} ahora «{p['repetibilidad']}»")
        elif args.accion == "revisar":
            encargo_mod.revisar(raiz, args.autor, args.motivo, args.fecha or None)
            print("✓ encargo «revisado»")
        elif args.accion == "verificar":
            v = encargo_mod.verificar(raiz)
            print(f"{v['estado']} · sha256 actual {v['sha256_actual']}")
            for rel in v["archivos_alterados"]:
                print(f"  integridad: {rel} no corresponde a la huella registrada")
            for s in v["sprints_alterados"]:
                print(f"  origen: la entrega {s} cambió")
            for x in v["pasos_alterados"]:
                print(f"  {x}: origen alterado")
            return v["codigo"]
        elif args.accion == "entregar":
            d = encargo_mod.entregar(raiz)
            if args.json:
                print(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True))
            else:
                print(f"{len(d['pasos'])} pasos para S08 · {d['contados']['repetibles']} repetibles · "
                      f"{len(d['condiciones'])} condiciones · {len(d['exclusiones'])} exclusiones · "
                      f"integro: {'sí' if d['integro'] else 'no'}")
    except encargo_mod.EncargoError as e:
        print(f"✗ {e}", file=sys.stderr)
        return e.codigo
    return 0


def _parser_encargo(sub) -> None:
    sp = sub.add_parser("encargo", help="S07 — abrir, corregir y entregar el encargo (sin firmar)")
    acc = sp.add_subparsers(dest="accion", required=True)

    def nuevo(nombre, ayuda):
        a = acc.add_parser(nombre, help=ayuda)
        a.add_argument("--raiz", default="..", help="raíz del repositorio del ejercicio (por defecto ..)")
        return a

    def autor_motivo(a):
        a.add_argument("--motivo", required=True)
        a.add_argument("--autor", required=True)
        a.add_argument("--fecha", default="")

    a = nuevo("abrir", "consolida el trabajo S01–S06 como pasos repetibles")
    a.add_argument("--fecha", default="")
    a.add_argument("--autor", default="", help="solo si la cadena cambió: decisión del auditor")
    a.add_argument("--motivo", default="", help="solo si la cadena cambió: motivo de la decisión")
    a = nuevo("corregir", "corrige la redacción de un paso (autoría registrada, sin firma)")
    a.add_argument("--paso", required=True)
    a.add_argument("--campo", required=True, choices=list(encargo_mod.CAMPOS_CORREGIBLES))
    a.add_argument("--valor", required=True)
    autor_motivo(a)
    a = nuevo("anadir", "añade un paso a mano")
    a.add_argument("--descripcion", required=True)
    a.add_argument("--entrada", required=True)
    a.add_argument("--salida", required=True)
    autor_motivo(a)
    a = nuevo("condicionar", "añade una condición de la repetición a un paso")
    a.add_argument("--paso", required=True)
    a.add_argument("--condicion", required=True)
    autor_motivo(a)
    for nombre, ayuda in (("excluir", "marca un paso «no repetible» (no se borra)"),
                          ("incluir", "revierte la exclusión")):
        a = nuevo(nombre, ayuda)
        a.add_argument("--paso", required=True)
        autor_motivo(a)
    a = nuevo("revisar", "marca el encargo «revisado»")
    autor_motivo(a)
    nuevo("verificar", "recalcula la integridad (JSON, vista, fichas) y la cadena S01–S06")
    a = nuevo("entregar", "encargo completo para S08")
    a.add_argument("--json", action="store_true")
    sp.set_defaults(func=_cmd_encargo)


def _cmd_frases(args) -> int:
    """S08 — Las dos frases: la herramienta propone; el auditor corrige y firma (contracts/cli-frases.md)."""
    _consola()
    raiz = Path(args.raiz)
    try:
        if args.accion == "abrir":
            c = frases_mod.abrir(raiz, args.fecha or None)
            print(f"✓ frases abiertas · estado {frases_mod.estado_efectivo(raiz)} · "
                  f"{c['conteos']['riesgos']} riesgos · {c['conteos']['vacios']} vacíos")
            print(f"  {frases_mod.ARCHIVO_JSON} · {frases_mod.ARCHIVO_MD}")
            for a in c["avisos"]:
                print(f"  aviso: {a}")
        elif args.accion == "corregir":
            f = frases_mod.corregir(raiz, args.frase, args.valor, args.motivo,
                                    args.autor, args.fecha or None)
            print(f"✓ frase «{args.frase}» corregida (consistencia verificada con la otra frase)")
        elif args.accion == "revisar":
            frases_mod.revisar(raiz, args.autor, args.motivo, args.fecha or None)
            print("✓ frases «revisadas»")
        elif args.accion == "firmar":
            r = frases_mod.firmar(raiz, args.firmante, args.motivo, args.fecha or None)
            print(f"✓ frases firmadas por {r['firmante']} · sha256 {r['sha256']}")
            print(f"  {r['nota']}")
        elif args.accion == "verificar":
            v = frases_mod.verificar(raiz)
            print(f"{v['estado_informado']} · sha256 actual {v['sha256_actual']}")
            for p in v["inconsistencias"]:
                print(f"  inconsistencia: {p}")
            for x in v.get("pasos_origen_alterado", []):
                print(f"  encargo: paso {x} con «origen alterado»")
            return v["codigo"]
        elif args.accion == "entregar":
            d = frases_mod.entregar(raiz)
            if args.json:
                print(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True))
            else:
                print(f"2 frases para S09 · estado {d['estado']} · "
                      f"{len(d['inconsistencias'])} inconsistencias")
    except (frases_mod.FrasesError, encargo_mod.EncargoError) as e:
        print(f"✗ {e}", file=sys.stderr)
        return e.codigo
    return 0


def _parser_frases(sub) -> None:
    sp = sub.add_parser("frases", help="S08 — abrir, corregir, firmar y entregar las dos frases")
    acc = sp.add_subparsers(dest="accion", required=True)

    def nuevo(nombre, ayuda):
        a = acc.add_parser(nombre, help=ayuda)
        a.add_argument("--raiz", default="..", help="raíz del repositorio del ejercicio (por defecto ..)")
        return a

    def autor_motivo(a):
        a.add_argument("--motivo", required=True)
        a.add_argument("--autor", required=True)
        a.add_argument("--fecha", default="")

    a = nuevo("abrir", "propone la frase de gerencia y la de quien corrige desde la entrega de S07")
    a.add_argument("--fecha", default="")
    a = nuevo("corregir", "corrige una frase; se rechaza si rompe la consistencia con la otra")
    a.add_argument("--frase", required=True, choices=list(frases_mod.FRASES))
    a.add_argument("--valor", required=True)
    autor_motivo(a)
    a = nuevo("revisar", "marca las frases «revisadas»")
    autor_motivo(a)
    a = nuevo("firmar", "firma las frases revisadas y consistentes (no abre la compuerta)")
    a.add_argument("--firmante", required=True)
    a.add_argument("--motivo", required=True, help="justificación de la firma (principio I)")
    a.add_argument("--fecha", default="")
    nuevo("verificar", "recalcula huellas y la consistencia entre las dos frases")
    a = nuevo("entregar", "las dos frases para S09")
    a.add_argument("--json", action="store_true")
    sp.set_defaults(func=_cmd_frases)


def _cmd_borrador(args) -> int:
    """S09 — El borrador: la herramienta propone; el auditor corrige y firma.
    Códigos (specs/009-borrador-informe/contracts/cli-borrador.md): 0 hecho · 1 regla ·
    2 falta S08, el producto o un argumento · 3 huella o enlace que no verifica · 4 origen cambió."""
    _consola()
    raiz = Path(args.raiz)
    try:
        if args.accion == "abrir":
            c = borrador_mod.abrir(raiz, args.fecha or None, args.autor or None, args.motivo or None)
            n = c["conteos"]
            print(f"✓ borrador abierto · {n['secciones']} secciones ({n['partes_no_consta']} partes «no consta») · "
                  f"{n['enlaces']} enlaces · cliente {c['cliente']} · estado {borrador_mod.estado_efectivo(raiz)}")
            print(f"  {borrador_mod.ARCHIVO_JSON} · {borrador_mod.ARCHIVO_MD}")
            for a in c["avisos"]:
                print(f"  aviso: {a}")
        elif args.accion == "corregir":
            s = borrador_mod.corregir(raiz, args.seccion, args.valor, args.motivo,
                                      args.autor, args.fecha or None)
            print(f"✓ sección «{s['nombre']}» corregida (contradicción con el origen verificada)")
        elif args.accion == "agregar":
            s = borrador_mod.agregar(raiz, args.titulo, args.valor, args.motivo, args.autor, args.fecha or None)
            print(f"✓ sección «{s['nombre']}» añadida como aporte del auditor")
        elif args.accion == "revisar":
            borrador_mod.revisar(raiz, args.autor, args.motivo, args.fecha or None)
            print("✓ borrador «revisado»")
        elif args.accion == "firmar":
            r = borrador_mod.firmar(raiz, args.firmante, args.motivo, args.fecha or None)
            print(f"✓ borrador firmado por {r['firmante']} · sha256 {r['sha256']}")
            print(f"  {r['nota']}")
        elif args.accion == "verificar":
            v = borrador_mod.verificar(raiz)
            print(f"{v['estado_informado']} · sha256 actual {v['sha256_actual']}")
            for s in v["cadena_alteradas"]:
                print(f"  entrega alterada: {s}")
            for s in v["secciones_alteradas"]:
                print(f"  sección con origen alterado: {s}")
            for e in v["enlaces_rotos"]:
                print(f"  enlace roto {e['id']} · {e['ficha']}: {e['causa']}")
            return v["codigo"]
        elif args.accion == "entregar":
            d = borrador_mod.entregar(raiz)
            if args.json:
                print(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True))
            else:
                print(f"{len(d['secciones'])} secciones y {len(d['enlaces'])} enlaces para S10 · firmado: "
                      f"{'sí' if d['firmado'] else 'no'} · {len(d['inconsistencias'])} inconsistencias")
    except (borrador_mod.BorradorError, frases_mod.FrasesError, encargo_mod.EncargoError) as e:
        print(f"✗ {e}", file=sys.stderr)
        return e.codigo
    return 0


def _parser_borrador(sub) -> None:
    sp = sub.add_parser("borrador", help="S09 — abrir, corregir, firmar y entregar el borrador")
    acc = sp.add_subparsers(dest="accion", required=True)

    def nuevo(nombre, ayuda):
        a = acc.add_parser(nombre, help=ayuda)
        a.add_argument("--raiz", default="..", help="raíz del repositorio del ejercicio (por defecto ..)")
        return a

    def autor_motivo(a):
        a.add_argument("--motivo", required=True)
        a.add_argument("--autor", required=True)
        a.add_argument("--fecha", default="")

    a = nuevo("abrir", "ensambla el borrador del informe de cierre desde la entrega de S08")
    a.add_argument("--fecha", default="")
    a.add_argument("--autor", default="", help="solo para rehacer un borrador firmado cuyo origen cambió")
    a.add_argument("--motivo", default="", help="solo para rehacer un borrador firmado cuyo origen cambió")
    a = nuevo("corregir", "corrige una sección; se rechaza si contradice su entrega de origen")
    a.add_argument("--seccion", required=True, help=f"{', '.join(borrador_mod.SECCIONES)} o un aporte-<slug>")
    a.add_argument("--valor", required=True)
    autor_motivo(a)
    a = nuevo("agregar", "añade una sección escrita por el auditor (su aporte)")
    a.add_argument("--titulo", required=True)
    a.add_argument("--valor", required=True)
    autor_motivo(a)
    a = nuevo("revisar", "marca el borrador «revisado»")
    autor_motivo(a)
    a = nuevo("firmar", "firma el borrador revisado y completo (no abre la compuerta)")
    a.add_argument("--firmante", required=True)
    a.add_argument("--motivo", required=True, help="justificación de la firma (principio I)")
    a.add_argument("--fecha", default="")
    nuevo("verificar", "recalcula huellas, el origen, cada sección y cada enlace del anexo")
    a = nuevo("entregar", "borrador completo para S10")
    a.add_argument("--json", action="store_true")
    sp.set_defaults(func=_cmd_borrador)


def _cmd_cierre(args) -> int:
    """S10 — El cierre: la herramienta propone; el auditor corrige y firma; el tercero recorre.
    Códigos (specs/010-cierre/contracts/cli-cierre.md): 0 hecho · 1 regla · 2 falta S09, el
    producto o un argumento · 3 huella o enlace sin resolver · 4 origen cambió · 5 S09 sin firmar."""
    _consola()
    raiz = Path(args.raiz)
    try:
        if args.accion == "abrir":
            c = cierre_mod.abrir(raiz, args.fecha or None, args.autor or None, args.motivo or None)
            n = c["conteos"]
            print(f"✓ cierre abierto · {n['entradas']} entradas de recorrido · {n['verifican']} verifican · "
                  f"{n['no_verifican'] + n['ilegibles'] + n['pendientes']} sin resolver · "
                  f"estado {cierre_mod.estado_efectivo(raiz)}")
            print(f"  {cierre_mod.ARCHIVO_JSON} · {cierre_mod.ARCHIVO_MD}")
            print("  publicar o entregar el informe es decisión del dueño: el cierre no lo ejecuta")
            for a in c["avisos"]:
                print(f"  aviso: {a}")
        elif args.accion == "corregir":
            r = cierre_mod.corregir(raiz, args.entrada or None, args.valor, args.motivo, args.autor,
                                    args.fecha or None, campo=args.campo, seccion=args.seccion or None)
            objeto = f"sección «{r['nombre']}»" if args.seccion else f"entrada {r['id']}"
            print(f"✓ {objeto} corregida (contradicción con el borrador verificada)")
        elif args.accion == "resolver":
            e = cierre_mod.resolver(raiz, args.entrada, args.motivo, args.autor, args.fecha or None,
                                    modo=args.modo)
            print(f"✓ entrada {e['id']} resuelta ({args.modo}) · estado {e['estado']}")
        elif args.accion == "concluir":
            k = cierre_mod.concluir(raiz, args.texto, args.motivo, args.autor, args.fecha or None)
            print(f"✓ conclusión {k['id']} registrada como texto del auditor")
        elif args.accion == "registrar":
            entendido = {"si": True, "no": False}.get(args.entendido)
            reg = cierre_mod.registrar(raiz, args.tercero, args.observaciones, args.recorridos,
                                       args.verificados, args.no_verifica, entendido, args.fecha or None)
            print(f"✓ recorrido registrado por {reg['tercero']} · {reg['fecha']} · "
                  f"{len(reg['discrepancias'])} discrepancias con la herramienta")
        elif args.accion == "revisar":
            cierre_mod.revisar(raiz, args.autor, args.motivo, args.fecha or None)
            print("✓ cierre «revisado»")
        elif args.accion == "firmar":
            r = cierre_mod.firmar(raiz, args.firmante, args.motivo, args.fecha or None)
            print(f"✓ cierre firmado por {r['firmante']} · sha256 {r['sha256']}")
            print(f"  {r['nota']}")
        elif args.accion == "verificar":
            v = cierre_mod.verificar(raiz)
            print(f"{v['estado_informado']} · sha256 actual {v['sha256_actual']}")
            for e in v["enlaces_rotos"]:
                print(f"  enlace roto {e['id']} · {e['ficha']}: {e['causa']}")
            if v["enlaces_abiertos"]:
                print(f"  {len(v['enlaces_abiertos'])} entradas sin resolver")
            return v["codigo"]
    except (cierre_mod.CierreError, borrador_mod.BorradorError) as e:
        print(f"✗ {e}", file=sys.stderr)
        return e.codigo
    return 0


def _parser_cierre(sub) -> None:
    sp = sub.add_parser("cierre", help="S10 — abrir, corregir, firmar y recorrer el informe de cierre")
    acc = sp.add_subparsers(dest="accion", required=True)

    def nuevo(nombre, ayuda):
        a = acc.add_parser(nombre, help=ayuda)
        a.add_argument("--raiz", default="..", help="raíz del repositorio del ejercicio (por defecto ..)")
        return a

    def autor_motivo(a):
        a.add_argument("--motivo", required=True)
        a.add_argument("--autor", required=True)
        a.add_argument("--fecha", default="")

    a = nuevo("abrir", "informe de cierre a partir del borrador firmado de S09")
    a.add_argument("--fecha", default="")
    a.add_argument("--autor", default="", help="solo para rehacer un cierre firmado cuyo origen cambió")
    a.add_argument("--motivo", default="", help="solo para rehacer un cierre firmado cuyo origen cambió")
    a = nuevo("corregir", "corrige una entrada de la tabla (afirmación o sección) o la redacción de una sección")
    a.add_argument("--entrada", default="")
    a.add_argument("--campo", default="afirmacion", choices=list(cierre_mod.CAMPOS_ENTRADA))
    a.add_argument("--seccion", default="", help="corrige la redacción de esta sección del informe")
    a.add_argument("--valor", required=True)
    autor_motivo(a)
    a = nuevo("resolver", "resuelve un enlace abierto: lo declara con motivo o lo da por corregido")
    a.add_argument("--entrada", required=True)
    a.add_argument("--modo", default="declarar", choices=list(cierre_mod.MODOS_RESOLUCION))
    autor_motivo(a)
    a = nuevo("concluir", "registra una conclusión del auditor, identificada como su texto")
    a.add_argument("--texto", required=True)
    autor_motivo(a)
    a = nuevo("registrar", "registra el recorrido del tercero sobre el informe firmado (no lo simula)")
    a.add_argument("--tercero", required=True)
    a.add_argument("--recorridos", type=int, required=True)
    a.add_argument("--verificados", type=int, required=True)
    a.add_argument("--no-verifica", dest="no_verifica", action="append", default=[],
                   help="entrada que el tercero no pudo verificar (repetible)")
    a.add_argument("--entendido", choices=["si", "no"], default=None,
                   help="el tercero declara si entendió el informe sin haber estado en la sala")
    a.add_argument("--observaciones", required=True)
    a.add_argument("--fecha", default="")
    a = nuevo("revisar", "marca el cierre «revisado»")
    autor_motivo(a)
    a = nuevo("firmar", "firma el cierre revisado y con el recorrido resuelto (no publica nada)")
    a.add_argument("--firmante", required=True)
    a.add_argument("--motivo", required=True, help="justificación de la firma (principio I)")
    a.add_argument("--fecha", default="")
    nuevo("verificar", "recalcula huellas, el origen y el estado de cada enlace")
    sp.set_defaults(func=_cmd_cierre)


# --- M2: línea base, diff y tendencia ---------------------------------------

def _utf8_safe() -> None:
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(errors="replace")


def _cmd_baseline(args) -> int:
    _utf8_safe()
    cfg = _load(args)
    try:
        if args.fijar:
            e = baseline_mod.set_baseline(cfg, args.fijar, args.por, args.motivo)
            print(f"✓ línea base fijada: {e['run_id']} · por {e['por']} · {e['fecha']}")
            if e["motivo"]:
                print(f"  motivo: {e['motivo']}")
            return 0
        e = baseline_mod.get_baseline(cfg)
        if not e:
            print("sin línea base fijada (use --fijar <RUN-ID>)")
            return 0
        print(f"línea base: {e['run_id']} · por {e.get('por','')} · {e.get('fecha','')}")
        if e.get("motivo"):
            print(f"  motivo: {e['motivo']}")
    except baseline_mod.BaselineError as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_diff(args) -> int:
    _utf8_safe()
    cfg = _load(args)
    try:
        d = baseline_mod.diff_runs(cfg, args.base, args.run)
    except baseline_mod.BaselineError as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 2
    c = d["counts"]
    print(f"Diff · base {d['base']['run_id']}{' (fijada)' if d['base']['fijada'] else ''} → corrida {d['run']['run_id']}")
    print(f"  nuevos: {c['nuevos']} · conocidos: {c['conocidos']} · resueltos (ya no observados): {c['resueltos']}")
    for key, marca in (("nuevos", "+"), ("resueltos", "-")):
        for r in d[key]:
            print(f"  {marca} {r['id']} [{r['severity']}] triaje={r['triage']} {r['component']} — {r['title']}")
    tri = [r for r in d["conocidos"] if r["triage"] != baseline_mod.SIN_TRIAR]
    if tri:
        print(f"  conocidos triados: {len(tri)} (" + ", ".join(f"{r['id']}={r['triage']}" for r in tri[:10])
              + (", …" if len(tri) > 10 else "") + ")")
    print(f"  vista: {cfg.phase['informe'] / 'diff_corridas.md'}")
    return 0


def _cmd_tendencia(args) -> int:
    _utf8_safe()
    cfg = _load(args)
    t = baseline_mod.trend(cfg)
    print(f"Tendencia · {t['corridas']} corrida(s) registradas · {t['con_datos']} con datos")
    print("  conteos observables por corrida; no es dictamen de cumplimiento")
    for r in t["serie"]:
        if not r["datos"]:
            print(f"  {r['run_id']} · sin datos")
            continue
        d = "—" if r["delta_abiertos"] is None else f"{r['delta_abiertos']:+d}"
        print(f"  {r['run_id']} · hallazgos {r['hallazgos']} · abiertos {r['abiertos_total']} (Δ {d}) "
              f"{json.dumps(r['abiertos'], ensure_ascii=False)} · triados {json.dumps(r['triados'], ensure_ascii=False)} "
              f"· controles con obs. {r['controles_con_observaciones']} · no evaluados "
              f"{'—' if r['controles_no_evaluados'] is None else r['controles_no_evaluados']}")
    print(f"  vista: {cfg.phase['informe'] / 'tendencia_corridas.md'}")
    return 0


def _parser_m2(sub) -> None:
    sp = sub.add_parser("baseline", help="M2 — fijar o mostrar la línea base")
    sp.add_argument("--config", default=_DEFAULT_CONFIG, help="ruta a la config JSON del encargo")
    sp.add_argument("--fijar", default="", help="run_id registrado que pasa a ser la línea base")
    sp.add_argument("--por", default="", help="quién fija la línea base")
    sp.add_argument("--motivo", default="", help="por qué se fija")
    sp.set_defaults(func=_cmd_baseline)

    sp = sub.add_parser("diff", help="M2 — nuevos / conocidos / resueltos entre dos corridas registradas")
    sp.add_argument("--config", default=_DEFAULT_CONFIG, help="ruta a la config JSON del encargo")
    sp.add_argument("--base", default="", help="run_id de la línea base (por defecto, la fijada)")
    sp.add_argument("--run", default="", help="run_id a comparar (por defecto, la última del ledger)")
    sp.set_defaults(func=_cmd_diff)

    sp = sub.add_parser("tendencia", help="M2 — conteos observables por corrida registrada")
    sp.add_argument("--config", default=_DEFAULT_CONFIG, help="ruta a la config JSON del encargo")
    sp.set_defaults(func=_cmd_tendencia)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="c4a", description="Plataforma de auditoría C4A")
    p.add_argument("--version", action="version", version=f"c4a {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    for name, func, extra in [
        ("init", _cmd_init, False),
        ("run", _cmd_run, True),
        ("reproduce", _cmd_reproduce, "repro"),
        ("verify", _cmd_verify, "verify"),
        ("triage", _cmd_triage, "triage"),
        ("catalog", _cmd_catalog, False),
        ("runs", _cmd_runs, False),
    ]:
        sp = sub.add_parser(name)
        sp.add_argument("--config", default=_DEFAULT_CONFIG, help="ruta a la config JSON del encargo")
        if extra is True:
            sp.add_argument("--person", default="", help="quién ejecuta (para el ledger)")
            sp.add_argument("--fail-on", default="", dest="fail_on",
                            choices=["CRITICO", "ALTO", "MEDIO", "BAJO", "INFORMACIONAL"],
                            help="código de salida !=0 si hay hallazgos abiertos en o sobre esta severidad (para CI)")
        if extra == "repro":
            sp.add_argument("--run", required=True, help="run_id de la corrida a reproducir")
        if extra is True or extra == "repro":
            sp.add_argument("--sin-plan", default="", dest="sin_plan", metavar="MOTIVO",
                            help="excepción del ciclo estático (sin red): avanza sin 01_plan/plan.md; "
                                 "el motivo queda en el ledger y en la custodia")
        if extra == "verify":
            sp.add_argument("--run", required=True, help="run_id a verificar por hallazgo")
            sp.add_argument("--finding", default="", help="verificar solo este id de hallazgo")
        if extra == "triage":
            sp.add_argument("--finding", required=True, help="id del hallazgo a triar")
            sp.add_argument("--decision", required=True,
                            choices=list(triage_mod.VALID_DECISIONS),
                            help="false-positive | accepted-risk | confirmed")
            sp.add_argument("--reason", default="", help="motivo de la decisión")
            sp.add_argument("--by", default="", help="quién decide")
        sp.set_defaults(func=func)
    _parser_alcance(sub)
    _parser_registro(sub)
    _parser_enunciado(sub)
    _parser_cita(sub)
    _parser_perfil(sub)
    _parser_lista(sub)
    _parser_encargo(sub)
    _parser_frases(sub)
    _parser_borrador(sub)
    _parser_cierre(sub)
    cli_red.registrar(sub)
    cli_coherencia.registrar(sub)
    cli_bench.registrar(sub)
    cli_verifspec.registrar(sub)
    _parser_m2(sub)

    args = p.parse_args(argv)
    return args.func(args)
