"""S11 — Evaluación y benchmarks: mide los detectores contra casos con verdad conocida.

Inspirado en el concepto de CRSBench (ground truth completo + arnés de evaluación), sin
tomar su código ni su dataset. Un caso es una carpeta con `caso.json` (verdad esperada) y
`objetivo/` (archivos SINTÉTICOS rotulados). Se ejecuta el ciclo estático real
(`orchestrator.run_audit`) sobre una copia temporal, de solo lectura y sin red, y se compara
el conjunto de pares (detector, archivo) hallados con el esperado.

La herramienta propone una medición; no dictamina cumplimiento (principio I) ni acredita
nada del activo autorizado (principio III: los fixtures son una demostración de la
herramienta, no una auditoría del objetivo).
"""
from __future__ import annotations

import json
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from . import config as config_mod
from . import orchestrator
from .util import now_iso, sha256_text

ROTULO = "FIXTURE SINTÉTICO — no es el ejercicio"
ESQUEMA = "c4a.bench/1"
Par = Tuple[str, str]


class BenchError(Exception):
    """Caso mal formado o resultado ilegible."""


def _ratio(num: int, den: int) -> Optional[float]:
    return round(num / den, 4) if den else None


def cargar_caso(carpeta: Path) -> Dict[str, Any]:
    try:
        caso = json.loads((carpeta / "caso.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BenchError(f"{carpeta.name}: caso.json ilegible ({exc})")
    if caso.get("rotulo") != ROTULO:
        raise BenchError(f"{carpeta.name}: el caso debe llevar el rótulo «{ROTULO}» (principio III)")
    for k in ("id", "detectores", "esperado"):
        if k not in caso:
            raise BenchError(f"{carpeta.name}: falta «{k}»")
    if not (carpeta / "objetivo").is_dir():
        raise BenchError(f"{carpeta.name}: falta la carpeta objetivo/")
    caso["_carpeta"] = carpeta
    return caso


def listar_casos(raiz: Path) -> List[Dict[str, Any]]:
    return [cargar_caso(p.parent) for p in sorted(raiz.glob("*/caso.json"))]


def _ejecutar_caso(caso: Dict[str, Any]) -> Tuple[Set[Par], float]:
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="c4a-bench-") as td:
        td = Path(td)
        objetivo, salida = td / "t", td / "o"
        shutil.copytree(caso["_carpeta"] / "objetivo", objetivo)
        salida.mkdir()
        cfgp = td / "a.json"
        cfgp.write_text(json.dumps({
            "audit_name": f"bench-{caso['id']}", "auditor": "bench",
            "target": str(objetivo), "output_root": str(salida),
            "normativas": ["ISO-27001"], "detectors": caso["detectores"],
            "scope": {"read_only": True},
        }), encoding="utf-8")
        cfg = config_mod.load(cfgp)
        _, findings, _ = orchestrator.run_audit(cfg)
        hallados = {(f.source, f.component.replace("\\", "/")) for f in findings
                    if f.source in caso["detectores"]}
    return hallados, time.perf_counter() - t0


def evaluar_caso(caso: Dict[str, Any]) -> Dict[str, Any]:
    esperado = {(e["detector"], e["archivo"]) for e in caso["esperado"]}
    hallados, seg = _ejecutar_caso(caso)
    tp, fp, fn = esperado & hallados, hallados - esperado, esperado - hallados
    return {
        "caso": caso["id"], "tp": len(tp), "fp": len(fp), "fn": len(fn),
        "falsos_positivos": sorted(map(list, fp)), "falsos_negativos": sorted(map(list, fn)),
        "segundos": round(seg, 3),
    }


def _metricas(filas: List[Dict[str, Any]]) -> Dict[str, Any]:
    tp, fp, fn = (sum(f[k] for f in filas) for k in ("tp", "fp", "fn"))
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": _ratio(tp, tp + fp), "recall": _ratio(tp, tp + fn)}


def ejecutar(raiz_casos: Path, *, sujeto: str = "detectores-c4a", version: str = "") -> Dict[str, Any]:
    """Corre todos los casos. `costo` queda en cero para detectores deterministas; la misma
    estructura registrará tokens y USD cuando se evalúen agentes (S13)."""
    casos = listar_casos(raiz_casos)
    if not casos:
        raise BenchError(f"sin casos en {raiz_casos}")
    filas = [evaluar_caso(c) for c in casos]
    from . import __version__
    res = {
        "esquema": ESQUEMA, "rotulo": ROTULO, "sujeto": sujeto,
        "version_c4a": version or __version__, "fecha": now_iso(),
        "casos": filas, "global": _metricas(filas),
        "costo": {"usd": 0.0, "tokens": 0, "segundos": round(sum(f["segundos"] for f in filas), 3)},
        "aprobacion": "borrador",
    }
    res["huella_resultado"] = huella(res)
    return res


def huella(res: Dict[str, Any]) -> str:
    """Hash solo del contenido determinista (sin fecha ni tiempos): prueba de reproducción."""
    nucleo = [(f["caso"], f["tp"], f["fp"], f["fn"], f["falsos_positivos"], f["falsos_negativos"])
              for f in res["casos"]]
    return sha256_text(json.dumps([res["sujeto"], nucleo], sort_keys=True, ensure_ascii=False))


def guardar(res: Dict[str, Any], carpeta: Path) -> Path:
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"BENCH-{res['fecha'].replace(':', '').replace('-', '')[:15]}-{res['huella_resultado'][:8]}.json"
    cuerpo = json.dumps(res, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    ruta.write_text(cuerpo, encoding="utf-8", newline="\n")
    from .util import sha256_file
    (carpeta / (ruta.name + ".sha256")).write_text(f"{sha256_file(ruta)}  {ruta.name}\n", encoding="utf-8")
    return ruta


def verificar(ruta: Path) -> bool:
    """La integridad se comprueba contra los bytes guardados y contra el contenido."""
    from .util import sha256_file
    suma = ruta.with_name(ruta.name + ".sha256")
    try:
        esperado = suma.read_text(encoding="utf-8").split()[0]
        res = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError, IndexError):
        return False
    return sha256_file(ruta) == esperado and huella(res) == res.get("huella_resultado")


def cargar(ruta: Path) -> Dict[str, Any]:
    if not verificar(ruta):
        raise BenchError(f"{ruta.name}: integridad no verificada (hash alterado o ausente)")
    return json.loads(ruta.read_text(encoding="utf-8"))


def comparar(antes: Dict[str, Any], despues: Dict[str, Any]) -> Dict[str, Any]:
    """Diferencias entre dos corridas: variación de métricas y errores nuevos/resueltos."""
    def errores(r: Dict[str, Any], clave: str) -> Set[Tuple[str, str, str]]:
        return {(c["caso"], *e) for c in r["casos"] for e in c[clave]}
    delta = {k: (None if antes["global"][k] is None or despues["global"][k] is None
                 else round(despues["global"][k] - antes["global"][k], 4))
             for k in ("precision", "recall")}
    return {
        "delta": delta,
        "fp_nuevos": sorted(errores(despues, "falsos_positivos") - errores(antes, "falsos_positivos")),
        "fp_resueltos": sorted(errores(antes, "falsos_positivos") - errores(despues, "falsos_positivos")),
        "fn_nuevos": sorted(errores(despues, "falsos_negativos") - errores(antes, "falsos_negativos")),
        "fn_resueltos": sorted(errores(antes, "falsos_negativos") - errores(despues, "falsos_negativos")),
        "reproducible": antes["huella_resultado"] == despues["huella_resultado"],
    }
