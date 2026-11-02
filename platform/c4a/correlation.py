"""Gestor de correlación (Fase 3 — Analizar): une hallazgos con controles, normativas y leyes.

Para cada CWE del hallazgo consulta el mapa curado (knowledge/cwe_map.json) y le
adjunta los controles ISO y las normativas con su porqué. Solo adjunta
normativas que la config del encargo declaró aplicables (directamente o con un
perfil normativo): no se asume que todas apliquen. La CVE NO se inventa: si no
hay fuente, queda marcada como manual.

Reglas que este módulo hace cumplir (constitución, principios II y IV):

  - La severidad o el CVSS NO producen una conclusión de cumplimiento. La matriz
    por control deja `no-evaluado` («pendiente de validación») y cuenta las
    observaciones técnicas; el dictamen lo firma el auditor (no hay todavía un
    mecanismo de firma de dictamen por control, así que nunca se sale de ahí).
  - Un falso positivo descartado no cuenta como observación; un riesgo aceptado
    no es cumplimiento y se rotula aparte.
  - El artículo legal afectado sale del catálogo oficial (knowledge/leyes_cl.json,
    verificado en BCN) mediante una correspondencia control→artículo curada; si el
    catálogo no la respalda, el artículo queda «VALIDAR». La aplicabilidad al
    sujeto auditado la declara el encargo (`aplicabilidad_legal`) o queda VALIDAR.
  - La Ley 21.719 se rotula «brecha/preparación» mientras no rija a la fecha de
    referencia del encargo.
  - CVSS v4.0 es el objetivo: cada hallazgo conserva su bloque v3.1 (rotulado como
    tal) y recibe un bloque v4.0 con versión, vector, origen y estado. El vector
    v4.0 se transcribe de la línea base v3.1 con una regla registrada y queda
    VALIDAR; sin el paquete opcional `cvss` el puntaje v4.0 no se calcula.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from . import cvss as cvss31
from . import cvss4
from . import risk
from .config import Config
from .model import Finding

VALIDAR = "VALIDAR"
PENDIENTE = "pendiente de validación"
NOMBRE_CORTO = {"LEY-21663": "Ley 21.663", "LEY-21719": "Ley 21.719"}


# --- Correlación por hallazgo ---------------------------------------------

def correlate(findings: List[Finding], cfg: Config) -> List[Dict]:
    """Rellena norma/control/artículo/CVSS v4 de cada hallazgo y devuelve el detalle."""
    enabled = set(cfg.normativas)
    details: List[Dict] = []

    for f in findings:
        controls: set = set()
        normativas: set = set()
        reasons: List[str] = []
        for cwe in f.cwe:
            entry = cfg.cwe_map.get(cwe)
            if not entry:
                continue
            for c in entry.get("controles", []):
                controls.add(c)
            for n in entry.get("normativas", []):
                if n in enabled:
                    normativas.add(n)
            if entry.get("porque"):
                reasons.append(f"{cwe}: {entry['porque']}")

        f.control = sorted(controls)
        f.norma = sorted(normativas)
        f.ley_articulo = articulos_ley(f.control, f.norma, cfg)
        f.cvss_v4 = cvss_v4_de(f.cvss)

        if not f.cve:
            f.cve = []  # explícito: sin correlación automática

        details.append({
            "finding_id": f.id,
            "cwe": f.cwe,
            "controles": f.control,
            "normativas": f.norma,
            "ley_articulo": f.ley_articulo,
            "cve": f.cve or "sin-correlacion-automatica",
            "cvss": f.cvss.get("base_score") if f.cvss else None,
            "cvss_version": f.cvss.get("version") if f.cvss else None,
            "cvss_v4": f.cvss_v4 or None,
            "porque": reasons,
        })
    return details


# --- Leyes: artículo afectado solo con respaldo del catálogo -----------------

def estado_ley(ley: str, cfg: Config) -> str:
    """Rótulo de exigibilidad de una ley a la fecha de referencia del encargo."""
    meta = cfg.leyes.get(ley, {})
    desde = meta.get("vigencia_desde", "")
    if ley == "LEY-21719":
        if not desde or cfg.fecha_referencia < desde:
            return f"brecha/preparación: no rige al {cfg.fecha_referencia} (vigencia {desde or VALIDAR})"
        return f"exigible desde {desde} ({VALIDAR}: confirmar que no se publicó una postergación)"
    return meta.get("rotulo", "obligación legal")


def articulos_ley(controles: List[str], normas: List[str], cfg: Config) -> List[Dict]:
    """Artículos legales que el catálogo respalda para los controles del hallazgo.

    Por cada ley del catálogo presente en `normas`: si alguna correspondencia
    control→artículo curada aplica, se devuelve cada artículo con su fuente oficial;
    si no, una sola entrada con artículo VALIDAR. Nada se infiere sin fuente.
    """
    out: List[Dict] = []
    for ley in normas:
        meta = cfg.leyes.get(ley)
        if not meta or ley.startswith("_"):
            continue
        corr = meta.get("correspondencias", {})
        aplic = cfg.aplicabilidad_legal.get(ley, "") or VALIDAR
        rotulo = estado_ley(ley, cfg)
        vistos: Dict[str, Dict] = {}
        for c in controles:
            entrada = corr.get(c)
            if not entrada:
                continue
            for art in entrada.get("articulos", []):
                a = meta.get("articulos", {}).get(art)
                if not a:
                    continue  # el catálogo no tiene el artículo: no se cita
                if art in vistos:
                    vistos[art]["controles"].append(c)
                    continue
                vistos[art] = {
                    "ley": ley,
                    "articulo": art,
                    "cita": meta.get("cita_articulo", "{art}").format(art=art),
                    "epigrafe": a.get("epigrafe", ""),
                    "url": a.get("url", ""),
                    "fecha_verificacion": a.get("fecha_verificacion", ""),
                    "verificacion": a.get("verificacion", VALIDAR),
                    "controles": [c],
                    "porque": entrada.get("porque", ""),
                    "aplicabilidad": aplic,
                    "rotulo": rotulo,
                    "revision_humana": entrada.get("revision_humana", "pendiente"),
                }
        if vistos:
            out.extend(vistos[k] for k in sorted(vistos))
        else:
            out.append({
                "ley": ley,
                "articulo": VALIDAR,
                "cita": NOMBRE_CORTO.get(ley, ley),
                "motivo": ("el catálogo no respalda un artículo para "
                           f"{', '.join(controles) or 'este hallazgo (sin control)'}"),
                "aplicabilidad": aplic,
                "rotulo": rotulo,
            })
    return out


def texto_ley_articulo(entradas: List[Dict], cfg: Config) -> str:
    """Una línea legible para la ficha y la matriz."""
    if not entradas:
        leyes_perfil = [n for n in cfg.normativas if n in cfg.leyes]
        if not leyes_perfil:
            return "n/a (el perfil normativo del encargo no incluye leyes)"
        return f"{VALIDAR} (el catálogo no respalda un artículo legal para este hallazgo)"
    partes = []
    for e in entradas:
        if e["articulo"] == VALIDAR:
            partes.append(f"{e['cita']}: {VALIDAR} ({e['motivo']}) [{e['rotulo']}]")
        else:
            partes.append(f"{e['cita']}, {e['epigrafe']} [{e['rotulo']}; "
                          f"aplicabilidad: {e['aplicabilidad']}]")
    return "; ".join(partes)


# --- CVSS v4.0 --------------------------------------------------------------

def transcribir_v31_a_v40(vector: str) -> Optional[str]:
    """Regla de transcripción mecánica v3.1 → v4.0 (docs/DECISIONES_DISCREPANCIAS.md).

    AV, AC y PR se copian; AT:N; UI:N→N y UI:R→P; VC/VI/VA = C/I/A; SC/SI/SA = C/I/A
    si el alcance cambia (S:C) y N si no. No es una equivalencia oficial de FIRST:
    el resultado queda VALIDAR hasta que el auditor ajuste el vector al contexto.
    """
    m = cvss31.parse_vector(vector)
    if any(k not in m for k in ("AV", "AC", "PR", "UI", "S", "C", "I", "A")):
        return None
    ui = {"N": "N", "R": "P"}.get(m["UI"])
    if ui is None:
        return None
    cambia = m["S"] == "C"
    sub = (m["C"], m["I"], m["A"]) if cambia else ("N", "N", "N")
    return (f"{cvss4.PREFIJO}AV:{m['AV']}/AC:{m['AC']}/AT:N/PR:{m['PR']}/UI:{ui}"
            f"/VC:{m['C']}/VI:{m['I']}/VA:{m['A']}/SC:{sub[0]}/SI:{sub[1]}/SA:{sub[2]}")


def cvss_v4_de(bloque: Dict) -> Dict:
    """Bloque CVSS v4.0 a partir del bloque CVSS del detector, sin inventar puntajes."""
    if not bloque or not bloque.get("vector"):
        return {}
    vec = str(bloque["vector"])
    if vec.startswith(cvss4.PREFIJO):
        origen, v4 = "vector v4.0 de la fuente", vec
    elif vec.startswith("CVSS:3."):
        origen, v4 = "transcripción mecánica desde la línea base v3.1 (regla registrada)", transcribir_v31_a_v40(vec)
    else:
        origen, v4 = "versión de origen no reconocida", None
    if not v4:
        return {"version": "4.0", "vector": "", "base_score": None, "origen": origen,
                "vector_origen": vec, "estado": VALIDAR,
                "motivo": "no se pudo derivar un vector v4.0 completo"}
    try:
        b = cvss4.evaluate(v4, source=bloque.get("source", "detector-baseline"))
    except Exception as exc:  # vector rechazado por la biblioteca: no se inventa
        return {"version": "4.0", "vector": v4, "base_score": None, "origen": origen,
                "vector_origen": vec, "estado": VALIDAR, "motivo": f"vector rechazado: {exc}"}
    b["origen"] = origen
    b["vector_origen"] = vec
    # Un vector transcrito siempre requiere revisión; uno de la fuente, solo si no hay puntaje.
    b["estado"] = VALIDAR if (v4 != vec or b.get("base_score") is None) else "calculado"
    return b


# --- Matriz por control (vista auxiliar, 04_informe/matriz_controles.csv) ---

def _titulo(ctrl_id: str, cfg: Config) -> str:
    meta = cfg.iso_catalog.get(ctrl_id) or {}
    return meta.get("titulo_es") or (cfg.controls.get(ctrl_id) or {}).get("objetivo", "") or VALIDAR


def controles_de_matriz(findings: List[Finding], cfg: Config) -> List[str]:
    """Controles que entran a la matriz: la selección del ciclo (o el Anexo A completo)
    más cualquier control al que apunte una observación. Vacío si ISO no está en el perfil."""
    if "ISO-27001" not in cfg.normativas:
        return []
    if cfg.controles_matriz == "anexo-a":
        base = [k for k in cfg.iso_catalog if not k.startswith("_")]
    else:
        base = [k for k in cfg.controls if not k.startswith("_")]
    extra = sorted({c for f in findings for c in f.control if c not in base})
    return base + extra


def controls_matrix(findings: List[Finding], cfg: Config, when: str) -> List[Dict]:
    """Matriz de controles: observaciones técnicas por control, sin dictamen.

    Principio II: la severidad no decide el cumplimiento. Cada fila queda
    `no-evaluado` / «pendiente de validación» y aprobación `borrador`; el riesgo
    (peor severidad técnica) se informa en su propia columna. Los falsos
    positivos no cuentan; los riesgos aceptados se cuentan aparte.
    """
    enabled = set(cfg.normativas)
    vivos = [f for f in findings if f.status != "false-positive"]
    by_control: Dict[str, List[Finding]] = {}
    for f in vivos:
        for c in f.control:
            by_control.setdefault(c, []).append(f)

    rows: List[Dict] = []
    for ctrl_id in controles_de_matriz(findings, cfg):
        meta = cfg.controls.get(ctrl_id) or {}
        hits = by_control.get(ctrl_id, [])
        norms = [n for n in meta.get("normativas", []) if n in enabled] or (
            ["ISO-27001"] if "ISO-27001" in enabled else [])
        arts = [a for a in articulos_ley([ctrl_id], [n for n in cfg.normativas if n in cfg.leyes], cfg)
                if a["articulo"] != VALIDAR]
        referencia = "; ".join(norms + [a["cita"] for a in arts])
        if hits:
            n_conf = sum(1 for h in hits if h.status == "validated")
            n_acc = sum(1 for h in hits if h.status == "accepted-risk")
            worst = _worst_sev(hits)
            result = (f"observaciones técnicas: {len(hits)} (confirmadas por triaje: {n_conf}; "
                      f"riesgo aceptado: {n_acc}); peor severidad {worst}")
            status = "con-observaciones"
            risk_txt = worst
            tech_ev = ", ".join(sorted({eid for h in hits for eid in h.evidence}))[:300]
        else:
            result = "sin observaciones técnicas en este ciclo estático (no implica «cumple»)"
            status = "sin-observaciones"
            risk_txt = "n/d"
            tech_ev = ""
        titulo = _titulo(ctrl_id, cfg)
        rows.append({
            "control": ctrl_id,
            "objetivo": titulo,
            "propietario": "por-asignar",
            "implementacion": "no-determinada (ciclo estático)",
            "evidencia": tech_ev or "n/d",
            "frecuencia": "por-ciclo",
            "responsable": "Rol de Control de Seguridad",
            "estado": status,
            "resultado": result,
            "riesgo": risk_txt,
            "cumplimiento": "no-evaluado",
            "dictamen": PENDIENTE,
            "aprobacion": "borrador",
            "observaciones_tecnicas": len(hits),
            "referencia": referencia,
            "requisito": f"ISO/IEC 27001:2022 {ctrl_id} — {titulo}",
            "evidencia_tecnica": tech_ev,
            "ultima_validacion": when,
        })
    return rows


# --- Matriz canónica (03_hallazgos/matriz_cumplimiento.csv) -------------------

COLUMNAS_CANONICAS = ["id", "hallazgo", "control_iso", "ley_articulo", "brecha",
                      "severidad", "prioridad", "accion"]


def compliance_matrix(findings: List[Finding], cfg: Config) -> List[Dict]:
    """Matriz canónica de docs/AUDIT_PROMPT.md, una fila por hallazgo no descartado.

    Permite seguir cada hallazgo hasta su control, su artículo legal (o VALIDAR) y
    su acción. La columna «brecha» declara el estado del dictamen, nunca lo decide.
    """
    rows: List[Dict] = []
    vivos = [f for f in findings if f.status != "false-positive"]
    for f in sorted(vivos, key=risk.priority, reverse=True):
        if "ISO-27001" not in cfg.normativas:
            control_iso = "n/a (ISO-27001 fuera del perfil normativo)"
        elif f.control:
            control_iso = "; ".join(f"ISO/IEC 27001:2022 {c} ({_titulo(c, cfg)})" for c in f.control)
        else:
            control_iso = f"{VALIDAR} (el mapa curado no asocia control a este hallazgo)"
        brecha = [f"cumplimiento no-evaluado: {PENDIENTE} por el auditor (observación técnica, no dictamen)"]
        if f.status == "accepted-risk":
            brecha.append("riesgo aceptado registrado aparte (no es cumplimiento)")
        if any(e["ley"] == "LEY-21719" for e in f.ley_articulo):
            brecha.append(f"Ley 21.719: {estado_ley('LEY-21719', cfg)}")
        accion = " ".join((f.remediation or "").split()) or VALIDAR
        rows.append({
            "id": f.id,
            "hallazgo": f.title,
            "control_iso": control_iso,
            "ley_articulo": texto_ley_articulo(f.ley_articulo, cfg),
            "brecha": "; ".join(brecha),
            "severidad": f.severity,
            "prioridad": risk.priority(f),
            "accion": accion,
        })
    return rows


_SEV_ORDER = {"CRITICO": 5, "ALTO": 4, "MEDIO": 3, "BAJO": 2, "INFORMACIONAL": 1,
              "REQUIERE-VALIDACION": 0, "NO-REPRODUCIDO": 0}


def _worst_sev(findings: List[Finding]) -> str:
    return max((f.severity for f in findings), key=lambda s: _SEV_ORDER.get(s, 0))
