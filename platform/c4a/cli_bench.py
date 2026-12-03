"""S11 — subcomando `c4a bench` (ejecutar, comparar, verificar). Solo lectura sobre los casos."""
from __future__ import annotations

import json
from pathlib import Path

from . import bench

_CASOS = Path(__file__).resolve().parent.parent / "benchmarks" / "sinteticos"
_SALIDA = Path(__file__).resolve().parent.parent.parent / "reports" / "bench"


def _fmt(x):
    return "n/d" if x is None else f"{x:.2%}"


def _cmd_ejecutar(a) -> int:
    try:
        res = bench.ejecutar(Path(a.casos))
    except bench.BenchError as exc:
        print(f"error: {exc}")
        return 2
    ruta = bench.guardar(res, Path(a.salida))
    g = res["global"]
    print(f"{res['rotulo']} · sujeto {res['sujeto']} · borrador (no es un dictamen)")
    for c in res["casos"]:
        print(f"  {c['caso']:<22} TP={c['tp']} FP={c['fp']} FN={c['fn']}  {c['segundos']}s")
    print(f"global: precisión {_fmt(g['precision'])} · recall {_fmt(g['recall'])} · "
          f"FP={g['fp']} FN={g['fn']} · costo {res['costo']['usd']} USD / {res['costo']['segundos']}s")
    print(f"huella {res['huella_resultado'][:16]} · {ruta}")
    return 0


def _cmd_comparar(a) -> int:
    try:
        d = bench.comparar(bench.cargar(Path(a.antes)), bench.cargar(Path(a.despues)))
    except bench.BenchError as exc:
        print(f"error: {exc}")
        return 2
    print(json.dumps(d, indent=2, ensure_ascii=False))
    return 0


def _cmd_verificar(a) -> int:
    ok = bench.verificar(Path(a.resultado))
    print("integridad: " + ("verificada" if ok else "NO verifica"))
    return 0 if ok else 1


def registrar(sub) -> None:
    sp = sub.add_parser("bench", help="S11 — evaluar detectores contra casos con verdad conocida")
    acc = sp.add_subparsers(dest="accion", required=True)
    e = acc.add_parser("ejecutar", help="correr los casos y guardar el resultado con hash")
    e.add_argument("--casos", default=str(_CASOS))
    e.add_argument("--salida", default=str(_SALIDA))
    e.set_defaults(func=_cmd_ejecutar)
    c = acc.add_parser("comparar", help="diferencias entre dos resultados guardados")
    c.add_argument("antes"); c.add_argument("despues")
    c.set_defaults(func=_cmd_comparar)
    v = acc.add_parser("verificar", help="comprobar la integridad de un resultado")
    v.add_argument("resultado")
    v.set_defaults(func=_cmd_verificar)
