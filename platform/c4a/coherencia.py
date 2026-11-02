"""Coherencia entre entregables y revisión por un segundo par (issue #33, DoD de #31).

Dos piezas, ambas de solo lectura sobre los entregables:

  - `comprobar(raiz)` cruza los ids y los totales de la Fase 3 y la Fase 4:
    fichas `03_hallazgos/F-*.md`, matriz canónica `03_hallazgos/matriz_cumplimiento.csv`,
    `04_informe/informe_tecnico.md`, `04_informe/plan_remediacion.md`,
    `04_informe/resumen_ejecutivo.md` y `04_informe/registro_evidencia.md`. Cada
    comprobación termina en «coincide», «discrepa» o «no consta» (falta el archivo);
    nunca se rellena un valor ausente.
  - `revisar(...)` registra la revisión por un segundo par en
    `04_informe/revision_par.json` (append-only): quién revisó, quién es el autor,
    cuándo, con qué resultado y motivo, y la huella SHA-256 de cada entregable
    revisado. El revisor DEBE ser una persona distinta del autor. La herramienta no
    revisa por nadie: solo deja constancia de lo que declara la persona.
    `estado(raiz)` recalcula las huellas: si un entregable cambió después de la
    revisión, esa revisión queda «vencida».

Nada de este módulo dictamina cumplimiento (principio II) ni abre la compuerta.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Dict, List, Optional

from .util import now_iso, sha256_file

ARCHIVO_REVISION = "04_informe/revision_par.json"
ARCHIVO_VISTA = "04_informe/coherencia.md"
RESULTADOS_REVISION = ("aprobado", "con-observaciones", "rechazado")

ENTREGABLES = (
    "03_hallazgos/matriz_cumplimiento.csv",
    "04_informe/informe_tecnico.md",
    "04_informe/resumen_ejecutivo.md",
    "04_informe/plan_remediacion.md",
    "04_informe/registro_evidencia.md",
)

_ID_F = re.compile(r"\bF-[0-9a-f]{10}\b")
_ID_E = re.compile(r"\bE-[0-9a-f]{10}\b")
_SEVERIDADES = ("CRITICO", "ALTO", "MEDIO", "BAJO", "INFORMACIONAL", "REQUIERE-VALIDACION")


class CoherenciaError(Exception):
    def __init__(self, mensaje: str, codigo: int = 1):
        super().__init__(mensaje)
        self.codigo = codigo


def _leer(raiz: Path, rel: str) -> Optional[str]:
    p = raiz / rel
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None


def _ids_matriz(raiz: Path) -> Optional[Dict[str, str]]:
    """id → severidad de la matriz canónica (una fila por hallazgo)."""
    p = raiz / "03_hallazgos/matriz_cumplimiento.csv"
    if not p.is_file():
        return None
    with open(p, encoding="utf-8", newline="") as fh:
        filas = list(csv.DictReader(fh))
    return {f["id"]: f.get("severidad", "") for f in filas if f.get("id")}


def _ids_fichas(raiz: Path) -> Optional[set]:
    d = raiz / "03_hallazgos"
    if not d.is_dir():
        return None
    return {p.stem for p in d.glob("F-*.md") if _ID_F.fullmatch(p.stem)}


def _ids_informe(texto: Optional[str]) -> Optional[set]:
    if texto is None:
        return None
    return set(re.findall(r"^###\s+(F-[0-9a-f]{10})\b", texto, flags=re.M))


def _ids_plan(texto: Optional[str]) -> Optional[set]:
    if texto is None:
        return None
    return {m for linea in texto.splitlines() if linea.startswith("|")
            for m in _ID_F.findall(linea)}


def _tabla_severidad(texto: Optional[str]) -> Optional[Dict[str, int]]:
    """Tabla «Hallazgos por severidad» del resumen ejecutivo."""
    if texto is None:
        return None
    out: Dict[str, int] = {}
    for sev, n in re.findall(r"^\|\s*([A-Z\-]+)\s*\|\s*(\d+)\s*\|", texto, flags=re.M):
        if sev in _SEVERIDADES:
            out[sev] = out.get(sev, 0) + int(n)
    return out


def _abiertos_declarados(texto: Optional[str]) -> Optional[int]:
    if texto is None:
        return None
    m = re.search(r"hay\s+(\d+)\s+hallazgos\s+ABIERTOS", texto, flags=re.S)
    return int(m.group(1)) if m else None


def _registro_evidencia(texto: Optional[str]):
    """(total declarado, {E-id: prefijo de hash}) de registro_evidencia.md."""
    if texto is None:
        return None, None
    m = re.search(r"Total:\s*(\d+)", texto)
    filas: Dict[str, str] = {}
    for linea in texto.splitlines():
        if linea.startswith("| E-"):
            celdas = [c.strip() for c in linea.strip("|").split("|")]
            h = celdas[3].strip("`").rstrip("…") if len(celdas) > 3 else ""
            filas[celdas[0]] = h
    return (int(m.group(1)) if m else None), filas


def _evidencias_fichas(raiz: Path, ids: set) -> Dict[str, Dict[str, str]]:
    """F-id → {E-id: prefijo de hash} citados en la sección «Evidencia» de cada ficha."""
    out: Dict[str, Dict[str, str]] = {}
    for fid in sorted(ids):
        texto = _leer(raiz, f"03_hallazgos/{fid}.md") or ""
        sec = texto.split("## Evidencia", 1)[1] if "## Evidencia" in texto else ""
        sec = sec.split("\n## ", 1)[0]
        citas: Dict[str, str] = {}
        for linea in sec.splitlines():
            for eid in _ID_E.findall(linea):
                h = re.search(r"sha256\s+`([0-9a-f]+)", linea)
                citas[eid] = h.group(1) if h else ""
        out[fid] = citas
    return out


def _cmp(cid: str, descripcion: str, a, b, nombre_a: str, nombre_b: str) -> Dict:
    if a is None or b is None:
        falta = nombre_a if a is None else nombre_b
        return {"id": cid, "descripcion": descripcion, "resultado": "no consta",
                "detalle": f"falta {falta}"}
    if a == b:
        return {"id": cid, "descripcion": descripcion, "resultado": "coincide", "detalle": ""}
    if isinstance(a, set):
        detalle = (f"solo en {nombre_a}: {sorted(a - b) or '—'}; "
                   f"solo en {nombre_b}: {sorted(b - a) or '—'}")
    else:
        detalle = f"{nombre_a}={a}; {nombre_b}={b}"
    return {"id": cid, "descripcion": descripcion, "resultado": "discrepa", "detalle": detalle}


def comprobar(raiz) -> Dict:
    """Cruza ids y totales entre entregables. No escribe nada."""
    raiz = Path(raiz)
    matriz = _ids_matriz(raiz)
    ids_m = set(matriz) if matriz is not None else None
    fichas = _ids_fichas(raiz)
    informe = _ids_informe(_leer(raiz, "04_informe/informe_tecnico.md"))
    plan = _ids_plan(_leer(raiz, "04_informe/plan_remediacion.md"))
    resumen = _leer(raiz, "04_informe/resumen_ejecutivo.md")
    tabla = _tabla_severidad(resumen)
    abiertos = _abiertos_declarados(resumen)
    total_ev, filas_ev = _registro_evidencia(_leer(raiz, "04_informe/registro_evidencia.md"))

    sev_matriz = None
    if matriz is not None:
        sev_matriz = {}
        for s in matriz.values():
            sev_matriz[s] = sev_matriz.get(s, 0) + 1

    checks = [
        _cmp("C1", "ids: matriz canónica ↔ fichas de hallazgo", ids_m, fichas,
             "matriz_cumplimiento.csv", "03_hallazgos/F-*.md"),
        _cmp("C2", "ids: matriz canónica ↔ informe técnico", ids_m, informe,
             "matriz_cumplimiento.csv", "informe_tecnico.md"),
        _cmp("C3", "ids: matriz canónica ↔ plan de remediación", ids_m, plan,
             "matriz_cumplimiento.csv", "plan_remediacion.md"),
        _cmp("C4", "total: abiertos declarados en el resumen ↔ suma de su tabla por severidad",
             abiertos, sum(tabla.values()) if tabla is not None else None,
             "resumen (texto)", "resumen (tabla)"),
        _cmp("C5", "totales por severidad: resumen ejecutivo ↔ matriz canónica",
             tabla, sev_matriz, "resumen_ejecutivo.md", "matriz_cumplimiento.csv"),
        _cmp("C6", "total: registro de evidencia declarado ↔ filas de su tabla",
             total_ev, len(filas_ev) if filas_ev is not None else None,
             "registro_evidencia.md (Total)", "registro_evidencia.md (filas)"),
    ]

    # C7: toda evidencia citada en una ficha figura en el registro con la misma huella.
    if fichas is None or filas_ev is None:
        checks.append({"id": "C7", "descripcion": "evidencias de las fichas ↔ registro de evidencia",
                       "resultado": "no consta",
                       "detalle": "faltan fichas o registro_evidencia.md"})
    else:
        faltan, distintas = [], []
        for fid, citas in _evidencias_fichas(raiz, fichas).items():
            for eid, h in citas.items():
                if eid not in filas_ev:
                    faltan.append(f"{fid}→{eid}")
                elif h and filas_ev[eid] and not (h.startswith(filas_ev[eid]) or filas_ev[eid].startswith(h)):
                    distintas.append(f"{fid}→{eid}")
        ok = not faltan and not distintas
        checks.append({"id": "C7", "descripcion": "evidencias de las fichas ↔ registro de evidencia",
                       "resultado": "coincide" if ok else "discrepa",
                       "detalle": "" if ok else f"no registradas: {faltan or '—'}; huella distinta: {distintas or '—'}"})

    resumen_r = {r: sum(1 for c in checks if c["resultado"] == r)
                 for r in ("coincide", "discrepa", "no consta")}
    return {"comprobaciones": checks, "resumen": resumen_r,
            "coherente": resumen_r["discrepa"] == 0 and resumen_r["no consta"] == 0}


def vista(resultado: Dict, revision: Optional[Dict] = None) -> str:
    r = resultado["resumen"]
    lineas = [
        "# Coherencia entre entregables (Fase 3 ↔ Fase 4)",
        "",
        "Comprobación automática de ids y totales entre la matriz canónica, las fichas,",
        "el informe técnico, el plan de remediación, el resumen ejecutivo y el registro",
        "de evidencia. Es una ayuda para el segundo par: **no reemplaza su revisión** ni",
        "dictamina cumplimiento.",
        "",
        f"**Resultado:** {r['coincide']} coinciden · {r['discrepa']} discrepan · "
        f"{r['no consta']} no constan.",
        "",
        "| Id | Comprobación | Resultado | Detalle |",
        "|---|---|---|---|",
    ]
    for c in resultado["comprobaciones"]:
        det = c["detalle"].replace("|", "\\|") or "—"
        lineas.append(f"| {c['id']} | {c['descripcion']} | {c['resultado']} | {det} |")
    lineas += ["", "## Revisión por un segundo par", ""]
    if not revision or not revision.get("ultima"):
        lineas.append("No consta ninguna revisión registrada. Se registra con "
                      "`c4a coherencia revisar --revisor … --autor … --resultado … --motivo …`.")
    else:
        u = revision["ultima"]
        lineas.append(f"- Última: **{u['resultado']}** por {u['revisor']} (autor: {u['autor']}) "
                      f"el {u['fecha']} — {u['motivo']}")
        lineas.append(f"- Vigencia: **{revision['vigencia']}**"
                      + (f" (cambiaron: {', '.join(revision['cambiados'])})" if revision["cambiados"] else ""))
    return "\n".join(lineas) + "\n"


def escribir_vista(raiz) -> Path:
    raiz = Path(raiz)
    res = comprobar(raiz)
    p = raiz / ARCHIVO_VISTA
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(vista(res, estado(raiz)).encode("utf-8"))
    return p


# --- Revisión por un segundo par -------------------------------------------------

def _norm(nombre: str) -> str:
    return " ".join((nombre or "").split()).casefold()


def _huellas(raiz: Path) -> Dict[str, Optional[str]]:
    return {rel: (sha256_file(raiz / rel) if (raiz / rel).is_file() else None)
            for rel in ENTREGABLES}


def _cargar_revisiones(raiz: Path) -> List[Dict]:
    p = raiz / ARCHIVO_REVISION
    if not p.is_file():
        return []
    return json.loads(p.read_text(encoding="utf-8")).get("revisiones", [])


def revisar(raiz, revisor: str, autor: str, resultado: str, motivo: str,
            fecha: Optional[str] = None) -> Dict:
    """Registra la revisión que declara un segundo par. Rechaza revisor = autor."""
    raiz = Path(raiz)
    for campo, valor in (("revisor", revisor), ("autor", autor), ("motivo", motivo)):
        if not (valor or "").strip():
            raise CoherenciaError(f"falta {campo}: la revisión exige revisor, autor y motivo")
    if _norm(revisor) == _norm(autor):
        raise CoherenciaError("el revisor debe ser una persona distinta del autor (segundo par)")
    if resultado not in RESULTADOS_REVISION:
        raise CoherenciaError(f"resultado inválido: use {', '.join(RESULTADOS_REVISION)}")
    res = comprobar(raiz)
    entrada = {
        "revisor": revisor.strip(), "autor": autor.strip(), "resultado": resultado,
        "motivo": motivo.strip(), "fecha": fecha or now_iso(),
        "huellas": _huellas(raiz), "coherencia": res["resumen"],
    }
    revisiones = _cargar_revisiones(raiz) + [entrada]
    p = raiz / ARCHIVO_REVISION
    p.parent.mkdir(parents=True, exist_ok=True)
    datos = {"nota": "Registro de revisiones por un segundo par (append-only). La herramienta "
                     "no revisa por nadie: deja constancia de lo que declara la persona revisora.",
             "revisiones": revisiones}
    p.write_bytes((json.dumps(datos, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return entrada


def estado(raiz) -> Dict:
    """Última revisión y su vigencia: «vigente», «vencida» (cambió un entregable) o «sin revisión»."""
    raiz = Path(raiz)
    revs = _cargar_revisiones(raiz)
    if not revs:
        return {"ultima": None, "vigencia": "sin revisión", "cambiados": []}
    ultima = revs[-1]
    actuales = _huellas(raiz)
    cambiados = sorted(rel for rel, h in ultima.get("huellas", {}).items() if actuales.get(rel) != h)
    return {"ultima": ultima, "vigencia": "vencida" if cambiados else "vigente",
            "cambiados": cambiados}
