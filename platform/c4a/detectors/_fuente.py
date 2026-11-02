"""Utilidades compartidas por los detectores de M5 (IaC, SAST, permisos de nube).

Solo librería estándar. Todo aquí es heurístico y conservador: sirve para que
los detectores OBSERVEN sin confundir comentarios con código vivo. Ninguna
función concluye riesgo.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence, Tuple

from ..util import has_ignore_marker, is_comment_line, redact_line

# Un acierto: (número de línea, extracto enmascarado, confianza)
Hit = Tuple[int, str, str]


def enmascarar_bloques(text: str, abre: str = "/*", cierra: str = "*/") -> str:
    """Reemplaza el contenido de comentarios de bloque por espacios.

    Conserva los saltos de línea para que los números de línea sigan valiendo.
    No intenta reconocer comillas: un ``/*`` dentro de un string es raro en los
    lenguajes cubiertos y, si ocurre, el efecto es perder una observación (falso
    negativo), nunca inventarla.
    """
    out: List[str] = []
    i = 0
    n = len(text)
    while i < n:
        j = text.find(abre, i)
        if j < 0:
            out.append(text[i:])
            break
        out.append(text[i:j])
        k = text.find(cierra, j + len(abre))
        fin = n if k < 0 else k + len(cierra)
        out.append(re.sub(r"[^\n]", " ", text[j:fin]))
        i = fin
    return "".join(out)


def sin_comentario_final(line: str, marcadores: Sequence[str]) -> str:
    """Corta un comentario de fin de línea respetando comillas simples, dobles y `.

    ``marcadores`` son los inicios de comentario del lenguaje (p. ej. ``("//",)``
    o ``("#",)``).
    """
    comilla: Optional[str] = None
    i = 0
    while i < len(line):
        c = line[i]
        if comilla:
            if c == "\\":
                i += 2
                continue
            if c == comilla:
                comilla = None
        elif c in ("'", '"', "`"):
            comilla = c
        else:
            for m in marcadores:
                if line.startswith(m, i):
                    # '#' de YAML/HCL solo es comentario al inicio o tras espacio
                    if m == "#" and i > 0 and not line[i - 1].isspace():
                        continue
                    return line[:i]
        i += 1
    return line


def en_string(line: str, pos: int) -> bool:
    """¿La posición ``pos`` de la línea cae dentro de un literal '…', "…" o `…`?

    Las interpolaciones ``${…}`` de un template literal cuentan como código.
    """
    comilla: Optional[str] = None
    prof = 0  # profundidad de ${ } dentro de un template literal
    i = 0
    while i < pos and i < len(line):
        c = line[i]
        if comilla:
            if c == "\\":
                i += 2
                continue
            if comilla == "`" and line.startswith("${", i):
                comilla, prof = None, prof + 1
                i += 2
                continue
            if c == comilla:
                comilla = None
        elif prof and c == "}":
            comilla, prof = "`", prof - 1
        elif c in ("'", '"', "`"):
            comilla = c
        i += 1
    return comilla is not None


def linea_viva(line: str) -> bool:
    """¿La línea es candidata a observación? (no comentario, sin c4a:ignore)."""
    return bool(line.strip()) and not is_comment_line(line) and not has_ignore_marker(line)


def extracto(line: str, limite: int = 160) -> str:
    return redact_line(line.strip())[:limite]


def agrupar(hits: List[Tuple[str, int, str, str]]) -> Dict[str, List[Hit]]:
    """Agrupa aciertos (regla, línea, extracto, confianza) por regla."""
    out: Dict[str, List[Hit]] = {}
    for regla, n, txt, conf in hits:
        out.setdefault(regla, []).append((n, txt, conf))
    return out


def confianza_global(hits: List[Hit], base: str = "indirect") -> str:
    """La confianza del hallazgo es «direct» si al menos un acierto lo es."""
    return "direct" if any(c == "direct" for _n, _t, c in hits) else base


def excerpt_de(hits: List[Hit], maximo: int = 12) -> str:
    return "\n".join(f"L{n}: {t}" for n, t, _c in hits[:maximo])


def lineas_de(hits: List[Hit], maximo: int = 8) -> str:
    return ", ".join(str(n) for n, _t, _c in hits[:maximo])


def emitir(detector, ctx, fb, regla: str, meta: Dict, hits: List[Hit], *,
           etype: str = "code", base: str = "indirect"):
    """Registra la evidencia hasheada del archivo y construye el hallazgo.

    ``meta`` trae: titulo, descripcion, cwe, cvss, remediacion, recomendaciones,
    cumplimiento y (opcional) notas. El hallazgo nace REQUIERE-VALIDACION y, si
    la confianza es indirecta, el gestor de riesgo lo pasa a requires-validation.
    """
    from .base import build_finding  # import local: evita ciclo con base

    por_linea: Dict[int, Hit] = {}
    for h in hits:  # una entrada por línea; si alguna es directa, gana la directa
        if h[0] not in por_linea or h[2] == "direct":
            por_linea[h[0]] = h
    hits = sorted(por_linea.values())
    ev = ctx.evidence.from_file(
        fb.path, etype=etype, responsible_role=meta.get("rol", "Rol Técnico de Investigación"),
        result=f"{len(hits)} línea(s) con patrón {regla}",
        description=f"{meta['titulo']} en {fb.rel}.",
        relevance=meta.get("relevancia", "Observación estática; requiere validación del auditor."),
        excerpt_masked=excerpt_de(hits), line=hits[0][0],
        confidence=confianza_global(hits, base),
    )
    return build_finding(
        detector_id=detector.id, rule=regla,
        title=f"{meta['titulo']} en {fb.rel}",
        description=meta["descripcion"] + f" Líneas: {lineas_de(hits)}.",
        component=fb.rel, finding_type=meta.get("tipo", detector.finding_type),
        evidence_ids=[ev.id], cwe=list(meta["cwe"]), cvss_vector=meta.get("cvss"),
        reproduction_command=f"python -m c4a verify --config <config> --run <run_id>  # re-corre {detector.id} sobre {fb.rel}",
        reproduction_expected=f"regla {regla} en las líneas {lineas_de(hits)}",
        remediation=meta["remediacion"], recommendations=meta.get("recomendaciones", ""),
        confidence=confianza_global(hits, base),
        impact_compliance=meta.get("cumplimiento", ""),
        notes=meta.get("notas", ""),
    )
