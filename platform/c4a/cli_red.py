"""Subcomandos `red` (compuerta de la fase de red, solo verificación) y `custodia`.

`c4a red compuerta` lee `scope/autorizacion.md` y `scope/alcance.md` e informa
ABIERTA o CERRADA con sus motivos. No hay subcomando que ejecute tráfico: en este
trabajo la fase de red está preparada y cerrada (docs/ESPEC_COMPUERTA_RED.md).

Códigos de salida: 0 ABIERTA / operación hecha · 3 CERRADA, cadena o sumas alteradas,
herramienta de cifrado ausente · 2 uso inválido.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import custodia as custodia_mod
from . import evidence as evidence_mod
from . import red as red_mod
from .util import sha256_file


def _consola() -> None:
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(errors="replace")


def _cmd_red(args) -> int:
    _consola()
    raiz = Path(args.raiz)
    try:
        if args.accion == "compuerta":
            ahora = None
            if args.ahora:
                ahora = datetime.fromisoformat(args.ahora)
                if ahora.tzinfo is None:
                    print("✗ --ahora debe llevar desfase horario (p. ej. +00:00)", file=sys.stderr)
                    return 2
            r = red_mod.evaluar(raiz, objetivo=args.objetivo or None, tecnica=args.tecnica or None,
                                ahora=ahora, ip_origen=args.ip_origen or None)
            if args.json:
                print(json.dumps(r, ensure_ascii=False, indent=2))
            else:
                print(f"compuerta de red {r['resultado']} · autorización declarada: "
                      f"{r['estado_declarado'] or 'sin estado'} · ventana: {r['ventana']}")
                for m in r["motivos"]:
                    print(f"  motivo: {m}")
                print(f"  técnicas permitidas (§6.3): {', '.join(r['tecnicas_permitidas']) or '—'}")
                print(f"  huella de scope/autorizacion.md: {r['huella_autorizacion'] or '—'}")
                print(f"  {r['nota']}")
            return 0 if r["resultado"] == red_mod.ABIERTA else 3
        if args.accion == "parar":
            p = red_mod.parar(raiz, motivo=args.motivo, quien=args.quien)
            print(f"✓ parada activa: {p}")
            return 0
        if args.accion == "reanudar":
            red_mod.reanudar(raiz, motivo=args.motivo, quien=args.quien)
            print("✓ parada retirada (registrada en evidence/CUSTODIA.jsonl)")
            return 0
    except ValueError as e:
        print(f"✗ {e}", file=sys.stderr)
        return 2
    return 2


def _cmd_custodia(args) -> int:
    _consola()
    try:
        if args.accion == "verificar":
            r = custodia_mod.verificar(Path(args.dir), comprobar_objetos=args.objetos)
            print(f"custodia {r['estado']} · entradas: {r['entradas']} · última huella: {r['ultima_huella'] or '—'}")
            for pr in r["problemas"]:
                print(f"  problema: {pr}")
            return 0 if r["estado"] in ("integra", "sin-registro") else 3
        if args.accion == "sumas":
            r = evidence_mod.verificar_sumas(Path(args.carpeta))
            print(f"SHA256SUMS {r['estado']} · ok: {len(r['ok'])} · alterados: {len(r['alterados'])} · "
                  f"faltantes: {len(r['faltantes'])} · ilegibles: {len(r['ilegibles'])} · no listados: {len(r['no_listados'])}")
            for clave in ("alterados", "faltantes", "ilegibles", "no_listados"):
                for x in r[clave]:
                    print(f"  {clave}: {x}")
            return 0 if r["estado"] == "integra" else 3
        if args.accion == "sellar":
            carpeta = Path(args.carpeta)
            destino = evidence_mod.sellar_carpeta(carpeta)
            base = Path(args.dir)
            try:
                rel = destino.resolve().relative_to(base.resolve()).as_posix()
            except ValueError:
                rel = destino.as_posix()
            e = custodia_mod.registrar(base, quien=args.quien, accion="sellar", objeto=rel,
                                       sha256=sha256_file(destino), detalle=args.motivo)
            print(f"✓ sellado {destino} · custodia n.º {e['n']} · acredita los bytes a la fecha del sello")
            return 0
        if args.accion == "registrar":
            e = custodia_mod.registrar(Path(args.dir), quien=args.quien, accion=args.accion_custodia,
                                       objeto=args.objeto, sha256=args.sha256, detalle=args.detalle)
            print(f"✓ custodia n.º {e['n']} · {e['accion']} · {e['objeto']} · huella {e['huella']}")
            return 0
        if args.accion == "cifrar":
            r = custodia_mod.cifrar(Path(args.dir), Path(args.archivo), herramienta=args.herramienta,
                                    destinatarios=args.destinatario, quien=args.quien)
            print(f"✓ cifrado {r['salida']} · sha256 claro {r['sha256_claro']} · cifrado {r['sha256_cifrado']}")
            print("  El claro NO se borra: decidir su destino es humano (y queda en la custodia).")
            return 0
    except custodia_mod.CustodiaError as e:
        print(f"✗ {e}", file=sys.stderr)
        return e.codigo
    return 2


def registrar(sub) -> None:
    sp = sub.add_parser("red", help="Fase de red PREPARADA y CERRADA: compuerta (solo verificación) y parada")
    acc = sp.add_subparsers(dest="accion", required=True)
    a = acc.add_parser("compuerta", help="ABIERTA/CERRADA con motivos; solo lee scope/")
    a.add_argument("--raiz", default="..", help="raíz del repositorio de la auditoría")
    a.add_argument("--objetivo", default="", help="objetivo a validar contra hosts, rango y exclusiones")
    a.add_argument("--tecnica", default="", help="técnica a validar contra scope/alcance.md §5/§6")
    a.add_argument("--ip-origen", default="", dest="ip_origen", help="IP de origen de la estación (se compara)")
    a.add_argument("--ahora", default="", help="instante de referencia ISO con desfase (por defecto, ahora UTC)")
    a.add_argument("--json", action="store_true")
    for nombre, ayuda in (("parar", "activa la parada (.c4a/red/STOP) y la registra en la custodia"),
                          ("reanudar", "retira la parada: decisión humana con motivo")):
        b = acc.add_parser(nombre, help=ayuda)
        b.add_argument("--raiz", default="..")
        b.add_argument("--motivo", required=True)
        b.add_argument("--quien", required=True)
    sp.set_defaults(func=_cmd_red)

    sp = sub.add_parser("custodia", help="Cadena de custodia de evidence/ y verificación de SHA256SUMS")
    acc = sp.add_subparsers(dest="accion", required=True)
    a = acc.add_parser("verificar", help="recalcula la cadena de evidence/CUSTODIA.jsonl")
    a.add_argument("--dir", default="../evidence", help="carpeta evidence/")
    a.add_argument("--objetos", action="store_true", help="además re-hashea los objetos que aún existen")
    a = acc.add_parser("sumas", help="verifica SHA256SUMS.txt contra los bytes de una carpeta")
    a.add_argument("--carpeta", required=True, help="p. ej. ../evidence/<run_id>")
    a = acc.add_parser("sellar", help="escribe SHA256SUMS.txt de una carpeta y lo registra (p. ej. evidence/registro_s02)")
    a.add_argument("--carpeta", required=True)
    a.add_argument("--dir", default="../evidence")
    a.add_argument("--quien", required=True)
    a.add_argument("--motivo", default="sello de carpeta de evidencia")
    a = acc.add_parser("registrar", help="agrega una entrada manual (entregar, transferir, verificar…)")
    a.add_argument("--dir", default="../evidence")
    a.add_argument("--quien", required=True)
    a.add_argument("--accion", required=True, dest="accion_custodia", choices=list(custodia_mod.ACCIONES))
    a.add_argument("--objeto", required=True, help="ruta relativa a evidence/")
    a.add_argument("--sha256", default="")
    a.add_argument("--detalle", default="")
    a = acc.add_parser("cifrar", help="cifra con age o gpg (externos, opcionales) y registra ambos hashes")
    a.add_argument("--dir", default="../evidence")
    a.add_argument("--archivo", required=True)
    a.add_argument("--herramienta", required=True, choices=list(custodia_mod.HERRAMIENTAS_CIFRADO))
    a.add_argument("--destinatario", action="append", default=[], help="clave pública (repetible)")
    a.add_argument("--quien", required=True)
    sp.set_defaults(func=_cmd_custodia)
