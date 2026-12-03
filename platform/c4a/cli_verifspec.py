"""S12 — subcomando `c4a verifspec` (extraer, verificar, contraejemplo, revisar).

Códigos: 0 hecho · 1 datos inválidos · 2 spec/invariante inexistente · 3 bloqueado por contraejemplo
abierto, o `verificar --estricto` con requisitos sin prueba o discrepancias.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import verifspec as vs


def _cmd(a) -> int:
    raiz = Path(a.raiz)
    try:
        if a.accion == "extraer":
            doc = vs.extraer(raiz, a.spec)
            n = sum(1 for i in doc["invariantes"] if i["invariante"])
            print(f"{doc['spec']}: {len(doc['invariantes'])} requisitos, {n} invariantes (MUST) en borrador")
            return 0
        if a.accion == "verificar":
            r = vs.verificar(raiz, a.spec)
            if a.json:
                print(json.dumps(r, indent=2, ensure_ascii=False))
            else:
                c = r["conteo"]
                print(f"{r['spec']}: {r['total']} requisitos · cubiertos {c['cubierto']} · por tabla {c['cubierto-por-tabla']} · "
                      f"declarados sin prueba {c['declarado-sin-prueba']} · sin cobertura {c['sin-cobertura']} · "
                      f"discrepancias {len(r['discrepancias'])}")
                for f in r["filas"]:
                    if f["estado"] != "cubierto":
                        print(f"  {f['id']}: {f['estado']}")
                for d in r["discrepancias"]:
                    print(f"  ✗ {d['tipo']}: {d['id']}")
                print(r["nota"])
            malo = r["conteo"]["sin-cobertura"] or r["conteo"]["declarado-sin-prueba"] or r["discrepancias"]
            return 3 if (a.estricto and malo) else 0
        if a.accion == "contraejemplo":
            vs.contraejemplo(raiz, a.spec, a.id, a.descripcion, a.autor)
            print(f"contraejemplo registrado para {a.id} (abierto)")
            return 0
        vs.revisar(raiz, a.spec, a.id, a.estado, a.por, a.motivo)
        print(f"{a.id} → {a.estado} por {a.por}")
        return 0
    except vs.VerifSpecError as exc:
        print(f"error: {exc}")
        return exc.codigo


def registrar(sub) -> None:
    sp = sub.add_parser("verifspec", help="S12 — invariantes, trazabilidad a pruebas y contraejemplos")
    acc = sp.add_subparsers(dest="accion", required=True)
    for nombre in ("extraer", "verificar", "contraejemplo", "revisar"):
        p = acc.add_parser(nombre)
        p.add_argument("spec", help="prefijo de la carpeta, p. ej. 010")
        p.add_argument("--raiz", default="..")
        p.set_defaults(func=_cmd)
        if nombre == "verificar":
            p.add_argument("--json", action="store_true")
            p.add_argument("--estricto", action="store_true")
        if nombre in ("contraejemplo", "revisar"):
            p.add_argument("--id", required=True)
        if nombre == "contraejemplo":
            p.add_argument("--descripcion", required=True); p.add_argument("--autor", required=True)
        if nombre == "revisar":
            p.add_argument("--estado", required=True, choices=["revisado", "firmado"])
            p.add_argument("--por", required=True); p.add_argument("--motivo", required=True)
