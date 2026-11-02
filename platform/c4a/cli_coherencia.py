"""Subcomando `coherencia` (issue #33): cruce de ids y totales entre entregables y
registro de la revisión por un segundo par.

  c4a coherencia comprobar [--raiz ..] [--json]   escribe 04_informe/coherencia.md
  c4a coherencia revisar --revisor R --autor A --resultado aprobado|con-observaciones|rechazado --motivo M
  c4a coherencia estado [--raiz ..]

Códigos de salida: 0 coherente / operación hecha · 3 hay discrepancias, faltan
entregables o la revisión está vencida o no consta · 1 revisión rechazada por datos
inválidos (p. ej. revisor = autor).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from . import coherencia as coh


def _consola() -> None:
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(errors="replace")


def _cmd(args) -> int:
    _consola()
    raiz = Path(args.raiz)
    if args.accion == "comprobar":
        res = coh.comprobar(raiz)
        p = coh.escribir_vista(raiz)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            for c in res["comprobaciones"]:
                marca = {"coincide": "✓", "discrepa": "✗", "no consta": "·"}[c["resultado"]]
                print(f"{marca} {c['id']} {c['descripcion']}: {c['resultado']}"
                      + (f" — {c['detalle']}" if c["detalle"] else ""))
            print(f"→ {p}")
        return 0 if res["coherente"] else 3
    if args.accion == "revisar":
        try:
            e = coh.revisar(raiz, args.revisor, args.autor, args.resultado, args.motivo, args.fecha or None)
        except coh.CoherenciaError as exc:
            print(f"✗ {exc}", file=sys.stderr)
            return exc.codigo
        coh.escribir_vista(raiz)
        print(f"✓ revisión registrada: {e['resultado']} por {e['revisor']} "
              f"(coherencia: {e['coherencia']}) → {coh.ARCHIVO_REVISION}")
        return 0
    st = coh.estado(raiz)
    if not st["ultima"]:
        print("· sin revisión por un segundo par registrada")
        return 3
    u = st["ultima"]
    print(f"{u['resultado']} por {u['revisor']} (autor {u['autor']}) el {u['fecha']}: {st['vigencia']}"
          + (f" — cambiaron {', '.join(st['cambiados'])}" if st["cambiados"] else ""))
    return 0 if st["vigencia"] == "vigente" else 3


def registrar(sub) -> None:
    sp = sub.add_parser("coherencia", help="#33: coherencia informe ↔ matriz ↔ evidencia y revisión por un segundo par")
    acc = sp.add_subparsers(dest="accion", required=True)
    a = acc.add_parser("comprobar", help="cruza ids y totales; escribe 04_informe/coherencia.md")
    a.add_argument("--raiz", default="..")
    a.add_argument("--json", action="store_true")
    a = acc.add_parser("revisar", help="registra la revisión que declara un segundo par (revisor ≠ autor)")
    a.add_argument("--raiz", default="..")
    a.add_argument("--revisor", required=True)
    a.add_argument("--autor", required=True)
    a.add_argument("--resultado", required=True, choices=coh.RESULTADOS_REVISION)
    a.add_argument("--motivo", required=True)
    a.add_argument("--fecha", default="")
    a = acc.add_parser("estado", help="última revisión y si sigue vigente")
    a.add_argument("--raiz", default="..")
    sp.set_defaults(func=_cmd)
