"""Línea base, diff entre corridas y tendencia (M2).

Compara corridas YA REGISTRADAS en `.c4a/` (ledger `runs.jsonl` + hallazgos de
cada corrida en `.c4a/findings/<run_id>.json`). No re-ejecuta detectores, no
toca el objetivo, no cambia el `result_hash` de ninguna corrida y no escribe en
`triage.json`: solo lee y deja vistas nuevas.

- Diff: la clave es el id DETERMINISTA del hallazgo. nuevos = R − B,
  conocidos = R ∩ B, resueltos = B − R («ya no se observa»; no acredita
  remediación).
- Tendencia: serie de conteos observables por corrida registrada. Nunca dictamina
  «cumple» (constitución, principio II); una corrida sin datos queda «sin datos»
  y no se rellena, interpola ni proyecta.

La definición de la métrica está documentada en `platform/README.md` (M2).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

from . import triage as triage_mod
from .config import Config
from .ledger import Ledger
from .util import now_iso

# orden de presentación de severidades (las del modelo)
_SEV_ORDER = ("CRITICO", "ALTO", "MEDIO", "BAJO", "INFORMACIONAL",
              "NO-REPRODUCIDO", "REQUIERE-VALIDACION")

# estado del hallazgo que deja el triaje → decisión de triaje
_STATUS_DECISION = {
    "false-positive": "false-positive",
    "accepted-risk": "accepted-risk",
    "validated": "confirmed",
}

# estados que dejan un hallazgo fuera de los «abiertos» en la tendencia
_NO_ABIERTOS = ("false-positive", "accepted-risk")

SIN_TRIAR = "sin-triar"


class BaselineError(ValueError):
    """Error de uso: corrida inexistente, sin hallazgos guardados o sin línea base."""


# --- lectura de corridas registradas --------------------------------------

def _findings_path(cfg: Config, run_id: str) -> Path:
    return cfg.phase["state"] / "findings" / f"{run_id}.json"


def _read_findings(cfg: Config, run_id: str) -> Optional[List[Dict]]:
    p = _findings_path(cfg, run_id)
    if not p.exists():
        return None
    try:
        with open(p, "r", encoding="utf-8") as fh:
            return list(json.load(fh).get("findings", []))
    except (OSError, json.JSONDecodeError):
        return None


def load_run(cfg: Config, run_id: str) -> Dict:
    """Corrida registrada: entrada del ledger + sus hallazgos guardados."""
    entry = Ledger(cfg.phase["state"]).get(run_id)
    if not entry:
        raise BaselineError(f"la corrida {run_id} no está registrada en el ledger")
    findings = _read_findings(cfg, run_id)
    if findings is None:
        raise BaselineError(f"la corrida {run_id} no tiene hallazgos guardados en .c4a/findings/")
    return {"run_id": run_id, "ledger": entry, "findings": findings}


# --- línea base fijada ------------------------------------------------------

def _baseline_path(cfg: Config) -> Path:
    return cfg.phase["state"] / "baseline.json"


def get_baseline(cfg: Config) -> Optional[Dict]:
    p = _baseline_path(cfg)
    if not p.exists():
        return None
    try:
        with open(p, "r", encoding="utf-8") as fh:
            return json.load(fh).get("actual")
    except (OSError, json.JSONDecodeError):
        return None


def set_baseline(cfg: Config, run_id: str, by: str = "", reason: str = "") -> Dict:
    """Fija la línea base. Exige que la corrida conste; el historial no se borra."""
    load_run(cfg, run_id)  # valida ledger + hallazgos
    p = _baseline_path(cfg)
    data: Dict = {"actual": None, "historial": []}
    if p.exists():
        try:
            with open(p, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, json.JSONDecodeError):
            pass
    entry = {"run_id": run_id, "por": by or "revisor", "motivo": reason, "fecha": now_iso()}
    data.setdefault("historial", []).append(entry)
    data["actual"] = entry
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    return entry


# --- diff -------------------------------------------------------------------

def _triage_state(rec: Dict, triage: Dict[str, Dict]) -> str:
    entry = triage.get(rec.get("id", ""))
    if entry and entry.get("decision") in triage_mod.VALID_DECISIONS:
        return entry["decision"]
    return _STATUS_DECISION.get(rec.get("status", ""), SIN_TRIAR)


def _row(rec: Dict, triage: Dict[str, Dict]) -> Dict:
    return {
        "id": rec.get("id", ""),
        "severity": rec.get("severity", ""),
        "title": rec.get("title", ""),
        "component": rec.get("component", ""),
        "source": rec.get("source", ""),
        "status": rec.get("status", ""),
        "triage": _triage_state(rec, triage),
    }


def _sev_key(row: Dict):
    sev = row["severity"]
    return (_SEV_ORDER.index(sev) if sev in _SEV_ORDER else len(_SEV_ORDER), row["id"])


def classify(base_findings: List[Dict], run_findings: List[Dict],
             triage: Optional[Dict[str, Dict]] = None) -> Dict[str, List[Dict]]:
    """Clasifica por id determinista: nuevos, conocidos y resueltos."""
    triage = triage or {}
    base = {f["id"]: f for f in base_findings if f.get("id")}
    run = {f["id"]: f for f in run_findings if f.get("id")}
    nuevos = [_row(run[i], triage) for i in run.keys() - base.keys()]
    conocidos = [_row(run[i], triage) for i in run.keys() & base.keys()]
    resueltos = [_row(base[i], triage) for i in base.keys() - run.keys()]
    return {k: sorted(v, key=_sev_key) for k, v in
            (("nuevos", nuevos), ("conocidos", conocidos), ("resueltos", resueltos))}


def resolve_base(cfg: Config, base_id: str = "") -> str:
    if base_id:
        return base_id
    fixed = get_baseline(cfg)
    if fixed and fixed.get("run_id"):
        return fixed["run_id"]
    raise BaselineError("no hay línea base: use --base <RUN-ID> o fíjela con `baseline --fijar`")


def resolve_run(cfg: Config, run_id: str = "") -> str:
    if run_id:
        return run_id
    last = Ledger(cfg.phase["state"]).last()
    if not last:
        raise BaselineError("el ledger no tiene corridas registradas")
    return last["run_id"]


def diff_runs(cfg: Config, base_id: str = "", run_id: str = "", write: bool = True) -> Dict:
    base_id = resolve_base(cfg, base_id)
    run_id = resolve_run(cfg, run_id)
    base = load_run(cfg, base_id)
    run = load_run(cfg, run_id)
    triage = triage_mod.load_triage(cfg)
    groups = classify(base["findings"], run["findings"], triage)
    fixed = get_baseline(cfg)
    result = {
        "base": {"run_id": base_id, "started_at": base["ledger"].get("started_at", ""),
                 "hash": base["ledger"].get("hash", ""),
                 "fijada": bool(fixed and fixed.get("run_id") == base_id)},
        "run": {"run_id": run_id, "started_at": run["ledger"].get("started_at", ""),
                "hash": run["ledger"].get("hash", "")},
        "counts": {k: len(v) for k, v in groups.items()},
        **groups,
    }
    if write:
        out = cfg.phase["state"] / "diff"
        out.mkdir(parents=True, exist_ok=True)
        with open(out / f"{base_id}_vs_{run_id}.json", "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
        cfg.phase["informe"].mkdir(parents=True, exist_ok=True)
        (cfg.phase["informe"] / "diff_corridas.md").write_text(render_diff_md(result), encoding="utf-8")
    return result


def _md_cell(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def render_diff_md(d: Dict) -> str:
    c = d["counts"]
    lines = [
        "# Diff entre corridas (línea base → corrida)",
        "",
        f"- Línea base: `{d['base']['run_id']}` ({d['base']['started_at']})"
        + (" · fijada" if d["base"].get("fijada") else ""),
        f"- Corrida: `{d['run']['run_id']}` ({d['run']['started_at']})",
        f"- Nuevos: **{c['nuevos']}** · Conocidos: **{c['conocidos']}** · Resueltos: **{c['resueltos']}**",
        "",
        "La clave es el id determinista del hallazgo. «Resuelto» significa que ya no se",
        "observa en la corrida; no acredita remediación. El triaje es la decisión vigente",
        "en `triage.json` (o «sin-triar»). Este diff no dictamina cumplimiento.",
        "",
    ]
    titulos = (("nuevos", "Nuevos"), ("conocidos", "Conocidos"), ("resueltos", "Resueltos"))
    for key, titulo in titulos:
        lines.append(f"## {titulo} ({c[key]})")
        lines.append("")
        if not d[key]:
            lines.append("_Ninguno._")
            lines.append("")
            continue
        lines.append("| Id | Severidad | Triaje | Componente | Título |")
        lines.append("|---|---|---|---|---|")
        for r in d[key]:
            lines.append(f"| `{r['id']}` | {r['severity']} | {r['triage']} | "
                         f"{_md_cell(r['component'])} | {_md_cell(r['title'])} |")
        lines.append("")
    return "\n".join(lines)


# --- tendencia --------------------------------------------------------------

def _run_metrics(entry: Dict, findings: List[Dict]) -> Dict:
    abiertos: Dict[str, int] = {}
    triados = {"false-positive": 0, "accepted-risk": 0, "confirmed": 0}
    controles = set()
    for f in findings:
        st = f.get("status", "")
        if st in _STATUS_DECISION:
            triados[_STATUS_DECISION[st]] += 1
        if st not in _NO_ABIERTOS:
            sev = f.get("severity", "")
            abiertos[sev] = abiertos.get(sev, 0) + 1
        for c in f.get("control", []) or []:
            controles.add(c)
    filas = (entry.get("result_summary") or {}).get("controls_evaluated")
    no_eval = None
    if isinstance(filas, int) and filas >= len(controles):
        no_eval = filas - len(controles)
    return {
        "hallazgos": len(findings),
        "abiertos": {s: abiertos[s] for s in sorted(abiertos, key=lambda s: (
            _SEV_ORDER.index(s) if s in _SEV_ORDER else len(_SEV_ORDER), s))},
        "abiertos_total": sum(abiertos.values()),
        "triados": triados,
        "controles_con_observaciones": len(controles),
        "filas_matriz": filas if isinstance(filas, int) else None,
        "controles_no_evaluados": no_eval,
    }


def trend(cfg: Config, write: bool = True) -> Dict:
    """Serie de conteos observables por corrida registrada (orden del ledger).

    Sin extrapolar: una corrida sin hallazgos guardados queda «sin datos»; las
    variaciones se calculan solo contra la corrida anterior CON datos.
    """
    serie: List[Dict] = []
    prev_ids = None
    prev_open = None
    for entry in Ledger(cfg.phase["state"]).all():
        rid = entry.get("run_id", "")
        row: Dict = {"run_id": rid, "started_at": entry.get("started_at", ""),
                     "hash": entry.get("hash", "")}
        findings = _read_findings(cfg, rid)
        if findings is None:
            row["datos"] = False
            serie.append(row)
            continue
        row["datos"] = True
        row.update(_run_metrics(entry, findings))
        ids = {f.get("id") for f in findings if f.get("id")}
        if prev_ids is None:
            row["nuevos"] = row["resueltos"] = row["delta_abiertos"] = None
        else:
            row["nuevos"] = len(ids - prev_ids)
            row["resueltos"] = len(prev_ids - ids)
            row["delta_abiertos"] = row["abiertos_total"] - prev_open
        prev_ids, prev_open = ids, row["abiertos_total"]
        serie.append(row)
    result = {
        "definicion": "conteos observables por corrida registrada; no es dictamen de cumplimiento "
                      "(ver platform/README.md, M2)",
        "corridas": len(serie),
        "con_datos": sum(1 for r in serie if r["datos"]),
        "serie": serie,
    }
    if write:
        st = cfg.phase["state"]
        st.mkdir(parents=True, exist_ok=True)
        with open(st / "tendencia.json", "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
        cfg.phase["informe"].mkdir(parents=True, exist_ok=True)
        (cfg.phase["informe"] / "tendencia_corridas.md").write_text(render_trend_md(result), encoding="utf-8")
    return result


def _fmt(v) -> str:
    return "—" if v is None else str(v)


def _fmt_delta(v) -> str:
    if v is None:
        return "—"
    return f"+{v}" if v > 0 else str(v)


def render_trend_md(t: Dict) -> str:
    lines = [
        "# Tendencia entre corridas registradas",
        "",
        f"- Corridas en el ledger: {t['corridas']} · con hallazgos guardados: {t['con_datos']}",
        "",
        "Conteos observables por corrida, en el orden del ledger. No es un porcentaje ni un",
        "dictamen de cumplimiento: «sin hallazgos» no implica «cumple», y los controles sin",
        "observaciones quedan «no-evaluado». Una corrida sin datos no se rellena ni se",
        "interpola; no hay proyección. «—» = no aplica o no consta.",
        "",
    ]
    if not t["serie"]:
        lines.append("_No hay corridas registradas._")
        return "\n".join(lines) + "\n"
    lines.append("| Corrida | Inicio | Hallazgos | Abiertos (por severidad) | Abiertos | Δ abiertos | "
                 "Nuevos | Resueltos | Triados FP/RA/conf. | Controles con obs. | No evaluados |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in t["serie"]:
        if not r["datos"]:
            lines.append(f"| `{r['run_id']}` | {r['started_at']} | sin datos | — | — | — | — | — | — | — | — |")
            continue
        sev = ", ".join(f"{k} {v}" for k, v in r["abiertos"].items()) or "0"
        tri = r["triados"]
        lines.append(
            f"| `{r['run_id']}` | {r['started_at']} | {r['hallazgos']} | {sev} | {r['abiertos_total']} | "
            f"{_fmt_delta(r['delta_abiertos'])} | {_fmt(r['nuevos'])} | {_fmt(r['resueltos'])} | "
            f"{tri['false-positive']}/{tri['accepted-risk']}/{tri['confirmed']} | "
            f"{r['controles_con_observaciones']} | {_fmt(r['controles_no_evaluados'])} |")
    return "\n".join(lines) + "\n"
